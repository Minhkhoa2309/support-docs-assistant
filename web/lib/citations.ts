import { METADATA_KEYS } from "./store-contract";

/** Metadata the chat route attaches to each assistant message. */
export type ChatMetadata = { citations?: string[] };

type MetadataEntry = { key?: unknown; stringValue?: unknown };

/**
 * Pull the Article URL of every chunk Gemini actually retrieved, in order.
 * Each Store document carries its URL in custom metadata (written by the sync job),
 * so citations point at real articles and are never invented by the model.
 */
export function extractCitationUrls(providerMetadata: unknown): string[] {
  const chunks = (providerMetadata as {
    google?: { groundingMetadata?: { groundingChunks?: unknown } };
  })?.google?.groundingMetadata?.groundingChunks;
  if (!Array.isArray(chunks)) return [];

  const urls: string[] = [];
  for (const chunk of chunks) {
    const entries = (chunk as { retrievedContext?: { customMetadata?: unknown } })
      ?.retrievedContext?.customMetadata;
    if (!Array.isArray(entries)) continue;
    const url = (entries as MetadataEntry[]).find((e) => e?.key === METADATA_KEYS.url)?.stringValue;
    if (typeof url === "string" && url) urls.push(url);
  }
  return urls;
}

/** Up to `max` distinct "Article URL: …" lines, in retrieval order. */
export function buildCitationLines(urls: string[], max = 3): string[] {
  const unique = [...new Set(urls.filter(Boolean))];
  return unique.slice(0, max).map((url) => `Article URL: ${url}`);
}
