"""Google Gemini API (generateContent) for writing, review and language editing.
https://ai.google.dev/api/generate-content

GEMINI_API_KEY, GEMINI_MODEL (optional: GEMINI_REVIEW_MODEL, GEMINI_EDIT_MODEL).
Terms: users must be 18+, and the service may not be aimed at or likely used by under-18s.
"""
import base64
import os
from urllib.parse import quote

from .common import ServiceError, post_json

DEFAULT_MODEL = "gemini-3.8-flash"


def key():
    return os.getenv("GEMINI_API_KEY", "").strip()


def model(role="writer"):
    specific = {"review": "GEMINI_REVIEW_MODEL", "edit": "GEMINI_EDIT_MODEL"}.get(role)
    return ((specific and os.getenv(specific, "").strip())
            or os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)


def ask(instructions, prompt, role="writer", pdf=None):
    base = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
    parts = [{"text": prompt}]
    if pdf:  # https://ai.google.dev/gemini-api/docs/generate-content/document-processing
        parts.insert(0, {"inline_data": {"mime_type": "application/pdf", "data": base64.b64encode(pdf).decode()}})
    data = post_json("gemini", f"{base}/models/{quote(model(role), safe='')}:generateContent", key(),
                     {"systemInstruction": {"parts": [{"text": instructions}]},
                      "contents": [{"role": "user", "parts": parts}],
                      "store": False},
                     timeout=180, attempts=4, key_header="x-goog-api-key")
    candidates = data.get("candidates") or []
    if not candidates:
        raise ServiceError("gemini", "blocked")
    if candidates[0].get("finishReason") not in (None, "STOP"):
        raise ServiceError("gemini", "incomplete")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    if not text:
        raise ServiceError("gemini", "empty")
    return text
