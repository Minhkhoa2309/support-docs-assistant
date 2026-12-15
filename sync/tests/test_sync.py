import pytest

from docsync.models import ArticleFile, StoredDoc
from docsync.sync import SyncAborted, run_sync
from tests.fake_store import FakeStore


def article(id_: str, sha: str = "v1", words: int = 10) -> ArticleFile:
    return ArticleFile(
        article_id=id_,
        title=f"Article {id_}",
        url=f"https://support.optisigns.com/hc/en-us/articles/{id_}",
        filename=f"{id_}-article.md",
        markdown=" ".join(["w"] * words),
        sha256=sha,
    )


def stored(id_: str, sha: str = "v1", name: str | None = None) -> StoredDoc:
    return StoredDoc(doc_name=name or f"doc-{id_}", article_id=id_, sha256=sha)


def test_first_run_adds_all():
    store = FakeStore()
    report = run_sync([article("1"), article("2"), article("3")], store)
    assert (report.added, report.updated, report.skipped, report.removed, report.failed) == (3, 0, 0, 0, 0)
    assert report.files_embedded == 3
    assert store.count() == 3
    assert report.store_docs == 3


def test_unchanged_skipped():
    store = FakeStore([stored("1"), stored("2"), stored("3")])
    report = run_sync([article("1"), article("2"), article("3")], store)
    assert report.skipped == 3
    assert store.calls == []


def test_changed_is_updated_put_before_delete():
    store = FakeStore([stored("1"), stored("2")])
    report = run_sync([article("1"), article("2", sha="v2")], store)
    assert (report.updated, report.skipped) == (1, 1)
    assert store.calls == [("put", "2"), ("delete", "doc-2")]
    assert [d.sha256 for d in store.by_article("2")] == ["v2"]


def test_missing_article_removed():
    store = FakeStore([stored("1"), stored("9")])
    report = run_sync([article("1")], store)
    assert report.removed == 1
    assert store.by_article("9") == []


def test_failed_put_keeps_old_doc():
    store = FakeStore([stored("1"), stored("2")], fail_put_ids={"2"})
    report = run_sync([article("1"), article("2", sha="v2")], store)
    assert report.failed == 1
    assert report.updated == 0
    assert report.files_embedded == 0
    assert store.by_article("2") == [stored("2")]


def test_aborts_when_fetch_shrinks():
    docs = [stored(str(i)) for i in range(10)]
    store = FakeStore(docs)
    with pytest.raises(SyncAborted):
        run_sync([article(str(i)) for i in range(4)], store)
    assert store.calls == []


def test_collapses_duplicates():
    store = FakeStore([stored("5", "v1", "doc-a"), stored("5", "old", "doc-b")])
    report = run_sync([article("5", "v1")], store)
    assert report.skipped == 1
    assert [d.doc_name for d in store.by_article("5")] == ["doc-a"]


def test_chunk_estimate_counted():
    report = run_sync([article("1", words=820)], FakeStore())
    assert report.chunks_embedded == 3
