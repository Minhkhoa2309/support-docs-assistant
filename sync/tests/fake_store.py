"""In-memory stand-in for the Gemini file search store, used by the sync tests."""

from __future__ import annotations

import threading

from docsync.models import ArticleFile, StoredDoc


class FakeStore:
    def __init__(self, docs: list[StoredDoc] | None = None, fail_put_ids: set[str] | None = None):
        self.docs: dict[str, StoredDoc] = {d.doc_name: d for d in docs or []}
        self.fail_put_ids = fail_put_ids or set()
        self.calls: list[tuple[str, str]] = []  # ("put", article_id) / ("delete", doc_name)
        self._next = 0
        self._lock = threading.Lock()

    def list(self) -> list[StoredDoc]:
        return list(self.docs.values())

    def put(self, article: ArticleFile) -> str:
        with self._lock:
            self.calls.append(("put", article.article_id))
            if article.article_id in self.fail_put_ids:
                raise RuntimeError(f"upload failed for {article.article_id}")
            self._next += 1
            name = f"doc-new-{self._next}"
            self.docs[name] = StoredDoc(name, article.article_id, article.sha256)
            return name

    def delete(self, doc_name: str) -> None:
        with self._lock:
            self.calls.append(("delete", doc_name))
            del self.docs[doc_name]

    def count(self) -> int:
        return len(self.docs)

    def by_article(self, article_id: str) -> list[StoredDoc]:
        return [d for d in self.docs.values() if d.article_id == article_id]
