"""AI engine 1 (research): Elicit API v2 paper search.  https://docs.elicit.com/

Requires an Elicit plan with API access (Pro or above). Elicit returns real paper records;
it does not write the project. Only the topic and field are sent: Elicit's API terms
forbid submitting personal data.
"""
import os

from .common import ServiceError, post_json


def key():
    return os.getenv("ELICIT_API_KEY", "").strip()


def search(topic, field="", limit=None):
    base = os.getenv("ELICIT_BASE_URL", "https://elicit.com/api/v2").rstrip("/")
    query = f"{topic} ({field})" if field else topic
    limit = limit or int(os.getenv("ELICIT_MAX_RESULTS", "10"))
    # a 429 blocks the address for 5 minutes, so it is not retried automatically
    data = post_json("elicit", f"{base}/search/papers", key(), {"query": query, "maxResults": limit},
                     timeout=60, retry_429=False)
    papers = data.get("papers") if isinstance(data, dict) else None
    if not isinstance(papers, list):
        raise ServiceError("elicit", "bad_response")
    return [tidy(p) for p in papers[:limit] if isinstance(p, dict) and p.get("title")]


def tidy(paper):
    """Keep only the fields we use. Nothing is added or guessed."""
    def text(name, size):
        return str(paper.get(name) or "").strip()[:size]

    authors = paper.get("authors") if isinstance(paper.get("authors"), list) else []
    urls = paper.get("urls") if isinstance(paper.get("urls"), list) else []
    link = next((u for u in urls if isinstance(u, str) and u.startswith("https://")), "")
    doi = text("doi", 200)
    return {"title": text("title", 400), "authors": [str(a)[:80] for a in authors[:20]],
            "year": text("year", 4), "venue": text("venue", 200), "doi": doi,
            "url": f"https://doi.org/{doi}" if doi.startswith("10.") else link,
            "abstract": text("abstract", 1500)}
