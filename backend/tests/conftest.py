
import pytest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import Session

from app.api.dependencies.rate_limit import get_client_identifier
from app.core.config import settings
from app.db.database import Base, get_db
from app.main import app
from app.models.rate_limit import RateLimitRecord
from app.services.rate_limit_service import _hash_identifier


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

        with engine.begin() as connection:
            connection.execute(text("""
                ALTER TABLE audit_logs
                DROP CONSTRAINT IF EXISTS fk_audit_logs_actor_id_users
            """))

            connection.execute(text("""
                ALTER TABLE audit_logs
                ADD CONSTRAINT fk_audit_logs_actor_id_users
                FOREIGN KEY (actor_id)
                REFERENCES users(id)
                ON DELETE RESTRICT
            """))

            connection.execute(text("""
                CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
                RETURNS trigger
                LANGUAGE plpgsql
                AS $$
                BEGIN
                    RAISE EXCEPTION 'Audit logs are append-only'
                        USING ERRCODE = '55000';
                END;
                $$
            """))

            connection.execute(text("""
                DROP TRIGGER IF EXISTS trg_audit_logs_append_only
                ON audit_logs
            """))

            connection.execute(text("""
                DROP TRIGGER IF EXISTS trg_audit_logs_no_truncate
                ON audit_logs
            """))

            connection.execute(text("""
                CREATE TRIGGER trg_audit_logs_append_only
                BEFORE UPDATE OR DELETE ON audit_logs
                FOR EACH ROW
                EXECUTE FUNCTION prevent_audit_log_mutation()
            """))

            connection.execute(text("""
                CREATE TRIGGER trg_audit_logs_no_truncate
                BEFORE TRUNCATE ON audit_logs
                FOR EACH STATEMENT
                EXECUTE FUNCTION prevent_audit_log_mutation()
            """))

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
def rate_limit_client_identifier():
    return f"test-{uuid4().hex}"

@pytest.fixture
def rate_limit_record_cleanup(
    test_engine,
    rate_limit_client_identifier,
):
    created_hashes = set()

    def track(scope: str, identifier: str):
        created_hashes.add(_hash_identifier(scope, identifier))

    yield track

    if created_hashes:
        with test_engine.begin() as connection:
            connection.execute(
                RateLimitRecord.__table__.delete().where(
                    RateLimitRecord.key_hash.in_(created_hashes)
                )
            )

@pytest.fixture
def client(db_session, rate_limit_client_identifier):
    original_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db_session

    def override_get_client_identifier():
       return rate_limit_client_identifier

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_client_identifier] = (
        override_get_client_identifier
    )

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
