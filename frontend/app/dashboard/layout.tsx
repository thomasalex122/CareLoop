"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { isAuthenticated, getUser, clearAuth } from "@/lib/auth";

const NAV_ITEMS = [
  { href: "/dashboard",           icon: "📊", label: "Overview" },
  { href: "/dashboard/patients",  icon: "👥", label: "Patients" },
  { href: "/dashboard/chat",      icon: "🤖", label: "AI Agent" },
  { href: "/dashboard/graph",     icon: "🕸️", label: "Knowledge Graph" },
  { href: "/dashboard/insights",  icon: "💡", label: "Insights" },
  { href: "/dashboard/settings",  icon: "⚙️", label: "Settings" },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<{ name: string; role: string; clinic_name: string } | null>(null);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }
    setUser(getUser());
  }, [router]);

  const handleLogout = useCallback(() => {
    clearAuth();
    router.replace("/login");
  }, [router]);

  if (!user) {
    return <div className="loading-screen"><div className="spinner" /><span>Loading…</span></div>;
  }

  return (
    <div className="app-shell">
      {/* Sidebar */}
      <nav className="sidebar">
        <div className="sidebar-logo">
          <div className="sidebar-logo-icon">🏥</div>
          <div>
            <div className="sidebar-logo-text">CareLoop</div>
            <div className="sidebar-logo-sub">AI Care Platform</div>
          </div>
        </div>

        <div className="sidebar-nav">
          <div className="sidebar-section-label">Dashboard</div>
          {NAV_ITEMS.map(item => (
            <Link
              key={item.href}
              href={item.href}
              className={`nav-link ${pathname === item.href ? "active" : ""}`}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </div>

        {/* Clinic info */}
        <div style={{ padding: "0 0.75rem", marginBottom: "0.5rem" }}>
          <div style={{ padding: "0.75rem", background: "rgba(99,102,241,0.06)", borderRadius: "var(--radius-md)", border: "1px solid rgba(99,102,241,0.1)" }}>
            <div style={{ fontSize: "0.65rem", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.25rem" }}>Clinic</div>
            <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)", fontWeight: 500 }}>{user.clinic_name}</div>
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <div className="sidebar-avatar">
              {user.name.split(" ").map(n => n[0]).slice(0, 2).join("")}
            </div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div className="sidebar-user-name truncate">{user.name}</div>
              <div className="sidebar-user-role">{user.role}</div>
            </div>
            <button
              onClick={handleLogout}
              className="btn btn-ghost btn-sm"
              style={{ padding: "0.25rem 0.5rem", fontSize: "0.75rem" }}
              title="Sign out"
            >
              ↩
            </button>
          </div>
        </div>
      </nav>

      {/* Main content */}
      <main className="main-content">
        {children}
      </main>
    </div>
  );
}
