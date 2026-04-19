# ============================================================
# app/db/database.py
# SQLAlchemy async engine, session factory, and Base model.
# Supports both SQLite (dev) and PostgreSQL (prod) via DATABASE_URL.
# ============================================================

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


# ── Create the async engine ───────────────────────────────────
# connect_args is only needed for SQLite (to allow multiple threads)
_connect_args = {}
if "sqlite" in settings.DATABASE_URL:
    _connect_args = {"check_same_thread": False}

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,        # Log all SQL queries in DEBUG mode
    connect_args=_connect_args,
)

# ── Session factory ───────────────────────────────────────────
# expire_on_commit=False keeps model attributes accessible after commit
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ── Declarative base for all ORM models ───────────────────────
class Base(DeclarativeBase):
    pass


# ── FastAPI dependency — yields a DB session per request ─────
async def get_db() -> AsyncSession:  # type: ignore[return]
    """
    Dependency injected into route handlers.
    Provides an async DB session and ensures it's closed after the request.

    Usage in a route:
        async def my_route(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Create all tables ─────────────────────────────────────────
async def create_tables() -> None:
    """
    Called at app startup to create all tables defined in models.
    In production prefer Alembic migrations over this.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
