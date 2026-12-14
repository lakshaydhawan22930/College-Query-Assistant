# Tests for the admin role (F16-F20, rule R10) and the admin account created from .env.
from datetime import date, time

import pytest

from app import config
from app.admin_account import ensure_admin_account
from app.models import Appointment, Professor, Review, ScheduleSlot, User
from conftest import TEST_PASSWORD, TEST_PASSWORD_HASH, auth_header

NEW_PROFESSOR = {
    "username": "t_new_prof", "password": "newprof123", "name": "Dr. New Prof", "qualification": "PhD in Databases",
    "specialization": "SQL, Excel", "department": "Data Science", "languages": [" English", "english", "Hindi"],
    "is_available": True, "slots": [{"day_of_week": 0, "start_time": "10:00", "end_time": "11:00"}],
}


@pytest.fixture
def admin(client, db):
    db.add(User(username="t_admin", full_name="Admin", role="admin", password_hash=TEST_PASSWORD_HASH))
    db.flush()
    response = client.post("/api/auth/admin-login", json={"username": "t_admin", "password": TEST_PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def add(client, admin, **changes):
    return client.post("/api/admin/professors", headers=admin, json={**NEW_PROFESSOR, **changes})


# --- F16: separate logins ---

def test_admin_logs_in_on_the_admin_page(client, admin):
    assert client.get("/api/auth/me", headers=admin).json()["role"] == "admin"


def test_admin_cannot_use_the_normal_login(client, admin):
    response = client.post("/api/auth/login", json={"username": "t_admin", "password": TEST_PASSWORD})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"  # nothing revealed


def test_students_and_professors_cannot_use_the_admin_login(client, make_student, make_professor):
    make_student("t_stu_adm")
    make_professor("t_prof_adm")
    for username in ("t_stu_adm", "t_prof_adm"):
        response = client.post("/api/auth/admin-login", json={"username": username, "password": TEST_PASSWORD})
        assert response.status_code == 401


def test_admin_login_with_wrong_password_is_401(client, admin):
    assert client.post("/api/auth/admin-login", json={"username": "t_admin", "password": "wrong-pass"}).status_code == 401


# --- R10: admin only, and the admin can't do student or professor things ---

def test_rule_r10_students_and_professors_get_403(client, make_student, make_professor):
    make_student("t_stu_r10")
    make_professor("t_prof_r10")
    for username in ("t_stu_r10", "t_prof_r10"):
        assert client.get("/api/admin/professors", headers=auth_header(client, username)).status_code == 403


def test_rule_r10_admin_routes_need_a_login(client):
    assert client.get("/api/admin/professors").status_code == 401


def test_rule_r10_admin_cannot_use_the_chatbot_or_book(client, admin):
    assert client.post("/api/chat", headers=admin, json={"message": "linux"}).status_code == 403
    assert client.post("/api/appointments", headers=admin, json={}).status_code in (400, 403)


# --- F17: add a professor ---

def test_adding_a_professor_creates_a_linked_login_profile_and_slots(client, admin):
    response = add(client, admin)
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "t_new_prof" and body["login_role"] == "professor"
    assert body["languages"] == ["English", "Hindi"]
    assert len(body["slots"]) == 1

    # The new professor can log in straight away and owns that profile
    login = client.post("/api/auth/login", json={"username": "t_new_prof", "password": "newprof123"}).json()
    assert login["user"]["role"] == "professor"
    assert login["user"]["professor_id"] == body["id"]


def test_new_professor_appears_in_the_admin_list(client, admin):
    add(client, admin)
    listed = client.get("/api/admin/professors", headers=admin).json()
    assert any(p["username"] == "t_new_prof" for p in listed)


def test_taken_username_is_409(client, admin, make_student):
    make_student("t_taken_name")
    assert add(client, admin, username="t_taken_name").status_code == 409


def test_overlapping_first_slots_are_409_and_nothing_is_saved(client, admin, db):
    slots = [{"day_of_week": 0, "start_time": "10:00", "end_time": "12:00"},
             {"day_of_week": 0, "start_time": "11:00", "end_time": "13:00"}]
    assert add(client, admin, slots=slots).status_code == 409
    assert db.query(User).filter_by(username="t_new_prof").first() is None


@pytest.mark.parametrize("changes", [{"password": "short"}, {"username": "no spaces"}, {"languages": [" "]}])
def test_bad_input_is_400(client, admin, changes):
    assert add(client, admin, **changes).status_code == 400


# --- F18: delete a professor ---

def test_delete_removes_login_profile_slots_appointments_and_reviews(client, admin, db, make_student):
    professor_id = add(client, admin).json()["id"]
    student = make_student("t_stu_del")
    slot = db.query(ScheduleSlot).filter_by(professor_id=professor_id).one()
    appointment = Appointment(student_id=student.id, professor_id=professor_id, slot_id=slot.id,
                              requested_date=date(2026, 1, 5), start_time=time(10), end_time=time(10, 30),
                              help_type="subject", subject="SQL", topic="Joins",
                              status="completed")
    db.add(appointment)
    db.flush()
    db.add(Review(appointment_id=appointment.id, student_id=student.id, professor_id=professor_id, rating=5,
                  subject="SQL", topic="Joins"))
    db.flush()

    assert client.delete(f"/api/admin/professors/{professor_id}", headers=admin).status_code == 204
    db.expire_all()
    assert db.get(Professor, professor_id) is None
    assert db.query(User).filter_by(username="t_new_prof").first() is None
    assert db.query(ScheduleSlot).filter_by(professor_id=professor_id).count() == 0
    assert db.query(Appointment).filter_by(professor_id=professor_id).count() == 0
    assert db.query(Review).filter_by(professor_id=professor_id).count() == 0
    assert db.get(User, student.id) is not None  # the student is untouched


def test_profile_linked_to_a_student_by_mistake_deletes_only_the_profile(client, admin, db, make_student):
    student = make_student("t_stu_linked")
    profile = Professor(user_id=student.id, name="Dr. Mislinked", qualification="PhD", specialization="SQL",
                        department="Data Science", languages=["English"])
    db.add(profile)
    db.flush()

    listed = client.get("/api/admin/professors", headers=admin).json()
    assert next(p for p in listed if p["id"] == profile.id)["login_role"] == "student"  # the admin can see the problem

    assert client.delete(f"/api/admin/professors/{profile.id}", headers=admin).status_code == 204
    db.expire_all()
    assert db.get(Professor, profile.id) is None
    assert db.get(User, student.id) is not None  # never delete someone else's account


def test_deleting_a_missing_professor_is_404(client, admin):
    assert client.delete("/api/admin/professors/999999", headers=admin).status_code == 404


# --- F19: reset password ---

def test_reset_password_changes_the_login(client, admin):
    professor_id = add(client, admin).json()["id"]
    url = f"/api/admin/professors/{professor_id}/password"
    assert client.post(url, headers=admin, json={"password": "brandnew456"}).status_code == 204
    old = client.post("/api/auth/login", json={"username": "t_new_prof", "password": "newprof123"})
    new = client.post("/api/auth/login", json={"username": "t_new_prof", "password": "brandnew456"})
    assert (old.status_code, new.status_code) == (401, 200)


def test_reset_password_too_short_is_400(client, admin):
    professor_id = add(client, admin).json()["id"]
    response = client.post(f"/api/admin/professors/{professor_id}/password", headers=admin, json={"password": "short"})
    assert response.status_code == 400


# --- F20: add a slot ---

def test_admin_adds_a_slot_and_overlaps_are_409(client, admin):
    professor_id = add(client, admin).json()["id"]
    url = f"/api/admin/professors/{professor_id}/slots"
    assert client.post(url, headers=admin, json={"day_of_week": 2, "start_time": "14:00", "end_time": "15:00"}).status_code == 201
    assert client.post(url, headers=admin, json={"day_of_week": 0, "start_time": "10:30", "end_time": "11:30"}).status_code == 409


# --- F20: edit and remove slots ---

def slot_url(professor):
    return f"/api/admin/professors/{professor['id']}/slots/{professor['slots'][0]['id']}"


def book(db, make_student, professor):
    student = make_student("t_stu_slot")
    db.add(Appointment(student_id=student.id, professor_id=professor["id"], slot_id=professor["slots"][0]["id"],
                       requested_date=date(2030, 1, 7), start_time=time(10), end_time=time(10, 30),
                       help_type="subject", subject="SQL", topic="Joins"))
    db.flush()


def test_admin_changes_a_slots_day_and_times(client, admin):
    professor = add(client, admin).json()
    response = client.put(slot_url(professor), headers=admin,
                          json={"day_of_week": 4, "start_time": "15:00", "end_time": "16:30"})
    assert response.status_code == 200
    assert response.json()["day_of_week"] == 4 and response.json()["end_time"] == "16:30:00"
    listed = next(p for p in client.get("/api/admin/professors", headers=admin).json() if p["id"] == professor["id"])
    assert listed["slots"][0]["day_of_week"] == 4  # the admin sees the updated slot


def test_a_slot_can_be_moved_within_its_own_old_time(client, admin):
    professor = add(client, admin).json()  # Monday 10:00-11:00
    response = client.put(slot_url(professor), headers=admin,
                          json={"day_of_week": 0, "start_time": "10:30", "end_time": "11:30"})
    assert response.status_code == 200  # it doesn't clash with itself


def test_edited_slot_cannot_overlap_another_slot(client, admin):
    slots = [{"day_of_week": 0, "start_time": "10:00", "end_time": "11:00"},
             {"day_of_week": 0, "start_time": "12:00", "end_time": "13:00"}]
    professor = add(client, admin, slots=slots).json()
    response = client.put(slot_url(professor), headers=admin,
                          json={"day_of_week": 0, "start_time": "11:30", "end_time": "12:30"})
    assert response.status_code == 409


def test_admin_removes_a_slot(client, admin):
    professor = add(client, admin).json()
    assert client.delete(slot_url(professor), headers=admin).status_code == 204
    listed = next(p for p in client.get("/api/admin/professors", headers=admin).json() if p["id"] == professor["id"])
    assert listed["slots"] == []


def test_booked_slot_cannot_be_changed_or_removed(client, admin, db, make_student):
    professor = add(client, admin).json()
    book(db, make_student, professor)
    edit = client.put(slot_url(professor), headers=admin, json={"day_of_week": 2, "start_time": "09:00", "end_time": "10:00"})
    remove = client.delete(slot_url(professor), headers=admin)
    assert (edit.status_code, remove.status_code) == (409, 409)
    assert "can't be changed" in edit.json()["detail"]


def test_slot_of_another_professor_is_404(client, admin):
    first = add(client, admin).json()
    second = add(client, admin, username="t_new_prof2").json()
    wrong_url = f"/api/admin/professors/{second['id']}/slots/{first['slots'][0]['id']}"
    assert client.delete(wrong_url, headers=admin).status_code == 404


def test_professors_cannot_edit_slots_through_the_admin_routes(client, admin, make_professor):
    professor = add(client, admin).json()
    make_professor("t_prof_sneaky")
    response = client.delete(slot_url(professor), headers=auth_header(client, "t_prof_sneaky"))
    assert response.status_code == 403


# --- The admin account from .env ---

@pytest.fixture
def admin_settings(monkeypatch):
    def use(username, password):
        monkeypatch.setattr(config, "ADMIN_USERNAME", username)
        monkeypatch.setattr(config, "ADMIN_PASSWORD", password)
    return use


def test_admin_account_is_created_from_env(db, admin_settings):
    admin_settings("t_env_admin", "envpass123")
    ensure_admin_account(db)
    assert db.query(User).filter_by(username="t_env_admin", role="admin").one()


def test_changed_admin_password_is_updated(client, db, admin_settings):
    admin_settings("t_env_admin", "envpass123")
    ensure_admin_account(db)
    admin_settings("t_env_admin", "changed456")
    ensure_admin_account(db)
    response = client.post("/api/auth/admin-login", json={"username": "t_env_admin", "password": "changed456"})
    assert response.status_code == 200


def test_only_one_admin_is_kept(db, admin_settings):
    admin_settings("t_env_admin", "envpass123")
    ensure_admin_account(db)
    admin_settings("t_env_admin2", "envpass123")
    ensure_admin_account(db)
    assert [u.username for u in db.query(User).filter_by(role="admin")] == ["t_env_admin2"]


def test_admin_username_of_a_student_is_never_taken_over(db, admin_settings, make_student):
    make_student("t_stu_env")
    admin_settings("t_stu_env", "envpass123")
    ensure_admin_account(db)
    assert db.query(User).filter_by(username="t_stu_env").one().role == "student"


@pytest.mark.parametrize("username, password", [("", "envpass123"), ("t_env_admin", ""), ("t_env_admin", "short")])
def test_missing_or_bad_settings_create_no_admin(db, admin_settings, username, password):
    admin_settings(username, password)
    ensure_admin_account(db)
    assert db.query(User).filter_by(username="t_env_admin").first() is None
