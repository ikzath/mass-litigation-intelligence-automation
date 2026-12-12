from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# LLM structured-output schemas (used with client.messages.parse)
# Keep these simple: no minLength/maximum constraints (unsupported by the
# structured-outputs schema compiler). Dates are ISO strings, parsed later.
# ---------------------------------------------------------------------------

BreachType = Literal[
    "unauthorized_access",
    "data_leak",
    "ransomware",
    "accidental_disclosure",
    "phishing",
    "lost_device",
    "other",
]

Recommendation = Literal["pursue", "review", "reject"]


class ClaimExtraction(BaseModel):
    """Structured facts extracted from a GDPR Art. 82 claimant intake document."""

    claimant_name: str | None = None
    claimant_email: str | None = None
    data_controller: str | None = Field(
        default=None, description="Organisation responsible for the data (the defendant)."
    )
    data_processors: list[str] = Field(default_factory=list)
    breach_type: BreachType = "other"
    data_categories: list[str] = Field(
        default_factory=list, description="e.g. name, email, address, financial, health, ID"
    )
    incident_date: str | None = Field(default=None, description="Breach date, YYYY-MM-DD")
    notified_date: str | None = Field(default=None, description="Date claimant was notified")
    jurisdiction: str | None = Field(default=None, description="e.g. Germany, Berlin")
    claimed_damages_eur: float | None = None
    legal_basis: str | None = Field(default=None, description="e.g. Art. 82 GDPR")
    representation: str | None = Field(default=None, description="Law firm / counsel, if any")
    summary: str = Field(default="", description="One or two sentence summary of the claim")


class Triage(BaseModel):
    """Merit assessment of a claim."""

    merit_score: int = Field(description="0-100 strength of the claim")
    recommendation: Recommendation = "review"
    flags: list[str] = Field(default_factory=list)
    rationale: str = ""


class KGEntity(BaseModel):
    type: Literal[
        "claimant", "controller", "processor", "incident", "legal_basis", "jurisdiction"
    ]
    name: str


class KGRelationship(BaseModel):
    source_type: str
    source_name: str
    target_type: str
    target_name: str
    rel_type: str


class KGExtraction(BaseModel):
    entities: list[KGEntity] = Field(default_factory=list)
    relationships: list[KGRelationship] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# API DTOs
# ---------------------------------------------------------------------------


ReviewStatus = Literal["pending", "accepted", "rejected", "escalated"]


class ReviewRequest(BaseModel):
    """A human reviewer's decision on a case."""

    status: ReviewStatus
    note: str | None = None
    reviewer: str = "Legal reviewer"


class CaseSummary(BaseModel):
    id: str
    created_at: datetime
    claimant_name: str | None
    data_controller: str | None
    breach_type: str | None
    incident_date: date | None
    claimed_damages_eur: float | None
    merit_score: int | None
    recommendation: str | None
    flags: list[str]
    llm_source: str
    review_status: str = "pending"

    model_config = {"from_attributes": True}


class CaseDetail(CaseSummary):
    claimant_email: str | None
    data_processors: list[str]
    data_categories: list[str]
    notified_date: date | None
    jurisdiction: str | None
    legal_basis: str | None
    representation: str | None
    summary: str | None
    reviewer_note: str | None = None
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    document_count: int = 0


class DashboardStats(BaseModel):
    total_cases: int
    total_exposure_eur: float
    avg_merit_score: float
    by_controller: list[dict]
    by_breach_type: list[dict]
    by_recommendation: list[dict]
    score_histogram: list[dict]
    timeline: list[dict]
    flag_counts: list[dict]
    by_review_status: list[dict]
    pending_review: int


class GraphNode(BaseModel):
    id: str
    label: str
    type: str


class GraphEdge(BaseModel):
    source: str
    target: str
    rel_type: str


class GraphData(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class Citation(BaseModel):
    case_id: str
    claimant_name: str | None = None
    document: str | None = None
    page: int | None = None
    cited_text: str


class AskRequest(BaseModel):
    question: str
    top_k: int = 8


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    llm_source: str
    strategy: str = "vector"
    matched_entities: list[str] = Field(default_factory=list)
