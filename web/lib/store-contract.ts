// Mirrors sync/docsync/models.py. The sync job writes these; the chat reads them.
export const STORE_NAME = "support-docs-articles";

export const METADATA_KEYS = {
  articleId: "article_id",
  url: "url",
  sha256: "sha256",
} as const;
