"""Local web UI: Start -> (autonomous run) -> Review -> Approve / Request changes. Setup + History pages."""
from __future__ import annotations

import json
import threading
import traceback
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .. import paths, secrets
from ..config import get_config
from ..db import DB
from ..engine.episode import Episode
from ..engine.logs import log

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


class Worker:
    """Single background job runner (one pipeline action at a time)."""

    def __init__(self) -> None:
        self.state = "idle"  # idle | running | done | error | paused
        self.job = ""
        self.stage = ""
        self.message = ""
        self.episode_id: str | None = None
        self.log: deque[dict[str, str]] = deque(maxlen=200)
        self._thread: threading.Thread | None = None

    def progress(self, stage: str, msg: str) -> None:
        self.stage, self.message = stage, msg
        self.log.append({"ts": datetime.now().strftime("%H:%M:%S"), "stage": stage, "msg": msg})

    def busy(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, job: str, fn: Any) -> bool:
        if self.busy():
            return False
        self.state, self.job, self.stage, self.message = "running", job, "", f"Starting {job}"
        self.log.clear()

        def target() -> None:
            try:
                res = fn()
                if isinstance(res, Episode):
                    self.episode_id = res.id
                self.state = "done"
            except Exception as e:
                from ..providers.errors import AllProvidersFailed
                from ..stages.base import StopRun

                self.state = "paused" if isinstance(e, (StopRun, AllProvidersFailed)) else "error"
                self.progress("error", str(e)[:400])
                log.error("Job %s failed: %s\n%s", job, e, traceback.format_exc()[-1200:])
            _notify(f"ReelForge: {self.job} {self.state}", self.message)

        self._thread = threading.Thread(target=target, daemon=True)
        self._thread.start()
        return True

    def snapshot(self) -> dict[str, Any]:
        return {"state": self.state, "job": self.job, "stage": self.stage, "message": self.message,
                "episode_id": self.episode_id, "log": list(self.log)[-40:]}


def _notify(title: str, msg: str) -> None:
    """Desktop notification: Windows toast or macOS Notification Center (best effort, no extra dependency)."""
    import os
    import subprocess
    import sys

    t = title.replace("'", "").replace('"', "")[:60]
    m = msg.replace("'", "").replace('"', "")[:120]
    if sys.platform == "darwin":
        try:
            subprocess.Popen(["osascript", "-e", f'display notification "{m}" with title "{t}" sound name "Glass"'],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass
        return
    if os.name != "nt":
        return
    ps = ("[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
          "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
          f"$x.GetElementsByTagName('text')[0].AppendChild($x.CreateTextNode('{t}')) > $null;"
          f"$x.GetElementsByTagName('text')[1].AppendChild($x.CreateTextNode('{m}')) > $null;"
          "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('ReelForge').Show([Windows.UI.Notifications.ToastNotification]::new($x))")
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def _episode_view(ep: Episode) -> dict[str, Any]:
    r = ep.read_raw
    return {
        "id": ep.id, "state": ep.state, "topic": r("topic.json") or {}, "script": r("script.json") or {},
        "script_review": r("script_review.json") or {},
        "evidence": r("evidence.json") or {}, "package": r("package.json") or {}, "voice": r("voice.json") or {},
        "storyboard": r("storyboard_final.json") or r("storyboard.json") or {}, "posts": r("post_ids.json") or {},
        "assets": r("assets.json") or [],
        "has_video": ep.path("renders/final.mp4").exists(),
        "revisions": sorted(p.name for p in ep.path("renders").glob("rev*.mp4")),
        "frames": sorted(p.name for p in ep.path("frames").glob("*.jpg")) if ep.path("frames").exists() else [],
        "gates": ep.state.get("gates", {}),
    }


def create_app() -> FastAPI:
    app = FastAPI(title="ReelForge")
    worker = Worker()
    db = DB()
    paths.ensure_dirs()
    app.mount("/media", StaticFiles(directory=str(paths.EPISODES_DIR)), name="media")
    app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

    def pipeline():  # type: ignore[no-untyped-def]
        from ..pipeline import Pipeline

        return Pipeline(progress=worker.progress)

    def ctx(request: Request, **kw: Any) -> dict[str, Any]:
        cfg = get_config()
        return {"request": request, "offline": cfg.offline, "channel": cfg.get("channel.name"), **kw}

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request) -> HTMLResponse:
        from ..pipeline import awaiting_review
        from ..preflight import run_checks

        checks = run_checks(db, refresh_tokens=False)
        ep = awaiting_review()
        backlog = db.backlog()
        nxt = next((t for t in backlog if t["series"] == _peek_series(db)), backlog[0] if backlog else None)
        return TEMPLATES.TemplateResponse(request, "home.html", ctx(
            request, checks=checks, awaiting=ep.id if ep else None, worker=worker.snapshot(), next_topic=nxt,
            spent=db.month_spend(), cap=get_config().get("budget.monthly_cap_inr", 500),
            blocking=[c for c in checks if c.status == "fail"]))

    @app.post("/api/start")
    def start() -> JSONResponse:
        ok = worker.start("production", lambda: pipeline().produce())
        return JSONResponse({"started": ok, **worker.snapshot()})

    @app.get("/api/status")
    def status() -> JSONResponse:
        from ..pipeline import awaiting_review

        snap = worker.snapshot()
        ep = awaiting_review()
        snap["awaiting"] = ep.id if ep else None
        return JSONResponse(snap)

    @app.get("/review/{ep_id}", response_class=HTMLResponse)
    def review(request: Request, ep_id: str) -> HTMLResponse:
        if not (paths.EPISODES_DIR / ep_id / "state.json").exists():
            return HTMLResponse("Episode not found", status_code=404)
        ep = Episode(ep_id)
        return TEMPLATES.TemplateResponse(request, "review.html", ctx(request, ep=_episode_view(ep), worker=worker.snapshot()))

    @app.post("/api/approve/{ep_id}")
    def approve(ep_id: str) -> RedirectResponse:
        worker.start("publishing", lambda: pipeline().approve(ep_id))
        return RedirectResponse("/progress", status_code=303)

    @app.post("/api/feedback/{ep_id}")
    def feedback(ep_id: str, notes: str = Form(...), keep_global: bool = Form(False)) -> RedirectResponse:
        worker.start("revision", lambda: pipeline().request_changes(ep_id, notes, keep_global))
        return RedirectResponse("/progress", status_code=303)

    @app.post("/api/reject/{ep_id}")
    def reject(ep_id: str) -> RedirectResponse:
        pipeline().reject(ep_id)
        return RedirectResponse("/", status_code=303)

    @app.get("/progress", response_class=HTMLResponse)
    def progress(request: Request) -> HTMLResponse:
        return TEMPLATES.TemplateResponse(request, "progress.html", ctx(request, worker=worker.snapshot()))

    @app.get("/history", response_class=HTMLResponse)
    def history(request: Request) -> HTMLResponse:
        eps = db.episodes(200)
        for e in eps:
            e["analytics"] = db.analytics_for(e["id"])
        return TEMPLATES.TemplateResponse(request, "history.html", ctx(
            request, episodes=eps, spend=db.spend_by_provider(), month=db.month_spend(),
            quota=db.quota_today(), topics=db.q("SELECT * FROM topics ORDER BY status, id")))

    @app.get("/setup", response_class=HTMLResponse)
    def setup(request: Request, msg: str = "") -> HTMLResponse:
        from ..providers.instagram import InstagramPublisher

        return TEMPLATES.TemplateResponse(request, "setup.html", ctx(
            request, status=secrets.status(), known=secrets.KNOWN_SECRETS, msg=msg,
            ig_days=InstagramPublisher().days_left()))

    @app.post("/api/secret")
    def set_secret(name: str = Form(...), value: str = Form(...)) -> RedirectResponse:
        if name in secrets.KNOWN_SECRETS and value.strip():
            secrets.set_secret(name, value.strip())
        return RedirectResponse(f"/setup?msg=Saved+{name}", status_code=303)

    @app.post("/api/connect/instagram")
    def connect_ig(token: str = Form(...)) -> RedirectResponse:
        from ..providers.instagram import InstagramPublisher

        try:
            user = InstagramPublisher().connect(token.strip())
            msg = f"Connected @{user}"
        except Exception as e:
            msg = f"Instagram connection failed: {str(e)[:200]}"
        return RedirectResponse(f"/setup?msg={msg}", status_code=303)

    @app.post("/api/connect/youtube")
    async def connect_yt(file: UploadFile) -> RedirectResponse:
        raw = (await file.read()).decode("utf-8")
        try:
            json.loads(raw)
        except json.JSONDecodeError:
            return RedirectResponse("/setup?msg=Invalid+client+JSON", status_code=303)
        from ..providers.youtube import YouTubePublisher

        worker.start("youtube-login", lambda: worker.progress("youtube", f"Connected: {YouTubePublisher().connect(raw)}"))
        return RedirectResponse("/progress", status_code=303)

    @app.post("/api/analytics")
    def analytics() -> RedirectResponse:
        from ..stages.learn import collect_due

        worker.start("analytics", lambda: worker.progress("analytics", f"Collected {collect_due(db)} snapshots"))
        return RedirectResponse("/progress", status_code=303)

    return app


def _peek_series(db: DB) -> str:
    rotation = get_config().series.get("rotation", ["everyday_science"])
    last = db.last_series()
    return rotation[(rotation.index(last) + 1) % len(rotation)] if last in rotation else rotation[0]
