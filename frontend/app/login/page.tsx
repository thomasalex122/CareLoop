"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { auth } from "@/lib/api";
import { saveToken, saveUser } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("doctor@careloop.app");
  const [password, setPassword] = useState("demo1234");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const { access_token } = await auth.login(email, password);
      saveToken(access_token);
      const user = await auth.me();
      saveUser(user);
      router.replace("/dashboard");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "var(--bg-base)", padding: "1rem" }}>
      {/* Background glow */}
      <div style={{ position: "fixed", top: "20%", left: "50%", transform: "translateX(-50%)", width: 600, height: 600, borderRadius: "50%", background: "radial-gradient(circle, rgba(99,102,241,0.08) 0%, transparent 70%)", pointerEvents: "none" }} />

      <div style={{ width: "100%", maxWidth: 420 }}>
        {/* Logo */}
        <div style={{ textAlign: "center", marginBottom: "2rem" }}>
          <div style={{ width: 56, height: 56, borderRadius: 16, background: "linear-gradient(135deg, var(--brand-600), var(--teal-500))", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "1.75rem", margin: "0 auto 1rem", boxShadow: "0 0 30px rgba(99,102,241,0.35)" }}>
            🏥
          </div>
          <h1 style={{ fontSize: "1.75rem", fontWeight: 700, letterSpacing: "-0.03em" }}>CareLoop</h1>
          <p style={{ color: "var(--text-tertiary)", marginTop: "0.25rem", fontSize: "0.875rem" }}>AI follow-up agent for clinics</p>
        </div>

        {/* Card */}
        <div className="card" style={{ padding: "2rem" }}>
          <h2 style={{ fontSize: "1.125rem", marginBottom: "0.25rem" }}>Staff sign in</h2>
          <p className="text-sm" style={{ color: "var(--text-tertiary)", marginBottom: "1.5rem" }}>
            Access the clinic dashboard
          </p>

          <form onSubmit={handleLogin} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
            <div className="input-group">
              <label className="input-label" htmlFor="email">Email</label>
              <input
                id="email"
                type="email"
                className="input"
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="doctor@careloop.app"
                required
              />
            </div>

            <div className="input-group">
              <label className="input-label" htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                className="input"
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="••••••••"
                required
              />
            </div>

            {error && (
              <div className="alert alert-danger" style={{ fontSize: "0.8125rem" }}>
                ⚠️ {error}
              </div>
            )}

            <button
              id="login-submit"
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ marginTop: "0.5rem", height: "44px" }}
            >
              {loading ? <><span className="spinner" style={{ width: 16, height: 16 }} /> Signing in…</> : "Sign in →"}
            </button>
          </form>

          {/* Demo credentials hint */}
          <div style={{ marginTop: "1.5rem", padding: "0.875rem", background: "var(--bg-surface)", borderRadius: "var(--radius-md)", border: "1px solid var(--border)" }}>
            <p style={{ fontSize: "0.7rem", color: "var(--text-muted)", marginBottom: "0.5rem", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em" }}>Demo credentials</p>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
              {[
                { role: "Doctor", email: "doctor@careloop.app" },
                { role: "Staff",  email: "staff@careloop.app" },
              ].map(c => (
                <button
                  key={c.role}
                  onClick={() => { setEmail(c.email); setPassword("demo1234"); }}
                  style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.375rem 0.5rem", background: "none", border: "none", cursor: "pointer", borderRadius: 6, transition: "background 0.15s" }}
                  onMouseOver={e => (e.currentTarget.style.background = "var(--glass-hover)")}
                  onMouseOut={e => (e.currentTarget.style.background = "none")}
                >
                  <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>{c.role}</span>
                  <span style={{ fontSize: "0.75rem", color: "var(--text-tertiary)", fontFamily: "monospace" }}>{c.email}</span>
                </button>
              ))}
            </div>
          </div>
        </div>

        <p style={{ textAlign: "center", marginTop: "1.5rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
          Patient link? Visit <span style={{ color: "var(--brand-400)" }}>careloop.app/p/your-token</span>
        </p>
      </div>
    </div>
  );
}
