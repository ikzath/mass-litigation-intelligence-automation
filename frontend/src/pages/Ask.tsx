import { useState } from "react";
import { api } from "../api/client";
import type { AskResponse } from "../types";

const SUGGESTIONS = [
  "Which claimants were affected by the NordBank breach and how much do they claim?",
  "Summarise the claims involving sensitive health data.",
  "Which cases are at risk from the limitation period?",
];

export default function Ask() {
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState<AskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function run(question: string) {
    if (!question.trim()) return;
    setBusy(true);
    setError(null);
    try {
      setRes(await api.ask(question));
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className="page-title">Ask the corpus</h1>
      <p className="page-sub">
        <b>GraphRAG</b> Q&A — entities in your question anchor a knowledge-graph walk that pulls
        in related cases, fused with vector search. Answers cite the exact passages they rely on.
      </p>

      <div className="panel">
        <textarea
          placeholder="Ask a question about the claim portfolio…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <div className="row" style={{ marginTop: 12 }}>
          <button onClick={() => run(q)} disabled={busy}>
            {busy ? "Thinking…" : "Ask"}
          </button>
          <div className="spacer" />
        </div>
        <div className="row" style={{ marginTop: 12 }}>
          {SUGGESTIONS.map((s) => (
            <span
              key={s}
              className="chip"
              style={{ cursor: "pointer" }}
              onClick={() => {
                setQ(s);
                run(s);
              }}
            >
              {s}
            </span>
          ))}
        </div>
        {error && <div className="banner warn" style={{ marginTop: 14 }}>{error}</div>}
      </div>

      {res && (
        <div className="panel">
          <div className="row">
            <h3 style={{ margin: 0 }}>Answer</h3>
            <span className="chip">{res.strategy === "graph+vector" ? "graph + vector" : "vector only"}</span>
            <span className="chip">{res.llm_source === "claude" ? "Claude + citations" : "heuristic"}</span>
          </div>
          {res.matched_entities.length > 0 && (
            <p className="muted" style={{ marginTop: 6 }}>
              Graph-anchored on:{" "}
              {res.matched_entities.map((e) => (
                <span key={e} className="chip">
                  {e}
                </span>
              ))}
            </p>
          )}
          <p className="answer">{res.answer}</p>
          {res.citations.length > 0 && (
            <>
              <h3 style={{ marginTop: 18 }}>Citations</h3>
              {res.citations.map((c, i) => (
                <div className="citation" key={i}>
                  <div className="src">
                    {c.claimant_name || "Claimant"}
                    {c.document ? ` · ${c.document}` : ""}
                    {c.page ? ` · p.${c.page}` : ""}
                  </div>
                  <div>“{c.cited_text}”</div>
                </div>
              ))}
            </>
          )}
        </div>
      )}
    </>
  );
}
