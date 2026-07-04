"use client";

import { useEffect, useState } from "react";
import { insights, type InsightsData } from "@/lib/api";

const CATEGORY_COLORS: Record<string, string> = {
  medication:   "var(--brand-400)",
  messaging:    "var(--teal-400)",
  compliance:   "var(--success)",
  appointment:  "var(--warning)",
  default:      "var(--text-secondary)",
};

const IMPACT_CLASS: Record<string, string> = {
  high:   "insight-impact-high",
  medium: "insight-impact-medium",
  low:    "insight-impact-low",
};

export default function InsightsPage() {
  const [data, setData] = useState<InsightsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [improving, setImproving] = useState(false);

  useEffect(() => {
    insights.get().then(setData).finally(() => setLoading(false));
  }, []);

  async function handleImprove() {
    setImproving(true);
    await insights.triggerImprove();
    const fresh = await insights.get();
    setData(fresh);
    setImproving(false);
  }

  if (loading) return <div className="loading-screen"><div className="spinner" /></div>;

  return (
    <div>
      <div className="page-header">
        <div className="flex-between">
          <div>
            <h1>Insights</h1>
            <p>Cross-patient patterns discovered by Cognee knowledge graph</p>
          </div>
          <button className="btn btn-primary" onClick={handleImprove} disabled={improving}>
            {improving ? <><span className="spinner" style={{ width: 16, height: 16 }} /> Re-weighting graph…</> : "🔄 Run improve()"}
          </button>
        </div>
      </div>

      {/* Stats overview */}
      <div className="stats-grid" style={{ marginBottom: "2rem" }}>
        {[
          { label: "Total Patients",    value: data?.stats.total_patients ?? 0,   icon: "👥" },
          { label: "Total Visits",      value: data?.stats.total_visits ?? 0,     icon: "🩺" },
          { label: "Patient Replies",   value: data?.stats.total_replies ?? 0,    icon: "💬" },
          { label: "Negative Reply Rate", value: `${data?.stats.negative_reply_rate ?? 0}%`, icon: "😟" },
        ].map(s => (
          <div key={s.label} className="stat-card">
            <div className="flex-between">
              <span className="stat-label">{s.label}</span>
              <span className="stat-icon">{s.icon}</span>
            </div>
            <div className="stat-value">{s.value}</div>
          </div>
        ))}
      </div>

      {/* Top diagnoses */}
      {data?.top_diagnoses && data.top_diagnoses.length > 0 && (
        <div className="card" style={{ marginBottom: "2rem" }}>
          <h3 style={{ marginBottom: "1rem" }}>📊 Top Diagnoses</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.625rem" }}>
            {data.top_diagnoses.map((d, i) => {
              const max = data.top_diagnoses[0].count;
              return (
                <div key={d.diagnosis} style={{ display: "flex", gap: "1rem", alignItems: "center" }}>
                  <div style={{ width: 24, textAlign: "right", fontSize: "0.75rem", color: "var(--text-muted)" }}>#{i + 1}</div>
                  <div style={{ flex: 1, fontSize: "0.875rem", fontWeight: 500 }}>{d.diagnosis}</div>
                  <div style={{ width: 200, height: 6, background: "var(--bg-elevated)", borderRadius: "var(--radius-full)", overflow: "hidden" }}>
                    <div style={{ height: "100%", width: `${(d.count / max) * 100}%`, background: "linear-gradient(90deg, var(--brand-600), var(--teal-500))", borderRadius: "var(--radius-full)" }} />
                  </div>
                  <div style={{ width: 30, textAlign: "right", fontSize: "0.875rem", color: "var(--text-secondary)" }}>{d.count}</div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Insight cards */}
      <h3 style={{ marginBottom: "1rem" }}>🧠 AI-Generated Insights</h3>
      {(!data?.insights || data.insights.length === 0) ? (
        <div className="card" style={{ textAlign: "center", padding: "3rem", color: "var(--text-muted)" }}>
          <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>🧠</div>
          <h3 style={{ marginBottom: "0.5rem" }}>Not enough data yet</h3>
          <p>Insights appear after patients start replying to follow-ups. Add more patients and run improve().</p>
        </div>
      ) : (
        <div className="grid-2" style={{ gap: "1rem" }}>
          {data.insights.map((insight, i) => (
            <div key={i} className={`insight-card ${IMPACT_CLASS[insight.impact] || ""}`}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "0.75rem" }}>
                <span className="badge" style={{ background: "rgba(99,102,241,0.1)", color: CATEGORY_COLORS[insight.category] || CATEGORY_COLORS.default, borderColor: "transparent" }}>
                  {insight.category}
                </span>
                <span className={`badge badge-${insight.impact === "high" ? "success" : insight.impact === "medium" ? "warning" : "brand"}`}>
                  {insight.impact} impact
                </span>
              </div>
              <h4 style={{ marginBottom: "0.5rem", fontSize: "0.9375rem" }}>{insight.title}</h4>
              <p style={{ fontSize: "0.8125rem", lineHeight: 1.6, marginBottom: "0.875rem" }}>{insight.description}</p>
              <div style={{ background: "rgba(99,102,241,0.06)", border: "1px solid rgba(99,102,241,0.1)", borderRadius: "var(--radius-sm)", padding: "0.625rem 0.75rem" }}>
                <div style={{ fontSize: "0.7rem", fontWeight: 600, color: "var(--brand-400)", marginBottom: "0.25rem", textTransform: "uppercase", letterSpacing: "0.06em" }}>💡 Suggestion</div>
                <div style={{ fontSize: "0.8125rem", color: "var(--text-secondary)" }}>{insight.suggestion}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
