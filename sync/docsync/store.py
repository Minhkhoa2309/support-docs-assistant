"""The Gemini file search store, behind the small Store interface (list/put/delete/count).

Upload waiting, retries and the metadata format all stay in here, so the sync
logic never touches the Gemini SDK.
"""

from __future__ import annotations

import io
import time

from google import genai
from google.genai import errors

from .models import CHUNK_OVERLAP, CHUNK_WORDS, STORE_NAME, ArticleFile, StoredDoc

POLL_EVERY_S = 2
UPLOAD_TIMEOUT_S = 120
MAX_ATTEMPTS = 4  # first try + 3 retries


class GeminiStore:
    def __init__(self, client: genai.Client, store_name: str | None, display_name: str = STORE_NAME):
        self.client = client
        self.name = store_name or self._find_or_create(display_name)

    def _find_or_create(self, display_name: str) -> str:
        for store in self.client.file_search_stores.list():
            if store.display_name == display_name:
                return store.name
        return self.client.file_search_stores.create(config={"display_name": display_name}).name

    def list(self) -> list[StoredDoc]:
        docs: list[StoredDoc] = []
        for doc in self.client.file_search_stores.documents.list(parent=self.name):
            meta = {m.key: m.string_value for m in doc.custom_metadata or []}
            if meta.get("article_id"):
                docs.append(StoredDoc(doc.name, meta["article_id"], meta.get("sha256") or ""))
        return docs

    def put(self, article: ArticleFile) -> str:
        config = {
            "display_name": article.title,
            "mime_type": "text/plain",
            "custom_metadata": [
                {"key": "article_id", "string_value": article.article_id},
                {"key": "url", "string_value": article.url},
                {"key": "sha256", "string_value": article.sha256},
            ],
            "chunking_config": {
                "white_space_config": {
                    "max_tokens_per_chunk": CHUNK_WORDS,
                    "max_overlap_tokens": CHUNK_OVERLAP,
                }
            },
        }
        return _with_retries(lambda: self._upload_and_wait(article, config))

    def _upload_and_wait(self, article: ArticleFile, config: dict) -> str:
        operation = self.client.file_search_stores.upload_to_file_search_store(
            file_search_store_name=self.name,
            file=io.BytesIO(article.markdown.encode("utf-8")),
            config=config,
        )
        deadline = time.monotonic() + UPLOAD_TIMEOUT_S
        while not operation.done:
            if time.monotonic() > deadline:
                raise TimeoutError(f"upload of {article.article_id} did not finish in {UPLOAD_TIMEOUT_S}s")
            time.sleep(POLL_EVERY_S)
            operation = self.client.operations.get(operation)
        if operation.error:
            raise RuntimeError(f"upload of {article.article_id} failed: {operation.error}")
        return operation.response.document_name

    def delete(self, doc_name: str) -> None:
        _with_retries(lambda: self.client.file_search_stores.documents.delete(name=doc_name, config={"force": True}))

    def count(self) -> int:
        return self.client.file_search_stores.get(name=self.name).active_documents_count or 0


def _with_retries(call):
    """Run `call`, retrying on rate limits (429) and server errors (5xx)."""
    for attempt in range(MAX_ATTEMPTS):
        try:
            return call()
        except errors.APIError as error:
            retryable = error.code == 429 or (error.code or 0) >= 500
            if not retryable or attempt == MAX_ATTEMPTS - 1:
                raise
            time.sleep(2 ** (attempt + 1))
    raise RuntimeError("unreachable")


