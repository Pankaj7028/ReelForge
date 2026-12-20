from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

import yaml

from . import paths


def _load(name: str) -> dict[str, Any]:
    p = paths.CONFIG_DIR / name
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class Config:
    """Thin accessor over the YAML config files with dotted-path lookup."""

    def __init__(self) -> None:
        self.settings = _load("settings.yaml")
        self.providers = _load("providers.yaml")
        self.series = _load("series.yaml")
        self.lexicon = _load("lexicon.yaml")
        if os.environ.get("REELFORGE_OFFLINE") == "1":
            self.settings.setdefault("run", {})["offline"] = True

    def get(self, dotted: str, default: Any = None, source: str = "settings") -> Any:
        node: Any = getattr(self, source)
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def p(self, dotted: str, default: Any = None) -> Any:
        return self.get(dotted, default, source="providers")

    @property
    def offline(self) -> bool:
        return bool(self.get("run.offline", False))

    def series_info(self, key: str) -> dict[str, Any]:
        return self.series.get("series", {}).get(key, {"label": key, "color": "#BDE6F6", "hashtags": []})


@lru_cache(maxsize=1)
def get_config() -> Config:
    return Config()


def reload_config() -> Config:
    get_config.cache_clear()
    return get_config()
