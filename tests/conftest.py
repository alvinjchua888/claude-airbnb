import asyncio
from datetime import date, timedelta
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.main import app
from app.database import Base, get_db
from app.models import User, UserType, Room

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def test_db():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with async_session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    async with async_session_maker() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client(test_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def test_host(test_db):
    host = User(email="host@example.com", name="Test Host", user_type=UserType.HOST)
    test_db.add(host)
    await test_db.commit()
    await test_db.refresh(host)
    return host


@pytest_asyncio.fixture
async def test_guest(test_db):
    guest = User(email="guest@example.com", name="Test Guest", user_type=UserType.GUEST)
    test_db.add(guest)
    await test_db.commit()
    await test_db.refresh(guest)
    return guest


@pytest_asyncio.fixture
async def test_room(test_db, test_host):
    room = Room(host_id=test_host.id, city="New York", price=150.00)
    test_db.add(room)
    await test_db.commit()
    await test_db.refresh(room)
    return room


@pytest.fixture
def future_dates():
    check_in = date.today() + timedelta(days=10)
    check_out = date.today() + timedelta(days=15)
    return check_in, check_out
