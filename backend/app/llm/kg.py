"""Build the portfolio knowledge graph from extracted claim facts.

This is deterministic on purpose: entities and relationships are derived
directly from the structured extraction, so shared controllers / processors /
incidents reliably link many claimants without hallucination. (An LLM
enrichment pass could be layered on later for fuzzier entity resolution.)
"""

from __future__ import annotations

from app.schemas import ClaimExtraction, KGEntity, KGExtraction, KGRelationship


def build_kg(ex: ClaimExtraction) -> KGExtraction:
    entities: list[KGEntity] = []
    rels: list[KGRelationship] = []

    claimant = ex.claimant_name or "Unknown claimant"
    controller = ex.data_controller
    entities.append(KGEntity(type="claimant", name=claimant))

    incident_name = None
    if controller:
        entities.append(KGEntity(type="controller", name=controller))
        incident_name = f"{controller} breach"
        if ex.incident_date:
            incident_name += f" ({ex.incident_date})"
        entities.append(KGEntity(type="incident", name=incident_name))
        rels.append(
            KGRelationship(
                source_type="claimant",
                source_name=claimant,
                target_type="incident",
                target_name=incident_name,
                rel_type="AFFECTED_BY",
            )
        )
        rels.append(
            KGRelationship(
                source_type="incident",
                source_name=incident_name,
                target_type="controller",
                target_name=controller,
                rel_type="CONTROLLED_BY",
            )
        )
        for proc in ex.data_processors:
            entities.append(KGEntity(type="processor", name=proc))
            rels.append(
                KGRelationship(
                    source_type="controller",
                    source_name=controller,
                    target_type="processor",
                    target_name=proc,
                    rel_type="USES",
                )
            )

    if ex.legal_basis:
        entities.append(KGEntity(type="legal_basis", name=ex.legal_basis))
        rels.append(
            KGRelationship(
                source_type="claimant",
                source_name=claimant,
                target_type="legal_basis",
                target_name=ex.legal_basis,
                rel_type="CLAIMS_UNDER",
            )
        )

    if ex.jurisdiction:
        entities.append(KGEntity(type="jurisdiction", name=ex.jurisdiction))
        rels.append(
            KGRelationship(
                source_type="claimant",
                source_name=claimant,
                target_type="jurisdiction",
                target_name=ex.jurisdiction,
                rel_type="LOCATED_IN",
            )
        )

    return KGExtraction(entities=entities, relationships=rels)
