"""End-to-end ingestion pipeline for a single claim document."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.embeddings import embed_texts
from app.llm.extract import extract_claim
from app.llm.kg import build_kg
from app.llm.triage import triage_case
from app.models import AuditLog, Case, Chunk, Document, Entity, Relationship
from app.util import chunk_text, normalized_key, parse_date


async def log_audit(
    session: AsyncSession, action: str, target_type: str, target_id: str | None, detail: dict
) -> None:
    session.add(
        AuditLog(action=action, target_type=target_type, target_id=target_id, detail=detail)
    )


async def _get_or_create_entity(session: AsyncSession, etype: str, name: str) -> Entity:
    key = normalized_key(name)
    existing = (
        await session.execute(
            select(Entity).where(Entity.type == etype, Entity.normalized_key == key)
        )
    ).scalar_one_or_none()
    if existing:
        return existing
    entity = Entity(type=etype, name=name, normalized_key=key)
    session.add(entity)
    await session.flush()
    return entity


async def _detect_duplicate(session: AsyncSession, claimant: str | None, controller: str | None):
    if not claimant or not controller:
        return None
    key = normalized_key(claimant)
    ckey = normalized_key(controller)
    rows = (await session.execute(select(Case))).scalars().all()
    for c in rows:
        if normalized_key(c.claimant_name or "") == key and normalized_key(
            c.data_controller or ""
        ) == ckey:
            return c
    return None


async def ingest(session: AsyncSession, filename: str, text: str) -> Case:
    extraction, extract_source = extract_claim(text)
    triage, triage_source = triage_case(extraction)

    dup = await _detect_duplicate(session, extraction.claimant_name, extraction.data_controller)
    flags = list(triage.flags)
    if dup is not None and "possible_duplicate" not in flags:
        flags.append("possible_duplicate")

    case = Case(
        claimant_name=extraction.claimant_name,
        claimant_email=extraction.claimant_email,
        data_controller=extraction.data_controller,
        data_processors=extraction.data_processors,
        breach_type=extraction.breach_type,
        data_categories=extraction.data_categories,
        incident_date=parse_date(extraction.incident_date),
        notified_date=parse_date(extraction.notified_date),
        jurisdiction=extraction.jurisdiction,
        claimed_damages_eur=extraction.claimed_damages_eur,
        legal_basis=extraction.legal_basis,
        representation=extraction.representation,
        summary=extraction.summary,
        merit_score=triage.merit_score,
        recommendation=triage.recommendation,
        flags=flags,
        llm_source=f"extract:{extract_source}|triage:{triage_source}",
    )
    session.add(case)
    await session.flush()

    document = Document(case_id=case.id, filename=filename, content_text=text)
    session.add(document)
    await session.flush()

    chunks = chunk_text(text)
    if chunks:
        vectors = embed_texts(chunks)
        for i, (chunk, vec) in enumerate(zip(chunks, vectors, strict=True)):
            session.add(
                Chunk(
                    case_id=case.id,
                    document_id=document.id,
                    ord=i,
                    page=1,
                    text=chunk,
                    embedding=vec,
                )
            )

    # Knowledge graph: upsert entities + relationships derived from the facts.
    kg = build_kg(extraction)
    name_to_entity: dict[tuple[str, str], Entity] = {}
    for ent in kg.entities:
        e = await _get_or_create_entity(session, ent.type, ent.name)
        name_to_entity[(ent.type, ent.name)] = e
    for rel in kg.relationships:
        src = name_to_entity.get((rel.source_type, rel.source_name))
        tgt = name_to_entity.get((rel.target_type, rel.target_name))
        if src and tgt:
            session.add(
                Relationship(
                    source_id=src.id, target_id=tgt.id, rel_type=rel.rel_type, case_id=case.id
                )
            )

    await log_audit(
        session,
        action="ingest_document",
        target_type="case",
        target_id=case.id,
        detail={
            "filename": filename,
            "extract_source": extract_source,
            "triage_source": triage_source,
            "merit_score": triage.merit_score,
            "chunks": len(chunks),
        },
    )
    await session.commit()
    await session.refresh(case)
    return case
