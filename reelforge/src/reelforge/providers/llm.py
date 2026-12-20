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
from ..engine.logs import log
from ..util import extract_json
from .errors import RETRIABLE_STATUS, AllProvidersFailed, NotConfigured, ProviderError

T = TypeVar("T", bound=BaseModel)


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

    def available(self) -> bool:
        return True

    def generate(self, req: LLMRequest) -> LLMResult:  # pragma: no cover - interface
        raise NotImplementedError


class GeminiProvider(LLMProvider):
    name = "gemini"
    supports_vision = True
    supports_grounding = True

    def __init__(self) -> None:
        cfg = get_config()
        self.base = cfg.p("llm.gemini.base_url")
        self.preferred: list[str] = cfg.p("llm.gemini.preferred_models", [])
        self.timeout = float(cfg.p("llm.timeout_seconds", 180))
        self._model: str | None = None

    @property
    def key(self) -> str | None:
        return secrets.get_secret("GEMINI_API_KEY")

    def available(self) -> bool:
        return bool(self.key)

    def model(self) -> str:
        if self._model:
            return self._model
        cache = paths.CACHE_DIR / "gemini_model.json"
        if cache.exists():
            c = json.loads(cache.read_text())
            if c.get("date") == date.today().isoformat() and c.get("preferred") == self.preferred:
                self._model = c["model"]
                return self._model
        r = httpx.get(f"{self.base}/models", params={"pageSize": 1000}, headers={"x-goog-api-key": self.key or ""},
                      timeout=30)
        if r.status_code != 200:
            raise _http_error(self.name, r)
        names = [m["name"].split("/", 1)[1] for m in r.json().get("models", [])
                 if "generateContent" in m.get("supportedGenerationMethods", [])]
        chosen = next((p for p in self.preferred if p in names), None)
        if not chosen:
            flash = [n for n in names if "flash" in n and "tts" not in n and "image" not in n and "live" not in n]
            chosen = flash[0] if flash else (names[0] if names else None)
        if not chosen:
            raise ProviderError(self.name, "no generateContent models available for this key")
        paths.ensure_dirs()
        cache.write_text(json.dumps({"date": date.today().isoformat(), "preferred": self.preferred, "model": chosen}))
        log.info("Gemini model selected: %s", chosen)
        self._model = chosen
        return chosen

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
        model = self.model()

        def call() -> LLMResult:
            r = httpx.post(f"{self.base}/models/{model}:generateContent", json=body,
                           headers={"x-goog-api-key": self.key or ""}, timeout=self.timeout)
            if r.status_code != 200:
                raise _http_error(self.name, r)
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
            return LLMResult(text=text, provider=self.name, model=model, sources=sources)

        return _with_retries(self.name, call)


class OpenAICompatProvider(LLMProvider):
    def __init__(self, name: str, secret: str | None) -> None:
        cfg = get_config()
        self.name = name
        self.secret = secret
        self.base = cfg.p(f"llm.{name}.base_url")
        self.model_name = cfg.p(f"llm.{name}.model")
        self.timeout = float(cfg.p("llm.timeout_seconds", 180))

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

        def call() -> LLMResult:
            r = httpx.post(f"{self.base}/chat/completions", json=body, timeout=self.timeout,
                           headers={"Authorization": f"Bearer {self.key}"})
            if r.status_code == 400 and "response_format" in body:
                body.pop("response_format")
                r = httpx.post(f"{self.base}/chat/completions", json=body, timeout=self.timeout,
                               headers={"Authorization": f"Bearer {self.key}"})
            if r.status_code != 200:
                raise _http_error(self.name, r)
            text = r.json()["choices"][0]["message"]["content"] or ""
            if not text.strip():
                raise ProviderError(self.name, "empty response", retriable=True)
            return LLMResult(text=text, provider=self.name, model=self.model_name)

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
    def __init__(self, db: DB | None = None) -> None:
        self.cfg = get_config()
        self.db = db
        self._providers: dict[str, LLMProvider] = {
            "gemini": GeminiProvider(),
            "groq": OpenAICompatProvider("groq", "GROQ_API_KEY"),
            "openrouter": OpenAICompatProvider("openrouter", "OPENROUTER_API_KEY"),
            "ollama": OpenAICompatProvider("ollama", None),
            "offline": OfflineProvider(),
        }
        self._avail: dict[str, bool] = {}
        self.calls: list[dict[str, str]] = []

    def chain(self, role: str) -> list[LLMProvider]:
        if self.cfg.offline:
            return [self._providers["offline"]]
        names = self.cfg.p(f"llm.roles.{role}", ["gemini", "groq", "openrouter", "ollama"])
        out = []
        for n in names:
            prov = self._providers.get(n)
            if prov is None:
                continue
            if n not in self._avail:
                self._avail[n] = prov.available()
            if self._avail[n]:
                out.append(prov)
        return out

    def configured_any(self, role: str = "writer") -> bool:
        return bool(self.chain(role))

    def generate(self, role: str, req: LLMRequest) -> LLMResult:
        errors = []
        chain = self.chain(role)
        if not chain and role in ("research", "vision"):
            chain = self.chain("writer")  # degrade: no grounding/vision-capable provider configured
        for prov in chain:
            if (req.images or req.video) and not prov.supports_vision:
                continue
            r = req
            if req.grounding and not prov.supports_grounding:
                r = LLMRequest(**{**req.__dict__, "grounding": False})
            try:
                res = prov.generate(r)
                if self.db:
                    self.db.count_call(prov.name)
                self.calls.append({"task": req.task, "provider": prov.name, "model": res.model})
                return res
            except ProviderError as e:
                if self.db:
                    self.db.count_call(prov.name, failed=True)
                log.warning("LLM %s failed for %s: %s", prov.name, req.task, str(e)[:300])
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
                log.warning("Invalid JSON from %s for %s: %s", res.provider, req.task, last_err[:200])
        raise AllProvidersFailed(f"Could not obtain valid JSON for {req.task}: {last_err[:300]}")
