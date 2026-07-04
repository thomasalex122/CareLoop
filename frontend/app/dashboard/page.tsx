"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { dashboard, type DashboardStats, type Alert, type Followup } from "@/lib/api";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [followups, setFollowups] = useState<Followup[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [s, a, f] = await Promise.all([
          dashboard.stats(),
          dashboard.alerts(),
          dashboard.followups(),
        ]);
        setStats(s);
        setAlerts(a);
        setFollowups(f);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleDismissAlert = async (id: string) => {
    await dashboard.markRead(id);
    setAlerts(prev => prev.filter(a => a.message_id !== id));
  };

  if (loading) return <div className="loading-screen"><div className="spinner" /><span>Loading dashboard…</span></div>;

  const today = new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });

  return (
    <div>
      <div className="page-header">
        <div className="flex-between">
          <div>
            <h1>Good morning 👋</h1>
            <p>{today} · {stats?.total_patients ?? 0} patients in system</p>
          </div>
          <Link href="/dashboard/patients" className="btn btn-primary">
            + Log Visit
          </Link>
        </div>
      </div>

      {/* Stats grid */}
      <div className="stats-grid">
        {[
          { label: "Today's Appointments", value: stats?.todays_appointments ?? 0, icon: "📅", color: "brand", href: "/dashboard/patients?filter=today" },
          { label: "Completed",           value: stats?.completed_today ?? 0,      icon: "✅", color: "success" },
          { label: "Follow-ups Due",      value: stats?.followups_due ?? 0,         icon: "⏰", color: "teal" },
          { label: "Pending Replies",     value: stats?.pending_replies ?? 0,       icon: "💬", color: "brand" },
          { label: "Unread Alerts",       value: stats?.unread_alerts ?? 0,         icon: "🚨", color: "danger" },
          { label: "Total Patients",      value: stats?.total_patients ?? 0,        icon: "👥", color: "", href: "/dashboard/patients" },
        ].map(s => {
          const cardContent = (
            <>
              <div className="flex-between">
                <span className="stat-label">{s.label}</span>
                <span className="stat-icon">{s.icon}</span>
              </div>
              <div className={`stat-value ${s.color}`}>{s.value}</div>
            </>
          );
          
          return s.href ? (
            <Link key={s.label} href={s.href} className="stat-card" style={{ textDecoration: 'none', display: 'block' }}>
              {cardContent}
            </Link>
          ) : (
            <div key={s.label} className="stat-card">
              {cardContent}
            </div>
          );
        })}
      </div>

      <div className="grid-2" style={{ gap: "1.5rem" }}>
        {/* Alerts */}
        <div>
          <div className="flex-between mb-4">
            <h3>🚨 Alerts Needing Attention</h3>
            <span className="badge badge-danger">{alerts.length}</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {alerts.length === 0 ? (
              <div className="card" style={{ textAlign: "center", padding: "2rem", color: "var(--text-muted)" }}>
                <div style={{ fontSize: "2rem", marginBottom: "0.5rem" }}>✅</div>
                <div>No unread alerts</div>
              </div>
            ) : alerts.map(alert => (
              <div key={alert.message_id} className="card" style={{ borderLeft: `3px solid ${alert.severity === "high" ? "var(--danger)" : "var(--warning)"}` }}>
                <div className="flex-between mb-4" style={{ marginBottom: "0.5rem" }}>
                  <Link href={`/dashboard/patients/${alert.patient_id}`} style={{ fontWeight: 600, fontSize: "0.875rem", color: "var(--text-primary)" }}>
                    {alert.patient_name}
                  </Link>
                  <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                    <span className={`badge badge-${alert.severity === "high" ? "danger" : "warning"}`}>{alert.severity}</span>
                    <button onClick={() => handleDismissAlert(alert.message_id)} className="btn btn-ghost btn-sm" style={{ fontSize: "0.75rem", padding: "0.125rem 0.5rem" }}>✓</button>
                  </div>
                </div>
                <p style={{ fontSize: "0.8125rem", color: "var(--text-secondary)", lineHeight: 1.5 }}>
                  "{alert.content}"
                </p>
                <div style={{ fontSize: "0.7rem", color: "var(--text-muted)", marginTop: "0.5rem" }}>
                  {new Date(alert.created_at).toLocaleString()}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Today's follow-ups */}
        <div>
          <div className="flex-between mb-4">
            <h3>📬 Today's Follow-ups</h3>
            <span className="badge badge-teal">{followups.length}</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {followups.length === 0 ? (
              <div className="card" style={{ textAlign: "center", padding: "2rem", color: "var(--text-muted)" }}>
                <div style={{ fontSize: "2rem", marginBottom: "0.5rem" }}>📭</div>
                <div>No follow-ups today</div>
              </div>
            ) : followups.map(f => (
              <div key={f.message_id} className="card">
                <div className="flex-between" style={{ marginBottom: "0.375rem" }}>
                  <Link href={`/dashboard/patients/${f.patient_id}`} style={{ fontWeight: 600, fontSize: "0.875rem", color: "var(--text-primary)" }}>
                    {f.patient_name}
                  </Link>
                  <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                    <span className={`badge ${f.sent ? "badge-success" : "badge-neutral"}`}>
                      {f.sent ? "Sent ✓" : "Pending"}
                    </span>
                    <span className="badge badge-brand">{f.message_type.replace("_", " ")}</span>
                  </div>
                </div>
                <p style={{ fontSize: "0.8125rem", color: "var(--text-secondary)", lineHeight: 1.4 }}>
                  {f.content}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
