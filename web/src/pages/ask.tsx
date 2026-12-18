import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import Markdown from "react-markdown";
import { Link, useNavigate, useParams } from "react-router";

import { Icon } from "../layout/icons";
import { sendMessage } from "../lib/chat";
import { keys, useChat, useChats, useCreateChat, useDeleteChat } from "../lib/queries";
import type { ChatMessage } from "../lib/types";

const STARTERS = [
  "What should I stock up on before Christmas?",
  "Which products make me the most money?",
  "What new products should I add to my shop?",
  "Which supplier is least reliable, and what should I do?",
];

const Answer = ({ m, streaming }: { m: ChatMessage; streaming?: boolean }) => {
  const [copied, setCopied] = useState(false);
  return (
    <div className="msg assistant">
      <span className="avatar" aria-hidden="true"><Icon name="agent" /></span>
      <div className="msg-body">
        <div className="md"><Markdown>{m.text || "…"}</Markdown></div>
        {m.unchecked && m.unchecked.length > 0 && (
          <p className="warn">Check these numbers yourself, they aren't in your shop's data: {m.unchecked.join(", ")}</p>
        )}
        {!streaming && m.text && (
          <button
            className="msg-tool"
            onClick={() => {
              navigator.clipboard?.writeText(m.text);
              setCopied(true);
              setTimeout(() => setCopied(false), 1500);
            }}
          >
            {copied ? "Copied" : "Copy"}
          </button>
        )}
      </div>
    </div>
  );
};

export const AskPage = () => {
  const { chatId } = useParams();
  const navigate = useNavigate();
  const client = useQueryClient();
  const chats = useChats();
  const chat = useChat(chatId);
  const create = useCreateChat();
  const remove = useDeleteChat();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const stop = useRef<AbortController | null>(null);
  const end = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLTextAreaElement>(null);

  // Show the saved conversation when opening a chat (but not mid-reply).
  useEffect(() => {
    if (busy) return;
    setMessages(chatId ? (chat.data?.messages ?? []) : []);
    setError(null);
  }, [chatId, chat.data]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages]);

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [text]);

  const send = async (question: string) => {
    const q = question.trim();
    if (!q || busy) return;
    setText("");
    setError(null);
    setBusy(true);
    const controller = new AbortController();
    stop.current = controller;
    try {
      let id = chatId;
      if (!id) {
        id = (await create.mutateAsync()).id;
        navigate(`/ask/${id}`, { replace: true });
      }
      setMessages((m) => [...m, { role: "owner", text: q }, { role: "assistant", text: "" }]);
      const replace = (update: (last: ChatMessage) => ChatMessage) =>
        setMessages((m) => [...m.slice(0, -1), update(m[m.length - 1])]);
      await sendMessage(id, q, controller.signal, {
        onDelta: (piece) => replace((last) => ({ ...last, text: last.text + piece })),
        onDone: (message) => replace(() => message),
      });
    } catch (e) {
      if ((e as Error).name !== "AbortError") setError((e as Error).message);
      setMessages((m) => (m.length && m[m.length - 1].role === "assistant" && !m[m.length - 1].text ? m.slice(0, -1) : m));
    } finally {
      setBusy(false);
      stop.current = null;
      client.invalidateQueries({ queryKey: keys.chats });
    }
  };

  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send(text);
    }
  };

  const newChat = () => {
    stop.current?.abort();
    navigate("/ask");
    setTimeout(() => box.current?.focus(), 0);
  };

  return (
    <div className="chat-page">
      <aside className="chat-list">
        <button className="button ghost new-chat" onClick={newChat}>+ New chat</button>
        <nav aria-label="Chats">
          {chats.data?.map((c) => (
            <div key={c.id} className={c.id === chatId ? "chat-link active" : "chat-link"}>
              <Link to={`/ask/${c.id}`} title={c.title}>{c.title}</Link>
              <button
                aria-label={`Delete ${c.title}`}
                onClick={() => remove.mutate(c.id, { onSuccess: () => c.id === chatId && navigate("/ask") })}
              >
                ×
              </button>
            </div>
          ))}
          {chats.data?.length === 0 && <p className="fine">Your chats will appear here.</p>}
        </nav>
      </aside>

      <section className="conversation">
        <div className="thread" aria-live="polite">
          {!messages.length && !busy && (
            <div className="welcome">
              <span className="avatar big" aria-hidden="true"><Icon name="agent" /></span>
              <h1>How can I help with the shop today?</h1>
              <p className="muted">I know your stock, sales, orders, suppliers and prices, and I can give general advice for running a shop in Lagos.</p>
              <div className="starters">
                {STARTERS.map((s) => <button key={s} className="starter" onClick={() => send(s)}>{s}</button>)}
              </div>
            </div>
          )}
          {messages.map((m, i) =>
            m.role === "owner" ? (
              <div key={i} className="msg owner"><p>{m.text}</p></div>
            ) : (
              <Answer key={i} m={m} streaming={busy && i === messages.length - 1} />
            ),
          )}
          {error && <p className="error" role="alert">{error}</p>}
          <div ref={end} />
        </div>
        <form className="composer" onSubmit={(e) => { e.preventDefault(); send(text); }}>
          <label className="sr" htmlFor="question">Message the assistant</label>
          <textarea
            id="question"
            ref={box}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={onKey}
            placeholder="Ask anything about your shop"
          />
          {busy ? (
            <button className="button ghost" type="button" onClick={() => stop.current?.abort()}>Stop</button>
          ) : (
            <button className="button pink" type="submit" disabled={!text.trim()}>Send</button>
          )}
        </form>
        <p className="composer-note">Shop numbers come from your data and are checked. General advice is the assistant's own view.</p>
      </section>
    </div>
  );
};
