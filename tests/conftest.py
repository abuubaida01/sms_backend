import os
import sys
from pathlib import Path
from collections.abc import AsyncGenerator

# Add the project root to the python path so the 'app' module can be found
sys.path.append(str(Path(__file__).resolve().parent.parent))

# Setup os variables
os.environ["DB_USER"]="abuubaida"
os.environ["DB_PASS"]="dadajan"
os.environ["DB_NAME"]="fastapi_test"
os.environ["DB_PORT"]="5432"
os.environ["DB_HOST"]="localhost"

os.environ["EMAIL_HOST_PASSWORD"]="ddkbuimnyedhkmpy"
os.environ["EMAIL_HOST_USER"]="famior01@gmail.com"
os.environ["EMAIL_FROM"]="famior01@gmail.com"
os.environ["EMAIL_HOST"]="smtp.gmail.com"
os.environ["EMAIL_PORT"]="587"

DATABASE_URL = (
    f"postgresql+asyncpg://"
    f"{os.environ['DB_USER']}:{os.environ['DB_PASS']}"
    f"@{os.environ['DB_HOST']}:{os.environ['DB_PORT']}"
    f"/{os.environ['DB_NAME']}"
)

# some imports
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from app.core.base import Base
from app.main import app
from app.core.config import get_session
from app.account.models import User


# config for pytest
pytest_plugins = ["anyio"] # it let pytest run async code


# Fixture for running tests as async 
@pytest.fixture(scope='session')
def anyio_backend(): 
  return 'asyncio'

# create async engine 
@pytest.fixture(scope='session') # so that engine is created only once
def test_engine(): 
  engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    poolclass=NullPool,
  )
  return engine


# database fixture to create and drop tables
@pytest.fixture(scope='session')
async def setup_database(test_engine): 
  async with test_engine.begin() as conn: 
    await conn.run_sync(Base.metadata.create_all)

  yield

  async with test_engine.begin() as conn: 
    await conn.run_sync(Base.metadata.drop_all)
  
  await test_engine.dispose()


# database session creation
@pytest.fixture # this fixture scope is function
async def db_session(test_engine, setup_database) -> AsyncGenerator[AsyncSession, None]:

    conn = await test_engine.connect()
    trans = await conn.begin()

    test_async_session = async_sessionmaker(
      bind=conn, 
      class_=AsyncSession,
      expire_on_commit=False, 
      join_transaction_mode="create_savepoint",
    )

    async with test_async_session() as session: 
      try: 
        yield session
      finally: 
        await session.close()
        await trans.rollback()
        await conn.close()


@pytest.fixture
async def client(
  db_session: AsyncSession, 
) -> AsyncGenerator[AsyncClient, None]: 

  async def override_get_db(): 
    yield db_session

  app.dependency_overrides[get_session] = override_get_db

  async with AsyncClient(transport=ASGITransport(app=app), base_url="https://test") as client: 
    yield client  

  app.dependency_overrides.clear()


# Create User 
async def create_test_user(
  client: AsyncClient,
  fullname: str = "Abu Ubaida",
  email: str = "abuubaida901@gmail.com",
  password: str = "password",
  user_type: str = "super_user",
) -> User:

  response = await client.post(
    "/api/account/register-superuser",
    json={
      "fullname": fullname,
      "email": email,
      "password": password,
    }
  )
  assert response.status_code == 201, f"Failed to create test user: {response.text}"
  return response.json()

# login user
async def login_test_user(
  client: AsyncClient,
  email: str = "abuubaida901@gmail.com",
  password: str = "password",
):

  response = await client.post(
    "/api/account/login",
    json={
      "email": email,
      "password": password,
    }
  )

  assert response.status_code == 200, f"Failed to login test user: {response.text}"
  return response.cookies
  
  
def get_auth_header(access_token: str) -> dict:
  return {"Authorization": f"Bearer {access_token}"}