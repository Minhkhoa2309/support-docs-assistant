import { describe, expect, it } from "vitest";
import { buildCitationLines, extractCitationUrls } from "./citations";

const A = "https://support.optisigns.com/hc/en-us/articles/1";
const B = "https://support.optisigns.com/hc/en-us/articles/2";
const C = "https://support.optisigns.com/hc/en-us/articles/3";
const D = "https://support.optisigns.com/hc/en-us/articles/4";

function chunk(meta: Record<string, string>) {
  return {
    retrievedContext: {
      title: "t",
      customMetadata: Object.entries(meta).map(([key, stringValue]) => ({ key, stringValue })),
    },
  };
}

function metadata(...chunks: unknown[]) {
  return { google: { groundingMetadata: { groundingChunks: chunks } } };
}

describe("extractCitationUrls", () => {
  it("extracts urls in chunk order", () => {
    expect(extractCitationUrls(metadata(chunk({ url: A }), chunk({ url: B })))).toEqual([A, B]);
  });

  it("ignores chunks without url", () => {
    expect(extractCitationUrls(metadata(chunk({ article_id: "1" }), chunk({ url: B })))).toEqual([B]);
  });

  it("handles missing metadata", () => {
    expect(extractCitationUrls(undefined)).toEqual([]);
    expect(extractCitationUrls({})).toEqual([]);
    expect(extractCitationUrls(metadata({ web: { uri: "x" } }))).toEqual([]);
  });
});

describe("buildCitationLines", () => {
  it("dedupes and caps at 3", () => {
    expect(buildCitationLines([A, A, B, C, D])).toEqual([
      `Article URL: ${A}`,
      `Article URL: ${B}`,
      `Article URL: ${C}`,
    ]);
  });

  it("drops empty", () => {
    expect(buildCitationLines(["", A])).toEqual([`Article URL: ${A}`]);
  });
});
