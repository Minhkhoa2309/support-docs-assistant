"""One Sync run: scrape the help center, write Article files, sync the store, report.

Exit code 0 when nothing failed, 1 otherwise. Needs GEMINI_API_KEY.
Optional: FILE_SEARCH_STORE (store resource name), LAST_RUN_PATH (where last_run.json goes).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from google import genai

from docsync.convert import build_article_file
from docsync.store import GeminiStore
from docsync.sync import run_sync
from docsync.zendesk import fetch_articles

HERE = Path(__file__).parent
ARTICLES_DIR = HERE / "articles"
LAST_RUN = HERE / "last_run.json"


def main() -> int:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("fatal: GEMINI_API_KEY not set")
        return 1

    store_name = None
    try:
        raw_articles, sections = fetch_articles()
        articles = [build_article_file(a, sections.get(a["section_id"])) for a in raw_articles]
        write_article_files(articles)

        store = GeminiStore(genai.Client(api_key=api_key), os.environ.get("FILE_SEARCH_STORE") or None)
        store_name = store.name
        print(f"store={store.name}")

        report = run_sync(articles, store)
        print(report.summary_line())
        publish({**report.to_dict(), "store": store.name})
        return 1 if report.failed else 0
    except Exception as error:  # noqa: BLE001 - report any fatal error, then exit 1
        print(f"fatal: {error}")
        publish({"error": str(error), "store": store_name})
        return 1


def write_article_files(articles) -> None:
    """Rewrite articles/ (keeping the committed samples/ folder)."""
    ARTICLES_DIR.mkdir(exist_ok=True)
    for path in ARTICLES_DIR.glob("*.md"):
        path.unlink()
    for article in articles:
        (ARTICLES_DIR / article.filename).write_text(article.markdown, encoding="utf-8")


def publish(result: dict) -> None:
    """Write last_run.json (to LAST_RUN_PATH if set; the daily workflow commits it)."""
    path = Path(os.environ.get("LAST_RUN_PATH") or LAST_RUN)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())


