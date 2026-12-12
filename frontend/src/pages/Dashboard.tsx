import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import type { CaseSummary, DashboardStats, Meta } from "../types";
import { Flags, RecBadge, ReviewBadge, ScoreBadge, fmtEur, useApi } from "../ui";

const PIE = ["#2b5ce6", "#0f766e", "#d97706", "#9333ea", "#dc2626", "#0891b2", "#65a30d", "#db2777"];

export default function Dashboard() {
  const nav = useNavigate();
  const meta = useApi<Meta>(() => api.meta());
  const stats = useApi<DashboardStats>(() => api.dashboard());
  const cases = useApi<CaseSummary[]>(() => api.cases());
  const [seeding, setSeeding] = useState(false);

  async function seed() {
    setSeeding(true);
    try {
      await api.seed();
      stats.reload();
      cases.reload();
    } finally {
      setSeeding(false);
    }
  }

  const d = stats.data;
  const empty = d && d.total_cases === 0;

  return (
    <>
      <h1 className="page-title">Portfolio dashboard</h1>
      <p className="page-sub">
        Mass GDPR Art. 82 data-breach claims — extracted, triaged and scored.
      </p>

      {meta.data && (
        <div className={`banner ${meta.data.llm_enabled ? "info" : "warn"}`}>
          {meta.data.llm_enabled ? (
            <>
              ✅ Claude connected — extraction/RAG via <b>{meta.data.models.extract}</b>, triage via{" "}
              <b>{meta.data.models.triage}</b>. Embeddings: <b>{meta.data.embed_backend}</b> (local).
            </>
          ) : (
            <>
              ⚠️ No ANTHROPIC_API_KEY — running the deterministic heuristic pipeline. Embeddings:{" "}
              <b>{meta.data.embed_backend}</b> (local). Set the key for Claude extraction &
              cited RAG answers.
            </>
          )}{" "}
          Retrieval: <b>GraphRAG</b> (knowledge-graph walk fused with vector search) — see the
          Ask page.
        </div>
      )}

      {empty && (
        <div className="panel">
          <h3>No claims yet</h3>
          <p className="muted">Load the bundled synthetic claim set to explore the tool.</p>
          <button onClick={seed} disabled={seeding}>
            {seeding ? "Seeding…" : "Load 15 sample claims"}
          </button>
        </div>
      )}

      {d && !empty && (
        <>
          <div className="cards">
            <div className="card">
              <div className="k">Total cases</div>
              <div className="v">{d.total_cases}</div>
            </div>
            <div className="card">
              <div className="k">Claimed exposure</div>
              <div className="v">{fmtEur(d.total_exposure_eur)}</div>
            </div>
            <div className="card">
              <div className="k">Avg merit score</div>
              <div className="v">{d.avg_merit_score}</div>
            </div>
            <div className="card">
              <div className="k">Recommended pursue</div>
              <div className="v">
                {d.by_recommendation.find((r) => r.name === "pursue")?.count ?? 0}
              </div>
            </div>
            <div className="card">
              <div className="k">Awaiting review</div>
              <div className="v">{d.pending_review}</div>
            </div>
          </div>

          <div className="grid2">
            <div className="panel">
              <h3>Claims by data controller</h3>
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={d.by_controller} layout="vertical" margin={{ left: 30 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} />
                  <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#2b5ce6" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="panel">
              <h3>Breach types</h3>
              <ResponsiveContainer width="100%" height={240}>
                <PieChart>
                  <Pie
                    data={d.by_breach_type}
                    dataKey="count"
                    nameKey="name"
                    outerRadius={90}
                    label={(e) => e.name.replace(/_/g, " ")}
                  >
                    {d.by_breach_type.map((_, i) => (
                      <Cell key={i} fill={PIE[i % PIE.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>

            <div className="panel">
              <h3>Merit score distribution</h3>
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={d.score_histogram}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0f766e" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="panel">
              <h3>Incidents over time</h3>
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={d.timeline}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Line type="monotone" dataKey="count" stroke="#d97706" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}

      <div className="panel">
        <div className="row">
          <h3 style={{ margin: 0 }}>Cases</h3>
          <div className="spacer" />
          {cases.data && cases.data.length > 0 && (
            <button className="secondary" onClick={seed} disabled={seeding}>
              Re-seed
            </button>
          )}
        </div>
        {cases.loading && <div className="loading">Loading…</div>}
        {cases.data && cases.data.length > 0 && (
          <table style={{ marginTop: 12 }}>
            <thead>
              <tr>
                <th>Claimant</th>
                <th>Controller</th>
                <th>Breach</th>
                <th>Incident</th>
                <th>Claimed</th>
                <th>Score</th>
                <th>Recommendation</th>
                <th>Review</th>
                <th>Flags</th>
              </tr>
            </thead>
            <tbody>
              {cases.data.map((c) => (
                <tr key={c.id} onClick={() => nav(`/cases/${c.id}`)}>
                  <td>{c.claimant_name || "—"}</td>
                  <td>{c.data_controller || "—"}</td>
                  <td>{(c.breach_type || "—").replace(/_/g, " ")}</td>
                  <td>{c.incident_date || "—"}</td>
                  <td>{fmtEur(c.claimed_damages_eur)}</td>
                  <td>
                    <ScoreBadge score={c.merit_score} />
                  </td>
                  <td>
                    <RecBadge rec={c.recommendation} />
                  </td>
                  <td>
                    <ReviewBadge status={c.review_status} />
                  </td>
                  <td>
                    <Flags flags={c.flags} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
