import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { CaseDetail, GraphData } from "../types";
import { Chips, Flags, RecBadge, ReviewBadge, ScoreBadge, fmtEur, useApi } from "../ui";
import GraphView from "../components/GraphView";

const DECISIONS: { status: string; label: string; cls: string }[] = [
  { status: "accepted", label: "Accept", cls: "" },
  { status: "rejected", label: "Reject", cls: "danger" },
  { status: "escalated", label: "Escalate", cls: "secondary" },
  { status: "pending", label: "Reset to pending", cls: "secondary" },
];

function isOverride(status: string, rec: string | null): boolean {
  if (!rec) return false;
  return (status === "accepted" && rec === "reject") || (status === "rejected" && rec === "pursue");
}

function ReviewPanel({ c, onReviewed }: { c: CaseDetail; onReviewed: () => void }) {
  const [note, setNote] = useState("");
  const [reviewer, setReviewer] = useState("Legal reviewer");
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    setNote(c.reviewer_note || "");
    setReviewer(c.reviewed_by || "Legal reviewer");
  }, [c.id, c.reviewer_note, c.reviewed_by]);

  async function decide(status: string) {
    setBusy(status);
    try {
      await api.review(c.id, status, note, reviewer);
      onReviewed();
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="panel">
      <div className="row">
        <h3 style={{ margin: 0 }}>Reviewer decision</h3>
        <div className="spacer" />
        <span className="muted">AI recommends</span>
        <RecBadge rec={c.recommendation} />
        <span className="muted">· current</span>
        <ReviewBadge status={c.review_status} />
      </div>

      {c.reviewed_by && c.review_status !== "pending" && (
        <p className="muted" style={{ marginTop: 8 }}>
          Decided by {c.reviewed_by}
          {c.reviewed_at ? ` on ${new Date(c.reviewed_at).toLocaleString()}` : ""}.
          {isOverride(c.review_status, c.recommendation) && (
            <span className="override-note">
              {" "}
              ⚠︎ This decision overrides the AI recommendation.
            </span>
          )}
        </p>
      )}

      <div style={{ marginTop: 12 }}>
        <label className="muted">Reviewer</label>
        <input
          type="text"
          value={reviewer}
          onChange={(e) => setReviewer(e.target.value)}
          style={{ maxWidth: 260, marginTop: 4 }}
        />
      </div>
      <div style={{ marginTop: 12 }}>
        <label className="muted">Note / rationale</label>
        <textarea
          placeholder="Why accept, reject or escalate this claim?"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          style={{ marginTop: 4 }}
        />
      </div>
      <div className="row" style={{ marginTop: 12 }}>
        {DECISIONS.map((d) => (
          <button
            key={d.status}
            className={d.cls}
            onClick={() => decide(d.status)}
            disabled={busy !== null || c.review_status === d.status}
          >
            {busy === d.status ? "Saving…" : d.label}
          </button>
        ))}
      </div>
    </div>
  );
}

export default function CaseDetailPage() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const { data: c, loading, reload } = useApi<CaseDetail>(() => api.case(id), [id]);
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
      <p className="page-sub">{c.summary || "—"}</p>

      <div className="cards">
        <div className="card">
          <div className="k">Merit score</div>
          <div className="v">
            <ScoreBadge score={c.merit_score} />
          </div>
        </div>
        <div className="card">
          <div className="k">AI recommendation</div>
          <div className="v">
            <RecBadge rec={c.recommendation} />
          </div>
        </div>
        <div className="card">
          <div className="k">Review status</div>
          <div className="v">
            <ReviewBadge status={c.review_status} />
          </div>
        </div>
        <div className="card">
          <div className="k">Claimed damages</div>
          <div className="v">{fmtEur(c.claimed_damages_eur)}</div>
        </div>
      </div>

      <ReviewPanel c={c} onReviewed={reload} />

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
