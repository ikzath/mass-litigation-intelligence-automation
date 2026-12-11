import { api } from "../api/client";
import type { GraphData } from "../types";
import { useApi } from "../ui";
import GraphView from "../components/GraphView";

export default function GraphPage() {
  const { data, loading } = useApi<GraphData>(() => api.graph());

  return (
    <>
      <h1 className="page-title">Knowledge graph</h1>
      <p className="page-sub">
        Entities and relationships across the whole portfolio — shared controllers, processors
        and breach incidents link otherwise separate claimants.
      </p>
      {loading && <div className="loading">Building graph…</div>}
      {data && (
        <div className="panel">
          <div className="muted" style={{ marginBottom: 10 }}>
            {data.nodes.length} entities · {data.edges.length} relationships
          </div>
          <GraphView data={data} />
        </div>
      )}
    </>
  );
}
