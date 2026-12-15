"""Live check of GeminiStore against a throwaway store. Needs GEMINI_API_KEY.

Run from sync/:  python scripts/smoke_store.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google import genai  # noqa: E402

from docsync.models import ArticleFile  # noqa: E402
from docsync.store import GeminiStore  # noqa: E402

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
store = GeminiStore(client, None, display_name="support-docs-smoke")
article = ArticleFile(
    article_id="1",
    title="Smoke test",
    url="https://support.optisigns.com/hc/en-us/articles/1",
    filename="1-smoke-test.md",
    markdown="# Smoke test\nArticle URL: https://support.optisigns.com/hc/en-us/articles/1\n\nHello.",
    sha256="abc",
)
try:
    name = store.put(article)
    docs = store.list()
    assert [(d.article_id, d.sha256) for d in docs] == [("1", "abc")], docs
    assert store.count() == 1, store.count()
    store.delete(name)
    assert store.list() == [], store.list()
    print("SMOKE OK")
finally:
    client.file_search_stores.delete(name=store.name, config={"force": True})
