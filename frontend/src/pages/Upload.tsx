import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { CaseSummary } from "../types";
import { Flags, RecBadge, ScoreBadge, fmtEur } from "../ui";

export default function Upload() {
  const nav = useNavigate();
  const fileRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<CaseSummary[]>([]);

  async function submit() {
    const files = fileRef.current?.files;
    if (!files || files.length === 0) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.upload(files);
      setResults(res);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className="page-title">Ingest claims</h1>
      <p className="page-sub">
        Upload claimant intake documents (PDF or text). Each is parsed, the facts extracted and
        the claim triaged, embedded for retrieval, and linked into the knowledge graph.
      </p>

      <div className="panel">
        <input ref={fileRef} type="file" multiple accept=".pdf,.txt" />
        <div className="row" style={{ marginTop: 14 }}>
          <button onClick={submit} disabled={busy}>
            {busy ? "Processing…" : "Upload & process"}
          </button>
          <span className="muted">PDF or .txt · multiple files supported</span>
        </div>
        {error && <div className="banner warn" style={{ marginTop: 14 }}>{error}</div>}
      </div>

      {results.length > 0 && (
        <div className="panel">
          <h3>Processed {results.length} document(s)</h3>
          <table>
            <thead>
              <tr>
                <th>Claimant</th>
                <th>Controller</th>
                <th>Claimed</th>
                <th>Score</th>
                <th>Recommendation</th>
                <th>Flags</th>
              </tr>
            </thead>
            <tbody>
              {results.map((c) => (
                <tr key={c.id} onClick={() => nav(`/cases/${c.id}`)}>
                  <td>{c.claimant_name || "—"}</td>
                  <td>{c.data_controller || "—"}</td>
                  <td>{fmtEur(c.claimed_damages_eur)}</td>
                  <td>
                    <ScoreBadge score={c.merit_score} />
                  </td>
                  <td>
                    <RecBadge rec={c.recommendation} />
                  </td>
                  <td>
                    <Flags flags={c.flags} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
