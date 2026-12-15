import { describe, expect, it } from "vitest";
import { describeChatError } from "./chat-errors";

describe("describeChatError", () => {
  it("explains an overloaded model (503)", () => {
    expect(describeChatError({ statusCode: 503, message: "UNAVAILABLE" })).toBe(
      "Gemini is overloaded right now. Please try again in a minute.",
    );
  });

  it("explains a timeout (504)", () => {
    expect(describeChatError({ statusCode: 504 })).toBe(
      "Gemini took too long to answer. Please try again in a minute.",
    );
  });

  it("explains rate limiting (429)", () => {
    expect(describeChatError({ statusCode: 429 })).toBe(
      "Too many requests to Gemini. Please wait a moment and try again.",
    );
  });

  it("falls back to a generic message without leaking details", () => {
    expect(describeChatError(new Error("key=secret"))).toBe(
      "Something went wrong while answering. Please try again.",
    );
  });
});
