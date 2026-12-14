# Integration tests for sign-up (F1), login (F2), "me", and role checks (building block for R1/R2).
import pytest
from fastapi import HTTPException

from app.auth import require_role
from app.models import User
from app.passwords import verify_password
from conftest import TEST_PASSWORD as PASSWORD


@pytest.fixture
def professor(make_professor):
    return make_professor("t_prof").user


def signup(client, username="t_student", password=PASSWORD, full_name="Test Student"):
    return client.post("/api/auth/signup", json={"username": username, "full_name": full_name, "password": password})


def login(client, username, password=PASSWORD):
    return client.post("/api/auth/login", json={"username": username, "password": password})


# --- F1: sign up ---

def test_signup_creates_a_student_and_logs_them_in(client, db):
    response = signup(client)
    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["user"]["role"] == "student"
    assert "password_hash" not in body["user"]

    saved = db.query(User).filter_by(username="t_student").one()
    assert saved.password_hash != PASSWORD          # rule R8: stored hashed
    assert verify_password(PASSWORD, saved.password_hash)


@pytest.mark.parametrize("typed, saved", [
    ("sidhant suri", "Sidhant Suri"),
    ("  riya   kapoor ", "Riya Kapoor"),
    ("ronald mcDonald", "Ronald McDonald"),  # only first letters change
])
def test_signup_capitalizes_each_word_of_the_full_name(client, typed, saved):
    assert signup(client, full_name=typed).json()["user"]["full_name"] == saved


@pytest.mark.parametrize("name", ["Sidhant Suri2", "Aman 123", "riya@gmail.com", "Riya_K", "#Aman"])
def test_signup_rejects_digits_and_symbols_in_the_name(client, name):
    response = signup(client, full_name=name)
    assert response.status_code == 400
    assert "Invalid name" in response.json()["detail"]


@pytest.mark.parametrize("name", ["Mary-Ann D'Souza", "A. K. Verma", "José Álvarez", "अमन वर्मा"])
def test_signup_accepts_real_names_with_accents_and_other_scripts(client, name):
    assert signup(client, full_name=name).status_code == 201


def test_signup_with_taken_username_is_409(client):
    signup(client)
    assert signup(client).status_code == 409


@pytest.mark.parametrize("bad", [
    {"username": "ab"},                  # too short
    {"username": "bad name!"},           # spaces / symbols not allowed
    {"password": "short"},               # under 8 characters
    {"full_name": "   "},                # empty after trimming
])
def test_signup_rejects_bad_input_with_400(client, bad):
    data = {"username": "t_student", "full_name": "Test Student", "password": PASSWORD, **bad}
    response = client.post("/api/auth/signup", json=data)
    assert response.status_code == 400
    assert isinstance(response.json()["detail"], str)


def test_nobody_can_sign_up_as_a_professor(client):
    response = client.post("/api/auth/signup", json={"username": "sneaky", "full_name": "X",
                                                     "password": PASSWORD, "role": "professor"})
    assert response.json()["user"]["role"] == "student"


# --- F2: log in ---

def test_professor_can_log_in_and_gets_their_professor_id(client, professor):
    response = login(client, "t_prof")
    assert response.status_code == 200
    user = response.json()["user"]
    assert user["role"] == "professor"
    assert user["professor_id"] == professor.professor.id


def test_wrong_password_and_unknown_user_give_the_same_401(client, professor):
    wrong_password = login(client, "t_prof", "not-the-password")
    unknown_user = login(client, "nobody_here")
    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json()["detail"] == unknown_user.json()["detail"] == "Invalid username or password"


# --- /me and tokens ---

def test_me_returns_the_logged_in_user(client, professor):
    token = login(client, "t_prof").json()["access_token"]
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["username"] == "t_prof"


def test_me_without_token_is_401(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_fake_token_is_401(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.real.token"})
    assert response.status_code == 401


# --- role checks ---

def test_require_role_blocks_the_wrong_role_with_403(professor):
    student = User(username="s", full_name="S", role="student", password_hash="x")
    only_professors = require_role("professor")
    with pytest.raises(HTTPException) as blocked:
        only_professors(user=student)
    assert blocked.value.status_code == 403
    assert only_professors(user=professor) is professor
