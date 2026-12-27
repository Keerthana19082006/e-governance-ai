import asyncio
from typing import AsyncGenerator
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.core.config import settings
from app.core.rate_limit import rate_limiter
from app.core.security import create_access_token, get_password_hash
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.center import ServiceCenter
from app.models.document import DocumentItem
from app.models.service import ApplicationStep, GovernmentService, ServiceDocument, ServiceFAQ
from app.models.user import User
from app.services.ai_provider_manager import ai_provider_manager

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
)

TestAsyncSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    autoflush=False,
    expire_on_commit=False,
)

# Pre-hash static fixture passwords once per test process for fast suite execution
_TEST_ADMIN_HASH = get_password_hash("Admin@123")
_TEST_CITIZEN_HASH = get_password_hash("Citizen@123")


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    rate_limiter.clear()
    ai_provider_manager.reset_stats()
    prev_keys = (settings.GEMINI_API_KEY_1, settings.GEMINI_API_KEY_2, settings.GROK_API_KEY)
    settings.GEMINI_API_KEY_1 = ""
    settings.GEMINI_API_KEY_2 = ""
    settings.GROK_API_KEY = ""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    try:
        async with TestAsyncSessionLocal() as session:
            admin = User(
                id="usr-admin-test",
                name="Test Admin",
                email="admin@test.gov.in",
                hashed_password=_TEST_ADMIN_HASH,
                role="admin",
                auth_provider="email",
                phone="+91 99999 11111",
                state="Delhi",
                is_active=True,
            )
            citizen = User(
                id="usr-citizen-test",
                name="Test Citizen",
                email="citizen@test.gov.in",
                hashed_password=_TEST_CITIZEN_HASH,
                role="citizen",
                auth_provider="email",
                phone="+91 99999 22222",
                state="Tamil Nadu",
                is_active=True,
            )
            session.add_all([admin, citizen])
            await session.flush()

            svc = GovernmentService(
                id="test-pan-card",
                title="PAN Card Test Service",
                code="TEST-PAN-01",
                category="identity",
                short_description="Permanent Account Number test description",
                full_description="Full description for PAN Card application process",
                eligibility=["Indian citizen", "18+ years"],
                required_documents=["Aadhaar Card", "Proof of Address"],
                required_documents_count=2,
                processing_time="10 days",
                fee="₹107",
                official_portal_url="https://onlineservices.nsdl.com",
                official_portal_name="NSDL Portal",
                icon_name="CreditCard",
                is_popular=True,
                is_active=True,
            )
            svc.steps = [
                ApplicationStep(step_number=1, title="Form 49A", description="Fill application online"),
                ApplicationStep(step_number=2, title="eKYC", description="Verify via Aadhaar OTP"),
            ]
            svc.faqs = [
                ServiceFAQ(
                    question="Is Aadhaar required?",
                    answer="Yes, recommended for instant verification.",
                )
            ]
            session.add(svc)
            await session.flush()

            doc = DocumentItem(
                id="test-doc-aadhaar",
                name="Aadhaar Card",
                category="identity",
                description="Unique 12-digit identity",
                acceptable_proofs=["Original PVC Card", "e-Aadhaar"],
                instructions="Must have registered mobile number.",
                services=["PAN Card Test Service"],
                is_active=True,
            )
            session.add(doc)
            await session.flush()
            session.add(ServiceDocument(service_id=svc.id, document_id=doc.id))

            center = ServiceCenter(
                id="test-cnt-1",
                name="Chennai Central Aadhaar Kendra",
                type="aadhaar",
                address="123 Anna Salai",
                city="Chennai",
                state="Tamil Nadu",
                pincode="600002",
                lat=13.0827,
                lng=80.2707,
                phone="+91 44 11223344",
                email="ask.chennai@test.gov.in",
                opening_hours="09:00 AM - 05:00 PM",
                working_days="Monday to Friday",
                services_offered=["Aadhaar Enrolment", "Biometric Update"],
                is_active=True,
            )
            session.add(center)
            await session.commit()

            yield session

        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    finally:
        settings.GEMINI_API_KEY_1, settings.GEMINI_API_KEY_2, settings.GROK_API_KEY = prev_keys
        ai_provider_manager.reset_stats()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def citizen_auth_headers() -> dict:
    token = create_access_token(subject="usr-citizen-test", role="citizen")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_auth_headers() -> dict:
    token = create_access_token(subject="usr-admin-test", role="admin")
    return {"Authorization": f"Bearer {token}"}
