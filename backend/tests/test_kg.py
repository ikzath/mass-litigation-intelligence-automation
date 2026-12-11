from app.llm.kg import build_kg
from app.schemas import ClaimExtraction


def test_build_kg_links_claimant_controller_processor():
    ex = ClaimExtraction(
        claimant_name="Anna Keller",
        data_controller="NordBank AG",
        data_processors=["CloudHost EU", "DataSys GmbH"],
        breach_type="unauthorized_access",
        incident_date="2024-03-14",
        legal_basis="Art. 82 GDPR",
        jurisdiction="Berlin, Germany",
    )
    kg = build_kg(ex)
    types = {e.type for e in kg.entities}
    assert {"claimant", "controller", "processor", "incident", "legal_basis", "jurisdiction"} <= types

    rel_types = {r.rel_type for r in kg.relationships}
    assert "AFFECTED_BY" in rel_types
    assert "CONTROLLED_BY" in rel_types
    assert "USES" in rel_types
    assert "CLAIMS_UNDER" in rel_types

    processor_names = {e.name for e in kg.entities if e.type == "processor"}
    assert processor_names == {"CloudHost EU", "DataSys GmbH"}
