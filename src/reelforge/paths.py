from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("REELFORGE_HOME", Path(__file__).resolve().parents[2]))
CONFIG_DIR = ROOT / "config"
PROMPTS_DIR = ROOT / "prompts"
MEMORY_DIR = ROOT / "memory"
DATA_DIR = Path(os.environ.get("REELFORGE_DATA", ROOT / "data"))
EPISODES_DIR = DATA_DIR / "episodes"
CACHE_DIR = DATA_DIR / "cache"
BACKLOG_DIR = ROOT / "data" / "backlog"
RENDERER_DIR = ROOT / "renderer"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def ensure_dirs() -> None:
    for d in (DATA_DIR, EPISODES_DIR, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)


def use_data_dir(p: Path) -> None:
    """Redirect all runtime data (db, episodes, cache) - used for offline demos and tests."""
    global DATA_DIR, EPISODES_DIR, CACHE_DIR
    DATA_DIR = p
    EPISODES_DIR = p / "episodes"
    CACHE_DIR = p / "cache"
    ensure_dirs()
