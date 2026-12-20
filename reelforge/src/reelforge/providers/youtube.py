"""YouTube Shorts upload + captions + stats via the official Data/Analytics APIs (OAuth installed-app flow)."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from .. import secrets
from ..config import get_config
from ..engine.logs import log
from .errors import NotConfigured, ProviderError

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


class YouTubePublisher:
    def configured(self) -> bool:
        return bool(secrets.get_secret("YOUTUBE_TOKEN_JSON"))

    def connect(self, client_secret_json: str | None = None) -> str:
        """Opens the browser for a one-time Google login; stores a refresh token in Credential Manager."""
        from google_auth_oauthlib.flow import InstalledAppFlow

        raw = client_secret_json or secrets.get_secret("YOUTUBE_CLIENT_SECRET_JSON")
        if not raw:
            raise NotConfigured("youtube", "OAuth client JSON missing")
        secrets.set_secret("YOUTUBE_CLIENT_SECRET_JSON", raw)
        flow = InstalledAppFlow.from_client_config(json.loads(raw), SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent", access_type="offline", open_browser=True)
        secrets.set_secret("YOUTUBE_TOKEN_JSON", creds.to_json())
        ch = self._yt().channels().list(part="snippet", mine=True).execute()
        items = ch.get("items", [])
        return items[0]["snippet"]["title"] if items else "(no channel found)"

    def _creds(self) -> Any:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials

        raw = secrets.get_secret("YOUTUBE_TOKEN_JSON")
        if not raw:
            raise NotConfigured("youtube", "not connected (Setup page -> YouTube)")
        creds = Credentials.from_authorized_user_info(json.loads(raw), SCOPES)
        if not creds.valid:
            if creds.refresh_token:
                creds.refresh(Request())
                secrets.set_secret("YOUTUBE_TOKEN_JSON", creds.to_json())
            else:
                raise NotConfigured("youtube", "token invalid; reconnect")
        return creds

    def _yt(self) -> Any:
        from googleapiclient.discovery import build

        return build("youtube", "v3", credentials=self._creds(), cache_discovery=False)

    def check(self) -> dict[str, Any]:
        ch = self._yt().channels().list(part="snippet,contentDetails", mine=True).execute()
        items = ch.get("items", [])
        if not items:
            raise ProviderError("youtube", "No YouTube channel on this Google account")
        return {"channel": items[0]["snippet"]["title"], "id": items[0]["id"]}

    def find_existing(self, title: str) -> str | None:
        yt = self._yt()
        ch = yt.channels().list(part="contentDetails", mine=True).execute()
        items = ch.get("items", [])
        if not items:
            return None
        uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=10).execute()
        for it in pl.get("items", []):
            if it["snippet"]["title"].strip() == title.strip():
                return it["snippet"]["resourceId"]["videoId"]
        return None

    def publish(self, video: Path, title: str, description: str, tags: list[str], srt: Path | None,
                state: dict[str, Any], save: Any, privacy: str | None = None) -> dict[str, Any]:
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload

        if state.get("video_id"):
            return state
        cfg = get_config()
        existing = self.find_existing(title)
        if existing:
            log.info("YouTube: video with same title exists (%s); not re-uploading", existing)
            state["video_id"] = existing
            save()
        else:
            body = {
                "snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:15],
                            "categoryId": cfg.p("youtube.category_id", "27"),
                            "defaultLanguage": "en", "defaultAudioLanguage": "en"},
                "status": {"privacyStatus": privacy or cfg.p("youtube.default_privacy", "public"),
                           "selfDeclaredMadeForKids": bool(cfg.p("youtube.made_for_kids", False)),
                           "containsSyntheticMedia": bool(cfg.p("youtube.contains_synthetic_media", True))},
            }
            media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
            try:
                req = self._yt().videos().insert(part="snippet,status", body=body, media_body=media)
                resp = None
                while resp is None:
                    status, resp = req.next_chunk(num_retries=5)
                    if status:
                        log.info("YouTube upload %d%%", int(status.progress() * 100))
            except HttpError as e:
                raise ProviderError("youtube", f"upload failed: {e}", retriable=e.resp.status >= 500) from e
            state["video_id"] = resp["id"]
            save()
            log.info("YouTube uploaded: https://youtube.com/shorts/%s", resp["id"])
        state["url"] = f"https://youtube.com/shorts/{state['video_id']}"
        if srt and srt.exists() and not state.get("captions"):
            try:
                self._yt().captions().insert(
                    part="snippet", body={"snippet": {"videoId": state["video_id"], "language": "en",
                                                      "name": "English", "isDraft": False}},
                    media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream")).execute()
                state["captions"] = True
            except HttpError as e:
                log.warning("YouTube captions upload failed (non-fatal): %s", e)
            save()
        return state

    def stats(self, video_id: str, published: date | None = None) -> dict[str, Any]:
        from googleapiclient.discovery import build

        out: dict[str, Any] = {}
        v = self._yt().videos().list(part="statistics,status", id=video_id).execute().get("items", [])
        if v:
            out.update({k: int(x) for k, x in v[0].get("statistics", {}).items() if x.isdigit()})
            out["privacy"] = v[0]["status"].get("privacyStatus")
        try:
            ya = build("youtubeAnalytics", "v2", credentials=self._creds(), cache_discovery=False)
            start = (published or date.today() - timedelta(days=30)).isoformat()
            rep = ya.reports().query(ids="channel==MINE", startDate=start, endDate=date.today().isoformat(),
                                     metrics="views,averageViewDuration,averageViewPercentage,shares,subscribersGained",
                                     filters=f"video=={video_id}").execute()
            if rep.get("rows"):
                cols = [c["name"] for c in rep["columnHeaders"]]
                out.update(dict(zip(cols, rep["rows"][0], strict=False)))
        except Exception as e:  # analytics can lag 24-48h; never fatal
            log.info("YouTube analytics not available yet: %s", str(e)[:120])
        return out
