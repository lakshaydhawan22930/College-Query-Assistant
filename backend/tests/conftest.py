# Shared test setup: a rolled-back database session, an API client using it, and helpers to make users.
from datetime import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import config
from app.db import create_tables, engine, get_db
from app.main import app
from app.models import Professor, ScheduleSlot, User
from app.passwords import hash_password

TEST_PASSWORD = "testpass123"
# bcrypt is slow on purpose, so hash the test password once and reuse it
TEST_PASSWORD_HASH = hash_password(TEST_PASSWORD)


@pytest.fixture(autouse=True)
def no_real_gemini_calls(monkeypatch):
    """Every test runs as if no Gemini key were set, so tests never spend the real free-tier quota.
    Tests that need Gemini put in a fake key and a fake client themselves (see test_chatbot.py)."""
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")


@pytest.fixture
def db():
    """Runs a test inside a transaction, then rolls it back so real data is never changed."""
    create_tables()
    connection = engine.connect()
    outer_transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def client(db):
    """API client whose routes use the test's rolled-back session."""
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_professor(db):
    """Factory: make_professor("t_prof1", department="Test Dept", slots=[(0, "10:00", "11:00")])."""
    def make(username, name="Test Prof", department="Test Dept", languages=("English",),
             specialization="Testing", is_available=True, slots=()):
        user = User(username=username, full_name=name, role="professor", password_hash=TEST_PASSWORD_HASH)
        professor = Professor(user=user, name=name, qualification="PhD", specialization=specialization,
                              department=department, languages=list(languages), is_available=is_available)
        for day, start, end in slots:
            professor.slots.append(ScheduleSlot(day_of_week=day, start_time=time.fromisoformat(start),
                                                end_time=time.fromisoformat(end)))
        db.add(professor)
        db.flush()
        return professor
    return make


@pytest.fixture
def make_student(db):
    def make(username="t_student"):
        user = User(username=username, full_name="Test Student", role="student",
                    password_hash=TEST_PASSWORD_HASH)
        db.add(user)
        db.flush()
        return user
    return make


def auth_header(client, username, password=TEST_PASSWORD):
    """Logs in through the API and returns the header to send with protected requests."""
    token = client.post("/api/auth/login", json={"username": username, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
