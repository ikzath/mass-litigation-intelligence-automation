const STEPS: { title: string; text: string; human?: boolean }[] = [
  { title: "Ingest", text: "Claim PDFs or text uploaded, cleaned and parsed" },
  {
    title: "Extract",
    text: "Claude structured output into a Pydantic schema: claimant, controller, processors, breach type, data, dates, damages",
  },
  {
    title: "Triage",
    text: "Merit score 0–100, recommendation, risk flags such as lapsed limitation or likely duplicate",
  },
  {
    title: "Embed and link",
    text: "Local embeddings into pgvector; entities merged into the shared knowledge graph",
  },
  { title: "Ask", text: "GraphRAG answers across the corpus, each citing its source text" },
  {
    title: "Lawyer review",
    text: "Accept, reject or escalate with a note; overrides of the AI are flagged",
    human: true,
  },
];

const LAYERS = [
  {
    title: "Frontend",
    stack: "React 18, TypeScript, Vite",
    items: [
      "Portfolio dashboard (Recharts)",
      "Ingest screen",
      "Knowledge graph (Cytoscape)",
      "Ask page with citations",
      "Case detail and review",
    ],
  },
  {
    title: "API and pipeline",
    stack: "Python 3.12, FastAPI (async), SQLAlchemy 2",
    items: [
      "Extraction with Claude or heuristics",
      "Triage with Claude or rules",
      "fastembed (ONNX, multilingual)",
      "Knowledge-graph upsert",
      "Audit and erasure services",
    ],
  },
  {
    title: "Data",
    stack: "Postgres + pgvector",
    items: ["cases, documents", "chunks (vector, 384 dims)", "entities, relationships", "audit_log"],
  },
];

const ENDPOINTS: [string, string, string][] = [
  ["POST", "/api/upload", "Ingest claim PDFs or text"],
  ["POST", "/api/seed", "Load 15 synthetic sample claims"],
  ["GET", "/api/cases, /api/cases/{id}", "List and detail"],
  ["POST", "/api/cases/{id}/review", "Record a lawyer's decision"],
  ["DELETE", "/api/cases/{id}", "Right to erasure"],
  ["GET", "/api/dashboard", "Portfolio aggregates"],
  ["GET", "/api/graph", "Knowledge graph, whole portfolio or one case"],
  ["POST", "/api/ask", "Question answering with citations"],
];

export default function About() {
  return (
    <div className="about">
      <h1 className="page-title">About this prototype</h1>
      <p className="page-sub">
        A prototype for firms running GDPR Article 82 data-breach claims at scale. It turns
        thousands of near-identical claimant intake documents into structured, scored cases, a
        knowledge graph of who was breached by whom, and cited answers across the whole portfolio.
      </p>

      <div className="panel">
        <h3>How a claim moves through the system</h3>
        <p className="muted about-lead">
          The AI recommends; a lawyer decides. Every step is written to an append-only audit log.
        </p>
        <ol className="steps">
          {STEPS.map((s) => (
            <li key={s.title} className={s.human ? "human" : undefined}>
              <b>{s.title}</b>
              <span>{s.text}</span>
            </li>
          ))}
        </ol>
      </div>

      <div className="panel">
        <h3>Architecture</h3>
        <p className="muted about-lead">
          Three layers, one database. Postgres holds case records, vectors and the graph, so there
          is nothing extra to run or secure.
        </p>
        <div className="layers">
          {LAYERS.map((l) => (
            <div key={l.title} className="layer">
              <b>{l.title}</b>
              <div className="muted layer-stack">{l.stack}</div>
              <ul>
                {l.items.map((i) => (
                  <li key={i}>{i}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <div className="kv about-models">
          <div className="k">Claude Sonnet 4.6</div>
          <div>Extraction and RAG answers, with native citations</div>
          <div className="k">Claude Haiku 4.5</div>
          <div>Cheap, fast triage across high claim volumes</div>
          <div className="k">No API key?</div>
          <div>
            A deterministic heuristic pipeline and local hash embeddings keep every screen working
            offline
          </div>
        </div>
        <div className="citation about-graph">
          <b>Graph-aware retrieval.</b> Entities named in a question are matched to the graph,
          which is walked two hops to gather related cases. Those chunks are boosted and fused with
          vector similarity before Claude answers. If no entity matches, it falls back to plain
          vector search.
        </div>
      </div>

      <div className="grid2">
        <div className="panel">
          <h3>GDPR by design</h3>
          <ul className="about-list">
            <li>Embeddings run locally, so personal data never leaves the server for retrieval</li>
            <li>Optional pseudonymisation of emails and phone numbers before any Claude call</li>
            <li>Article 17 erasure cascades through documents, chunks and graph, and is audited</li>
            <li>EU-region deployment for database and backend</li>
          </ul>
        </div>
        <div className="panel">
          <h3>Accountable decisions</h3>
          <ul className="about-list">
            <li>Scores and recommendations are advice, never outcomes</li>
            <li>
              Each review records the decision, the reviewer's note and whether it overrode the AI
            </li>
            <li>Answers carry the cited passage and source document so they can be checked</li>
            <li>Shared controllers link many claimants, exposing portfolio-level patterns</li>
          </ul>
        </div>
      </div>

      <div className="grid2">
        <div className="panel">
          <h3>Deployment</h3>
          <ul className="about-list">
            <li>Frontend on Vercel</li>
            <li>Containerised backend on Render, EU region</li>
            <li>Neon serverless Postgres with pgvector</li>
            <li>CI through GitHub Actions; Docker Compose for local runs</li>
          </ul>
        </div>
        <div className="panel">
          <h3>Path to production</h3>
          <p className="muted">
            The backend already ships with a Dockerfile, so it maps directly to Azure Container
            Apps.
          </p>
        </div>
      </div>

      <div className="panel">
        <h3>Key endpoints</h3>
        <table className="about-table">
          <thead>
            <tr>
              <th>Method</th>
              <th>Path</th>
              <th>Purpose</th>
            </tr>
          </thead>
          <tbody>
            {ENDPOINTS.map(([m, p, d]) => (
              <tr key={p}>
                <td>
                  <b>{m}</b>
                </td>
                <td>
                  <code>{p}</code>
                </td>
                <td>{d}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="muted about-foot">
        All sample data is synthetic. A demonstration prototype, not legal advice.
      </p>
    </div>
  );
}
