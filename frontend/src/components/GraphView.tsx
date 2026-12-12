import { useCallback, useMemo, useState } from "react";
import CytoscapeComponent from "react-cytoscapejs";
import type { GraphData } from "../types";

const COLORS: Record<string, string> = {
  claimant: "#2b5ce6",
  controller: "#dc2626",
  processor: "#d97706",
  incident: "#9333ea",
  legal_basis: "#0f766e",
  jurisdiction: "#0891b2",
};
const TYPES = Object.keys(COLORS);

export default function GraphView({ data }: { data: GraphData }) {
  const [enabled, setEnabled] = useState<Record<string, boolean>>(
    Object.fromEntries(TYPES.map((t) => [t, true])),
  );

  // Degree over the full graph → node importance (size), stable across filtering.
  const degree = useMemo(() => {
    const d: Record<string, number> = {};
    for (const e of data.edges) {
      d[e.source] = (d[e.source] || 0) + 1;
      d[e.target] = (d[e.target] || 0) + 1;
    }
    return d;
  }, [data]);

  const elements = useMemo(() => {
    const visibleNodes = data.nodes.filter((n) => enabled[n.type]);
    const visibleIds = new Set(visibleNodes.map((n) => n.id));
    const nodeEls = visibleNodes.map((n) => ({
      data: {
        id: n.id,
        label: n.label,
        color: COLORS[n.type] || "#64748b",
        type: n.type,
        size: Math.min(58, 18 + 4 * (degree[n.id] || 0)),
      },
    }));
    const edgeEls = data.edges
      .filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target))
      .map((e) => ({
        data: { source: e.source, target: e.target, label: e.rel_type.replace(/_/g, " ") },
      }));
    return [...nodeEls, ...edgeEls];
  }, [data, enabled, degree]);

  const stylesheet = [
    {
      selector: "node",
      style: {
        "background-color": "data(color)",
        label: "data(label)",
        color: "#334155",
        "font-size": 10,
        "text-wrap": "wrap",
        "text-max-width": "110px",
        "text-valign": "bottom",
        "text-margin-y": 4,
        "text-background-color": "#ffffff",
        "text-background-opacity": 0.82,
        "text-background-padding": 2,
        "text-background-shape": "roundrectangle",
        width: "data(size)",
        height: "data(size)",
        "border-width": 2,
        "border-color": "#ffffff",
      },
    },
    {
      selector: "edge",
      style: {
        label: "data(label)",
        "font-size": 8,
        color: "#64748b",
        "text-opacity": 0,
        "text-background-color": "#ffffff",
        "text-background-opacity": 0.85,
        "text-background-padding": 2,
        width: 1.2,
        "line-color": "#cbd5e1",
        "target-arrow-color": "#cbd5e1",
        "target-arrow-shape": "triangle",
        "curve-style": "bezier",
        "arrow-scale": 0.7,
      },
    },
    { selector: ".dim", style: { opacity: 0.12 } },
    { selector: "node.focus", style: { "font-size": 12, "z-index": 10, "border-color": "#1f2933" } },
    { selector: "edge.focus", style: { "text-opacity": 1, "line-color": "#94a3b8", width: 2 } },
  ];

  const layout = {
    name: "cose",
    animate: false,
    randomize: true,
    nodeRepulsion: 14000,
    idealEdgeLength: 130,
    edgeElasticity: 0.35,
    gravity: 0.2,
    numIter: 2500,
    componentSpacing: 140,
    nodeOverlap: 28,
    padding: 40,
    coolingFactor: 0.95,
  };

  const onCy = useCallback((cy: any) => {
    cy.on("mouseover", "node", (e: any) => {
      const hood = e.target.closedNeighborhood();
      cy.elements().addClass("dim");
      hood.removeClass("dim").addClass("focus");
    });
    cy.on("mouseout", "node", () => cy.elements().removeClass("dim focus"));
  }, []);

  // Remount (and re-run layout) when the visible type set changes.
  const key = TYPES.filter((t) => enabled[t]).join(",");

  return (
    <>
      <div className="legend" style={{ marginTop: 0, marginBottom: 12 }}>
        <span className="muted">Filter — click to toggle · hover a node to focus:</span>
        {TYPES.map((t) => (
          <button
            key={t}
            onClick={() => setEnabled((s) => ({ ...s, [t]: !s[t] }))}
            className="secondary"
            style={{
              padding: "3px 10px",
              background: enabled[t] ? COLORS[t] : "#e5e9f0",
              color: enabled[t] ? "#fff" : "#94a3b8",
              opacity: enabled[t] ? 1 : 0.7,
            }}
          >
            {t.replace(/_/g, " ")}
          </button>
        ))}
      </div>
      <CytoscapeComponent
        key={key}
        elements={elements}
        className="cy"
        style={{ width: "100%" }}
        stylesheet={stylesheet}
        layout={layout}
        cy={onCy}
        minZoom={0.3}
        maxZoom={2.5}
      />
      <div className="legend">
        <span className="muted">Node size = number of connections (shared hubs are larger).</span>
      </div>
    </>
  );
}
