from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Case, Document
from app.pipeline import log_audit
from app.schemas import CaseDetail, CaseSummary

router = APIRouter(prefix="/api/cases", tags=["cases"])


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
    doc_count = (
        await session.execute(
            select(func.count(Document.id)).where(Document.case_id == case_id)
        )
    ).scalar_one()
    detail = CaseDetail.model_validate(case)
    detail.document_count = doc_count
    return detail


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
