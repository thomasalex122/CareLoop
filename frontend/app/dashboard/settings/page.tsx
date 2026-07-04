"use client";

import { useEffect, useState } from "react";
import { settings, type AvailabilityItem } from "@/lib/api";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export default function SettingsPage() {
  const [availability, setAvailability] = useState<AvailabilityItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    settings.getAvailability().then(data => {
      // Fill all 7 days
      const filled = DAYS.map((day, i) => {
        const existing = data.find(d => d.day_of_week === i);
        return existing || { day_of_week: i, day_name: day, start_time: "09:00", end_time: "17:00", slot_duration: 30, is_available: false };
      });
      setAvailability(filled);
    }).finally(() => setLoading(false));
  }, []);

  function update(index: number, field: keyof AvailabilityItem, value: unknown) {
    setAvailability(prev => prev.map((item, i) => i === index ? { ...item, [field]: value } : item));
  }

  async function handleSave() {
    setSaving(true);
    try {
      await settings.updateAvailability(availability);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <div className="loading-screen"><div className="spinner" /></div>;

  return (
    <div>
      <div className="page-header">
        <div className="flex-between">
          <div>
            <h1>Settings</h1>
            <p>Clinic availability and booking configuration</p>
          </div>
          <button className="btn btn-primary" onClick={handleSave} disabled={saving}>
            {saving ? <><span className="spinner" style={{ width: 16, height: 16 }} /> Saving…</> : saved ? "✅ Saved!" : "💾 Save Changes"}
          </button>
        </div>
      </div>

      <div className="card" style={{ maxWidth: 680 }}>
        <h3 style={{ marginBottom: "0.5rem" }}>📅 Clinic Availability</h3>
        <p style={{ fontSize: "0.8125rem", marginBottom: "1.5rem" }}>
          Set your clinic hours. Patients can only book slots within these windows.
        </p>

        <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
          {availability.map((day, i) => (
            <div key={day.day_of_week} style={{
              display: "grid",
              gridTemplateColumns: "120px 1fr 1fr 100px 60px",
              gap: "0.75rem",
              alignItems: "center",
              padding: "0.875rem 1rem",
              borderRadius: "var(--radius-md)",
              background: day.is_available ? "rgba(99,102,241,0.04)" : "var(--bg-surface)",
              border: `1px solid ${day.is_available ? "rgba(99,102,241,0.15)" : "var(--border)"}`,
              opacity: day.is_available ? 1 : 0.6,
            }}>
              <div style={{ fontWeight: 600, fontSize: "0.875rem" }}>{DAYS[day.day_of_week]}</div>

              <div className="input-group" style={{ gap: "0.25rem" }}>
                <label className="input-label">Open</label>
                <input type="time" className="input" value={day.start_time} onChange={e => update(i, "start_time", e.target.value)} disabled={!day.is_available} style={{ padding: "0.4rem 0.5rem", fontSize: "0.8125rem" }} />
              </div>

              <div className="input-group" style={{ gap: "0.25rem" }}>
                <label className="input-label">Close</label>
                <input type="time" className="input" value={day.end_time} onChange={e => update(i, "end_time", e.target.value)} disabled={!day.is_available} style={{ padding: "0.4rem 0.5rem", fontSize: "0.8125rem" }} />
              </div>

              <div className="input-group" style={{ gap: "0.25rem" }}>
                <label className="input-label">Slot (min)</label>
                <select className="input" value={day.slot_duration} onChange={e => update(i, "slot_duration", Number(e.target.value))} disabled={!day.is_available} style={{ padding: "0.4rem 0.5rem", fontSize: "0.8125rem" }}>
                  {[15, 20, 30, 45, 60].map(v => <option key={v}>{v}</option>)}
                </select>
              </div>

              <div style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
                <button
                  onClick={() => update(i, "is_available", !day.is_available)}
                  style={{
                    width: 44, height: 24,
                    borderRadius: 12,
                    background: day.is_available ? "var(--brand-600)" : "var(--bg-elevated)",
                    border: `1px solid ${day.is_available ? "var(--brand-500)" : "var(--border-medium)"}`,
                    position: "relative",
                    cursor: "pointer",
                    transition: "all 0.2s",
                  }}
                >
                  <div style={{
                    position: "absolute",
                    top: 2, left: day.is_available ? 20 : 2,
                    width: 18, height: 18,
                    borderRadius: "50%",
                    background: day.is_available ? "#fff" : "var(--text-muted)",
                    transition: "left 0.2s",
                  }} />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Booking link card */}
      <div className="card" style={{ maxWidth: 680, marginTop: "1.5rem" }}>
        <h3 style={{ marginBottom: "0.75rem" }}>🔗 Patient Booking Link</h3>
        <p style={{ fontSize: "0.875rem", marginBottom: "1rem" }}>Share this link for self-service booking:</p>
        <div style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
          <div style={{ flex: 1, padding: "0.625rem 0.875rem", background: "var(--bg-surface)", border: "1px solid var(--border)", borderRadius: "var(--radius-md)", fontFamily: "monospace", fontSize: "0.8125rem", color: "var(--text-secondary)" }}>
            {typeof window !== "undefined" ? `${window.location.origin}/book/` : "http://localhost:3000/book/"}dr-naik-clinic
          </div>
          <button className="btn btn-secondary" onClick={() => navigator.clipboard?.writeText(`${window.location.origin}/book/dr-naik-clinic`)}>
            📋 Copy
          </button>
        </div>
      </div>
    </div>
  );
}
