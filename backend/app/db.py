from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

engine = create_async_engine(settings.database_url, pool_pre_ping=True, future=True)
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
