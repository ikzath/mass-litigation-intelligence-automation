"""GraphRAG: entity-aware hybrid retrieval.

Plain vector RAG retrieves chunks by embedding similarity alone. GraphRAG also
uses the knowledge graph: it links entities mentioned in the question, walks the
graph a couple of hops to gather every *related* case (e.g. a controller → its
breach incident → all affected claimants), and fuses those graph-anchored chunks
with the vector hits — boosting passages that are structurally relevant even when
they aren't the closest lexical/semantic match.
"""

from __future__ import annotations

import re
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.embeddings import embed_query
from app.models import Case, Chunk, Document, Entity, Relationship

# Legal-form suffixes and generic words that shouldn't anchor an entity match.
_STOP = {
    "ag", "gmbh", "mbh", "co", "kg", "ev", "inc", "ltd", "llc", "plc",
    "the", "and", "for", "breach", "claim", "claimant", "data", "clinic",
    "studios", "portal", "gmbhco",
}

GRAPH_BOOST = 0.12  # subtracted from cosine distance for graph-anchored chunks


def significant_tokens(name: str) -> list[str]:
    toks = re.findall(r"\w+", (name or "").lower())
    return [t for t in toks if len(t) >= 4 and t not in _STOP]


def match_entities(entities: list[Entity], question: str) -> list[Entity]:
    """Link a question to graph entities by significant-token overlap."""
    q = question.lower()
    matched: list[Entity] = []
    for e in entities:
        if any(tok in q for tok in significant_tokens(e.name)):
            matched.append(e)
    return matched


def expand(
    relationships: list[Relationship], seed_ids: set[str], hops: int = 2
) -> tuple[set[str], set[str]]:
    """BFS over the entity graph from seeds. Returns (visited_entity_ids, case_ids)."""
    adj: dict[str, list[tuple[str, str | None]]] = defaultdict(list)
    for r in relationships:
        adj[r.source_id].append((r.target_id, r.case_id))
        adj[r.target_id].append((r.source_id, r.case_id))

    visited = set(seed_ids)
    frontier = set(seed_ids)
    case_ids: set[str] = set()
    for _ in range(hops):
        nxt: set[str] = set()
        for eid in frontier:
            for neighbor, cid in adj.get(eid, []):
                if cid:
                    case_ids.add(cid)
                if neighbor not in visited:
                    visited.add(neighbor)
                    nxt.add(neighbor)
        frontier = nxt
        if not frontier:
            break
    return visited, case_ids


async def _vector_rows(session: AsyncSession, qvec, limit: int, case_ids: set[str] | None = None):
    dist = Chunk.embedding.cosine_distance(qvec).label("dist")
    stmt = (
        select(Chunk.case_id, Chunk.ord, Chunk.page, Chunk.text, Case.claimant_name,
               Document.filename, dist)
        .join(Case, Chunk.case_id == Case.id)
        .join(Document, Chunk.document_id == Document.id)
    )
    if case_ids:
        stmt = stmt.where(Chunk.case_id.in_(case_ids))
    stmt = stmt.order_by(dist).limit(limit)
    return (await session.execute(stmt)).all()


async def hybrid_retrieve(
    session: AsyncSession, question: str, k: int = 8
) -> tuple[list[dict], list[str], int]:
    """Fuse graph-anchored and vector-similar chunks.

    Returns (docs, matched_entity_names, graph_case_count).
    """
    entities = (await session.execute(select(Entity))).scalars().all()
    matched = match_entities(entities, question)

    graph_case_ids: set[str] = set()
    if matched:
        rels = (await session.execute(select(Relationship))).scalars().all()
        _, graph_case_ids = expand(rels, {e.id for e in matched}, hops=2)

    qvec = embed_query(question)
    rows = list(await _vector_rows(session, qvec, limit=25))
    if graph_case_ids:
        rows += list(await _vector_rows(session, qvec, limit=15, case_ids=graph_case_ids))

    merged: dict[tuple[str, int], dict] = {}
    for r in rows:
        key = (r.case_id, r.ord)
        if key in merged:
            continue
        in_graph = r.case_id in graph_case_ids
        merged[key] = {
            "case_id": r.case_id,
            "claimant": r.claimant_name,
            "document": r.filename,
            "page": r.page,
            "text": r.text,
            "distance": float(r.dist),
            "in_graph": in_graph,
            "score": float(r.dist) - (GRAPH_BOOST if in_graph else 0.0),
        }

    ranked = sorted(merged.values(), key=lambda d: d["score"])[:k]
    return ranked, [e.name for e in matched], len(graph_case_ids)
