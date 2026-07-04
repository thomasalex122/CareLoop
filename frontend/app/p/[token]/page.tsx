"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { patientView, type CarePageData, type CareMessage } from "@/lib/api";

export default function PatientCareGate() {
  const { token } = useParams<{ token: string }>();
  const [dob, setDob] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionToken, setSessionToken] = useState<string | null>(null);
  const [careData, setCareData] = useState<CarePageData | null>(null);
  const [reply, setReply] = useState("");
  const [sending, setSending] = useState(false);
  const [autoResponse, setAutoResponse] = useState<string | null>(null);
  const [messages, setMessages] = useState<CareMessage[]>([]);

  async function handleVerify(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true); setError("");
    try {
      const { session_token } = await patientView.verify(token, dob);
      setSessionToken(session_token);
      const data = await patientView.getCare(token, session_token);
      setCareData(data);
      setMessages(data.messages || []);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Verification failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleReply(e: React.FormEvent) {
    e.preventDefault();
    if (!reply.trim() || !sessionToken) return;
    setSending(true);
    const content = reply;
    setReply("");
    // Optimistic add
    const temp: CareMessage = { id: "temp", direction: "inbound", content, message_type: "reply", created_at: new Date().toISOString() };
    setMessages(prev => [...prev, temp]);
    try {
      const { auto_response } = await patientView.reply(token, sessionToken, content);
      setAutoResponse(auto_response);
      if (auto_response) {
        const autoMsg: CareMessage = { id: "auto", direction: "outbound", content: auto_response, message_type: "auto_response", created_at: new Date().toISOString() };
        setMessages(prev => [...prev, autoMsg]);
      }
    } finally {
      setSending(false);
    }
  }

  const SENTIMENT_EMOJI: Record<string, string> = { positive: "😊", negative: "😟", neutral: "😐" };

  // ── Verify screen ──────────────────────────────────────────────────────────
  if (!sessionToken) {
    return (
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "var(--bg-base)", padding: "1rem" }}>
        <div style={{ width: "100%", maxWidth: 380 }}>
          {/* Header */}
          <div style={{ textAlign: "center", marginBottom: "2rem" }}>
            <div style={{ width: 56, height: 56, borderRadius: 16, background: "linear-gradient(135deg, var(--brand-600), var(--teal-500))", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "1.75rem", margin: "0 auto 1rem", boxShadow: "0 0 30px rgba(99,102,241,0.3)" }}>
              🏥
            </div>
            <h1 style={{ fontSize: "1.5rem" }}>Your Care Page</h1>
            <p style={{ color: "var(--text-tertiary)", fontSize: "0.875rem", marginTop: "0.25rem" }}>Verify your identity to continue</p>
          </div>

          <div className="card" style={{ padding: "2rem" }}>
            <form onSubmit={handleVerify} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div className="input-group">
                <label className="input-label" htmlFor="dob-input">Date of Birth</label>
                <input id="dob-input" type="date" className="input" value={dob} onChange={e => setDob(e.target.value)} required />
                <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>We use this to protect your health data</span>
              </div>
              {error && <div className="alert alert-danger">{error}</div>}
              <button type="submit" className="btn btn-primary" disabled={loading} style={{ height: 44 }}>
                {loading ? <><span className="spinner" style={{ width: 16, height: 16 }} /> Verifying…</> : "Access My Care Page →"}
              </button>
            </form>
          </div>
        </div>
      </div>
    );
  }

  // ── Care page ──────────────────────────────────────────────────────────────
  const visit = careData?.latest_visit;

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-base)", padding: "1rem" }}>
      <div style={{ maxWidth: 480, margin: "0 auto" }}>
        {/* Header */}
        <div style={{ background: "linear-gradient(135deg, var(--brand-700), var(--brand-600))", borderRadius: "var(--radius-xl) var(--radius-xl) 0 0", padding: "1.5rem", textAlign: "center" }}>
          <div style={{ fontSize: "1.5rem", marginBottom: "0.25rem" }}>🏥 CareLoop</div>
          <h2 style={{ color: "#fff", fontSize: "1.125rem" }}>Hi {careData?.patient.name?.split(" ")[0]}!</h2>
          <p style={{ color: "rgba(255,255,255,0.7)", fontSize: "0.8125rem" }}>Your care information from your recent visit</p>
        </div>

        {/* Visit summary card */}
        {visit && (
          <div className="card" style={{ borderRadius: 0, borderTop: "none" }}>
            {visit.diagnosis && (
              <div style={{ marginBottom: "1rem" }}>
                <div style={{ fontSize: "0.7rem", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em" }}>Diagnosis</div>
                <div style={{ fontWeight: 600, fontSize: "1rem", color: "var(--text-primary)", marginTop: "0.25rem" }}>{String(visit.diagnosis)}</div>
              </div>
            )}

            {visit.medications && Array.isArray(visit.medications) && visit.medications.length > 0 && (
              <div style={{ marginBottom: "1rem" }}>
                <div style={{ fontSize: "0.7rem", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.5rem" }}>💊 Medications</div>
                {visit.medications.map((med: { name: string; dose?: string; frequency?: string }, i: number) => (
                  <div key={i} style={{ background: "var(--bg-elevated)", border: "1px solid var(--border)", borderRadius: "var(--radius-md)", padding: "0.625rem 0.875rem", marginBottom: "0.375rem" }}>
                    <div style={{ fontWeight: 600, fontSize: "0.875rem" }}>{med.name} {med.dose && <span style={{ color: "var(--brand-400)" }}>{med.dose}</span>}</div>
                    {med.frequency && <div style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>{med.frequency}</div>}
                  </div>
                ))}
              </div>
            )}

            {visit.instructions && (
              <div style={{ background: "rgba(20,184,166,0.08)", border: "1px solid rgba(20,184,166,0.15)", borderRadius: "var(--radius-md)", padding: "0.875rem" }}>
                <div style={{ fontSize: "0.7rem", fontWeight: 600, color: "var(--teal-400)", marginBottom: "0.5rem", textTransform: "uppercase", letterSpacing: "0.08em" }}>📋 Instructions</div>
                <p style={{ fontSize: "0.8125rem", lineHeight: 1.6 }}>{String(visit.instructions)}</p>
              </div>
            )}
          </div>
        )}

        {/* Messages */}
        <div style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: "0 0 var(--radius-xl) var(--radius-xl)", overflow: "hidden" }}>
          <div style={{ padding: "0.875rem 1rem", borderBottom: "1px solid var(--border)", fontSize: "0.8125rem", fontWeight: 600, color: "var(--text-secondary)" }}>
            Messages from your clinic
          </div>
          <div style={{ maxHeight: 400, overflowY: "auto", padding: "1rem", display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {messages.map((msg, i) => (
              <div key={i} className={`phone-msg ${msg.direction === "outbound" ? "out" : "in"}`}>
                <div>{msg.content}</div>
                {msg.sentiment && (
                  <div style={{ fontSize: "0.65rem", marginTop: "0.25rem", opacity: 0.7 }}>
                    {SENTIMENT_EMOJI[msg.sentiment]} {msg.sentiment}
                  </div>
                )}
                <div style={{ fontSize: "0.65rem", marginTop: "0.25rem", opacity: 0.6 }}>
                  {new Date(msg.created_at).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" })}
                </div>
              </div>
            ))}
            {autoResponse && (
              <div className="alert alert-success" style={{ fontSize: "0.8125rem" }}>
                ✅ Your reply has been received! Our AI sent an acknowledgement.
              </div>
            )}
          </div>

          {/* Reply input */}
          <form onSubmit={handleReply} style={{ padding: "0.75rem", borderTop: "1px solid var(--border)", display: "flex", gap: "0.5rem" }}>
            <input
              id="patient-reply-input"
              className="input"
              placeholder="Type your reply…"
              value={reply}
              onChange={e => setReply(e.target.value)}
              disabled={sending}
            />
            <button type="submit" className="btn btn-primary btn-sm" disabled={sending || !reply.trim()} style={{ flexShrink: 0 }}>
              {sending ? <span className="spinner" style={{ width: 14, height: 14 }} /> : "Send"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
