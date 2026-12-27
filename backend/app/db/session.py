from typing import Any, AsyncGenerator, Dict
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from app.core.config import settings
from app.core.logging import logger
from app.db.base import Base

is_sqlite = settings.DATABASE_URL.startswith("sqlite")
is_supabase = "supabase.co" in settings.DATABASE_URL or "supabase.com" in settings.DATABASE_URL
is_pooler = "pooler.supabase.com" in settings.DATABASE_URL or ":6543/" in settings.DATABASE_URL

engine_kwargs: Dict[str, Any] = {
    "echo": False,
    "future": True,
}

if is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    connect_args: Dict[str, Any] = {}

    ssl_mode = settings.DB_SSL_MODE.lower()
    if ssl_mode == "require" or (ssl_mode == "auto" and is_supabase):
        connect_args["ssl"] = "require"

    # Supavisor transaction pooler (port 6543) does not support asyncpg prepared statement caching
    if settings.DB_STATEMENT_CACHE_SIZE is not None:
        connect_args["statement_cache_size"] = settings.DB_STATEMENT_CACHE_SIZE
    elif is_pooler:
        connect_args["statement_cache_size"] = 0

    if connect_args:
        engine_kwargs["connect_args"] = connect_args

    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_size"] = settings.DB_POOL_SIZE
    engine_kwargs["max_overflow"] = settings.DB_MAX_OVERFLOW
    engine_kwargs["pool_recycle"] = settings.DB_POOL_RECYCLE

engine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autoflush=False,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency yielding an async DB session with automatic rollback on unhandled errors."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Create database tables from SQLAlchemy metadata (dev/test convenience only)."""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables initialized successfully.")
    except Exception as exc:
        logger.error(f"Error initializing database tables: {exc}")
        raise
