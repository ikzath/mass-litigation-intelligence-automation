import io

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.pipeline import ingest
from app.schemas import CaseSummary

router = APIRouter(prefix="/api/upload", tags=["upload"])


def _pdf_to_text(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


@router.post("", response_model=list[CaseSummary])
async def upload(
    files: list[UploadFile] = File(...), session: AsyncSession = Depends(get_session)
):
    results: list[CaseSummary] = []
    for f in files:
        data = await f.read()
        name = f.filename or "upload"
        if name.lower().endswith(".pdf"):
            text = _pdf_to_text(data)
        else:
            text = data.decode("utf-8", errors="ignore")
        case = await ingest(session, name, text)
        results.append(CaseSummary.model_validate(case))
    return results
