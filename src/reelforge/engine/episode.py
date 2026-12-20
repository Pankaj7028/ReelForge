from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel

from .. import paths

T = TypeVar("T", bound=BaseModel)


def _replace(src: Path, dst: Path, attempts: int = 8) -> None:
    """Atomic rename; retried because antivirus/indexers on Windows briefly lock freshly written files."""
    for i in range(attempts):
        try:
            src.replace(dst)
            return
        except PermissionError:
            if i == attempts - 1:
                raise
            time.sleep(0.05 * (i + 1))


class Episode:
    """One folder per episode; every stage artifact is a JSON file inside it."""

    def __init__(self, ep_id: str) -> None:
        self.id = ep_id
        self.dir = paths.EPISODES_DIR / ep_id
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "assets").mkdir(exist_ok=True)
        (self.dir / "sources").mkdir(exist_ok=True)
        (self.dir / "renders").mkdir(exist_ok=True)
        self._state_path = self.dir / "state.json"
        self.state: dict[str, Any] = self._read_json(self._state_path) or {
            "id": ep_id,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "status": "new",
            "revision": 1,
            "stages": {},     # stage -> {"hash": str, "done_at": str}
            "gates": {},      # gate  -> GateResult dict
            "loops": {},      # loop counters
            "fix_notes": {},  # stage -> list of notes to apply on next run of that stage
            "history": [],
        }

    @staticmethod
    def new_id(series: str) -> str:
        return f"{datetime.now():%Y-%m-%d_%H%M}_{series[:4]}"

    # ---- generic json artifacts --------------------------------------
    @staticmethod
    def _read_json(p: Path) -> Any:
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        return None

    def path(self, name: str) -> Path:
        return self.dir / name

    def has(self, name: str) -> bool:
        return (self.dir / name).exists()

    def write(self, name: str, obj: BaseModel | dict[str, Any] | list[Any]) -> Path:
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        data = obj.model_dump() if isinstance(obj, BaseModel) else obj
        tmp = p.with_suffix(p.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        _replace(tmp, p)
        return p

    def read(self, name: str, model: type[T]) -> T:
        return model.model_validate(self._read_json(self.dir / name))

    def read_raw(self, name: str) -> Any:
        return self._read_json(self.dir / name)

    # ---- state --------------------------------------------------------
    def save(self) -> None:
        self.write("state.json", self.state)

    def log(self, msg: str) -> None:
        self.state["history"].append({"ts": datetime.now().isoformat(timespec="seconds"), "msg": msg})
        self.save()

    def set_status(self, status: str) -> None:
        self.state["status"] = status
        self.save()

    def mark_stage(self, stage: str, input_hash: str) -> None:
        self.state["stages"][stage] = {"hash": input_hash, "done_at": datetime.now().isoformat(timespec="seconds")}
        self.save()

    def stage_hash(self, stage: str) -> str | None:
        s = self.state["stages"].get(stage)
        return s["hash"] if s else None

    def invalidate_from(self, stages_in_order: list[str], start: str) -> None:
        idx = stages_in_order.index(start)
        for s in stages_in_order[idx:]:
            self.state["stages"].pop(s, None)
        self.save()

    def invalidate(self, stage: str) -> None:
        """Force one stage to re-run; downstream stages re-run only if their input hashes change."""
        self.state["stages"].pop(stage, None)
        self.save()

    def bump_loop(self, key: str) -> int:
        self.state["loops"][key] = self.state["loops"].get(key, 0) + 1
        self.save()
        return self.state["loops"][key]

    def add_fix_notes(self, stage: str, notes: list[str]) -> None:
        self.state["fix_notes"].setdefault(stage, []).extend(n for n in notes if n)
        self.save()

    def pop_fix_notes(self, stage: str) -> list[str]:
        notes = self.state["fix_notes"].pop(stage, [])
        self.save()
        return notes

    def peek_fix_notes(self, stage: str) -> list[str]:
        return list(self.state["fix_notes"].get(stage, []))

    def set_gate(self, result: Any) -> None:
        self.state["gates"][result.gate] = result.model_dump()
        self.save()


def latest_episode_awaiting(status_values: tuple[str, ...] = ("awaiting_review",)) -> Episode | None:
    if not paths.EPISODES_DIR.exists():
        return None
    for d in sorted(paths.EPISODES_DIR.iterdir(), reverse=True):
        sp = d / "state.json"
        if sp.exists():
            st = json.loads(sp.read_text(encoding="utf-8"))
            if st.get("status") in status_values:
                return Episode(d.name)
    return None
