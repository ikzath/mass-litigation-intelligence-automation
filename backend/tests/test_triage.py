from datetime import date

from app.llm.triage import heuristic_triage
from app.schemas import ClaimExtraction

TODAY = date(2026, 12, 11)


def test_limitation_period_lapsed_rejects():
    ex = ClaimExtraction(
        claimant_name="Old Claim",
        claimant_email="x@example.de",
        data_controller="Acme",
        breach_type="unauthorized_access",
        incident_date="2020-11-30",
        claimed_damages_eur=1500,
    )
    t = heuristic_triage(ex, today=TODAY)
    assert "limitation_period_lapsed" in t.flags
    assert t.recommendation == "reject"


def test_sensitive_data_and_missing_contact_flags():
    ex = ClaimExtraction(
        claimant_name="Patient A",
        claimant_email=None,
        data_controller="Clinic",
        breach_type="ransomware",
        data_categories=["name", "health", "diagnosis"],
        incident_date="2024-06-11",
        claimed_damages_eur=6000,
    )
    t = heuristic_triage(ex, today=TODAY)
    assert "sensitive_data" in t.flags
    assert "missing_claimant_contact" in t.flags
    assert t.merit_score >= 65
    assert t.recommendation == "pursue"


def test_no_damages_flag():
    ex = ClaimExtraction(
        claimant_name="B",
        claimant_email="b@example.de",
        data_controller="Edu",
        breach_type="data_leak",
        incident_date="2024-10-02",
        claimed_damages_eur=0,
    )
    t = heuristic_triage(ex, today=TODAY)
    assert "no_damages_quantified" in t.flags
    assert 0 <= t.merit_score <= 100
