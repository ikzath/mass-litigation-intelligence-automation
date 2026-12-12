# Mass Litigation Legal Intelligence

AI tooling for **mass litigation** (German *Massenverfahren*) — built around **GDPR
Article 82 data-breach compensation claims**. A firm running mass claims receives
thousands of near-identical claimant intake documents. This prototype ingests those
documents, uses **Claude** to extract structured facts, triages and scores each claim,
builds a **knowledge graph** of the parties involved, surfaces **portfolio analytics**,
and answers questions across the whole corpus with **retrieval-augmented, cited answers**.

> Built as a focused prototype for the **Fieldfisher X — AI Software Engineer** role.
> It exercises the stack in the job description: RAG + vector DBs, document analysis,
> knowledge graphs, workflow automation, Python / TypeScript / React, containerisation
> + CI/CD, and GDPR-by-design.

---

## What it does

| Capability | How |
|---|---|
| **Document ingestion** | Upload claim PDFs/text → cleaned → parsed |
| **Structured extraction** | Claude `messages.parse()` + Pydantic schema → claimant, controller, processors, breach type, data categories, dates, damages, legal basis |
| **Triage & scoring** | Merit score 0–100 + recommendation + risk flags (lapsed limitation period, missing contact, sensitive data, possible duplicate) |
| **Knowledge graph** | Entities (claimant / controller / processor / incident / legal basis / jurisdiction) and relationships, deduplicated across cases so shared controllers link many claimants |
| **Portfolio dashboard** | Exposure, score distribution, claims by controller / breach type, incident timeline, flag counts |
| **GraphRAG Q&A** | **Entity-aware hybrid retrieval**: link entities in the question → walk the knowledge graph 2 hops to gather related cases → fuse with pgvector similarity (graph-anchored chunks boosted) → Claude answer with verifiable **citations** (`cited_text` + source). Falls back to vector-only when no entity is matched |
| **Human-in-the-loop review** | The AI *recommends*; a lawyer *decides*. Reviewers accept / reject / escalate each case with a note; decisions are audited and flagged when they **override** the AI recommendation |
| **GDPR surface** | Local embeddings (PII never leaves the box), append-only audit log, Art. 17 right-to-erasure cascade, optional PII pseudonymisation before any LLM call |

**Runs with or without an API key.** With `ANTHROPIC_API_KEY`, extraction/triage/RAG use
Claude. Without it, a deterministic heuristic pipeline + local hash embeddings keep the
whole app demoable offline — every screen still works.

---

## Architecture

```
React + TS (Vite)                 FastAPI (async)                     Postgres + pgvector
 ├─ Dashboard (Recharts)   ──▶ /api/dashboard                          ├─ cases
 ├─ Ingest                 ──▶ /api/upload ─┐                          ├─ documents
 ├─ Knowledge graph (Cyto) ──▶ /api/graph   │  pipeline:               ├─ chunks (Vector(384))
 ├─ Ask (RAG)              ──▶ /api/ask      ├─ extract (Claude/heur.)  ├─ entities
 └─ Case detail            ──▶ /api/cases    ├─ triage  (Claude/rules)  ├─ relationships
                                             ├─ embed   (fastembed)     └─ audit_log
                                             └─ knowledge-graph upsert
                           Claude Sonnet 4.6 (extract/RAG) · Haiku 4.5 (triage)
                           Local multilingual embeddings (fastembed, ONNX)
```

**LLM production patterns:** model tiering (Sonnet for extraction/RAG, Haiku for cheap
triage), structured outputs for reliable extraction, prompt-cached system prompts,
Claude citations for grounded answers, graceful degradation when no key is present.

### Tech
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2 (async) + asyncpg, pgvector, Anthropic SDK, fastembed, pypdf, fpdf2.
- **Frontend:** React 18 + TypeScript, Vite, Recharts, Cytoscape.
- **Data:** Postgres + `pgvector` — one store for case records, embeddings, and the graph.

---

## Run it locally

Prereqs: Docker, Node 20, and (for host dev) Python 3.12 + [uv](https://docs.astral.sh/uv/).

```bash
# 1. Database (Postgres + pgvector) on host port 55432
docker compose up -d db

# 2. Backend
cd backend
uv venv --python 3.12 .venv && uv pip install --python .venv -e ".[dev]"
# optional: export ANTHROPIC_API_KEY=sk-ant-...   (otherwise heuristic mode)
.venv/bin/uvicorn app.main:app --port 8000

# 3. Frontend
cd ../frontend
npm install && npm run dev        # http://localhost:5173
```

Open the app, click **“Load 15 sample claims”** on the dashboard (or `POST /api/seed`),
then explore the dashboard, knowledge graph, a case, and the Ask page.

### Everything in Docker

```bash
export ANTHROPIC_API_KEY=sk-ant-...   # optional
docker compose up --build             # backend on :8000, db on :55432
```

### Tests & lint

```bash
cd backend
EMBED_FALLBACK=true .venv/bin/pytest -q     # fast; skips the model download
.venv/bin/ruff check app
cd ../frontend && npm run build             # typecheck + build
```

---

## Key API endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/upload` | Ingest claim PDFs/text |
| `POST` | `/api/seed` | Load the 15 synthetic sample claims |
| `GET`  | `/api/cases` · `/api/cases/{id}` | List / detail |
| `POST` | `/api/cases/{id}/review` | Record a reviewer's decision (accept/reject/escalate + note; audited, override-flagged) |
| `DELETE` | `/api/cases/{id}` | GDPR Art. 17 erasure (cascades + audited) |
| `GET`  | `/api/dashboard` | Portfolio aggregates |
| `GET`  | `/api/graph[?case_id=]` | Knowledge graph (whole portfolio or one case) |
| `POST` | `/api/ask` | RAG Q&A with citations |
| `GET`  | `/api/meta` | LLM / embedding status |

---

## Deployment

Designed for a quick split deploy (the JD's Azure Container Apps story maps 1:1 — the
backend is already containerised with a `Dockerfile`):

- **Frontend → Vercel.** Set `VITE_API_URL` to the backend URL. `vercel.json` included.
- **Backend → Render / Fly** (EU region). Build the `backend/Dockerfile`. Env:
  `ANTHROPIC_API_KEY`, `DATABASE_URL`, `FRONTEND_ORIGIN`. See `render.yaml`.
- **Database → Neon** (serverless Postgres + pgvector, EU region). Use the pooled
  connection string as `DATABASE_URL` (keep the `+asyncpg` driver prefix).

### GDPR notes
Local embeddings keep PII in-process; deploy DB + backend in the EU; the audit log
records every ingest / LLM call / erasure; `PSEUDONYMIZE_BEFORE_LLM=true` masks emails
and phone numbers before any Claude call.

---

## Configuration (`backend/.env`)

See `backend/.env.example`. Notable: `ANTHROPIC_API_KEY` (optional),
`DATABASE_URL`, model IDs, `EMBED_MODEL` / `EMBED_DIM`, `EMBED_FALLBACK`,
`PSEUDONYMIZE_BEFORE_LLM`, `FRONTEND_ORIGIN`.

---

*Sample data is synthetic. Not legal advice; a prototype for demonstration.*
