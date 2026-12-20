from __future__ import annotations

import getpass
import json
import os
from pathlib import Path

import typer

from . import paths, secrets

app = typer.Typer(help="ReelForge - automated explainer Reels / Shorts factory", no_args_is_help=True)


@app.callback()
def _init() -> None:
    import sys

    for s in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252 (no ₹ or emoji)
        try:
            s.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass

secrets_app = typer.Typer(help="Manage API keys (stored in the OS keychain: Credential Manager / macOS Keychain)")
connect_app = typer.Typer(help="Connect publishing accounts (one-time)")
topics_app = typer.Typer(help="Topic backlog")
app.add_typer(secrets_app, name="secrets")
app.add_typer(connect_app, name="connect")
app.add_typer(topics_app, name="topics")


def _offline(flag: bool) -> None:
    if flag:
        os.environ["REELFORGE_OFFLINE"] = "1"
        from .config import reload_config

        reload_config()
        if "REELFORGE_DATA" not in os.environ:
            paths.use_data_dir(paths.ROOT / "data" / "demo")


@app.command()
def ui(port: int = 8765, no_browser: bool = False, offline: bool = False) -> None:
    """Start the local app (Start / Review / Setup pages) in your browser."""
    _offline(offline)
    import threading
    import webbrowser

    import uvicorn

    from .app.server import create_app

    url = f"http://127.0.0.1:{port}"
    if not no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    typer.echo(f"ReelForge running at {url}  (Ctrl+C to stop)")
    uvicorn.run(create_app(), host="127.0.0.1", port=port, log_level="warning")


@app.command()
def preflight(offline: bool = False) -> None:
    """Check tools, keys, tokens, quotas and budget."""
    _offline(offline)
    from .db import DB
    from .preflight import run_checks

    for c in run_checks(DB()):
        icon = {"ok": "OK  ", "warn": "WARN", "fail": "FAIL"}[c.status]
        typer.echo(f"[{icon}] {c.name}: {c.detail}")


@app.command()
def run(offline: bool = typer.Option(False, help="Demo mode: fixture content, no network, no publishing"),
        yes: bool = typer.Option(False, "--yes", "-y", help="Skip the start confirmation")) -> None:
    """Produce today's video up to the review step (no questions asked after you confirm)."""
    _offline(offline)
    from .db import DB
    from .pipeline import Pipeline
    from .preflight import blocking, run_checks

    checks = run_checks(DB())
    for c in checks:
        typer.echo(f"  [{c.status.upper():4}] {c.name}: {c.detail}")
    if blocking(checks):
        raise typer.Exit("Fix the FAIL items above first (see `reelforge ui` -> Setup).")
    if not yes and not typer.confirm("Start today's video generation?", default=True):
        raise typer.Exit()
    ep = Pipeline(progress=lambda s, m: None).produce()
    typer.echo(f"\nReady for review: {ep.path('renders/final.mp4')}")
    typer.echo(f"Approve: reelforge approve {ep.id}   |   Changes: reelforge feedback {ep.id} \"your notes\"")


@app.command()
def approve(episode_id: str | None = typer.Argument(None), offline: bool = False) -> None:
    """Publish the reviewed video to Instagram + YouTube."""
    _offline(offline)
    from .pipeline import Pipeline, awaiting_review

    ep_id = episode_id or (awaiting_review().id if awaiting_review() else None)
    if not ep_id:
        raise typer.Exit("No episode awaiting review.")
    typer.echo(json.dumps(Pipeline().approve(ep_id), indent=2))


@app.command()
def feedback(episode_id: str, notes: str, no_global: bool = False, offline: bool = False) -> None:
    """Send improvement notes; the affected stages are re-run and a new cut is produced."""
    _offline(offline)
    from .pipeline import Pipeline

    ep = Pipeline().request_changes(episode_id, notes, keep_global=not no_global)
    typer.echo(f"Revised cut ready: {ep.path('renders/final.mp4')}")


@app.command()
def reject(episode_id: str) -> None:
    """Discard this episode's topic; next run picks another."""
    from .pipeline import Pipeline

    Pipeline().reject(episode_id)
    typer.echo("Rejected.")


@app.command()
def analytics() -> None:
    """Pull due 24h / 7d analytics for published videos."""
    from .db import DB
    from .stages.learn import collect_due

    typer.echo(f"Collected {collect_due(DB())} snapshots")


@app.command()
def voices(text: str = "Why did Greenwich become zero degrees longitude in 1884?",
           speakers: str = "shubh,aditya,rahul,anand,priya,ritu,kavya,neha") -> None:
    """Audition Sarvam narrators: writes sample WAVs to data/voices/ for a blind listening test."""
    from .config import get_config
    from .providers.tts import SarvamTTS

    out = paths.DATA_DIR / "voices"
    out.mkdir(parents=True, exist_ok=True)
    cfg = get_config()
    for sp in speakers.split(","):
        t = SarvamTTS(None)
        t.speaker = sp.strip()
        p = out / f"{t.model.replace(':', '_')}_{t.speaker}.wav"
        t.synthesize(text, p)
        typer.echo(f"  {p}")
    typer.echo(f"Pick one and set tts.sarvam.speaker in config/providers.yaml (currently '{cfg.p('tts.sarvam.speaker')}').")


@app.command("setup-kokoro")
def setup_kokoro() -> None:
    """Download the free local Kokoro TTS model (~340 MB). Also run: uv sync --extra kokoro"""
    import httpx

    base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    d = paths.ROOT / "data" / "models" / "kokoro"
    d.mkdir(parents=True, exist_ok=True)
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        dst = d / name
        if dst.exists():
            continue
        typer.echo(f"Downloading {name} ...")
        with httpx.stream("GET", base + name, follow_redirects=True, timeout=600) as r:
            r.raise_for_status()
            with dst.open("wb") as f:
                for chunk in r.iter_bytes(1 << 20):
                    f.write(chunk)
    typer.echo(f"Kokoro model ready in {d}")


# ---- secrets ----------------------------------------------------------
@secrets_app.command("status")
def secrets_status() -> None:
    for k, ok in secrets.status().items():
        typer.echo(f"  {'set ' if ok else '----'}  {k:28} {secrets.KNOWN_SECRETS[k]}")


@secrets_app.command("set")
def secrets_set(name: str, value: str | None = typer.Option(None, help="Omit to type it hidden")) -> None:
    name = name.upper()
    if name not in secrets.KNOWN_SECRETS:
        typer.echo(f"Unknown secret. Known: {', '.join(secrets.KNOWN_SECRETS)}")
        raise typer.Exit(1)
    secrets.set_secret(name, value or getpass.getpass(f"{name}: "))
    typer.echo("Saved to the OS keychain.")


@secrets_app.command("delete")
def secrets_delete(name: str) -> None:
    secrets.delete_secret(name.upper())


@app.command("revoke-all")
def revoke_all() -> None:
    """Delete every stored key and token from this PC."""
    if typer.confirm("Delete ALL ReelForge keys and tokens from the OS keychain?"):
        for k in secrets.KNOWN_SECRETS:
            secrets.delete_secret(k)
        typer.echo("Done. Also remove app access at https://myaccount.google.com/permissions and "
                   "Facebook Settings > Business integrations.")


# ---- connect ------------------------------------------------------------
@connect_app.command("instagram")
def connect_instagram(token: str = typer.Option(..., prompt=True, hide_input=True,
                                                help="User access token from Graph API Explorer")) -> None:
    from .providers.instagram import InstagramPublisher

    typer.echo(f"Connected Instagram account: @{InstagramPublisher().connect(token)}")


@connect_app.command("youtube")
def connect_youtube(client_secret: Path = typer.Option(..., exists=True, help="OAuth desktop client JSON")) -> None:
    from .providers.youtube import YouTubePublisher

    typer.echo(f"Connected YouTube channel: {YouTubePublisher().connect(client_secret.read_text())}")


# ---- topics ----------------------------------------------------------------
@topics_app.command("list")
def topics_list() -> None:
    from .db import DB

    for t in DB().q("SELECT id, status, series, question FROM topics ORDER BY status, id"):
        typer.echo(f"  {t['id']:>3} {t['status']:15} {t['series']:17} {t['question']}")


@topics_app.command("add")
def topics_add(question: str, series: str = "everyday_science", visual_idea: str = "") -> None:
    from .db import DB

    typer.echo(f"Added topic #{DB().add_topic(question, series, visual_idea)}")


if __name__ == "__main__":
    app()
