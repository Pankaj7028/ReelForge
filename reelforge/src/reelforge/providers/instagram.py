"""Instagram Reels publishing via the official Graph API (Facebook Login for Business flow).

Flow: create REELS container (upload_type=resumable) -> upload local bytes to rupload.facebook.com
-> poll status_code until FINISHED -> media_publish exactly once -> read permalink.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from .. import secrets
from ..config import get_config
from ..engine.logs import log
from .errors import NotConfigured, ProviderError


class InstagramPublisher:
    def __init__(self) -> None:
        cfg = get_config()
        self.ver = cfg.p("instagram.graph_version", "v27.0")
        self.mode = cfg.p("instagram.mode", "facebook_login")
        self.share_to_feed = bool(cfg.p("instagram.share_to_feed", True))
        self.base = f"https://graph.facebook.com/{self.ver}"

    # ---- auth ---------------------------------------------------------
    @property
    def token(self) -> str:
        t = secrets.get_secret("INSTAGRAM_ACCESS_TOKEN")
        if not t:
            raise NotConfigured("instagram", "not connected (Setup page -> Instagram)")
        return t

    @property
    def ig_id(self) -> str:
        i = secrets.get_secret("INSTAGRAM_USER_ID")
        if not i:
            raise NotConfigured("instagram", "Instagram account ID unknown (reconnect on Setup page)")
        return i

    def configured(self) -> bool:
        return bool(secrets.get_secret("INSTAGRAM_ACCESS_TOKEN") and secrets.get_secret("INSTAGRAM_USER_ID"))

    def _get(self, path: str, **params: Any) -> dict[str, Any]:
        r = httpx.get(f"{self.base}/{path}", params={"access_token": self.token, **params}, timeout=60)
        if r.status_code != 200:
            raise ProviderError("instagram", f"GET {path}: HTTP {r.status_code} {r.text[:300]}",
                                retriable=r.status_code >= 500)
        return r.json()

    def _post(self, path: str, **data: Any) -> dict[str, Any]:
        r = httpx.post(f"{self.base}/{path}", data={"access_token": self.token, **data}, timeout=120)
        if r.status_code != 200:
            raise ProviderError("instagram", f"POST {path}: HTTP {r.status_code} {r.text[:300]}",
                                retriable=r.status_code >= 500)
        return r.json()

    def exchange_long_lived(self, short_token: str) -> tuple[str, int]:
        app_id, app_secret = secrets.get_secret("META_APP_ID"), secrets.get_secret("META_APP_SECRET")
        if not (app_id and app_secret):
            raise NotConfigured("instagram", "META_APP_ID / META_APP_SECRET missing")
        r = httpx.get(f"{self.base}/oauth/access_token", params={
            "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": app_secret,
            "fb_exchange_token": short_token}, timeout=30)
        if r.status_code != 200:
            raise ProviderError("instagram", f"token exchange failed: {r.text[:300]}")
        d = r.json()
        return d["access_token"], int(d.get("expires_in", 60 * 86400))

    def connect(self, short_token: str) -> str:
        """Exchange a user token (from Graph API Explorer / login) and discover the IG professional account."""
        token, expires_in = self.exchange_long_lived(short_token)
        r = httpx.get(f"{self.base}/me/accounts", params={
            "access_token": token, "fields": "name,instagram_business_account{id,username}"}, timeout=30)
        if r.status_code != 200:
            raise ProviderError("instagram", f"could not list Pages: {r.text[:300]}")
        for page in r.json().get("data", []):
            iga = page.get("instagram_business_account")
            if iga:
                secrets.set_secret("INSTAGRAM_ACCESS_TOKEN", token)
                secrets.set_secret("INSTAGRAM_USER_ID", iga["id"])
                secrets.set_secret("INSTAGRAM_TOKEN_EXPIRES", str(int(time.time()) + expires_in))
                return iga.get("username", iga["id"])
        raise ProviderError("instagram", "No Facebook Page with a linked Instagram professional account was found")

    def days_left(self) -> float | None:
        exp = secrets.get_secret("INSTAGRAM_TOKEN_EXPIRES")
        return (int(exp) - time.time()) / 86400 if exp else None

    def refresh_if_needed(self, min_days: float = 20) -> None:
        left = self.days_left()
        if left is None or left > min_days:
            return
        token, expires_in = self.exchange_long_lived(self.token)
        secrets.set_secret("INSTAGRAM_ACCESS_TOKEN", token)
        secrets.set_secret("INSTAGRAM_TOKEN_EXPIRES", str(int(time.time()) + expires_in))
        log.info("Instagram token refreshed (%.0f days)", expires_in / 86400)

    def check(self) -> dict[str, Any]:
        me = self._get(self.ig_id, fields="id,username,account_type")
        try:
            lim = self._get(f"{self.ig_id}/content_publishing_limit", fields="quota_usage,config")
            me["publishing_limit"] = lim.get("data", [{}])[0]
        except ProviderError:
            pass
        me["token_days_left"] = self.days_left()
        return me

    # ---- publishing --------------------------------------------------
    def find_existing(self, caption: str) -> dict[str, Any] | None:
        head = caption.strip()[:120]
        data = self._get(f"{self.ig_id}/media", fields="id,caption,permalink,timestamp", limit=10).get("data", [])
        return next((m for m in data if (m.get("caption") or "").strip()[:120] == head), None)

    def publish(self, video: Path, caption: str, thumb_offset_ms: int, state: dict[str, Any],
                save: Callable[[], None], trial: bool = False) -> dict[str, Any]:
        """Idempotent publish. `state` is persisted by `save()` after every step."""
        if state.get("media_id"):
            return state
        existing = self.find_existing(caption)
        if existing:
            log.info("Instagram: identical post already exists (%s); not reposting", existing["id"])
            state.update(media_id=existing["id"], permalink=existing.get("permalink"))
            save()
            return state

        if not state.get("container_id"):
            params: dict[str, Any] = {"media_type": "REELS", "caption": caption,
                                      "share_to_feed": str(self.share_to_feed).lower(),
                                      "thumb_offset": str(thumb_offset_ms)}
            if trial:
                params["trial_params"] = '{"graduation_strategy":"SS_PERFORMANCE"}'
            if self.mode == "public_url":
                from .r2 import presigned_upload

                params["video_url"] = presigned_upload(video)
            else:
                params["upload_type"] = "resumable"
            res = self._post(f"{self.ig_id}/media", **params)
            state["container_id"] = res["id"]
            state["uploaded"] = self.mode == "public_url"
            save()
            log.info("Instagram container created: %s", res["id"])

        cid = state["container_id"]
        if not state.get("uploaded"):
            size = video.stat().st_size
            with video.open("rb") as f:
                r = httpx.post(f"https://rupload.facebook.com/ig-api-upload/{self.ver}/{cid}",
                               headers={"Authorization": f"OAuth {self.token}", "offset": "0",
                                        "file_size": str(size)}, content=f.read(), timeout=600)
            if r.status_code != 200 or not r.json().get("success", False):
                raise ProviderError("instagram", f"upload failed: HTTP {r.status_code} {r.text[:300]}", retriable=True)
            state["uploaded"] = True
            save()
            log.info("Instagram upload complete (%d bytes)", size)

        deadline = time.time() + 900
        while True:
            st = self._get(cid, fields="status_code,status")
            code = st.get("status_code")
            if code == "FINISHED":
                break
            if code == "PUBLISHED":
                break
            if code in ("ERROR", "EXPIRED"):
                state.pop("container_id", None)
                state.pop("uploaded", None)
                save()
                raise ProviderError("instagram", f"container {code}: {st.get('status')}")
            if time.time() > deadline:
                raise ProviderError("instagram", "processing timeout", retriable=True)
            time.sleep(10)

        existing = self.find_existing(caption)
        if existing:
            media_id = existing["id"]
        else:
            media_id = self._post(f"{self.ig_id}/media_publish", creation_id=cid)["id"]
        state["media_id"] = media_id
        save()
        info = self._get(media_id, fields="permalink,timestamp,media_type")
        state["permalink"] = info.get("permalink")
        save()
        log.info("Instagram published: %s", state["permalink"])
        return state

    def insights(self, media_id: str) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for metric in ["views", "reach", "saved", "shares", "likes", "comments", "total_interactions",
                       "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]:
            try:
                d = self._get(f"{media_id}/insights", metric=metric).get("data", [])
                if d:
                    out[metric] = d[0].get("values", [{}])[0].get("value")
            except ProviderError:
                continue
        return out
