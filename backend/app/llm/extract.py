"""Structured extraction of GDPR Art. 82 claim facts.

Claude path uses messages.parse() with the ClaimExtraction schema. The
heuristic fallback parses the labelled intake-form layout used by the synthetic
sample documents, so the pipeline produces sensible data with no API key.
"""

from __future__ import annotations

import re

from app.llm import client
from app.schemas import ClaimExtraction

EXTRACT_SYSTEM = (
    "You extract structured facts from a claimant intake document for a GDPR "
    "Article 82 data-breach compensation claim (German mass litigation). "
    "Return fields exactly per the schema. Use null when a fact is absent; never "
    "invent values. Dates must be YYYY-MM-DD. claimed_damages_eur is a number only."
)

_BREACH_MAP = {
    "unauthorized access": "unauthorized_access",
    "unauthorised access": "unauthorized_access",
    "hacking": "unauthorized_access",
    "data leak": "data_leak",
    "leak": "data_leak",
    "ransomware": "ransomware",
    "accidental disclosure": "accidental_disclosure",
    "misdirected": "accidental_disclosure",
    "phishing": "phishing",
    "lost device": "lost_device",
    "stolen laptop": "lost_device",
}

_LABELS = {
    "claimant_name": r"Claimant Name",
    "claimant_email": r"Email",
    "data_controller": r"Data Controller",
    "data_processors": r"Data Processor\(s\)|Data Processors",
    "breach_type": r"Type of Breach",
    "data_categories": r"Categories of Personal Data(?: Affected)?",
    "incident_date": r"Date of Incident",
    "notified_date": r"Date Notified",
    "jurisdiction": r"Jurisdiction",
    "claimed_damages_eur": r"Claimed Damages(?: \(EUR\))?",
    "legal_basis": r"Legal Basis",
    "representation": r"Represented by|Representation",
    "summary": r"Summary",
}


def _field(text: str, label_re: str) -> str | None:
    m = re.search(rf"^\s*(?:{label_re})\s*:\s*(.+?)\s*$", text, re.IGNORECASE | re.MULTILINE)
    return m.group(1).strip() if m else None


def _breach(value: str | None) -> str:
    if not value:
        return "other"
    low = value.lower()
    for key, mapped in _BREACH_MAP.items():
        if key in low:
            return mapped
    return "other"


def _money(value: str | None) -> float | None:
    if not value:
        return None
    cleaned = re.sub(r"[^\d.,]", "", value)
    if not cleaned:
        return None
    # Handle German "1.234,56" and plain "1234.56"
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _list(value: str | None) -> list[str]:
    if not value:
        return []
    parts = (p.strip() for p in re.split(r"[,;]", value))
    return [p for p in parts if p and p.lower() != "none"]


def heuristic_extract(text: str) -> ClaimExtraction:
    return ClaimExtraction(
        claimant_name=_field(text, _LABELS["claimant_name"]),
        claimant_email=_field(text, _LABELS["claimant_email"]),
        data_controller=_field(text, _LABELS["data_controller"]),
        data_processors=_list(_field(text, _LABELS["data_processors"])),
        breach_type=_breach(_field(text, _LABELS["breach_type"])),
        data_categories=_list(_field(text, _LABELS["data_categories"])),
        incident_date=_field(text, _LABELS["incident_date"]),
        notified_date=_field(text, _LABELS["notified_date"]),
        jurisdiction=_field(text, _LABELS["jurisdiction"]),
        claimed_damages_eur=_money(_field(text, _LABELS["claimed_damages_eur"])),
        legal_basis=_field(text, _LABELS["legal_basis"]),
        representation=_field(text, _LABELS["representation"]),
        summary=_field(text, _LABELS["summary"]) or "",
    )


def extract_claim(text: str) -> tuple[ClaimExtraction, str]:
    """Returns (extraction, source) where source is 'claude' or 'heuristic'."""
    result = client.parse_structured(
        client.settings.extract_model, EXTRACT_SYSTEM, text, ClaimExtraction
    )
    if result is not None:
        return result, "claude"
    return heuristic_extract(text), "heuristic"
