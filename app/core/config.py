"""
Database Configuration Module
----------------------------
This module initializes the SQLAlchemy Async Engine and Sessionmaker, providing 
the core infrastructure for database communication.

COMPONENTS:
1. Engine (The Infrastructure):
   - Acts as the central connection factory and manager.
   - Handles the 'Dialect' (translating Python to SQL) and the 'Connection Pool'.
   - Lifecycle: Should be created once per application instance (Singleton).

2. Session (The Workspace):
   - Represents a 'Unit of Work' or a single transaction.
   - Manages the identity map of objects and tracks changes.
   - Lifecycle: Created at the start of a request and closed at the end.

CONNECTION POOL TUNING:
The following parameters in `create_async_engine` determine how your app scales:

- pool_size (Steady State):
    The number of permanent connections kept open.
    Your database has a hard limit on total connections (in Postgres, check this with SHOW max_connections;). 
    Usually, the default is 100. 
    (Number of App Instances)×(pool_size+max_overflow)<DB max_connections

    If you have 3 servers running your API, and each has pool_size=10 and max_overflow=20:
            3×(10+20) = 90 This is safe if your DB limit is 100.
     
    Formula: Set this to your average concurrent request volume.
    Range: 5 (Small) to 20+ (High Traffic).

- max_overflow (Burst Capacity):
    The number of extra connections allowed during traffic spikes.
    Note: These are closed immediately after use.
    Formula: (pool_size + max_overflow) must be < (DB max_connections / App Instances).

- pool_timeout (Queue Patience):
    How many seconds a request waits for a connection from the pool before 
    raising an error. Keep this low (5-15s) for Web APIs to 'fail fast'.

- pool_recycle (Connection Age):
    Prevents "stale connection" errors by closing connections older than X seconds.
    Commonly set to 1800 (30 mins) to stay below DB-side timeout limits.

- pool_pre_ping (Liveness Probe):
    Checks if a connection is still alive before handing it to a session.
    Prevents "Connection reset by peer" errors after network hiccups or DB restarts.

USAGE:
Use `SessionDep` (Annotated Depends) in FastAPI endpoints to ensure every request 
gets a clean, isolated session that is automatically closed/rolled back.
"""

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