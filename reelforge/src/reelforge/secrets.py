"""Secrets live in Windows Credential Manager (via keyring), never in files.

Environment variables REELFORGE_<NAME> override keyring (useful for CI / tests).
"""
from __future__ import annotations

import json
import os
from typing import Any

import keyring
from keyring.errors import KeyringError, PasswordDeleteError

SERVICE = "reelforge"

KNOWN_SECRETS: dict[str, str] = {
    "GEMINI_API_KEY": "Google AI Studio API key (research, writing, review)",
    "GROQ_API_KEY": "Groq API key (free critic / fallback LLM)",
    "OPENROUTER_API_KEY": "OpenRouter key (premium script writer/critic, prepaid credit)",
    "SARVAM_API_KEY": "Sarvam AI key (Bulbul narration)",
    "CLOUDFLARE_ACCOUNT_ID": "Cloudflare account ID (Workers AI images)",
    "CLOUDFLARE_API_TOKEN": "Cloudflare API token with Workers AI permission",
    "PEXELS_API_KEY": "Pexels API key (stock images)",
    "PIXABAY_API_KEY": "Pixabay API key (stock images)",
    "META_APP_ID": "Meta developer app ID",
    "META_APP_SECRET": "Meta developer app secret",
    "INSTAGRAM_ACCESS_TOKEN": "Instagram long-lived token (set via Setup page)",
    "INSTAGRAM_USER_ID": "Instagram professional account ID (auto-detected)",
    "INSTAGRAM_TOKEN_EXPIRES": "Token expiry (unix seconds, auto)",
    "YOUTUBE_CLIENT_SECRET_JSON": "Google OAuth desktop client JSON (set via Setup page)",
    "YOUTUBE_TOKEN_JSON": "YouTube OAuth token (auto, after login)",
    "R2_ACCOUNT_ID": "Cloudflare R2 account (only for instagram.mode=public_url)",
    "R2_ACCESS_KEY_ID": "R2 access key",
    "R2_SECRET_ACCESS_KEY": "R2 secret key",
    "R2_BUCKET": "R2 bucket name",
}


def get_secret(name: str) -> str | None:
    env = os.environ.get(f"REELFORGE_{name}")
    if env:
        return env
    try:
        return keyring.get_password(SERVICE, name)
    except KeyringError:
        return None


def set_secret(name: str, value: str) -> None:
    keyring.set_password(SERVICE, name, value)


def delete_secret(name: str) -> None:
    try:
        keyring.delete_password(SERVICE, name)
    except (PasswordDeleteError, KeyringError):
        pass


def get_json_secret(name: str) -> Any | None:
    raw = get_secret(name)
    return json.loads(raw) if raw else None


def status() -> dict[str, bool]:
    return {k: bool(get_secret(k)) for k in KNOWN_SECRETS}


def redact(text: str) -> str:
    """Remove any known secret values from text (for logs)."""
    for k in KNOWN_SECRETS:
        v = get_secret(k)
        if v and len(v) > 8 and v in text:
            text = text.replace(v, f"<{k}>")
    return text
