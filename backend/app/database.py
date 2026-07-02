"""
CareLoop — Database
SQLAlchemy async engine + session factory for PostgreSQL (Neon).
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker  # pyright: ignore[reportMissingImports]
from sqlalchemy.orm import DeclarativeBase  # pyright: ignore[reportMissingImports]
from app.config import settings

# Convert postgresql:// → postgresql+asyncpg://
_url = settings.database_url

# Strip query params — asyncpg doesn't support sslmode/channel_binding in URL
if "?" in _url:
    _url = _url.split("?")[0]

DATABASE_URL = _url.replace("postgresql://", "postgresql+asyncpg://")

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_size=5,   # 5 users 
    max_overflow=10,
    connect_args={"ssl": True},  # Neon requires SSL
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    """FastAPI dependency — yields a database session."""
    async with AsyncSessionLocal() as session:
        try:
            #make the session 
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_tables():
    """Create all tables on startup (dev convenience)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
