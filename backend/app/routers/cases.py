from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Case, Document
from app.pipeline import log_audit
from app.schemas import CaseDetail, CaseSummary, ReviewRequest

router = APIRouter(prefix="/api/cases", tags=["cases"])


async def _with_doc_count(session: AsyncSession, case: Case) -> CaseDetail:
    doc_count = (
        await session.execute(
            select(func.count(Document.id)).where(Document.case_id == case.id)
        )
    ).scalar_one()
    detail = CaseDetail.model_validate(case)
    detail.document_count = doc_count
    return detail


def _is_override(status: str, ai_rec: str | None) -> bool:
    """True when the human's decision contradicts the AI recommendation."""
    if not ai_rec:
        return False
    return (status == "accepted" and ai_rec == "reject") or (
        status == "rejected" and ai_rec == "pursue"
    )


@router.get("", response_model=list[CaseSummary])
async def list_cases(session: AsyncSession = Depends(get_session)):
    rows = (await session.execute(select(Case).order_by(Case.created_at.desc()))).scalars().all()
    return rows


@router.get("/{case_id}", response_model=CaseDetail)
async def get_case(case_id: str, session: AsyncSession = Depends(get_session)):
    case = (
        await session.execute(select(Case).where(Case.id == case_id))
    ).scalar_one_or_none()
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return await _with_doc_count(session, case)


@router.post("/{case_id}/review", response_model=CaseDetail)
async def review_case(
    case_id: str, req: ReviewRequest, session: AsyncSession = Depends(get_session)
):
    """Record a human reviewer's judgment on a case (may override the AI)."""
    case = (
        await session.execute(select(Case).where(Case.id == case_id))
    ).scalar_one_or_none()
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")

    override = _is_override(req.status, case.recommendation)
    case.review_status = req.status
    case.reviewer_note = req.note
    case.reviewed_by = req.reviewer
    case.reviewed_at = datetime.now(UTC)

    await log_audit(
        session,
        action="human_review",
        target_type="case",
        target_id=case_id,
        detail={
            "status": req.status,
            "reviewer": req.reviewer,
            "note": req.note,
            "ai_recommendation": case.recommendation,
            "overrides_ai": override,
        },
    )
    await session.commit()
    await session.refresh(case)
    return await _with_doc_count(session, case)


@router.delete("/{case_id}")
async def delete_case(case_id: str, session: AsyncSession = Depends(get_session)):
    """GDPR Art. 17 right to erasure — cascades to documents, chunks, edges."""
    case = (
        await session.execute(select(Case).where(Case.id == case_id))
    ).scalar_one_or_none()
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    claimant = case.claimant_name
    await session.delete(case)
    await log_audit(
        session,
        action="erasure_art17",
        target_type="case",
        target_id=case_id,
        detail={"claimant_name": claimant},
    )
    await session.commit()
    return {"deleted": True, "case_id": case_id, "claimant_name": claimant}
