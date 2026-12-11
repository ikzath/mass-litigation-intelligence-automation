from collections import Counter, defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Case
from app.schemas import DashboardStats

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardStats)
async def dashboard(session: AsyncSession = Depends(get_session)):
    cases = (await session.execute(select(Case))).scalars().all()
    total = len(cases)
    exposure = sum(c.claimed_damages_eur or 0 for c in cases)
    scores = [c.merit_score for c in cases if c.merit_score is not None]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0

    by_controller = Counter(c.data_controller or "Unknown" for c in cases)
    by_breach = Counter(c.breach_type or "unknown" for c in cases)
    by_rec = Counter(c.recommendation or "review" for c in cases)
    by_review = Counter(c.review_status or "pending" for c in cases)

    flags = Counter(f for c in cases for f in (c.flags or []))

    bins = defaultdict(int)
    for s in scores:
        bins[min(90, (s // 10) * 10)] += 1
    histogram = [{"bucket": f"{b}-{b + 9}", "count": bins[b]} for b in range(0, 100, 10)]

    timeline = defaultdict(int)
    for c in cases:
        if c.incident_date:
            timeline[c.incident_date.strftime("%Y-%m")] += 1

    return DashboardStats(
        total_cases=total,
        total_exposure_eur=round(exposure, 2),
        avg_merit_score=avg_score,
        by_controller=[
            {"name": k, "count": v} for k, v in by_controller.most_common()
        ],
        by_breach_type=[{"name": k, "count": v} for k, v in by_breach.most_common()],
        by_recommendation=[{"name": k, "count": v} for k, v in by_rec.most_common()],
        score_histogram=histogram,
        timeline=[{"month": k, "count": timeline[k]} for k in sorted(timeline)],
        flag_counts=[{"name": k, "count": v} for k, v in flags.most_common()],
        by_review_status=[{"name": k, "count": v} for k, v in by_review.most_common()],
        pending_review=by_review.get("pending", 0),
    )
