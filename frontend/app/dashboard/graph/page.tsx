"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { patients as patientsApi, type GraphData } from "@/lib/api";

// Force-graph uses canvas — must be client-side only
const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), { ssr: false });

export default function GraphPage() {
  const [patientsList, setPatientsList] = useState<Array<{ id: string; name: string }>>([]);
  const [selectedPatient, setSelectedPatient] = useState<string>("");
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    patientsApi.list().then(p => {
      setPatientsList(p);
      if (p.length > 0) setSelectedPatient(p[0].id);
    });
  }, []);

  useEffect(() => {
    if (!selectedPatient) return;
    setLoading(true);
    patientsApi.graph(selectedPatient).then(setGraphData).finally(() => setLoading(false));
  }, [selectedPatient]);

  const NODE_COLORS: Record<string, string> = {
    patient:    "#6366f1",
    medication: "#14b8a6",
    diagnosis:  "#f59e0b",
    test:       "#10b981",
    visit:      "#8b5cf6",
    instruction:"#3b82f6",
    default:    "#94a3b8",
  };

  return (
    <div>
      <div className="page-header">
        <div className="flex-between">
          <div>
            <h1>Knowledge Graph</h1>
            <p>Visualize Cognee's persistent memory for each patient</p>
          </div>
          <select
            id="graph-patient-select"
            className="input"
            style={{ width: 240 }}
            value={selectedPatient}
            onChange={e => setSelectedPatient(e.target.value)}
          >
            {patientsList.map(p => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>
      </div>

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
        {loading ? (
          <div className="loading-screen"><div className="spinner" /><span>Loading graph…</span></div>
        ) : !graphData || graphData.nodes.length === 0 ? (
          <div className="loading-screen">
            <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>🕸️</div>
            <h3 style={{ marginBottom: "0.5rem" }}>No graph data yet</h3>
            <p>Log a visit to populate this patient's knowledge graph via Cognee.</p>
          </div>
        ) : (
          <ForceGraph2D
            graphData={{
              nodes: graphData.nodes.map(n => ({ ...n, val: n.size })),
              links: graphData.links,
            }}
            width={typeof window !== "undefined" ? window.innerWidth - 320 : 1000}
            height={600}
            backgroundColor="#09090f"
            nodeLabel={n => (n as { label: string }).label}
            nodeColor={n => NODE_COLORS[(n as { type: string }).type] || NODE_COLORS.default}
            nodeRelSize={6}
            linkColor={() => "rgba(255,255,255,0.12)"}
            linkWidth={1}
            nodeCanvasObjectMode={() => "after"}
            nodeCanvasObject={(node, ctx, globalScale) => {
              if (globalScale < 1.5) return;
              const n = node as { label: string; x: number; y: number };
              ctx.font = `${10 / globalScale}px Inter`;
              ctx.fillStyle = "rgba(241,245,249,0.8)";
              ctx.textAlign = "center";
              ctx.fillText(n.label?.slice(0, 20) || "", n.x, n.y + 12 / globalScale);
            }}
            cooldownTicks={60}
            d3AlphaDecay={0.02}
          />
        )}
      </div>
    </div>
  );
}
