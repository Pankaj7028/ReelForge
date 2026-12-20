"""SQLite persistence: topics backlog, episodes, spend ledger, quotas, analytics, run status."""
from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from . import paths

_SCHEMA = """
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    series TEXT NOT NULL,
    visual_idea TEXT DEFAULT '',
    seed_sources TEXT DEFAULT '[]',
    status TEXT DEFAULT 'backlog',      -- backlog | in_progress | used | rejected | needs_research
    note TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    used_at TEXT
);
CREATE TABLE IF NOT EXISTS episodes (
    id TEXT PRIMARY KEY,
    series TEXT,
    question TEXT,
    topic_id INTEGER,
    state TEXT,
    revision INTEGER DEFAULT 1,
    score REAL,
    cost_inr REAL DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    published_at TEXT,
    ig_media_id TEXT,
    ig_permalink TEXT,
    yt_video_id TEXT
);
CREATE TABLE IF NOT EXISTS spend (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT DEFAULT (datetime('now')),
    provider TEXT, episode_id TEXT, inr REAL, units REAL, note TEXT
);
CREATE TABLE IF NOT EXISTS quota (
    day TEXT, provider TEXT, calls INTEGER DEFAULT 0, failures INTEGER DEFAULT 0,
    PRIMARY KEY (day, provider)
);
CREATE TABLE IF NOT EXISTS analytics (
    episode_id TEXT, platform TEXT, win TEXT, metrics TEXT, ts TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (episode_id, platform, win)
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT, started TEXT DEFAULT (datetime('now')), ended TEXT,
    status TEXT, stage TEXT, message TEXT
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT, ts TEXT DEFAULT (datetime('now')), notes TEXT, actions TEXT
);
"""

_lock = threading.RLock()


class DB:
    def __init__(self, path: Path | None = None) -> None:
        paths.ensure_dirs()
        self.path = path or (paths.DATA_DIR / "reelforge.db")
        with self.conn() as c:
            c.executescript(_SCHEMA)
        self.seed_backlog()

    @contextmanager
    def conn(self) -> Iterator[sqlite3.Connection]:
        with _lock:
            c = sqlite3.connect(self.path, timeout=30)
            c.row_factory = sqlite3.Row
            try:
                yield c
                c.commit()
            finally:
                c.close()

    def q(self, sql: str, args: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with self.conn() as c:
            return [dict(r) for r in c.execute(sql, args).fetchall()]

    def x(self, sql: str, args: tuple[Any, ...] = ()) -> int:
        with self.conn() as c:
            cur = c.execute(sql, args)
            return cur.lastrowid or 0

    # ---- topics -------------------------------------------------------
    def seed_backlog(self) -> None:
        if self.q("SELECT COUNT(*) AS n FROM topics")[0]["n"]:
            return
        seed = paths.BACKLOG_DIR / "seed_topics.yaml"
        if not seed.exists():
            return
        data = yaml.safe_load(seed.read_text(encoding="utf-8")) or {}
        for t in data.get("topics", []):
            self.add_topic(t["question"], t["series"], t.get("visual_idea", ""), t.get("seed_sources", []))

    def add_topic(self, question: str, series: str, visual_idea: str = "", seed_sources: list[str] | None = None) -> int:
        return self.x(
            "INSERT INTO topics (question, series, visual_idea, seed_sources) VALUES (?,?,?,?)",
            (question, series, visual_idea, json.dumps(seed_sources or [])),
        )

    def backlog(self) -> list[dict[str, Any]]:
        rows = self.q("SELECT * FROM topics WHERE status='backlog' ORDER BY id")
        for r in rows:
            r["seed_sources"] = json.loads(r["seed_sources"] or "[]")
        return rows

    def all_questions(self) -> list[str]:
        return [r["question"] for r in self.q("SELECT question FROM topics WHERE status IN ('used','in_progress')")] + [
            r["question"] for r in self.q("SELECT question FROM episodes")
        ]

    def set_topic_status(self, topic_id: int, status: str, note: str = "") -> None:
        used = datetime.now().isoformat() if status == "used" else None
        self.x("UPDATE topics SET status=?, note=?, used_at=COALESCE(?, used_at) WHERE id=?", (status, note, used, topic_id))

    # ---- episodes -----------------------------------------------------
    def upsert_episode(self, ep_id: str, **fields: Any) -> None:
        existing = self.q("SELECT id FROM episodes WHERE id=?", (ep_id,))
        if not existing:
            self.x("INSERT INTO episodes (id) VALUES (?)", (ep_id,))
        if fields:
            cols = ", ".join(f"{k}=?" for k in fields)
            self.x(f"UPDATE episodes SET {cols} WHERE id=?", (*fields.values(), ep_id))

    def episodes(self, limit: int = 100) -> list[dict[str, Any]]:
        return self.q("SELECT * FROM episodes ORDER BY created_at DESC LIMIT ?", (limit,))

    def last_series(self) -> str | None:
        r = self.q("SELECT series FROM episodes WHERE series IS NOT NULL ORDER BY created_at DESC LIMIT 1")
        return r[0]["series"] if r else None

    # ---- spend & quota ------------------------------------------------
    def record_spend(self, provider: str, inr: float, episode_id: str = "", units: float = 0, note: str = "") -> None:
        self.x("INSERT INTO spend (provider, episode_id, inr, units, note) VALUES (?,?,?,?,?)",
               (provider, episode_id, inr, units, note))
        if episode_id:
            self.x("UPDATE episodes SET cost_inr = COALESCE(cost_inr,0) + ? WHERE id=?", (inr, episode_id))

    def month_spend(self) -> float:
        r = self.q("SELECT COALESCE(SUM(inr),0) AS s FROM spend WHERE strftime('%Y-%m', ts)=strftime('%Y-%m','now')")
        return float(r[0]["s"])

    def spend_by_provider(self) -> list[dict[str, Any]]:
        return self.q("SELECT provider, ROUND(SUM(inr),2) AS inr, COUNT(*) AS calls FROM spend "
                      "WHERE strftime('%Y-%m', ts)=strftime('%Y-%m','now') GROUP BY provider")

    def count_call(self, provider: str, failed: bool = False) -> None:
        day = datetime.now().strftime("%Y-%m-%d")
        self.x("INSERT INTO quota (day, provider, calls, failures) VALUES (?,?,0,0) ON CONFLICT DO NOTHING", (day, provider))
        self.x("UPDATE quota SET calls=calls+1, failures=failures+? WHERE day=? AND provider=?", (int(failed), day, provider))

    def quota_today(self) -> list[dict[str, Any]]:
        return self.q("SELECT * FROM quota WHERE day=?", (datetime.now().strftime("%Y-%m-%d"),))

    # ---- runs ---------------------------------------------------------
    def start_run(self, episode_id: str) -> int:
        return self.x("INSERT INTO runs (episode_id, status, stage, message) VALUES (?,?,?,?)",
                      (episode_id, "running", "start", "Starting"))

    def update_run(self, run_id: int, **fields: Any) -> None:
        cols = ", ".join(f"{k}=?" for k in fields)
        self.x(f"UPDATE runs SET {cols} WHERE id=?", (*fields.values(), run_id))

    def latest_run(self) -> dict[str, Any] | None:
        r = self.q("SELECT * FROM runs ORDER BY id DESC LIMIT 1")
        return r[0] if r else None

    # ---- analytics / feedback ----------------------------------------
    def save_analytics(self, episode_id: str, platform: str, window: str, metrics: dict[str, Any]) -> None:
        self.x("INSERT OR REPLACE INTO analytics (episode_id, platform, win, metrics) VALUES (?,?,?,?)",
               (episode_id, platform, window, json.dumps(metrics)))

    def analytics_for(self, episode_id: str) -> list[dict[str, Any]]:
        rows = self.q("SELECT * FROM analytics WHERE episode_id=?", (episode_id,))
        for r in rows:
            r["metrics"] = json.loads(r["metrics"])
        return rows

    def save_feedback(self, episode_id: str, notes: str, actions: list[dict[str, Any]]) -> None:
        self.x("INSERT INTO feedback (episode_id, notes, actions) VALUES (?,?,?)", (episode_id, notes, json.dumps(actions)))
