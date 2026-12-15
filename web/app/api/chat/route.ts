import { createGoogleGenerativeAI } from "@ai-sdk/google";
import {
  convertToModelMessages,
  createUIMessageStreamResponse,
  streamText,
  toUIMessageStream,
  type ToolSet,
  type UIMessage,
} from "ai";
import { buildCitationLines, extractCitationUrls, type ChatMetadata } from "@/lib/citations";
import { SYSTEM_PROMPT } from "@/lib/system-prompt";

export const maxDuration = 60;

export async function POST(req: Request) {
  const apiKey = process.env.GEMINI_API_KEY;
  const store = process.env.FILE_SEARCH_STORE;
  const missing = [!apiKey && "GEMINI_API_KEY", !store && "FILE_SEARCH_STORE"].filter(Boolean);
  if (missing.length) {
    return Response.json({ error: `Missing env: ${missing.join(", ")}` }, { status: 500 });
  }

  const { messages }: { messages: UIMessage[] } = await req.json();
  const google = createGoogleGenerativeAI({ apiKey });

  const result = streamText({
    model: google(process.env.GEMINI_MODEL ?? "gemini-4-hydrogen"),
    instructions: SYSTEM_PROMPT,
    messages: await convertToModelMessages(messages),
    tools: {
      file_search: google.tools.fileSearch({ fileSearchStoreNames: [store!], topK: 5 }),
    },
  });

  // Citations come from the chunks Gemini actually retrieved, never from the model's text.
  const retrievedUrls: string[] = [];
  return createUIMessageStreamResponse({
    stream: toUIMessageStream<ToolSet, UIMessage<ChatMetadata>>({
      stream: result.stream,
      sendSources: true,
      messageMetadata: ({ part }) => {
        if (part.type === "finish-step") {
          retrievedUrls.push(...extractCitationUrls(part.providerMetadata));
        }
        if (part.type === "finish") {
          return { citations: buildCitationLines(retrievedUrls) };
        }
        return undefined;
      },
    }),
  });
}
