import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { CaseDetail, GraphData } from "../types";
import { Chips, Flags, RecBadge, ScoreBadge, fmtEur, useApi } from "../ui";
import GraphView from "../components/GraphView";

export default function CaseDetailPage() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const { data: c, loading } = useApi<CaseDetail>(() => api.case(id), [id]);
  const { data: graph } = useApi<GraphData>(() => api.graph(id), [id]);
  const [deleting, setDeleting] = useState(false);

  async function erase() {
    if (!confirm("Erase this claimant's case and all associated data (GDPR Art. 17)?")) return;
    setDeleting(true);
    try {
      await api.deleteCase(id);
      nav("/");
    } finally {
      setDeleting(false);
    }
  }

  if (loading) return <div className="loading">Loading…</div>;
  if (!c) return <div className="loading">Case not found.</div>;

  return (
    <>
      <div className="row">
        <button className="secondary" onClick={() => nav(-1)}>
          ← Back
        </button>
        <div className="spacer" />
        <button className="danger" onClick={erase} disabled={deleting}>
          {deleting ? "Erasing…" : "Erase (Art. 17)"}
        </button>
      </div>

      <h1 className="page-title" style={{ marginTop: 16 }}>
        {c.claimant_name || "Unknown claimant"}
      </h1>
      <p className="page-sub">
        {c.summary || "—"}
      </p>

      <div className="cards">
        <div className="card">
          <div className="k">Merit score</div>
          <div className="v">
            <ScoreBadge score={c.merit_score} />
          </div>
        </div>
        <div className="card">
          <div className="k">Recommendation</div>
          <div className="v">
            <RecBadge rec={c.recommendation} />
          </div>
        </div>
        <div className="card">
          <div className="k">Claimed damages</div>
          <div className="v">{fmtEur(c.claimed_damages_eur)}</div>
        </div>
      </div>

      <div className="panel">
        <h3>Extracted facts</h3>
        <div className="kv">
          <div className="k">Email</div>
          <div>{c.claimant_email || "—"}</div>
          <div className="k">Data controller</div>
          <div>{c.data_controller || "—"}</div>
          <div className="k">Data processors</div>
          <div>
            <Chips items={c.data_processors} />
          </div>
          <div className="k">Breach type</div>
          <div>{(c.breach_type || "—").replace(/_/g, " ")}</div>
          <div className="k">Data categories</div>
          <div>
            <Chips items={c.data_categories} />
          </div>
          <div className="k">Incident date</div>
          <div>{c.incident_date || "—"}</div>
          <div className="k">Notified date</div>
          <div>{c.notified_date || "—"}</div>
          <div className="k">Jurisdiction</div>
          <div>{c.jurisdiction || "—"}</div>
          <div className="k">Legal basis</div>
          <div>{c.legal_basis || "—"}</div>
          <div className="k">Representation</div>
          <div>{c.representation || "—"}</div>
          <div className="k">Flags</div>
          <div>
            <Flags flags={c.flags} />
          </div>
          <div className="k">Pipeline source</div>
          <div className="muted">
            {c.llm_source} · {c.document_count} document(s)
          </div>
        </div>
      </div>

      {graph && graph.nodes.length > 0 && (
        <div className="panel">
          <h3>Case relationships</h3>
          <GraphView data={graph} />
        </div>
      )}
    </>
  );
}
