from __future__ import annotations

import hashlib
import json
import re
import string
from pathlib import Path
from typing import Any

import yaml

from . import paths


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stable_hash(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def extract_json(text: str) -> Any:
    """Parse JSON from an LLM reply that may include fences or prose around it."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    m = _FENCE.search(text)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            text = m.group(1)
    # first balanced {...} or [...]
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        while start != -1:
            depth, in_str, esc = 0, False, False
            for i in range(start, len(text)):
                ch = text[i]
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                elif ch == '"':
                    in_str = True
                elif ch == opener:
                    depth += 1
                elif ch == closer:
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(text[start : i + 1])
                        except json.JSONDecodeError:
                            break
            start = text.find(opener, start + 1)
    raise ValueError("No JSON object found in model output")


def render_prompt(name: str, **values: Any) -> str:
    """Load prompts/<name>.md and substitute $placeholders (JSON braces stay intact)."""
    tpl = (paths.PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")
    vals = {k: (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=1)) for k, v in values.items()}
    return string.Template(tpl).safe_substitute(vals)


def prompt_version(name: str) -> str:
    p = paths.PROMPTS_DIR / f"{name}.md"
    return sha256_bytes(p.read_bytes())[:8] if p.exists() else "none"


_WORD = re.compile(r"[a-z0-9']+")


def norm_words(text: str) -> list[str]:
    return _WORD.findall(text.lower().replace("’", "'"))


def style_rules() -> list[str]:
    p = paths.MEMORY_DIR / "style_rules.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
    return [r["rule"] for r in (data or {}).get("rules", []) if r.get("rule")]


def add_style_rule(rule: str, episode_id: str) -> None:
    from datetime import date

    from .config import get_config

    if get_config().offline:  # demo runs must not change the real house style
        return
    p = paths.MEMORY_DIR / "style_rules.yaml"
    data = (yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else None) or {"rules": []}
    if any(r.get("rule", "").strip().lower() == rule.strip().lower() for r in data["rules"]):
        return
    data["rules"].append({"rule": rule.strip(), "added": date.today().isoformat(), "source_episode": episode_id})
    p.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def blocklist() -> list[str]:
    p = paths.MEMORY_DIR / "blocklist.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
    return [t.lower() for t in (data or {}).get("terms", [])]


def blocked_terms(text: str) -> list[str]:
    """Whole-word / whole-phrase matches only ('war' must not match 'warm' or 'software')."""
    low = text.lower()
    return [t for t in blocklist() if re.search(rf"(?<![a-z]){re.escape(t)}(?:s|es)?(?![a-z])", low)]


def apply_lexicon(text: str, lexicon: dict[str, str]) -> str:
    for k, v in lexicon.items():
        if re.match(r"^\w+$", k):
            text = re.sub(rf"\b{re.escape(k)}\b", v, text)
        else:
            text = text.replace(k, v)
    return re.sub(r"\s{2,}", " ", text)
