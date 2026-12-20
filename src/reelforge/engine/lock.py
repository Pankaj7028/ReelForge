from __future__ import annotations

import os
from pathlib import Path

from .. import paths


class RunLock:
    """Prevents two pipeline runs at once. Stale locks (dead PID) are cleared automatically."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (paths.DATA_DIR / ".run.lock")

    @staticmethod
    def _alive(pid: int) -> bool:
        if pid <= 0:
            return False
        if os.name == "nt":
            import ctypes

            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return False
            code = ctypes.c_ulong()
            ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(h)
            return code.value == 259  # STILL_ACTIVE
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def holder(self) -> int | None:
        if not self.path.exists():
            return None
        try:
            pid = int(self.path.read_text().strip() or 0)
        except ValueError:
            pid = 0
        return pid if self._alive(pid) else None

    def acquire(self) -> bool:
        h = self.holder()
        if h is not None and h != os.getpid():
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(str(os.getpid()))
        return True

    def release(self) -> None:
        if self.path.exists() and self.holder() in (None, os.getpid()):
            self.path.unlink(missing_ok=True)
