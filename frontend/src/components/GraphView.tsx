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

  const elements = useMemo(() => {
    const visibleNodes = data.nodes.filter((n) => enabled[n.type]);
    const visibleIds = new Set(visibleNodes.map((n) => n.id));
    const nodeEls = visibleNodes.map((n) => ({
      data: { id: n.id, label: n.label, color: COLORS[n.type] || "#64748b", type: n.type },
    }));
    const edgeEls = data.edges
      .filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target))
      .map((e) => ({
        data: { source: e.source, target: e.target, label: e.rel_type.replace(/_/g, " ") },
      }));
    return [...nodeEls, ...edgeEls];
  }, [data, enabled]);

  const stylesheet = [
    {
      selector: "node",
      style: {
        "background-color": "data(color)",
        label: "data(label)",
        color: "#1f2933",
        "font-size": 9,
        "text-wrap": "wrap",
        "text-max-width": "90px",
        "text-valign": "bottom",
        "text-margin-y": 3,
        width: 18,
        height: 18,
      },
    },
    {
      selector: "edge",
      style: {
        label: "data(label)",
        "font-size": 7,
        color: "#94a3b8",
        width: 1.2,
        "line-color": "#cbd5e1",
        "target-arrow-color": "#cbd5e1",
        "target-arrow-shape": "triangle",
        "curve-style": "bezier",
        "arrow-scale": 0.7,
      },
    },
    { selector: ".dim", style: { opacity: 0.12 } },
    { selector: "node.focus", style: { "font-size": 11, "z-index": 10 } },
    { selector: "edge.focus", style: { "line-color": "#94a3b8", width: 2 } },
  ];

  const layout = {
    name: "cose",
    animate: false,
    nodeRepulsion: 9000,
    idealEdgeLength: 90,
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
      />
    </>
  );
}
