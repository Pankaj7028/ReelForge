from __future__ import annotations

import logging
import sys
from pathlib import Path

from .. import secrets

_secret_values: list[tuple[str, str]] = []


def refresh_redaction() -> None:
    _secret_values.clear()
    for k in secrets.KNOWN_SECRETS:
        v = secrets.get_secret(k)
        if v and len(v) > 8:
            _secret_values.append((k, v))


class _Redact(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        for k, v in _secret_values:
            if v in msg:
                msg = msg.replace(v, f"<{k}>")
        record.msg, record.args = msg, ()
        return True


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    log = logging.getLogger("reelforge")
    if not log.handlers:
        h = logging.StreamHandler(sys.stdout)
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%H:%M:%S"))
        h.addFilter(_Redact())
        log.addHandler(h)
        log.setLevel(level)
    return log


def attach_file(path: Path) -> logging.Handler:
    h = logging.FileHandler(path, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s"))
    h.addFilter(_Redact())
    logging.getLogger("reelforge").addHandler(h)
    return h


log = setup_logging()
