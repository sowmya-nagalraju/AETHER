import pytest

from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import Base, get_db
from app.main import app


TEST_DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=settings.TEST_DB_USER,
    password=settings.TEST_DB_PASSWORD,
    host=settings.DB_HOST,
    port=settings.DB_PORT,
    database=settings.TEST_DB_NAME,
)


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        TEST_DATABASE_URL,
        pool_pre_ping=True,
    )

    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if database_name != settings.TEST_DB_NAME:
                raise RuntimeError(
                    "Safety check failed: connected to the wrong database."
                )

        Base.metadata.create_all(bind=engine)

        yield engine

    finally:
        engine.dispose()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()

    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    original_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(
            app,
            headers={
                "Origin": settings.TRUSTED_ORIGINS.split(",")[0].strip()
            },
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)

@pytest.fixture
def authenticated_client(client):
    password = "Aether-Workspace-Test-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Workspace Test User",
            "email": "workspace.test@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "workspace.test@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200

    return client
