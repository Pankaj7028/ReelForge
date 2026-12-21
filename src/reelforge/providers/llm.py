"""LLM providers + per-role fallback chains with model overrides, paid-call budgeting and free-tier model fallback.

Role chains live in config/providers.yaml (llm.roles). Each entry is "provider" or "provider:model", e.g.
    script_writer: ["openrouter:anthropic/claude-sonnet-5.5", gemini, groq]
Paid entries are charged to the monthly budget ledger and skipped automatically once the budget guard
switches to free-only mode.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from .. import paths, secrets
from ..config import get_config
from ..db import DB
from ..engine.budget import Budget
from ..engine.logs import log
from ..util import extract_json
from .errors import RETRIABLE_STATUS, AllProvidersFailed, NotConfigured, ProviderError

T = TypeVar("T", bound=BaseModel)

SECRET_FOR = {"groq": "GROQ_API_KEY", "openrouter": "OPENROUTER_API_KEY", "ollama": None}
ROLE_FALLBACK = {"script_writer": "writer", "script_critic": "critic", "storyboard": "writer"}
DEFAULT_CHAIN = ["gemini", "groq", "openrouter", "ollama"]


@dataclass
class LLMRequest:
    prompt: str
    task: str = "generic"
    system: str | None = None
    json_mode: bool = False
    images: list[Path] = field(default_factory=list)
    video: Path | None = None
    grounding: bool = False
    temperature: float = 0.7


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    sources: list[dict[str, str]] = field(default_factory=list)
    in_tokens: int = 0
    out_tokens: int = 0
    cost_usd: float | None = None  # reported by the API (OpenRouter); else computed from the price table
    cost_inr: float = 0.0

    @property
    def label(self) -> str:
        return f"{self.provider}:{self.model}"


def _http_error(provider: str, r: httpx.Response) -> ProviderError:
    body = r.text[:400]
    return ProviderError(provider, f"HTTP {r.status_code}: {body}", retriable=r.status_code in RETRIABLE_STATUS,
                         status=r.status_code)


def _with_retries(provider: str, fn: Any, attempts: int = 3) -> Any:
    delay = 4.0
    for i in range(attempts):
        try:
            return fn()
        except ProviderError as e:
            if not e.retriable or i == attempts - 1:
                raise
            log.warning("%s transient error (%s); retrying in %.0fs", provider, e.status, delay)
        except (httpx.TimeoutException, httpx.TransportError) as e:
            if i == attempts - 1:
                raise ProviderError(provider, f"network: {e}", retriable=True) from e
            log.warning("%s network error; retrying in %.0fs", provider, delay)
        time.sleep(delay)
        delay *= 2.5
    raise ProviderError(provider, "unreachable")


class LLMProvider:
    name = "base"
    supports_vision = False
    supports_grounding = False
    paid = False
    model_label = ""

    @property
    def label(self) -> str:
        return f"{self.name}:{self.model_label}" if self.model_label else self.name

    def available(self) -> bool:
        return True

    def generate(self, req: LLMRequest) -> LLMResult:  # pragma: no cover - interface
        raise NotImplementedError


def _model_unusable(e: ProviderError) -> bool:
    """Errors that mean 'this model can't be used with this key today' (try the next model, don't retry)."""
    msg = str(e).lower()
    if e.status in (403, 404):
        return True
    if e.status == 400 and any(k in msg for k in ("free tier", "not available", "not supported", "is not found")):
        return True
    return e.status == 429 and any(k in msg for k in ("per day", "perday", "limit: 0", "free_tier"))


class GeminiProvider(LLMProvider):
    name = "gemini"
    supports_vision = True
    supports_grounding = True

    def __init__(self, model: str | None = None) -> None:
        cfg = get_config()
        self.base = cfg.p("llm.gemini.base_url")
        self.preferred: list[str] = cfg.p("llm.gemini.preferred_models", [])
        self.timeout = float(cfg.p("llm.timeout_seconds", 180))
        self.paid = bool(cfg.p("llm.gemini.paid", False))
        self.fixed = model
        self.model_label = model or "auto"

    @property
    def key(self) -> str | None:
        return secrets.get_secret("GEMINI_API_KEY")

    def available(self) -> bool:
        return bool(self.key)

    # -- model selection (daily caches) ------------------------------------
    @staticmethod
    def _daily(name: str) -> Any:
        p = paths.CACHE_DIR / name
        if p.exists():
            c = json.loads(p.read_text())
            if c.get("date") == date.today().isoformat():
                return c["value"]
        return None

    @staticmethod
    def _save_daily(name: str, value: Any) -> None:
        paths.ensure_dirs()
        (paths.CACHE_DIR / name).write_text(json.dumps({"date": date.today().isoformat(), "value": value}))

    def _listed(self) -> list[str]:
        names = self._daily("gemini_models.json")
        if names is None:
            r = httpx.get(f"{self.base}/models", params={"pageSize": 1000}, headers={"x-goog-api-key": self.key or ""},
                          timeout=30)
            if r.status_code != 200:
                raise _http_error(self.name, r)
            names = [m["name"].split("/", 1)[1] for m in r.json().get("models", [])
                     if "generateContent" in m.get("supportedGenerationMethods", [])]
            self._save_daily("gemini_models.json", names)
        return names

    def _bad(self) -> list[str]:
        return self._daily("gemini_bad_models.json") or []

    def _mark_bad(self, model: str) -> None:
        self._save_daily("gemini_bad_models.json", sorted(set(self._bad()) | {model}))

    def candidates(self) -> list[str]:
        if self.fixed:
            return [self.fixed]
        names, bad = self._listed(), set(self._bad())
        skip = ("tts", "image", "live", "audio", "embedding", "transcribe", "robotics", "banana")
        ordered = [p for p in self.preferred if p in names] + \
                  [n for n in names if "flash" in n and not any(s in n for s in skip)]
        return list(dict.fromkeys(m for m in ordered if m not in bad))

    def model(self) -> str:
        c = self.candidates()
        if not c:
            raise ProviderError(self.name, "no usable Gemini model for this key today")
        return c[0]

    def generate(self, req: LLMRequest) -> LLMResult:
        if not self.key:
            raise NotConfigured(self.name)
        parts: list[dict[str, Any]] = [{"text": req.prompt}]
        for img in req.images:
            mime = mimetypes.guess_type(img.name)[0] or "image/png"
            parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(img.read_bytes()).decode()}})
        if req.video:
            parts.append({"inline_data": {"mime_type": "video/mp4",
                                          "data": base64.b64encode(req.video.read_bytes()).decode()}})
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": req.temperature},
        }
        if req.system:
            body["systemInstruction"] = {"parts": [{"text": req.system}]}
        if req.grounding:
            body["tools"] = [{"google_search": {}}]
        elif req.json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"

        def call(model: str) -> LLMResult:
            r = httpx.post(f"{self.base}/models/{model}:generateContent", json=body,
                           headers={"x-goog-api-key": self.key or ""}, timeout=self.timeout)
            if r.status_code != 200:
                err = _http_error(self.name, r)
                if _model_unusable(err):
                    err.retriable = False
                raise err
            data = r.json()
            cands = data.get("candidates") or []
            if not cands:
                raise ProviderError(self.name, f"no candidates: {str(data.get('promptFeedback'))[:200]}")
            c0 = cands[0]
            text = "".join(p.get("text", "") for p in (c0.get("content") or {}).get("parts", []) if not p.get("thought"))
            sources = []
            for ch in (c0.get("groundingMetadata") or {}).get("groundingChunks", []) or []:
                web = ch.get("web") or {}
                if web.get("uri"):
                    sources.append({"url": web["uri"], "title": web.get("title", "")})
            if not text.strip():
                raise ProviderError(self.name, f"empty response (finishReason={c0.get('finishReason')})", retriable=True)
            um = data.get("usageMetadata") or {}
            return LLMResult(text=text, provider=self.name, model=model, sources=sources,
                             in_tokens=int(um.get("promptTokenCount", 0)),
                             out_tokens=int(um.get("candidatesTokenCount", 0)) + int(um.get("thoughtsTokenCount", 0)))

        last: ProviderError | None = None
        for model in self.candidates():
            try:
                return _with_retries(self.name, lambda m=model: call(m), attempts=2)
            except ProviderError as e:
                if self.fixed:
                    raise
                if _model_unusable(e):
                    log.info("Gemini model %s unavailable for this key today (%s); trying the next one",
                             model, str(e)[:120])
                    self._mark_bad(model)
                elif e.status in (500, 503, 504):
                    log.info("Gemini model %s is overloaded (HTTP %s); trying the next model", model, e.status)
                else:
                    raise
                last = e
        raise last or ProviderError(self.name, "no usable Gemini model for this key today")


class OpenAICompatProvider(LLMProvider):
    def __init__(self, name: str, secret: str | None, model: str | None = None) -> None:
        cfg = get_config()
        self.name = name
        self.secret = secret
        self.base = cfg.p(f"llm.{name}.base_url")
        self.model_name = model or cfg.p(f"llm.{name}.model")
        self.model_label = self.model_name or ""
        self.timeout = float(cfg.p("llm.timeout_seconds", 180))
        self.paid = (name == "openrouter" and not str(self.model_name).endswith(":free")) or \
            bool(cfg.p(f"llm.{name}.paid", False))

    @property
    def key(self) -> str | None:
        return secrets.get_secret(self.secret) if self.secret else "ollama"

    def available(self) -> bool:
        if self.name == "ollama":
            try:
                return httpx.get(self.base.replace("/v1", "/api/tags"), timeout=2).status_code == 200
            except httpx.HTTPError:
                return False
        return bool(self.key)

    def generate(self, req: LLMRequest) -> LLMResult:
        if not self.key:
            raise NotConfigured(self.name)
        if req.images or req.video:
            raise ProviderError(self.name, "vision not supported by this adapter")
        msgs = []
        if req.system:
            msgs.append({"role": "system", "content": req.system})
        msgs.append({"role": "user", "content": req.prompt})
        body: dict[str, Any] = {"model": self.model_name, "messages": msgs, "temperature": req.temperature}
        if req.json_mode:
            body["response_format"] = {"type": "json_object"}
        if self.name == "openrouter":
            body["usage"] = {"include": True}  # ask OpenRouter to report the exact cost of the call
            # Without a cap OpenRouter reserves credit for the model's maximum output (e.g. 65k tokens),
            # which fails with HTTP 402 on small balances. Scripts and reviews need far less.
            body["max_tokens"] = int(get_config().p("llm.max_output_tokens", 6000))

        def call() -> LLMResult:
            r = httpx.post(f"{self.base}/chat/completions", json=body, timeout=self.timeout,
                           headers={"Authorization": f"Bearer {self.key}"})
            if r.status_code == 400 and "response_format" in body:
                body.pop("response_format")
                r = httpx.post(f"{self.base}/chat/completions", json=body, timeout=self.timeout,
                               headers={"Authorization": f"Bearer {self.key}"})
            if r.status_code != 200:
                raise _http_error(self.name, r)
            data = r.json()
            text = data["choices"][0]["message"]["content"] or ""
            if not text.strip():
                raise ProviderError(self.name, "empty response", retriable=True)
            usage = data.get("usage") or {}
            cost = usage.get("cost")
            return LLMResult(text=text, provider=self.name, model=self.model_name,
                             in_tokens=int(usage.get("prompt_tokens", 0) or 0),
                             out_tokens=int(usage.get("completion_tokens", 0) or 0),
                             cost_usd=float(cost) if cost is not None else None)

        return _with_retries(self.name, call)


class OfflineProvider(LLMProvider):
    """Deterministic fixture responses keyed by task. Used for demo runs and tests (no network)."""

    name = "offline"
    supports_vision = True
    supports_grounding = True

    def generate(self, req: LLMRequest) -> LLMResult:
        p = paths.FIXTURES_DIR / "offline" / f"{req.task}.json"
        if not p.exists():
            raise ProviderError(self.name, f"no offline fixture for task '{req.task}'")
        data = json.loads(p.read_text(encoding="utf-8"))
        sources = data.pop("_sources", []) if isinstance(data, dict) else []
        return LLMResult(text=json.dumps(data), provider=self.name, model="fixture", sources=sources)


class LLMHub:
    def __init__(self, db: DB | None = None, episode_id: str = "") -> None:
        self.cfg = get_config()
        self.db = db
        self.episode_id = episode_id
        self.budget = Budget(db) if db is not None else None
        self._cache: dict[str, LLMProvider | None] = {}
        self._avail: dict[str, bool] = {}
        self._offline = OfflineProvider()
        self._disabled: dict[str, str] = {}  # provider label -> reason (credit/auth failures)
        self.calls: list[dict[str, Any]] = []

    def provider(self, entry: str) -> LLMProvider | None:
        if entry not in self._cache:
            name, _, model = entry.partition(":")
            prov: LLMProvider | None = None
            if name == "gemini":
                prov = GeminiProvider(model or None)
            elif name in SECRET_FOR:
                prov = OpenAICompatProvider(name, SECRET_FOR[name], model or None)
            self._cache[entry] = prov
        return self._cache[entry]

    def role_entries(self, role: str) -> list[str]:
        entries = self.cfg.p(f"llm.roles.{role}")
        if not entries and role in ROLE_FALLBACK:
            entries = self.cfg.p(f"llm.roles.{ROLE_FALLBACK[role]}")
        return [str(e) for e in (entries or DEFAULT_CHAIN)]

    def chain(self, role: str) -> list[LLMProvider]:
        if self.cfg.offline:
            return [self._offline]
        out = []
        for entry in self.role_entries(role):
            prov = self.provider(entry)
            if prov is None:
                continue
            if entry not in self._avail:
                self._avail[entry] = prov.available()
            if self._avail[entry]:
                out.append(prov)
        return out

    def configured_any(self, role: str = "writer") -> bool:
        return bool(self.chain(role))

    def _charge(self, prov: LLMProvider, res: LLMResult, task: str) -> None:
        if not prov.paid:
            return
        usd = res.cost_usd
        if usd is None:
            price = (self.cfg.p("llm.prices_usd_per_m", {}) or {}).get(res.model)
            if price:
                usd = (res.in_tokens * float(price[0]) + res.out_tokens * float(price[1])) / 1e6
            else:
                usd = 0.0
                log.warning("No price known for paid model %s; add it to llm.prices_usd_per_m", res.model)
        res.cost_inr = usd * float(self.cfg.p("llm.usd_inr", 100))
        if self.budget and res.cost_inr > 0:
            self.budget.charge(res.label, round(res.cost_inr, 4), self.episode_id,
                               units=res.in_tokens + res.out_tokens, note=task)

    def generate(self, role: str, req: LLMRequest) -> LLMResult:
        errors = []
        chain = self.chain(role)
        if not chain and role in ("research", "vision"):
            chain = self.chain("writer")  # degrade: no grounding/vision-capable provider configured
        free_only = bool(self.budget and self.budget.free_only())
        for prov in chain:
            if (req.images or req.video) and not prov.supports_vision:
                continue
            if prov.paid and free_only:
                errors.append(f"{prov.label}: skipped (budget guard: free providers only)")
                continue
            if prov.label in self._disabled:
                errors.append(f"{prov.label}: skipped ({self._disabled[prov.label]})")
                continue
            r = req
            if req.grounding and not prov.supports_grounding:
                r = LLMRequest(**{**req.__dict__, "grounding": False})
            try:
                res = prov.generate(r)
                self._charge(prov, res, req.task)
                if self.db:
                    self.db.count_call(prov.name)
                self.calls.append({"task": req.task, "provider": prov.name, "model": res.model,
                                   "cost_inr": round(res.cost_inr, 3)})
                return res
            except ProviderError as e:
                if self.db:
                    self.db.count_call(prov.name, failed=True)
                if e.status in (401, 402):  # bad key / no credit: won't fix itself during this run
                    reason = "out of credit" if e.status == 402 else "key rejected"
                    self._disabled[prov.label] = reason
                    log.warning("LLM %s %s - using the next provider for the rest of this run", prov.label, reason)
                else:
                    log.warning("LLM %s failed for %s: %s", prov.label, req.task, str(e)[:300])
                errors.append(str(e)[:200])
        raise AllProvidersFailed(f"All LLM providers failed for role={role} task={req.task}: {errors}")

    def json(self, role: str, req: LLMRequest, model: type[T] | None = None) -> Any:
        """Generate and parse JSON (validated against `model` if given). One self-repair retry."""
        req.json_mode = True
        last_err = ""
        for attempt in range(2):
            r = req if attempt == 0 else LLMRequest(**{**req.__dict__, "prompt": req.prompt + (
                f"\n\nYour previous reply was invalid: {last_err[:500]}\nReturn ONLY valid JSON matching the requested shape.")})
            res = self.generate(role, r)
            try:
                data = extract_json(res.text)
                if model is not None:
                    return model.model_validate(data), res
                return data, res
            except (ValueError, ValidationError) as e:
                last_err = str(e)
                log.warning("Invalid JSON from %s for %s: %s", res.label, req.task, last_err[:200])
        raise AllProvidersFailed(f"Could not obtain valid JSON for {req.task}: {last_err[:300]}")
