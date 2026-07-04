"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { patients, visits, type PatientDetail, type ExtractedVisitData, type GraphData } from "@/lib/api";

const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), { ssr: false });

type Tab = "timeline" | "log-visit" | "graph";

export default function PatientDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [data, setData] = useState<PatientDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<Tab>("timeline");

  // Visit logging state
  const [prescFile, setPrescFile] = useState<File | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [extracted, setExtracted] = useState<ExtractedVisitData | null>(null);
  const [rawNotes, setRawNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitDone, setSubmitDone] = useState(false);

  // Graph state
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [graphLoading, setGraphLoading] = useState(false);

  useEffect(() => {
    patients.get(id).then(setData).finally(() => setLoading(false));
  }, [id]);

  useEffect(() => {
    if (tab === "graph" && !graphData) {
      setGraphLoading(true);
      patients.graph(id).then(setGraphData).finally(() => setGraphLoading(false));
    }
  }, [tab, id, graphData]);

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setPrescFile(file);
    setExtracting(true);
    try {
      const result = await visits.extractPrescription(file);
      setExtracted(result);
    } catch {
      alert("OCR failed — please type notes manually.");
    } finally {
      setExtracting(false);
    }
  }

  async function handleSubmitVisit() {
    setSubmitting(true);
    try {
      await visits.create({
        patient_id: id,
        diagnosis: extracted?.diagnosis,
        medications: extracted?.medications,
        tests_ordered: extracted?.tests_ordered,
        instructions: extracted?.instructions,
        follow_up_date: extracted?.follow_up_date,
        raw_notes: rawNotes || undefined,
        prescription_image: prescFile ?? undefined,
      });
      setSubmitDone(true);
      setTimeout(() => { setTab("timeline"); setSubmitDone(false); setExtracted(null); setPrescFile(null); setRawNotes(""); }, 1500);
      // Refresh data
      const fresh = await patients.get(id);
      setData(fresh);
      setGraphData(null); // Reset graph so it reloads with new visit data
    } catch {
      alert("Failed to save visit.");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <div className="loading-screen"><div className="spinner" /></div>;
  if (!data) return <div className="loading-screen">Patient not found</div>;

  const { patient, timeline, cognee_summary, stats } = data;

  const TIMELINE_ICONS: Record<string, string> = { appointment: "📅", visit: "🩺", message: "💬" };
  const SENTIMENT_BADGE: Record<string, string> = { positive: "badge-success", negative: "badge-danger", neutral: "badge-neutral" };
  const NODE_COLORS: Record<string, string> = {
    patient: "#6366f1", medication: "#14b8a6", diagnosis: "#f59e0b",
    test: "#10b981", visit: "#8b5cf6", default: "#94a3b8",
  };

  return (
    <div>
      {/* Header */}
      <div className="page-header">
        <div style={{ display: "flex", gap: "0.75rem", marginBottom: "0.75rem" }}>
          <button onClick={() => router.back()} className="btn btn-ghost btn-sm">← Back</button>
        </div>
        <div className="flex-between">
          <div style={{ display: "flex", gap: "1.25rem", alignItems: "center" }}>
            <div style={{ width: 52, height: 52, borderRadius: "50%", background: "linear-gradient(135deg, var(--brand-600), var(--teal-500))", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "1.25rem", fontWeight: 700, color: "#fff" }}>
              {patient.name.charAt(0)}
            </div>
            <div>
              <h1 style={{ fontSize: "1.5rem" }}>{patient.name}</h1>
              <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", marginTop: "0.25rem" }}>
                {patient.age && <span className="text-sm text-secondary">{patient.age} yrs</span>}
                {patient.gender && <span className={`badge ${patient.gender === "male" ? "badge-brand" : "badge-teal"}`}>{patient.gender}</span>}
                <span className="text-sm" style={{ color: "var(--text-tertiary)", fontFamily: "monospace" }}>{patient.phone}</span>
              </div>
            </div>
          </div>
          <div style={{ display: "flex", gap: "0.75rem" }}>
            <a href={`/p/${patient.access_token}`} target="_blank" className="btn btn-secondary btn-sm">
              🔗 Care Page
            </a>
            <button onClick={() => setTab("log-visit")} className="btn btn-primary btn-sm">
              + Log Visit
            </button>
          </div>
        </div>
      </div>

      {/* Stats strip */}
      <div style={{ display: "flex", gap: "1rem", marginBottom: "1.5rem" }}>
        {[
          { label: "Visits", value: stats.total_visits },
          { label: "Messages Sent", value: stats.messages_sent },
          { label: "Replies", value: stats.replies_received },
          { label: "Alerts", value: stats.unread_alerts, color: stats.unread_alerts > 0 ? "var(--danger)" : undefined },
        ].map(s => (
          <div key={s.label} className="card" style={{ flex: 1, padding: "0.875rem 1rem", textAlign: "center" }}>
            <div style={{ fontSize: "1.5rem", fontWeight: 700, color: s.color || "var(--text-primary)" }}>{s.value}</div>
            <div style={{ fontSize: "0.7rem", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* AI Summary */}
      {cognee_summary && (
        <div className="card" style={{ marginBottom: "1.5rem", borderLeft: "3px solid var(--brand-500)", background: "rgba(99,102,241,0.04)" }}>
          <div style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--brand-400)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.5rem" }}>
            🤖 CareLoop AI Summary
          </div>
          <p style={{ fontSize: "0.875rem", lineHeight: 1.7 }}>{cognee_summary}</p>
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: "flex", gap: "0.25rem", marginBottom: "1.25rem", background: "var(--bg-surface)", borderRadius: "var(--radius-md)", padding: "0.25rem", width: "fit-content" }}>
        {(["timeline", "log-visit", "graph"] as Tab[]).map(t => (
          <button key={t} onClick={() => setTab(t)} className={`btn btn-sm ${tab === t ? "btn-primary" : "btn-ghost"}`} style={{ textTransform: "capitalize" }}>
            {t === "timeline" ? "📋 Timeline" : t === "log-visit" ? "🩺 Log Visit" : "🕸️ Graph"}
          </button>
        ))}
      </div>

      {/* Tab: Timeline */}
      {tab === "timeline" && (
        <div className="timeline">
          {timeline.length === 0 && <div style={{ padding: "2rem", textAlign: "center", color: "var(--text-muted)" }}>No timeline events yet</div>}
          {[...timeline].reverse().map((item, i) => (
            <div key={i} className="timeline-item">
              <div className={`timeline-dot ${item.type}`}>
                {TIMELINE_ICONS[item.type] || "•"}
              </div>
              <div className="timeline-content">
                <div className="timeline-date">{item.date}</div>
                {item.type === "appointment" && (
                  <>
                    <div className="timeline-title">Appointment</div>
                    <div className="timeline-detail">{String(item.detail)} · <span className={`badge badge-${item.status === "completed" ? "success" : item.status === "booked" ? "brand" : "danger"}`}>{String(item.status)}</span></div>
                  </>
                )}
                {item.type === "visit" && (
                  <>
                    <div className="timeline-title">{String(item.diagnosis || "Visit logged")}</div>
                    {item.medications && (
                      <div className="timeline-detail">
                        💊 {(item.medications as Array<{ name: string; dose?: string }>).map(m => `${m.name} ${m.dose || ""}`).join(", ")}
                      </div>
                    )}
                  </>
                )}
                {item.type === "message" && (
                  <>
                    <div className="timeline-title" style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                      <span>{item.direction === "inbound" ? "Patient reply" : String(item.message_type).replace("_", " ")}</span>
                      {Boolean(item.sentiment) && <span className={`badge ${SENTIMENT_BADGE[String(item.sentiment)] || "badge-neutral"}`}>{String(item.sentiment)}</span>}
                    </div>
                    <div className="timeline-detail">"{String(item.content)}"</div>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Log Visit */}
      {tab === "log-visit" && (
        <div className="card" style={{ maxWidth: 640 }}>
          <h3 style={{ marginBottom: "1.25rem" }}>Log Visit for {patient.name}</h3>

          {submitDone ? (
            <div className="alert alert-success">✅ Visit logged! Follow-ups scheduled automatically.</div>
          ) : (
            <>
              {/* Image upload */}
              <div className="input-group" style={{ marginBottom: "1rem" }}>
                <label className="input-label">📷 Upload Prescription (Gemini Vision OCR)</label>
                <label style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", border: "2px dashed var(--border-medium)", borderRadius: "var(--radius-md)", padding: "2rem", cursor: "pointer", background: "var(--bg-surface)", transition: "border-color 0.2s" }}
                  onMouseOver={e => (e.currentTarget.style.borderColor = "var(--brand-400)")}
                  onMouseOut={e => (e.currentTarget.style.borderColor = "var(--border-medium)")}
                >
                  <input type="file" accept="image/*" onChange={handleFileUpload} style={{ display: "none" }} />
                  {prescFile ? (
                    <span style={{ color: "var(--success)" }}>✅ {prescFile.name}</span>
                  ) : (
                    <>
                      <span style={{ fontSize: "1.5rem", marginBottom: "0.5rem" }}>📷</span>
                      <span style={{ fontSize: "0.875rem", color: "var(--text-secondary)" }}>Click to upload prescription photo</span>
                    </>
                  )}
                </label>
                {extracting && <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", marginTop: "0.5rem" }}><div className="spinner" style={{ width: 16, height: 16 }} /><span className="text-sm" style={{ color: "var(--text-secondary)" }}>Gemini Vision extracting…</span></div>}
              </div>

              {/* Extracted fields (editable) */}
              {extracted && (
                <div style={{ background: "var(--bg-surface)", border: "1px solid var(--border)", borderRadius: "var(--radius-md)", padding: "1rem", marginBottom: "1rem" }}>
                  <div style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--brand-400)", marginBottom: "0.875rem", textTransform: "uppercase", letterSpacing: "0.06em" }}>🤖 Extracted — Review before confirming</div>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                    <div className="input-group">
                      <label className="input-label">Diagnosis</label>
                      <input className="input" value={extracted.diagnosis || ""} onChange={e => setExtracted(prev => ({ ...prev!, diagnosis: e.target.value }))} />
                    </div>
                    <div className="input-group">
                      <label className="input-label">Medications (JSON)</label>
                      <textarea className="input" style={{ minHeight: 80, fontFamily: "monospace", fontSize: "0.75rem" }}
                        value={JSON.stringify(extracted.medications || [], null, 2)}
                        onChange={e => { try { setExtracted(prev => ({ ...prev!, medications: JSON.parse(e.target.value) })); } catch {} }}
                      />
                    </div>
                    <div className="input-group">
                      <label className="input-label">Instructions</label>
                      <textarea className="input" value={extracted.instructions || ""} onChange={e => setExtracted(prev => ({ ...prev!, instructions: e.target.value }))} />
                    </div>
                    <div className="input-group">
                      <label className="input-label">Follow-up Date</label>
                      <input type="date" className="input" value={extracted.follow_up_date || ""} onChange={e => setExtracted(prev => ({ ...prev!, follow_up_date: e.target.value }))} />
                    </div>
                  </div>
                </div>
              )}

              {/* Raw notes fallback */}
              <div className="input-group" style={{ marginBottom: "1.25rem" }}>
                <label className="input-label">📝 Or type notes (fallback)</label>
                <textarea className="input" placeholder="Diagnosis, medications, instructions…" value={rawNotes} onChange={e => setRawNotes(e.target.value)} style={{ minHeight: 100 }} />
              </div>

              <button className="btn btn-primary" style={{ width: "100%", height: 44 }} onClick={handleSubmitVisit} disabled={submitting || (!extracted && !rawNotes)}>
                {submitting ? <><span className="spinner" style={{ width: 16, height: 16 }} /> Saving…</> : "✅ Confirm Visit & Schedule Follow-ups"}
              </button>
            </>
          )}
        </div>
      )}

      {/* Tab: Graph */}
      {tab === "graph" && (
        <div>
          {/* Legend */}
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginBottom: "1rem" }}>
            {Object.entries(NODE_COLORS).filter(([k]) => k !== "default").map(([type, color]) => (
              <div key={type} style={{ display: "flex", alignItems: "center", gap: "0.375rem" }}>
                <div style={{ width: 10, height: 10, borderRadius: "50%", background: color }} />
                <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)", textTransform: "capitalize" }}>{type}</span>
              </div>
            ))}
          </div>

          <div className="graph-container" style={{ position: "relative" }}>
            {graphLoading ? (
              <div className="loading-screen"><div className="spinner" /><span>Loading graph…</span></div>
            ) : !graphData || graphData.nodes.length === 0 ? (
              <div className="loading-screen">
                <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>🕸️</div>
                <h3 style={{ marginBottom: "0.5rem" }}>No graph data yet</h3>
                <p>Log a visit to populate this patient&apos;s knowledge graph via Cognee.</p>
              </div>
            ) : (
              <ForceGraph2D
                graphData={{
                  nodes: graphData.nodes.map(n => ({ ...n, val: n.size })),
                  links: graphData.links,
                }}
                width={typeof window !== "undefined" ? Math.min(window.innerWidth - 360, 900) : 800}
                height={600}
                backgroundColor="#09090f"
                nodeLabel={n => (n as { label: string }).label}
                nodeColor={n => NODE_COLORS[(n as { type: string }).type] || NODE_COLORS.default}
                nodeRelSize={8}
                linkColor={() => "rgba(255,255,255,0.15)"}
                linkWidth={1.5}
                linkDirectionalParticles={3}
                linkDirectionalParticleWidth={2}
                linkDirectionalParticleSpeed={0.006}
                nodeCanvasObjectMode={() => "after"}
                nodeCanvasObject={(node, ctx, globalScale) => {
                  const n = node as { label: string; x: number; y: number };
                  const label = n.label || "";
                  
                  // Keep font readable regardless of zoom
                  const fontSize = Math.max(12 / globalScale, 3);
                  ctx.font = `${fontSize}px Inter, sans-serif`;
                  
                  const textWidth = ctx.measureText(label).width;
                  const bgWidth = textWidth + (8 / globalScale);
                  const bgHeight = fontSize + (4 / globalScale);
                  const yPos = n.y + (12 / globalScale);
                  
                  // Draw pill background
                  ctx.fillStyle = "rgba(15, 15, 20, 0.85)";
                  ctx.beginPath();
                  ctx.roundRect(n.x - bgWidth / 2, yPos, bgWidth, bgHeight, (4 / globalScale));
                  ctx.fill();
                  
                  // Draw text
                  ctx.fillStyle = "rgba(255, 255, 255, 0.95)";
                  ctx.textAlign = "center";
                  ctx.textBaseline = "middle";
                  ctx.fillText(label, n.x, yPos + (bgHeight / 2));
                }}
                cooldownTicks={60}
                d3AlphaDecay={0.02}
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
}
