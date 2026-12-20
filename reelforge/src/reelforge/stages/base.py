from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..config import Config
from ..db import DB
from ..engine.budget import Budget
from ..engine.episode import Episode
from ..providers.llm import LLMHub


class Rewind(Exception):
    """Ask the runner to re-run from `stage` with fix notes (bounded by loop limits)."""

    def __init__(self, stage: str, notes: list[str], reason: str = "") -> None:
        super().__init__(f"rewind to {stage}: {reason}")
        self.stage = stage
        self.notes = notes
        self.reason = reason


class SkipTopic(Exception):
    """The current topic cannot be produced well; pick another one."""


class StopRun(Exception):
    """Unrecoverable for now (e.g. all providers down). State is kept; next start resumes."""


@dataclass
class Ctx:
    ep: Episode
    db: DB
    cfg: Config
    llm: LLMHub
    budget: Budget
    progress: Callable[[str, str], None] = field(default=lambda s, m: None)

    def say(self, stage: str, msg: str) -> None:
        from ..engine.logs import log

        log.info("[%s] %s", stage, msg)
        self.ep.log(f"{stage}: {msg}")
        self.progress(stage, msg)
