from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urlparse

import httpx
from rapidfuzz import fuzz

from .. import paths
from ..engine.logs import log
from ..models import Claim, Evidence, GateResult, Source, TopicCandidate
from ..providers.errors import AllProvidersFailed
from ..providers.llm import LLMRequest
from ..util import render_prompt
from .base import Ctx, Rewind, SkipTopic

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "en-IN,en;q=0.9"}
PRIMARY_SUFFIXES = (".gov", ".gov.in", ".nic.in", ".edu", ".ac.in", ".ac.uk", ".int", ".mil", ".gc.ca", ".gov.uk",
                    ".europa.eu")
PRIMARY_DOMAINS = {"nasa.gov", "esa.int", "rmg.co.uk", "qrcode.com", "isro.gov.in", "si.edu", "nhm.ac.uk", "iau.org",
                   "metoffice.gov.uk", "eso.org", "ieee.org", "iso.org", "w3.org", "ietf.org", "royalsociety.org",
                   "nature.com", "science.org", "gutenberg.org", "bipm.org", "itu.int"}
EXPLAINER_DOMAINS = {"britannica.com", "wikipedia.org", "nationalgeographic.com", "scientificamerican.com",
                     "bbc.co.uk", "bbc.com", "howstuffworks.com", "livescience.com", "space.com", "smithsonianmag.com",
                     "khanacademy.org", "physics.org", "theconversation.com", "newscientist.com", "esri.com",
                     "apple.com", "energy.gov", "weather.gov", "noaa.gov", "usgs.gov", "mit.edu"}
BLOCKED_DOMAINS = {"youtube.com", "facebook.com", "instagram.com", "tiktok.com", "x.com", "twitter.com", "reddit.com",
                   "quora.com", "pinterest.com", "medium.com"}


def domain(url: str) -> str:
    d = urlparse(url).netloc.lower()
    return d[4:] if d.startswith("www.") else d


def tier(url: str) -> str:
    d = domain(url)
    if d in PRIMARY_DOMAINS or any(d.endswith("." + p) for p in PRIMARY_DOMAINS) or d.endswith(PRIMARY_SUFFIXES):
        return "primary"
    if any(d == e or d.endswith("." + e) for e in EXPLAINER_DOMAINS):
        return "explainer"
    return "other"


def _norm(t: str) -> str:
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", t).strip().lower()


def quote_found(quote: str, text: str) -> bool:
    q, t = _norm(quote), _norm(text)
    if len(q) < 15:
        return False
    if q in t:
        return True
    return fuzz.partial_ratio(q, t) >= 90


def resolve(url: str) -> str:
    if "vertexaisearch.cloud.google.com" in url or "grounding-api-redirect" in url:
        try:
            r = httpx.get(url, headers=UA, follow_redirects=True, timeout=20)
            return str(r.url)
        except httpx.HTTPError:
            return url
    return url


def _clean_markdown(md: str) -> str:
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)            # images
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)         # links -> text
    md = re.sub(r"[*_`#>]+", "", md)
    return re.sub(r"[ \t]+", " ", md)


def _reader_fallback(url: str) -> tuple[str, str]:
    """Public reader service for pages behind JS bot-challenges (only the public URL is sent)."""
    r = httpx.get(f"https://r.jina.ai/{url}", headers={"Accept": "text/plain"}, timeout=60)
    r.raise_for_status()
    body = r.text
    title_m = re.search(r"^Title:\s*(.+)$", body, re.M)
    content = body.split("Markdown Content:", 1)[-1]
    return _clean_markdown(content), (title_m.group(1).strip() if title_m else "")[:200]


def fetch_text(url: str) -> tuple[str, str]:
    import trafilatura

    from ..config import get_config

    text, title = "", ""
    try:
        r = httpx.get(url, headers=UA, follow_redirects=True, timeout=30)
        if r.status_code == 200:
            html = r.text
            text = trafilatura.extract(html, include_comments=False, include_tables=True, favor_recall=True) or ""
            title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
            title = re.sub(r"\s+", " ", title_m.group(1)).strip()[:200] if title_m else ""
    except httpx.HTTPError as e:
        log.info("Direct fetch failed for %s: %s", url, str(e)[:100])
    if len(text) < 400 and get_config().get("research.reader_fallback", True):
        try:
            text, title = _reader_fallback(url)
        except httpx.HTTPError as e:
            log.info("Reader fallback failed for %s: %s", url, str(e)[:100])
    return text, title


def gather_sources(ctx: Ctx, topic: TopicCandidate) -> list[Source]:
    ep = ctx.ep
    if ctx.cfg.offline:
        out = []
        for i, f in enumerate(sorted((paths.FIXTURES_DIR / "offline" / "sources").glob("*.txt")), 1):
            url, _, body = f.read_text(encoding="utf-8-sig").partition("\n")
            (ep.dir / "sources" / f"S{i}.txt").write_text(body, encoding="utf-8")
            out.append(Source(id=f"S{i}", url=url.strip(), title=f.stem, publisher=domain(url.strip()),
                              tier=tier(url.strip()), fetched_at=datetime.now().isoformat(timespec="seconds"),
                              text_file=f"sources/S{i}.txt", chars=len(body)))
        return out

    urls: list[str] = list(topic.seed_sources)
    try:
        res = ctx.llm.generate("research", LLMRequest(prompt=render_prompt("research_search", question=topic.question),
                                                      task="research_search", grounding=True, temperature=0.2))
        urls += [s["url"] for s in res.sources]
        urls += re.findall(r"https?://[^\s)\]>\"']+", res.text)
        (ep.dir / "sources" / "research_notes.md").write_text(res.text, encoding="utf-8")
    except AllProvidersFailed as e:
        log.warning("Grounded search unavailable: %s", e)

    seen, sources = set(), []
    for u in urls:
        u = resolve(u.rstrip(".,;"))
        key = domain(u) + urlparse(u).path.rstrip("/")
        if key in seen or domain(u) in BLOCKED_DOMAINS or not u.startswith("http"):
            continue
        seen.add(key)
        try:
            text, title = fetch_text(u)
        except Exception as e:
            log.info("Source fetch failed %s: %s", u, str(e)[:100])
            continue
        if len(text) < 400:
            continue
        sid = f"S{len(sources) + 1}"
        (ep.dir / "sources" / f"{sid}.txt").write_text(text, encoding="utf-8")
        sources.append(Source(id=sid, url=u, title=title, publisher=domain(u), tier=tier(u),  # type: ignore[arg-type]
                              fetched_at=datetime.now().isoformat(timespec="seconds"),
                              text_file=f"sources/{sid}.txt", chars=len(text)))
        if len(sources) >= 6:
            break
    order = {"primary": 0, "explainer": 1, "other": 2}
    sources.sort(key=lambda s: order[s.tier])
    return sources


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    topic = ep.read("topic.json", TopicCandidate)
    ctx.say("research", f"Researching: {topic.question}")
    sources = gather_sources(ctx, topic)
    if len(sources) < 1:
        raise SkipTopic("No usable sources could be fetched")
    ctx.say("research", f"Fetched {len(sources)} sources ({sum(s.tier == 'primary' for s in sources)} primary)")

    blob = "\n\n".join(
        f"[{s.id}] {s.title} ({s.publisher}, {s.tier})\n{(ep.dir / s.text_file).read_text(encoding='utf-8')[:9000]}"
        for s in sources)
    notes = ep.pop_fix_notes("research")
    prompt = render_prompt("research_claims", question=topic.question, sources=blob,
                           fix_notes=("Reviewer notes to address:\n- " + "\n- ".join(notes)) if notes else "")
    data, res = ctx.llm.json("writer", LLMRequest(prompt=prompt, task="research_claims", temperature=0.1))

    texts = {s.id: (ep.dir / s.text_file).read_text(encoding="utf-8") for s in sources}
    tiers = {s.id: s.tier for s in sources}
    claims = []
    for i, c in enumerate(data.get("claims", []), 1):
        cl = Claim(id=c.get("id") or f"C{i}", text=c.get("text", ""), source_ids=c.get("source_ids", []),
                   quotes=c.get("quotes", {}) or {}, caveat=c.get("caveat", "") or "")
        for sid, q in cl.quotes.items():
            cl.verified[sid] = sid in texts and quote_found(q, texts[sid])
        ok = [sid for sid, v in cl.verified.items() if v]
        if len(ok) >= 2 or any(tiers.get(sid) == "primary" for sid in ok):
            cl.status = "supported"
        elif ok:
            cl.status = "uncertain"
        else:
            cl.status = "dropped"
        claims.append(cl)

    ev = Evidence(question=topic.question, answer_one_line=data.get("answer_one_line", ""),
                  takeaway=data.get("takeaway", ""), strongest_exception=data.get("strongest_exception", ""),
                  claims=claims, sources=sources)
    ep.write("evidence.json", ev)
    sup = ev.supported_claims()
    gate = GateResult(gate="G2_evidence", passed=len(sup) >= 3, score=float(len(sup)),
                      details={"supported": len(sup), "uncertain": sum(c.status == "uncertain" for c in claims),
                               "dropped": sum(c.status == "dropped" for c in claims), "sources": len(sources)},
                      loops=ep.state["loops"].get("rewind:research", 0))
    if not gate.passed:
        gate.issues.append("Fewer than 3 claims verified against fetched source text")
    ep.set_gate(gate)
    ctx.say("research", f"Claims: {len(sup)} supported / {len(claims)} proposed")
    if not gate.passed:
        if ep.state["loops"].get("rewind:research", 0) >= int(ctx.cfg.get("gates.loops.research", 2)):
            raise SkipTopic("Could not verify enough claims")
        raise Rewind("research", ["Copy quotes EXACTLY character-for-character from the source text.",
                                  "Use narrower claims that the sources state explicitly.",
                                  "Prefer the primary sources."], "insufficient verified claims")
