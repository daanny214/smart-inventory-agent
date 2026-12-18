import { useRef, useState, type FormEvent } from "react";

import { PageHead } from "../components/ui";
import { useAsk } from "../lib/queries";

type Message = { role: "owner" | "assistant"; text: string; unchecked?: string[]; error?: boolean };

const STARTERS = [
  "What should I stock up on before Christmas?",
  "Which orders are urgent and why?",
  "Which supplier is least reliable?",
  "Which prices should I change?",
];

export const AskPage = () => {
  const ask = useAsk();
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);

  const send = (question: string) => {
    const q = question.trim();
    if (!q || ask.isPending) return;
    const history = messages.filter((m) => !m.error).map((m) => ({ role: m.role, text: m.text }));
    setMessages((m) => [...m, { role: "owner", text: q }]);
    setText("");
    ask.mutate(
      { question: q, history },
      {
        onSuccess: (a) => setMessages((m) => [...m, { role: "assistant", text: a.answer, unchecked: a.unchecked }]),
        onError: (e) => setMessages((m) => [...m, { role: "assistant", text: e.message, error: true }]),
        onSettled: () => setTimeout(() => end.current?.scrollIntoView({ behavior: "smooth", block: "end" }), 50),
      },
    );
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    send(text);
  };

  return (
    <div className="page narrow ask">
      <PageHead title="Ask the agent" lead="Questions about your stock, orders, suppliers and prices, answered from today's data. Numbers are checked against the data." />
      <div className="chat" aria-live="polite">
        {!messages.length && (
          <div className="starters">
            {STARTERS.map((s) => <button key={s} className="starter" onClick={() => send(s)}>{s}</button>)}
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}${m.error ? " failed" : ""}`}>
            <p>{m.text}</p>
            {m.unchecked && m.unchecked.length > 0 && (
              <small className="warn">Check these numbers yourself, they aren't in the shop's data: {m.unchecked.join(", ")}</small>
            )}
          </div>
        ))}
        {ask.isPending && <div className="bubble assistant thinking">Looking at today's data…</div>}
        <div ref={end} />
      </div>
      <form className="composer" onSubmit={submit}>
        <label className="sr" htmlFor="question">Your question</label>
        <input id="question" value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask about stock, orders, suppliers or prices" autoComplete="off" />
        <button className="button" type="submit" disabled={!text.trim() || ask.isPending}>Ask</button>
      </form>
    </div>
  );
};
