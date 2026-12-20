"""Learning loop: pull analytics at 24h / 7d and turn them into per-series priors for topic selection."""
from __future__ import annotations

import statistics
from datetime import datetime, timedelta
from typing import Any

from ..db import DB
from ..engine.logs import log
from ..providers.instagram import InstagramPublisher
from ..providers.youtube import YouTubePublisher

WINDOWS = {"24h": timedelta(hours=24), "7d": timedelta(days=7)}


def collect_due(db: DB) -> int:
    """Fetch metrics for published episodes whose 24h/7d window has passed and which lack that snapshot."""
    n = 0
    ig, yt = InstagramPublisher(), YouTubePublisher()
    for e in db.q("SELECT * FROM episodes WHERE published_at IS NOT NULL"):
        have = {(a["platform"], a["win"]) for a in db.analytics_for(e["id"])}
        age = datetime.now() - datetime.fromisoformat(e["published_at"])
        for win, delta in WINDOWS.items():
            if age < delta:
                continue
            if e.get("ig_media_id") and ("instagram", win) not in have and ig.configured():
                try:
                    db.save_analytics(e["id"], "instagram", win, ig.insights(e["ig_media_id"]))
                    n += 1
                except Exception as ex:
                    log.info("IG insights failed for %s: %s", e["id"], str(ex)[:120])
            if e.get("yt_video_id") and ("youtube", win) not in have and yt.configured():
                try:
                    db.save_analytics(e["id"], "youtube", win, yt.stats(e["yt_video_id"]))
                    n += 1
                except Exception as ex:
                    log.info("YT stats failed for %s: %s", e["id"], str(ex)[:120])
    return n


def engagement_score(m: dict[str, Any]) -> float | None:
    reach = m.get("reach") or m.get("views")
    if not reach:
        return None
    shares, saves = m.get("shares") or 0, m.get("saved") or 0
    return (shares * 2 + saves) / reach * 1000


def series_priors(db: DB) -> dict[str, float]:
    """Bonus in [-1, +1] per series from 7-day Instagram engagement medians (needs >= 3 posts per series)."""
    by_series: dict[str, list[float]] = {}
    for e in db.q("SELECT id, series FROM episodes WHERE published_at IS NOT NULL"):
        for a in db.analytics_for(e["id"]):
            if a["platform"] == "instagram" and a["win"] == "7d":
                s = engagement_score(a["metrics"])
                if s is not None:
                    by_series.setdefault(e["series"], []).append(s)
    medians = {k: statistics.median(v) for k, v in by_series.items() if len(v) >= 3}
    if len(medians) < 2:
        return {}
    overall = statistics.median(medians.values())
    spread = (max(medians.values()) - min(medians.values())) or 1
    return {k: max(-1.0, min(1.0, (v - overall) / spread * 2)) for k, v in medians.items()}
