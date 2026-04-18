# app/db/config.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from fastapi import Depends
from typing import AsyncGenerator, Annotated
from app.core.settings import settings 

DATABASE_URL = (
    f"postgresql+asyncpg://"
    f"{settings.DB_USER}:{settings.DB_PASS}"
    f"@{settings.DB_HOST}:{settings.DB_PORT}"
    f"/{settings.DB_NAME}"
)

engine = create_async_engine(
    DATABASE_URL,
    echo=False,        # query logs only in debug mode
    future=True,
    pool_size=10,               # max persistent connections
    max_overflow=20,            # extra connections under high load
    pool_timeout=30,            # seconds to wait for a connection before error
    pool_recycle=1800,          # recycle connections every 30 mins — prevents stale connections
    pool_pre_ping=True,         # test connection health before using — prevents "connection closed" errors
)

async_session = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,     # keep objects accessible after commit without re-query
    class_=AsyncSession,
    autoflush=False,            # don't flush automatically — you control when SQL is sent
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
            await session.commit()      # ← auto-commit if no exception
        except Exception:
            await session.rollback()    # ← auto-rollback on any error
            raise

# async def get_session() -> AsyncGenerator[AsyncSession, None]:
#     async with async_session() as session:
#         yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]