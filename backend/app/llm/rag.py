"""Retrieval-augmented Q&A over the claim corpus."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.embeddings import embed_query
from app.llm import client
from app.llm.graphrag import hybrid_retrieve
from app.models import Case, Chunk, Document


async def retrieve(session: AsyncSession, question: str, k: int = 8) -> list[dict]:
    qvec = embed_query(question)
    dist = Chunk.embedding.cosine_distance(qvec).label("dist")
    stmt = (
        select(
            Chunk.case_id,
            Chunk.page,
            Chunk.text,
            Case.claimant_name,
            Document.filename,
            dist,
        )
        .join(Case, Chunk.case_id == Case.id)
        .join(Document, Chunk.document_id == Document.id)
        .order_by(dist)
        .limit(k)
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "case_id": r.case_id,
            "claimant": r.claimant_name,
            "document": r.filename,
            "page": r.page,
            "text": r.text,
            "distance": float(r.dist),
        }
        for r in rows
    ]


def _extractive_answer(question: str, docs: list[dict]) -> tuple[str, list[dict]]:
    """Fallback answer when no LLM is configured: surface the top matches."""
    if not docs:
        return ("No relevant claim documents were found for that question.", [])
    lines = [
        "No LLM configured — showing the most relevant passages from the claim "
        "corpus (set ANTHROPIC_API_KEY for a synthesised, cited answer):",
        "",
    ]
    citations: list[dict] = []
    for d in docs[:5]:
        snippet = d["text"][:280].strip()
        lines.append(f"• {d.get('claimant') or 'Claimant'}: {snippet}…")
        citations.append(
            {
                "case_id": d["case_id"],
                "claimant_name": d.get("claimant"),
                "document": d.get("document"),
                "page": d.get("page"),
                "cited_text": snippet,
            }
        )
    return "\n".join(lines), citations


async def answer(
    session: AsyncSession, question: str, k: int = 8
) -> tuple[str, list[dict], str, list[str], str]:
    """Returns (answer, citations, llm_source, matched_entities, strategy)."""
    docs, matched, graph_case_count = await hybrid_retrieve(session, question, k)
    strategy = "graph+vector" if matched else "vector"
    result = client.answer_with_citations(question, docs)
    if result is not None:
        text, citations = result
        source = "claude"
    else:
        text, citations = _extractive_answer(question, docs)
        source = "heuristic"
    _ = graph_case_count  # reserved for future telemetry
    return text, citations, source, matched, strategy
