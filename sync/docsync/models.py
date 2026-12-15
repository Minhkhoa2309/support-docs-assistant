"""Shared types and constants for the sync job.

The constants here are a contract with the web app: web/lib/store-contract.ts
mirrors STORE_NAME and METADATA_KEYS. Change both together.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Protocol

# Display name of the Gemini file search store that holds every Article.
STORE_NAME = "support-docs-articles"

# Custom metadata keys attached to each Store document.
METADATA_KEYS = ("article_id", "url", "sha256")

# Chunking: whitespace-split words per chunk, and words shared between chunks.
CHUNK_WORDS = 300
CHUNK_OVERLAP = 40


@dataclass(frozen=True)
class ArticleFile:
    """The cleaned Markdown copy of one Help Center article."""

    article_id: str
    title: str
    url: str
    filename: str
    markdown: str
    sha256: str


@dataclass(frozen=True)
class StoredDoc:
    """One document already in the file search store."""

    doc_name: str
    article_id: str
    sha256: str


@dataclass
class RunReport:
    """What one Sync run did."""

    started_at: datetime
    added: int = 0
    updated: int = 0
    skipped: int = 0
    removed: int = 0
    failed: int = 0
    files_embedded: int = 0
    chunks_embedded: int = 0
    store_docs: int = 0
    duration_s: float = 0.0

    def run_id(self) -> str:
        return self.started_at.strftime("%Y-%m-%dT%H:%M:%SZ")

    def summary_line(self) -> str:
        return (
            f"run={self.run_id()} added={self.added} updated={self.updated} "
            f"skipped={self.skipped} removed={self.removed} failed={self.failed} "
            f"files_embedded={self.files_embedded} chunks_embedded≈{self.chunks_embedded} "
            f"store_docs={self.store_docs} duration={round(self.duration_s)}s"
        )

    def to_dict(self) -> dict:
        data = asdict(self)
        data.pop("started_at")
        data["duration_s"] = round(self.duration_s)
        return {"run": self.run_id(), **data}


class Store(Protocol):
    """The file search store, seen from the sync logic."""

    def list(self) -> list[StoredDoc]: ...

    def put(self, article: ArticleFile) -> str:
        """Upload one Article file; return its document name. Raises on failure."""
        ...

    def delete(self, doc_name: str) -> None: ...

    def count(self) -> int: ...


def estimate_chunks(markdown: str) -> int:
    """Estimate how many chunks the server makes from this text.

    The API does not report chunk counts, so we apply the documented rule
    locally: chunks of CHUNK_WORDS words that overlap by CHUNK_OVERLAP words.
    """
    n = len(markdown.split())
    if n <= CHUNK_WORDS:
        return 1
    return math.ceil((n - CHUNK_OVERLAP) / (CHUNK_WORDS - CHUNK_OVERLAP))
