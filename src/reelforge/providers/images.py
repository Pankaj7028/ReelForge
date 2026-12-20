from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path

import httpx

from .. import secrets
from ..config import get_config
from ..engine.logs import log
from ..util import sha256_file
from .errors import NotConfigured, ProviderError


@dataclass
class ImageResult:
    path: Path
    provider: str
    licence: str
    url: str = ""
    attribution: str = ""
    kind: str = "ai_image"


class CloudflareFlux:
    name = "cloudflare"

    def available(self) -> bool:
        return bool(secrets.get_secret("CLOUDFLARE_ACCOUNT_ID") and secrets.get_secret("CLOUDFLARE_API_TOKEN"))

    def generate(self, prompt: str, out: Path) -> ImageResult:
        acct, tok = secrets.get_secret("CLOUDFLARE_ACCOUNT_ID"), secrets.get_secret("CLOUDFLARE_API_TOKEN")
        if not (acct and tok):
            raise NotConfigured(self.name)
        cfg = get_config()
        model = cfg.p("images.cloudflare.model", "@cf/black-forest-labs/flux-1-schnell")
        steps = int(cfg.p("images.cloudflare.steps", 6))
        r = httpx.post(f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{model}",
                       headers={"Authorization": f"Bearer {tok}"}, json={"prompt": prompt[:2000], "steps": steps},
                       timeout=120)
        if r.status_code != 200:
            raise ProviderError(self.name, f"HTTP {r.status_code}: {r.text[:300]}", retriable=r.status_code >= 500)
        data = r.json()
        img = (data.get("result") or {}).get("image")
        if not img:
            raise ProviderError(self.name, "no image in response")
        out.write_bytes(base64.b64decode(img))
        return ImageResult(out, self.name, "FLUX.1 [schnell] output (Apache-2.0 model)", "", "", "ai_image")


class PexelsStock:
    name = "pexels"

    def available(self) -> bool:
        return bool(secrets.get_secret("PEXELS_API_KEY"))

    def search(self, query: str, out: Path) -> ImageResult:
        key = secrets.get_secret("PEXELS_API_KEY")
        if not key:
            raise NotConfigured(self.name)
        r = httpx.get("https://api.pexels.com/v1/search", params={"query": query, "orientation": "portrait", "per_page": 5},
                      headers={"Authorization": key}, timeout=30)
        if r.status_code != 200:
            raise ProviderError(self.name, f"HTTP {r.status_code}")
        photos = r.json().get("photos") or []
        if not photos:
            raise ProviderError(self.name, f"no results for '{query}'")
        p = photos[0]
        img = httpx.get(p["src"]["large2x"], timeout=60, follow_redirects=True)
        out.write_bytes(img.content)
        return ImageResult(out, self.name, "Pexels License", p.get("url", ""),
                           f"Photo by {p.get('photographer', 'unknown')} on Pexels", "stock_image")


class PixabayStock:
    name = "pixabay"

    def available(self) -> bool:
        return bool(secrets.get_secret("PIXABAY_API_KEY"))

    def search(self, query: str, out: Path) -> ImageResult:
        key = secrets.get_secret("PIXABAY_API_KEY")
        if not key:
            raise NotConfigured(self.name)
        r = httpx.get("https://pixabay.com/api/", params={"key": key, "q": query[:100], "image_type": "photo",
                                                          "orientation": "vertical", "safesearch": "true", "per_page": 5},
                      timeout=30)
        if r.status_code != 200:
            raise ProviderError(self.name, f"HTTP {r.status_code}")
        hits = r.json().get("hits") or []
        if not hits:
            raise ProviderError(self.name, f"no results for '{query}'")
        h = hits[0]
        img = httpx.get(h["largeImageURL"], timeout=60, follow_redirects=True)
        out.write_bytes(img.content)
        return ImageResult(out, self.name, "Pixabay Content License", h.get("pageURL", ""),
                           f"Image by {h.get('user', 'unknown')} on Pixabay", "stock_image")


def get_image(prompt: str | None, query: str | None, out: Path, exclude: set[str] | None = None) -> ImageResult | None:
    """AI first (if prompt), then stock (if query). Returns None if nothing available -> diagram fallback."""
    cfg = get_config()
    if cfg.offline:
        return None
    style = cfg.p("images.style_prefix", "")
    exclude = exclude or set()
    for name in cfg.p("images.chain", ["cloudflare", "pexels", "pixabay"]):
        if name in exclude:
            continue
        try:
            if name == "cloudflare" and prompt:
                prov = CloudflareFlux()
                if prov.available():
                    return prov.generate(f"{style} {prompt}", out)
            elif name in ("pexels", "pixabay") and (query or prompt):
                stock = PexelsStock() if name == "pexels" else PixabayStock()
                if stock.available():
                    return stock.search(query or (prompt or "")[:80], out)
        except ProviderError as e:
            log.warning("Image provider %s failed: %s", name, e)
    return None


def file_hash(p: Path) -> str:
    return sha256_file(p) if p.exists() else ""
