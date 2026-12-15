"use client";

import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport, type UIMessage } from "ai";
import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import type { ChatMetadata } from "@/lib/citations";

type ChatMessage = UIMessage<ChatMetadata>;

export function Chat() {
  const [input, setInput] = useState("");
  const { messages, sendMessage, status, error } = useChat<ChatMessage>({
    transport: new DefaultChatTransport({ api: "/api/chat" }),
  });
  const busy = status === "submitted" || status === "streaming";

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const text = input.trim();
    if (!text || busy) return;
    sendMessage({ text });
    setInput("");
  }

  return (
    <Card className="mx-auto flex h-[80vh] w-full max-w-2xl flex-col">
      <CardHeader>
        <CardTitle>Support Docs Assistant</CardTitle>
      </CardHeader>
      <CardContent className="min-h-0 flex-1">
        <ScrollArea className="h-full pr-3">
          <div className="flex flex-col gap-3">
            {messages.length === 0 && (
              <p className="text-sm text-muted-foreground">
                Ask a question about the help center, e.g. “How do I add a YouTube video?”
              </p>
            )}
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
            {status === "submitted" && <p className="text-sm text-muted-foreground">Searching the docs…</p>}
            {error && <p className="text-sm text-destructive">Something went wrong: {error.message}</p>}
          </div>
        </ScrollArea>
      </CardContent>
      <CardFooter>
        <form onSubmit={onSubmit} className="flex w-full gap-2">
          <Input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Type your question…"
            aria-label="Your question"
          />
          <Button type="submit" disabled={busy || !input.trim()}>
            Send
          </Button>
        </form>
      </CardFooter>
    </Card>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  const text = message.parts
    .filter((part) => part.type === "text")
    .map((part) => part.text)
    .join("");
  const citations = message.metadata?.citations ?? [];

  return (
    <div className={isUser ? "self-end max-w-[85%]" : "self-start max-w-[85%]"}>
      <div
        className={
          isUser
            ? "rounded-2xl bg-primary px-4 py-2 text-sm text-primary-foreground"
            : "rounded-2xl bg-muted px-4 py-2 text-sm whitespace-pre-wrap"
        }
      >
        {text}
      </div>
      {!isUser && citations.length > 0 && (
        <ul className="mt-1 space-y-0.5 px-2 text-xs text-muted-foreground">
          {citations.map((line) => {
            const url = line.replace(/^Article URL:\s*/, "");
            return (
              <li key={line}>
                Article URL:{" "}
                <a href={url} target="_blank" rel="noreferrer" className="underline">
                  {url}
                </a>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
