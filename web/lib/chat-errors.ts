/** Turn a Gemini/AI SDK error into a short message that is safe to show the user. */
export function describeChatError(error: unknown): string {
  const status = (error as { statusCode?: unknown })?.statusCode;
  if (status === 503) return "Gemini is overloaded right now. Please try again in a minute.";
  if (status === 504) return "Gemini took too long to answer. Please try again in a minute.";
  if (status === 429) return "Too many requests to Gemini. Please wait a moment and try again.";
  return "Something went wrong while answering. Please try again.";
}
