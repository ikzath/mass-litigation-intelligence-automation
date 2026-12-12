from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session, init_db
from app.embeddings import backend as embed_backend
from app.models import Case
from app.pipeline import ingest
from app.routers import ask, cases, dashboard, graph, upload
from app.schemas import CaseSummary
from app.seed import sample_documents


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Mass Litigation Legal Intelligence", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    # Accept any *.vercel.app deployment (prod + previews) and any localhost
    # port. Primary path is the Vercel /api proxy (same-origin, no CORS); this
    # is a safety net if the frontend is pointed directly at the backend.
    allow_origin_regex=r"https://([a-z0-9-]+\.)*vercel\.app|http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

meta = APIRouter(prefix="/api", tags=["meta"])


@meta.get("/health")
async def health():
    return {"status": "ok"}


@meta.get("/meta")
async def get_meta():
    return {
        "llm_enabled": settings.llm_enabled,
        "embed_backend": embed_backend(),
        "models": {
            "extract": settings.extract_model,
            "triage": settings.triage_model,
            "rag": settings.rag_model,
        },
        "pseudonymize_before_llm": settings.pseudonymize_before_llm,
    }


@meta.post("/seed", response_model=list[CaseSummary])
async def seed(session: AsyncSession = Depends(get_session)):
    """Ingest the bundled synthetic claim set. Idempotent-ish: skips if data exists."""
    existing = (await session.execute(select(func.count(Case.id)))).scalar_one()
    if existing:
        rows = (
            await session.execute(select(Case).order_by(Case.created_at.desc()))
        ).scalars().all()
        return [CaseSummary.model_validate(c) for c in rows]
    results = []
    for filename, text in sample_documents():
        case = await ingest(session, filename, text)
        results.append(CaseSummary.model_validate(case))
    return results


app.include_router(meta)
app.include_router(upload.router)
app.include_router(cases.router)
app.include_router(dashboard.router)
app.include_router(graph.router)
app.include_router(ask.router)
