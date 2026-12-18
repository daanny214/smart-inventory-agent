import type { ChatMessage } from "./types";

type Handlers = { onDelta: (text: string) => void; onDone: (message: ChatMessage) => void };

/** Send a message and read the streamed reply (server-sent events) piece by piece. */
export const sendMessage = async (chatId: string, text: string, signal: AbortSignal, { onDelta, onDone }: Handlers) => {
  const res = await fetch(`/api/chats/${encodeURIComponent(chatId)}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
    signal,
  });
  if (!res.ok || !res.body) {
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : res.statusText);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";
    for (const event of events) {
      if (!event.startsWith("data:")) continue;
      const data = JSON.parse(event.slice(5));
      if (data.delta) onDelta(data.delta);
      if (data.error) throw new Error(data.error);
      if (data.done) onDone(data.message);
    }
  }
};
