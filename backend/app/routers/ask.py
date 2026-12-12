from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.llm import rag
from app.pipeline import log_audit
from app.schemas import AskRequest, AskResponse

router = APIRouter(prefix="/api/ask", tags=["ask"])


@router.post("", response_model=AskResponse)
async def ask(req: AskRequest, session: AsyncSession = Depends(get_session)):
    answer, citations, source, matched, strategy = await rag.answer(
        session, req.question, req.top_k
    )
    await log_audit(
        session,
        action="rag_query",
        target_type="query",
        target_id=None,
        detail={
            "question": req.question,
            "source": source,
            "strategy": strategy,
            "matched_entities": matched,
            "citations": len(citations),
        },
    )
    await session.commit()
    return AskResponse(
        answer=answer,
        citations=citations,
        llm_source=source,
        strategy=strategy,
        matched_entities=matched,
    )
