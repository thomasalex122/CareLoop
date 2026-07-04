"use client";

import { useState, useRef, useEffect } from "react";
import { chat } from "@/lib/api";

interface Message { role: "user" | "assistant"; content: string; }

const QUICK_PROMPTS = [
  "Which patients have reported side effects this week?",
  "Summarize patients with Metformin compliance issues",
  "Which follow-ups are most overdue?",
  "What's the most common diagnosis in the last 30 days?",
];

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", content: "👋 Hi! I'm CareLoop, your AI care assistant. Ask me anything about your patients — their history, compliance, follow-up status, or anything from the knowledge graph." },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage(question: string) {
    if (!question.trim() || loading) return;
    const userMsg: Message = { role: "user", content: question };
    setMessages(prev => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const { answer } = await chat.ask(question);
      setMessages(prev => [...prev, { role: "assistant", content: answer }]);
    } catch {
      setMessages(prev => [...prev, { role: "assistant", content: "⚠️ I couldn't connect to the knowledge graph. Please try again." }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>AI Agent Chat</h1>
        <p>Ask anything about your patients — powered by Cognee knowledge graph</p>
      </div>

      {/* Quick prompts */}
      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
        {QUICK_PROMPTS.map(p => (
          <button key={p} onClick={() => sendMessage(p)} className="btn btn-secondary btn-sm" disabled={loading}>
            {p}
          </button>
        ))}
      </div>

      {/* Chat window */}
      <div className="chat-container">
        <div className="chat-messages">
          {messages.map((msg, i) => (
            <div key={i} className={`chat-message ${msg.role}`}>
              {msg.role === "assistant" && (
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.25rem" }}>
                  <div style={{ width: 24, height: 24, borderRadius: "50%", background: "linear-gradient(135deg, var(--brand-600), var(--teal-500))", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "0.7rem" }}>🤖</div>
                  <span style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>CareLoop</span>
                </div>
              )}
              <div className="chat-bubble" style={{ whiteSpace: "pre-wrap" }}>{msg.content}</div>
            </div>
          ))}

          {loading && (
            <div className="chat-message assistant">
              <div className="chat-bubble" style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                <div className="spinner" style={{ width: 14, height: 14 }} />
                <span style={{ color: "var(--text-secondary)", fontSize: "0.8125rem" }}>Searching knowledge graph…</span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <div className="chat-input-row">
          <input
            id="chat-input"
            className="input"
            placeholder="Ask about a patient, diagnosis, compliance…"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(input); } }}
            disabled={loading}
          />
          <button
            id="chat-send"
            className="btn btn-primary"
            style={{ flexShrink: 0, height: 42 }}
            onClick={() => sendMessage(input)}
            disabled={loading || !input.trim()}
          >
            Send →
          </button>
        </div>
      </div>
    </div>
  );
}
