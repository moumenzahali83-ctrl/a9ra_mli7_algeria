"""AI engines for writing, review and language editing: OpenAI Responses API.
https://developers.openai.com/api/docs/guides/text
Configure OPENAI_API_KEY and OPENAI_MODEL (optional: OPENAI_REVIEW_MODEL, OPENAI_EDIT_MODEL).
"""
import os

from .common import ServiceError, post_json


def key():
    return os.getenv("OPENAI_API_KEY", "").strip()


def model(role="writer"):
    specific = {"review": "OPENAI_REVIEW_MODEL", "edit": "OPENAI_EDIT_MODEL"}.get(role)
    return (specific and os.getenv(specific, "").strip()) or os.getenv("OPENAI_MODEL", "").strip()


def ask(instructions, prompt, role="writer"):
    if not model(role):
        raise ServiceError("openai", "bad_config", "OPENAI_MODEL is not set")
    base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    data = post_json("openai", f"{base}/responses", key(),
                     {"model": model(role), "instructions": instructions, "input": prompt, "store": False},
                     timeout=180)
    if data.get("status") not in (None, "completed"):
        raise ServiceError("openai", "incomplete")
    text = "".join(part.get("text", "")
                   for item in data.get("output", []) if item.get("type") == "message"
                   for part in item.get("content", []) if part.get("type") == "output_text").strip()
    if not text:
        raise ServiceError("openai", "empty")
    return text
