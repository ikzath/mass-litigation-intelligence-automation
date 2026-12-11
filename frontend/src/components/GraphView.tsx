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

export default function GraphView({ data }: { data: GraphData }) {
  const elements = [
    ...data.nodes.map((n) => ({
      data: { id: n.id, label: n.label, color: COLORS[n.type] || "#64748b", type: n.type },
    })),
    ...data.edges.map((e) => ({
      data: { source: e.source, target: e.target, label: e.rel_type.replace(/_/g, " ") },
    })),
  ];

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
  ];

  return (
    <>
      <CytoscapeComponent
        elements={elements}
        className="cy"
        style={{ width: "100%" }}
        stylesheet={stylesheet}
        layout={{ name: "cose", animate: false, nodeRepulsion: 9000, idealEdgeLength: 90 }}
      />
      <div className="legend">
        {Object.entries(COLORS).map(([t, c]) => (
          <span key={t}>
            <span className="dot" style={{ background: c }} />
            {t.replace(/_/g, " ")}
          </span>
        ))}
      </div>
    </>
  );
}
