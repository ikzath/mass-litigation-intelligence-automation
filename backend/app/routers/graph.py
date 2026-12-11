from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Entity, Relationship
from app.schemas import GraphData, GraphEdge, GraphNode

router = APIRouter(prefix="/api/graph", tags=["graph"])


@router.get("", response_model=GraphData)
async def graph(case_id: str | None = None, session: AsyncSession = Depends(get_session)):
    rel_stmt = select(Relationship)
    if case_id:
        rel_stmt = rel_stmt.where(Relationship.case_id == case_id)
    rels = (await session.execute(rel_stmt)).scalars().all()

    entities = {e.id: e for e in (await session.execute(select(Entity))).scalars().all()}

    used_ids: set[str] = set()
    edges: list[GraphEdge] = []
    seen_edge: set[tuple[str, str, str]] = set()
    for r in rels:
        key = (r.source_id, r.target_id, r.rel_type)
        if key in seen_edge:
            continue
        seen_edge.add(key)
        if r.source_id in entities and r.target_id in entities:
            edges.append(
                GraphEdge(source=r.source_id, target=r.target_id, rel_type=r.rel_type)
            )
            used_ids.add(r.source_id)
            used_ids.add(r.target_id)

    nodes = [
        GraphNode(id=e.id, label=e.name, type=e.type)
        for eid, e in entities.items()
        if not case_id or eid in used_ids
    ]
    return GraphData(nodes=nodes, edges=edges)
