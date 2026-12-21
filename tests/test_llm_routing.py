import httpx

from reelforge.config import get_config
from reelforge.db import DB
from reelforge.engine.budget import Budget
from reelforge.providers.llm import GeminiProvider, LLMHub, LLMRequest


def _online(monkeypatch):
    cfg = get_config()
    monkeypatch.setitem(cfg.settings.setdefault("run", {}), "offline", False)
    return cfg


def _resp(url, status=200, **body):
    return httpx.Response(status, json=body, request=httpx.Request("POST", url))


def test_premium_script_model_is_charged_then_skipped_at_budget_guard(monkeypatch):
    cfg = _online(monkeypatch)
    monkeypatch.setitem(cfg.providers["llm"]["roles"], "script_writer",
                        ["openrouter:anthropic/claude-sonnet-5.5", "groq"])
    monkeypatch.setenv("REELFORGE_OPENROUTER_API_KEY", "or-key")
    monkeypatch.setenv("REELFORGE_GROQ_API_KEY", "groq-key")
    models = []

    def fake_post(url, json=None, **kw):
        models.append(json["model"])
        usage = {"prompt_tokens": 1000, "completion_tokens": 400}
        if "openrouter" in url:
            usage["cost"] = 0.01
        return _resp(url, choices=[{"message": {"content": '{"ok": true}'}}], usage=usage)

    monkeypatch.setattr(httpx, "post", fake_post)
    db = DB()
    res = LLMHub(db, "ep1").generate("script_writer", LLMRequest(prompt="x", task="script_write"))
    assert res.label == "openrouter:anthropic/claude-sonnet-5.5"
    assert abs(db.month_spend() - 0.01 * cfg.p("llm.usd_inr")) < 1e-6

    db.record_spend("sarvam", Budget(db).cap)  # past the soft cap -> free providers only
    res2 = LLMHub(db, "ep1").generate("script_writer", LLMRequest(prompt="x", task="script_write"))
    assert res2.provider == "groq" and models[-1] == cfg.p("llm.groq.model")


def test_unset_premium_roles_fall_back_to_free_chains(monkeypatch):
    cfg = _online(monkeypatch)
    monkeypatch.delitem(cfg.providers["llm"]["roles"], "script_critic")
    monkeypatch.setenv("REELFORGE_GROQ_API_KEY", "groq-key")
    assert [p.label for p in LLMHub().chain("script_critic")][0].startswith("groq")


def test_gemini_skips_models_not_usable_on_free_key(monkeypatch):
    cfg = _online(monkeypatch)
    monkeypatch.setenv("REELFORGE_GEMINI_API_KEY", "g-key")
    monkeypatch.setitem(cfg.providers["llm"]["gemini"], "preferred_models", ["gemini-4-neon", "gemini-helium"])
    listed = [{"name": f"models/{m}", "supportedGenerationMethods": ["generateContent"]}
              for m in ("gemini-4-neon", "gemini-helium")]
    monkeypatch.setattr(httpx, "get", lambda url, **kw: httpx.Response(200, json={"models": listed},
                                                                      request=httpx.Request("GET", url)))

    def fake_post(url, json=None, **kw):
        if "gemini-4-neon" in url:
            return _resp(url, 429, error={"message": "Quota exceeded for metric generate_content_free_tier_requests, limit: 0"})
        return _resp(url, candidates=[{"content": {"parts": [{"text": "hello"}]}}],
                     usageMetadata={"promptTokenCount": 5, "candidatesTokenCount": 2})

    monkeypatch.setattr(httpx, "post", fake_post)
    res = GeminiProvider().generate(LLMRequest(prompt="hi"))
    assert (res.model, res.text, res.in_tokens) == ("gemini-helium", "hello", 5)
    assert GeminiProvider().model() == "gemini-helium"  # unusable model remembered for the rest of the day


def test_openrouter_caps_output_and_stops_calling_after_402(monkeypatch):
    cfg = _online(monkeypatch)
    monkeypatch.setitem(cfg.providers["llm"]["roles"], "script_writer",
                        ["openrouter:anthropic/claude-sonnet-5.5", "groq"])
    monkeypatch.setenv("REELFORGE_OPENROUTER_API_KEY", "or-key")
    monkeypatch.setenv("REELFORGE_GROQ_API_KEY", "groq-key")
    calls = []

    def fake_post(url, json=None, **kw):
        calls.append((url, json.get("max_tokens")))
        if "openrouter" in url:
            return _resp(url, 402, error={"message": "This request requires more credits, or fewer max_tokens."})
        return _resp(url, choices=[{"message": {"content": '{"ok": true}'}}], usage={})

    monkeypatch.setattr(httpx, "post", fake_post)
    hub = LLMHub(DB(), "ep1")
    for _ in range(3):
        assert hub.generate("script_writer", LLMRequest(prompt="x", task="script_write")).provider == "groq"
    openrouter_calls = [c for c in calls if "openrouter" in c[0]]
    assert openrouter_calls == [(openrouter_calls[0][0], cfg.p("llm.max_output_tokens"))]  # tried once, capped


def test_gemini_overloaded_model_moves_to_next_without_blacklisting(monkeypatch):
    cfg = _online(monkeypatch)
    monkeypatch.setenv("REELFORGE_GEMINI_API_KEY", "g-key")
    monkeypatch.setitem(cfg.providers["llm"]["gemini"], "preferred_models", ["gemini-helium", "gemini-3.8-flash"])
    monkeypatch.setattr("reelforge.providers.llm.time.sleep", lambda s: None)
    listed = [{"name": f"models/{m}", "supportedGenerationMethods": ["generateContent"]}
              for m in ("gemini-helium", "gemini-3.8-flash")]
    monkeypatch.setattr(httpx, "get", lambda url, **kw: httpx.Response(200, json={"models": listed},
                                                                      request=httpx.Request("GET", url)))

    def fake_post(url, json=None, **kw):
        if "gemini-helium" in url:
            return _resp(url, 503, error={"message": "This model is currently experiencing high demand."})
        return _resp(url, candidates=[{"content": {"parts": [{"text": "ok"}]}}])

    monkeypatch.setattr(httpx, "post", fake_post)
    assert GeminiProvider().generate(LLMRequest(prompt="hi")).model == "gemini-3.8-flash"
    assert GeminiProvider().model() == "gemini-helium"  # busy is temporary: still first choice next time
