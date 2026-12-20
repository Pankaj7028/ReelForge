"""Orchestrator: runs the stage DAG with caching, bounded rewinds, topic fallback and checkpoint resume."""
from __future__ import annotations

import shutil
import traceback
from collections.abc import Callable
from datetime import datetime
from typing import Any

from . import paths
from .config import get_config
from .db import DB
from .engine.budget import Budget
from .engine.episode import Episode, latest_episode_awaiting
from .engine.lock import RunLock
from .engine.logs import attach_file, log, refresh_redaction
from .providers.errors import AllProvidersFailed
from .providers.llm import LLMHub
from .stages import (
    compliance,
    feedback,
    package,
    publish,
    qa,
    render,
    research,
    script,
    storyboard,
    timeline,
    topic,
    visuals,
    voice,
)
from .stages.base import Ctx, Rewind, SkipTopic, StopRun
from .util import prompt_version, stable_hash

STAGES: list[tuple[str, Callable[[Ctx], Any], list[str], list[str]]] = [
    # name, fn, input artifacts, prompt names (versions feed the cache key)
    ("topic", topic.run, [], ["topic_ideas", "topic_score"]),
    ("research", research.run, ["topic.json"], ["research_search", "research_claims"]),
    ("script", script.run, ["evidence.json"], ["script_write", "script_critic"]),
    ("storyboard", storyboard.run, ["script.json"], ["storyboard", "storyboard_review"]),
    ("voice", voice.run, ["script.json"], []),
    ("visuals", visuals.run, ["storyboard.json"], ["image_qa"]),
    ("timeline", timeline.run, ["voice.json", "storyboard_final.json", "script.json"], []),
    ("render", render.run, ["props.json", "assets.json"], []),
    ("qa", qa.run, ["props.json"], ["render_review", "answer_match"]),
    ("package", package.run, ["script.json", "evidence.json", "timeline.json"], ["package"]),
    ("compliance", compliance.run, ["package.json", "assets.json"], []),
]
NAMES = [s[0] for s in STAGES]
ProgressCb = Callable[[str, str], None]


def input_hash(ep: Episode, inputs: list[str], prompts: list[str], stage: str) -> str:
    parts: dict[str, Any] = {p: prompt_version(p) for p in prompts}
    for name in inputs:
        f = ep.path(name)
        parts[name] = stable_hash(f.read_text(encoding="utf-8")) if f.exists() else None
    parts["notes"] = ep.peek_fix_notes(stage)
    return stable_hash(parts)


class Pipeline:
    def __init__(self, progress: ProgressCb | None = None) -> None:
        paths.ensure_dirs()
        self.cfg = get_config()
        self.db = DB()
        self.progress = progress or (lambda s, m: None)
        refresh_redaction()

    def _ctx(self, ep: Episode) -> Ctx:
        return Ctx(ep=ep, db=self.db, cfg=self.cfg, llm=LLMHub(self.db, ep.id), budget=Budget(self.db), progress=self.progress)

    # ---------------------------------------------------------------
    def resume_or_new(self) -> Episode:
        """Resume an unfinished production; else start a new episode."""
        if paths.EPISODES_DIR.exists():
            for d in sorted(paths.EPISODES_DIR.iterdir(), reverse=True):
                ep = Episode(d.name) if (d / "state.json").exists() else None
                if ep and ep.state.get("status") in ("producing", "paused", "new", "revising"):
                    log.info("Resuming episode %s (status %s)", ep.id, ep.state["status"])
                    return ep
        return Episode(Episode.new_id("ep"))

    def produce(self, ep: Episode | None = None, start_from: str | None = None) -> Episode:
        """Run stages until the video is ready for review. Never prompts the user."""
        lock = RunLock()
        if not lock.acquire():
            raise RuntimeError("Another ReelForge run is already in progress")
        ep = ep or self.resume_or_new()
        handler = attach_file(ep.path("run.log"))
        run_id = self.db.start_run(ep.id)
        ep.set_status("producing")
        try:
            if start_from:
                ep.invalidate(start_from)
            self._run_stages(ep, run_id)
            ep.set_status("awaiting_review")
            self.db.upsert_episode(ep.id, state="awaiting_review", revision=ep.state["revision"],
                                   score=(ep.state["gates"].get("G6_final_review") or {}).get("score"))
            self.db.update_run(run_id, status="done", stage="review", message="Ready for review",
                               ended=datetime.now().isoformat(timespec="seconds"))
            self.progress("review", "Ready for your review")
            self._maybe_auto_publish(ep)
            return ep
        except (StopRun, AllProvidersFailed) as e:
            ep.set_status("paused")
            ep.log(f"PAUSED: {e}")
            self.db.update_run(run_id, status="paused", message=str(e)[:500])
            self.progress("paused", f"Paused: {str(e)[:300]}. Start again later to resume.")
            raise
        except Exception as e:
            ep.set_status("paused")
            ep.log(f"ERROR: {e}\n{traceback.format_exc()[-1500:]}")
            self.db.update_run(run_id, status="error", message=str(e)[:500])
            self.progress("error", f"Error: {str(e)[:300]}. Start again to resume from the last checkpoint.")
            raise
        finally:
            lock.release()
            log.removeHandler(handler)
            handler.close()

    def _run_stages(self, ep: Episode, run_id: int) -> None:
        ctx = self._ctx(ep)
        i = 0
        while i < len(STAGES):
            name, fn, inputs, prompts = STAGES[i]
            h = input_hash(ep, inputs, prompts, name)
            if ep.stage_hash(name) == h:
                i += 1
                continue
            self.db.update_run(run_id, stage=name, message=f"Running {name}")
            try:
                fn(ctx)
                ep.mark_stage(name, input_hash(ep, inputs, prompts, name))
                i += 1
            except Rewind as rw:
                n = ep.bump_loop(f"rewind:{name}")
                if n > 3:
                    log.warning("Rewind limit hit for %s; continuing", name)
                    ep.mark_stage(name, h)
                    i += 1
                    continue
                ctx.say(name, f"Sending back to '{rw.stage}': {rw.reason}")
                ep.add_fix_notes(rw.stage, rw.notes)
                ep.invalidate(rw.stage)
                i = NAMES.index(rw.stage)
            except SkipTopic as st:
                n = ep.bump_loop("topic")
                ctx.say(name, f"Dropping topic: {st}")
                self._drop_topic(ep, str(st))
                if n >= int(self.cfg.get("gates.loops.topic", 3)):
                    raise StopRun(f"{n} topics failed in a row; check provider health") from st
                i = 0

    def _drop_topic(self, ep: Episode, reason: str, status: str = "needs_research") -> None:
        t = ep.read_raw("topic.json") or {}
        if t.get("backlog_id"):
            self.db.set_topic_status(int(t["backlog_id"]), status, reason[:200])
        ep.state.setdefault("rejected_topics", []).append(t.get("question", ""))
        for f in ("topic.json", "evidence.json", "script.json", "storyboard.json", "storyboard_final.json",
                  "voice.json", "voice.wav", "timeline.json", "props.json", "assets.json", "package.json"):
            ep.path(f).unlink(missing_ok=True)
        for sub in ("sources", "assets", "frames"):
            shutil.rmtree(ep.path(sub), ignore_errors=True)
            ep.path(sub).mkdir(exist_ok=True)
        ep.state["stages"], ep.state["gates"], ep.state["fix_notes"] = {}, {}, {}
        ep.state["loops"] = {"topic": ep.state["loops"].get("topic", 0)}
        ep.save()

    def _maybe_auto_publish(self, ep: Episode) -> None:
        thr = self.cfg.get("run.auto_publish_if_score")
        review_required = self.cfg.get("run.review_required", True)
        score = (ep.state["gates"].get("G6_final_review") or {}).get("score")
        all_pass = all(g.get("passed") for k, g in ep.state["gates"].items() if k.startswith(("G2", "G3", "G6", "G7")))
        if (not review_required or (thr is not None and score is not None and score >= float(thr))) and all_pass:
            log.info("Auto-publishing (score %s)", score)
            self.approve(ep.id)

    # ---------------------------------------------------------------
    def approve(self, ep_id: str) -> dict[str, Any]:
        ep = Episode(ep_id)
        ep.set_status("publishing")
        self.progress("publish", "Publishing")
        state = publish.run(self._ctx(ep))
        if state.get("skipped"):
            ep.set_status("approved_offline")
            self.db.upsert_episode(ep.id, state="approved_offline")
        self.progress("done", "Done")
        return state

    def request_changes(self, ep_id: str, notes: str, keep_global: bool = True) -> Episode:
        ep = Episode(ep_id)
        ctx = self._ctx(ep)
        ctx.say("feedback", "Interpreting your notes")
        earliest, actions = feedback.apply(ctx, notes, keep_global)
        ep.state["revision"] = ep.state.get("revision", 1) + 1
        ep.state["loops"] = {k: v for k, v in ep.state["loops"].items() if k == "topic"}
        prev = ep.path("renders/final.mp4")
        if prev.exists():
            shutil.copy2(prev, ep.path(f"renders/rev{ep.state['revision'] - 1}.mp4"))
        if earliest == "topic":
            self._drop_topic(ep, "owner asked for a different topic", status="rejected")
            earliest = "topic"
        ep.set_status("revising")
        ctx.say("feedback", f"{len(actions)} actions; re-running from '{earliest}'")
        return self.produce(ep, start_from=earliest)

    def reject(self, ep_id: str) -> None:
        ep = Episode(ep_id)
        self._drop_topic(ep, "rejected by owner", status="rejected")
        ep.set_status("rejected")
        self.db.upsert_episode(ep.id, state="rejected")


def awaiting_review() -> Episode | None:
    return latest_episode_awaiting()
