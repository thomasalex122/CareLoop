"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { patients, type Patient } from "@/lib/api";

export default function PatientsPage() {
  const searchParams = useSearchParams();
  const filterParam = searchParams.get("filter") || undefined;
  
  const [patientList, setPatientList] = useState<Patient[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  async function load(q?: string) {
    setLoading(true);
    try {
      const data = await patients.list(q, filterParam);
      setPatientList(data);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [filterParam]);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    load(search);
  }

  return (
    <div>
      <div className="page-header">
        <div className="flex-between">
          <div>
            <h1>Patients</h1>
            <p>{patientList.length} patients total</p>
          </div>
          <div style={{ display: "flex", gap: "0.75rem" }}>
            <Link href="/book/dr-naik" target="_blank" className="btn btn-secondary">
              📅 Booking Page ↗
            </Link>
          </div>
        </div>
      </div>

      {/* Search */}
      <form onSubmit={handleSearch} style={{ display: "flex", gap: "0.75rem", marginBottom: "1.5rem" }}>
        <input
          id="patient-search"
          className="input"
          placeholder="Search by name or phone…"
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
        <button type="submit" className="btn btn-primary" style={{ flexShrink: 0 }}>Search</button>
        {search && <button type="button" className="btn btn-secondary" onClick={() => { setSearch(""); load(); }}>Clear</button>}
      </form>

      {/* Table */}
      {loading ? (
        <div className="loading-screen"><div className="spinner" /></div>
      ) : (
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Patient</th>
                <th>Phone</th>
                <th>Age</th>
                <th>Gender</th>
                <th>Since</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {patientList.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: "center", padding: "2rem", color: "var(--text-muted)" }}>
                    No patients found
                  </td>
                </tr>
              ) : patientList.map(p => (
                <tr key={p.id} onClick={() => window.location.href = `/dashboard/patients/${p.id}`}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{p.name}</div>
                  </td>
                  <td style={{ color: "var(--text-secondary)", fontFamily: "monospace", fontSize: "0.8125rem" }}>{p.phone}</td>
                  <td>{p.age ?? "—"}</td>
                  <td>
                    {p.gender && (
                      <span className={`badge ${p.gender === "male" ? "badge-brand" : p.gender === "female" ? "badge-teal" : "badge-neutral"}`}>
                        {p.gender}
                      </span>
                    )}
                  </td>
                  <td style={{ color: "var(--text-tertiary)", fontSize: "0.8125rem" }}>
                    {new Date(p.created_at).toLocaleDateString("en-IN")}
                  </td>
                  <td onClick={e => e.stopPropagation()} style={{ display: "flex", gap: "0.5rem" }}>
                    <Link href={`/dashboard/patients/${p.id}`} className="btn btn-secondary btn-sm">
                      View
                    </Link>
                    <a href={`/p/${p.access_token}`} target="_blank" className="btn btn-ghost btn-sm" title="Care page">
                      🔗
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
