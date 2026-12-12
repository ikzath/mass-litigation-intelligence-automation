from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.engine.url import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


def _engine_url_and_args() -> tuple[object, dict]:
    """Normalise the DATABASE_URL for asyncpg.

    Managed Postgres (Neon, Supabase, Render) hands out libpq-style URLs with
    ``?sslmode=require`` (and sometimes ``channel_binding``). asyncpg doesn't
    accept those as connect kwargs, so translate them into ``ssl`` connect args.
    """
    url = make_url(settings.database_url)
    connect_args: dict = {}
    query = dict(url.query)
    sslmode = query.pop("sslmode", None)
    query.pop("channel_binding", None)
    if sslmode and sslmode != "disable":
        connect_args["ssl"] = True
    return url.set(query=query), connect_args


_url, _connect_args = _engine_url_and_args()
engine = create_async_engine(
    _url, pool_pre_ping=True, future=True, connect_args=_connect_args
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


class Base(DeclarativeBase):
    pass


async def init_db() -> None:
    """Enable pgvector and create tables. Safe to call repeatedly."""
    # Import models so they register on Base.metadata before create_all.
    from app import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
        # Lightweight, idempotent migration for columns added after the initial
        # schema (keeps existing data instead of requiring a drop/recreate).
        for stmt in (
            "ALTER TABLE cases ADD COLUMN IF NOT EXISTS review_status VARCHAR",
            "ALTER TABLE cases ADD COLUMN IF NOT EXISTS reviewer_note TEXT",
            "ALTER TABLE cases ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMPTZ",
            "ALTER TABLE cases ADD COLUMN IF NOT EXISTS reviewed_by VARCHAR",
            "UPDATE cases SET review_status = 'pending' WHERE review_status IS NULL",
        ):
            await conn.execute(text(stmt))


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session
