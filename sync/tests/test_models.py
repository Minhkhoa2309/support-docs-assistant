from datetime import datetime, timezone

from docsync.models import RunReport, estimate_chunks


def test_summary_line_format():
    report = RunReport(
        started_at=datetime(2026, 12, 16, 2, 0, tzinfo=timezone.utc),
        added=3,
        updated=1,
        skipped=395,
        removed=0,
        failed=0,
        files_embedded=4,
        chunks_embedded=27,
        store_docs=399,
        duration_s=48.2,
    )
    assert report.summary_line() == (
        "run=2026-12-16T02:00:00Z added=3 updated=1 skipped=395 removed=0 failed=0 "
        "files_embedded=4 chunks_embedded≈27 store_docs=399 duration=48s"
    )


def words(n: int) -> str:
    return " ".join(["w"] * n)


def test_estimate_chunks():
    assert estimate_chunks("") == 1
    assert estimate_chunks(words(300)) == 1
    assert estimate_chunks(words(301)) == 2
    assert estimate_chunks(words(820)) == 3
