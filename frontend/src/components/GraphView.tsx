import { useCallback } from "react";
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
        color: "#334155",
        "font-size": 10,
        "text-wrap": "wrap",
        "text-max-width": "110px",
        "text-valign": "bottom",
        "text-margin-y": 4,
        // white pill behind the label so it stays legible near other nodes
        "text-background-color": "#ffffff",
        "text-background-opacity": 0.82,
        "text-background-padding": 2,
        "text-background-shape": "roundrectangle",
        width: 22,
        height: 22,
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
        "text-opacity": 0, // hidden until the node is hovered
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
    {
      selector: "node.focus",
      style: { width: 30, height: 30, "font-size": 12, "z-index": 10 },
    },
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

  // Hover a node → highlight its neighbourhood (and reveal those edge labels),
  // dim the rest. Keeps a dense graph readable.
  const onCy = useCallback((cy: any) => {
    cy.on("mouseover", "node", (e: any) => {
      const hood = e.target.closedNeighborhood();
      cy.elements().addClass("dim");
      hood.removeClass("dim").addClass("focus");
    });
    cy.on("mouseout", "node", () => {
      cy.elements().removeClass("dim focus");
    });
  }, []);

  return (
    <>
      <CytoscapeComponent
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
        <span className="muted">Hover a node to focus its connections.</span>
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
