"""Read published articles and section names from the Zendesk Help Center API.

The API is public (no login) and returns each article's full body HTML,
so there is no page scraping and no nav or ads to strip.
"""

from __future__ import annotations

import time
from typing import Callable, TypedDict

import requests

BASE = "https://support.optisigns.com/api/v2/help_center/en-us"
ARTICLES_URL = f"{BASE}/articles.json?per_page=100"
SECTIONS_URL = f"{BASE}/sections.json?per_page=100"

TIMEOUT_S = 30
MAX_ATTEMPTS = 4  # first try + 3 retries


class RawArticle(TypedDict):
    id: int
    title: str
    body: str
    section_id: int | None
    edited_at: str


GetJson = Callable[[str], dict]


def http_get_json(url: str) -> dict:
    """GET a URL and parse JSON, retrying on 429 and 5xx."""
    for attempt in range(MAX_ATTEMPTS):
        response = requests.get(url, timeout=TIMEOUT_S)
        retryable = response.status_code == 429 or response.status_code >= 500
        if retryable and attempt < MAX_ATTEMPTS - 1:
            wait = response.headers.get("Retry-After")
            time.sleep(float(wait) if wait else 2**attempt)
            continue
        response.raise_for_status()
        return response.json()
    raise RuntimeError("unreachable")


def _all_pages(first_url: str, key: str, get_json: GetJson) -> list[dict]:
    """Collect `key` items from every page, following `next_page`."""
    items: list[dict] = []
    url: str | None = first_url
    while url:
        page = get_json(url)
        items.extend(page[key])
        url = page.get("next_page")
    return items


def fetch_articles(get_json: GetJson = http_get_json) -> tuple[list[RawArticle], dict[int, str]]:
    """Return (published articles, section name by section id)."""
    articles: list[RawArticle] = [
        {
            "id": a["id"],
            "title": a["title"],
            "body": a["body"] or "",
            "section_id": a.get("section_id"),
            "edited_at": a["edited_at"],
        }
        for a in _all_pages(ARTICLES_URL, "articles", get_json)
        if not a.get("draft")
    ]
    sections = {s["id"]: s["name"] for s in _all_pages(SECTIONS_URL, "sections", get_json)}
    return articles, sections
