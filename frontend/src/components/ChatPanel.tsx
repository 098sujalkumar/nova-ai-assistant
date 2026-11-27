"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import CitationsPanel from "./CitationsPanel";
import {
  createSession,
  streamChat,
  type ChatMessage,
  type Citation,
} from "@/lib/api";

interface Props {
  documentIds: string[] | null;
}

export default function ChatPanel({ documentIds }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    createSession().then(setSessionId).catch(console.error);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const send = async () => {
    const question = input.trim();
    if (!question || loading) return;

    setInput("");
    setLoading(true);

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: question,
    };
    setMessages((prev) => [...prev, userMsg]);

    const assistantId = crypto.randomUUID();
    let streamed = "";
    let citations: Citation[] = [];

    setMessages((prev) => [
      ...prev,
      { id: assistantId, role: "assistant", content: "", citations: [] },
    ]);

    abortRef.current = new AbortController();

    try {
      await streamChat(
        question,
        sessionId,
        documentIds?.length ? documentIds : null,
        {
          onMeta: (sid, cites) => {
            setSessionId(sid);
            citations = cites;
          },
          onToken: (token) => {
            streamed += token;
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantId
                  ? { ...m, content: streamed, citations }
                  : m
              )
            );
          },
          onDone: () => setLoading(false),
          onError: (err) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantId
                  ? { ...m, content: `Error: ${err.message}` }
                  : m
              )
            );
            setLoading(false);
          },
        },
        abortRef.current.signal
      );
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? {
                  ...m,
                  content: `Error: ${err instanceof Error ? err.message : "Request failed"}`,
                }
              : m
          )
        );
      }
      setLoading(false);
    }
  };

  const newChat = async () => {
    abortRef.current?.abort();
    setMessages([]);
    setLoading(false);
    const sid = await createSession();
    setSessionId(sid);
  };

  return (
    <section className="panel chat-panel">
      <div className="panel-header">
        <h2>Research Chat</h2>
        <button type="button" className="btn ghost" onClick={newChat}>
          New conversation
        </button>
      </div>

      <div className="messages">
        {messages.length === 0 && (
          <div className="welcome">
            <p>Ask questions about your uploaded PDFs.</p>
            <ul>
              <li>Answers are grounded in your documents</li>
              <li>Sources are cited with page numbers</li>
              <li>Conversation memory is maintained per session</li>
            </ul>
          </div>
        )}
        {messages.map((msg) => (
          <article key={msg.id} className={`message ${msg.role}`}>
            <header>{msg.role === "user" ? "You" : "Assistant"}</header>
            <div className="message-body">
              {msg.role === "assistant" ? (
                <ReactMarkdown>{msg.content || (loading ? "…" : "")}</ReactMarkdown>
              ) : (
                <p>{msg.content}</p>
              )}
              {msg.role === "assistant" && msg.citations && (
                <CitationsPanel citations={msg.citations} />
              )}
            </div>
          </article>
        ))}
        <div ref={bottomRef} />
      </div>

      <form
        className="chat-input"
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
      >
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about your documents…"
          rows={2}
          disabled={loading}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              send();
            }
          }}
        />
        <button type="submit" className="btn primary" disabled={loading || !input.trim()}>
          {loading ? "Thinking…" : "Send"}
        </button>
      </form>
    </section>
  );
}
