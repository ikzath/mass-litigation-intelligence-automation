"""Merit triage / scoring of an extracted claim.

Claude path asks Haiku for a structured assessment; the heuristic fallback
applies transparent rules (completeness, breach severity, limitation period).
The limitation check uses the German default 3-year Verjährung.
"""

from __future__ import annotations

from datetime import date

from app.config import settings
from app.llm import client
from app.schemas import ClaimExtraction, Triage
from app.util import parse_date

TRIAGE_SYSTEM = (
    "You assess the merit of a GDPR Article 82 data-breach compensation claim for "
    "a German mass-litigation practice. Score 0-100 (claim strength), choose a "
    "recommendation (pursue/review/reject), and list concise flags for any risks "
    "(e.g. limitation_period_lapsed, missing_claimant_contact, no_damages_quantified, "
    "sensitive_data). Base the assessment only on the facts given."
)

_SENSITIVE = {"health", "financial", "bank", "payment", "id", "passport", "biometric", "religion"}
_SEVERITY = {
    "ransomware": 20,
    "unauthorized_access": 18,
    "data_leak": 15,
    "phishing": 12,
    "lost_device": 10,
    "accidental_disclosure": 8,
    "other": 5,
}


def heuristic_triage(ex: ClaimExtraction, today: date | None = None) -> Triage:
    today = today or date.today()
    score = 35
    flags: list[str] = []

    if ex.claimant_name:
        score += 5
    if ex.claimant_email:
        score += 5
    else:
        flags.append("missing_claimant_contact")
    if ex.data_controller:
        score += 8
    if ex.incident_date:
        score += 5

    score += _SEVERITY.get(ex.breach_type or "other", 5)

    cats = {c.lower() for c in ex.data_categories}
    if any(s in c for c in cats for s in _SENSITIVE):
        score += 12
        flags.append("sensitive_data")

    if ex.claimed_damages_eur and ex.claimed_damages_eur > 0:
        score += min(12, int(ex.claimed_damages_eur / 500))
    else:
        flags.append("no_damages_quantified")

    incident = parse_date(ex.incident_date)
    lapsed = False
    if incident:
        years = (today - incident).days / 365.25
        if years > 3:
            lapsed = True
            flags.append("limitation_period_lapsed")

    score = max(0, min(100, score))

    if lapsed:
        recommendation = "reject"
    elif score >= 65:
        recommendation = "pursue"
    elif score >= 42:
        recommendation = "review"
    else:
        recommendation = "reject"

    return Triage(
        merit_score=score,
        recommendation=recommendation,
        flags=flags,
        rationale="Rule-based assessment (completeness, breach severity, limitation period).",
    )


def triage_case(ex: ClaimExtraction, today: date | None = None) -> tuple[Triage, str]:
    facts = ex.model_dump_json(indent=2)
    result = client.parse_structured(
        settings.triage_model,
        TRIAGE_SYSTEM,
        f"Assess this claim:\n{facts}",
        Triage,
    )
    if result is not None:
        result.merit_score = max(0, min(100, int(result.merit_score)))
        return result, "claude"
    return heuristic_triage(ex, today), "heuristic"
