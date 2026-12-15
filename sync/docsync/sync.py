"""Bring the file search store in line with the freshly scraped Article files.

Everything the daily job decides lives in run_sync():
- new article            -> upload                    (added)
- changed content (sha)  -> upload new, delete old    (updated)
- same content           -> nothing                   (skipped)
- article gone from Zendesk -> delete                 (removed)
- an upload or delete that raises                     (failed)

The store is the only state: each Store document carries its article id
and content hash in its metadata, so the job keeps no files between runs.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone

from .models import ArticleFile, RunReport, Store, StoredDoc, estimate_chunks


class SyncAborted(Exception):
    """Raised before any change when the scrape looks incomplete."""


@dataclass
class _Upload:
    article: ArticleFile
    kind: str  # "added" or "updated"
    old_docs: list[StoredDoc]


def run_sync(
    articles: list[ArticleFile],
    store: Store,
    workers: int = 8,
    min_ratio: float = 0.5,
) -> RunReport:
    report = RunReport(started_at=datetime.now(timezone.utc))
    clock = time.monotonic()

    stored_by_id = _group_by_article(store.list())
    _guard_against_shrink(len(articles), len(stored_by_id), min_ratio)

    uploads: list[_Upload] = []
    deletes: list[str] = []  # documents to delete that don't wait on an upload
    for article in articles:
        docs = stored_by_id.get(article.article_id, [])
        current = [d for d in docs if d.sha256 == article.sha256]
        if not docs:
            uploads.append(_Upload(article, "added", []))
        elif not current:
            uploads.append(_Upload(article, "updated", docs))
        else:
            report.skipped += 1
            keep = current[0]
            deletes.extend(d.doc_name for d in docs if d is not keep)  # duplicates

    scraped_ids = {a.article_id for a in articles}
    for article_id, docs in stored_by_id.items():
        if article_id not in scraped_ids:
            report.removed += 1
            deletes.extend(d.doc_name for d in docs)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for upload, ok in zip(uploads, pool.map(lambda u: _upload(store, u), uploads)):
            if not ok:
                report.failed += 1
                continue
            setattr(report, upload.kind, getattr(report, upload.kind) + 1)
            report.files_embedded += 1
            report.chunks_embedded += estimate_chunks(upload.article.markdown)
        for ok in pool.map(lambda name: _delete(store, name), deletes):
            if not ok:
                report.failed += 1

    report.store_docs = store.count()
    report.duration_s = time.monotonic() - clock
    return report


def _group_by_article(docs: list[StoredDoc]) -> dict[str, list[StoredDoc]]:
    grouped: dict[str, list[StoredDoc]] = {}
    for doc in docs:
        grouped.setdefault(doc.article_id, []).append(doc)
    return grouped


def _guard_against_shrink(scraped: int, stored: int, min_ratio: float) -> None:
    if stored and scraped < min_ratio * stored:
        raise SyncAborted(
            f"scraped only {scraped} articles but the store holds {stored}; "
            "refusing to delete most of the store"
        )


def _upload(store: Store, upload: _Upload) -> bool:
    """Upload the new version; only then delete the old ones."""
    try:
        store.put(upload.article)
    except Exception as error:  # noqa: BLE001 - one bad article must not stop the run
        print(f"error: upload {upload.article.article_id}: {error}")
        return False
    for old in upload.old_docs:
        if not _delete(store, old.doc_name):
            return False
    return True


def _delete(store: Store, doc_name: str) -> bool:
    try:
        store.delete(doc_name)
        return True
    except Exception as error:  # noqa: BLE001
        print(f"error: delete {doc_name}: {error}")
        return False
