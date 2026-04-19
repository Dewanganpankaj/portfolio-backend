# ============================================================
# tests/test_api.py
# Basic smoke tests for the portfolio backend.
# Run with: pytest tests/ -v
# ============================================================

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.database import Base, get_db
from app.main import app

# ── Use in-memory SQLite for tests ────────────────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSession = async_sessionmaker(
    bind=test_engine, class_=AsyncSession, expire_on_commit=False
)


# ── Override DB dependency with test DB ───────────────────────
async def override_get_db():
    async with TestSession() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    """Create tables before each test, drop after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


# ── Health Check ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# ── Contact Submission ────────────────────────────────────────
@pytest.mark.asyncio
async def test_submit_contact_success(client):
    payload = {
        "name": "Test User",
        "email": "test@example.com",
        "subject": "Hello",
        "message": "This is a test message from the test suite.",
    }
    response = await client.post("/api/contact/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True


@pytest.mark.asyncio
async def test_submit_contact_invalid_email(client):
    payload = {
        "name": "Test User",
        "email": "not-an-email",
        "message": "Hello there!",
    }
    response = await client.post("/api/contact/", json=payload)
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_submit_contact_short_message(client):
    payload = {
        "name": "Test User",
        "email": "test@example.com",
        "message": "Hi",  # Too short (min 10 chars)
    }
    response = await client.post("/api/contact/", json=payload)
    assert response.status_code == 422


# ── Projects ──────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_list_projects_empty(client):
    response = await client.get("/api/projects/")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
async def test_create_and_list_project(client):
    # Create
    payload = {
        "title": "Test Project",
        "description": "This is a test project description that is long enough.",
        "tech_stack": ["Python", "FastAPI"],
        "category": "fullstack",
        "github_url": "https://github.com/test/repo",
    }
    create_resp = await client.post("/api/projects/", json=payload)
    assert create_resp.status_code == 201
    project = create_resp.json()
    assert project["title"] == "Test Project"
    assert "Python" in project["tech_stack"]

    # List
    list_resp = await client.get("/api/projects/")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1


@pytest.mark.asyncio
async def test_analytics_summary(client):
    response = await client.get("/api/analytics/summary")
    assert response.status_code == 200
    data = response.json()
    assert "total_visits" in data
    assert "total_contacts" in data
