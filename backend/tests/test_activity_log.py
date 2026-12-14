# Tests for the admin's log history (F22): every appointment step and report is recorded, newest first.
from datetime import timedelta

import pytest

from app.activity import fill_in_older_history
from app.models import ActivityLog, Appointment, User
from conftest import TEST_PASSWORD, TEST_PASSWORD_HASH, auth_header
from test_appointments import next_date_on


@pytest.fixture
def people(client, db, make_professor, make_student):
    professor = make_professor("t_prof_log", name="Prof Log", slots=[(0, "10:00", "11:00")])
    make_student("t_stu_log")
    db.add(User(username="t_admin_log", full_name="Admin", role="admin", password_hash=TEST_PASSWORD_HASH))
    db.flush()
    admin = client.post("/api/auth/admin-login", json={"username": "t_admin_log", "password": TEST_PASSWORD})
    return {"professor": professor, "student": auth_header(client, "t_stu_log"),
            "prof_login": auth_header(client, "t_prof_log"),
            "admin": {"Authorization": f"Bearer {admin.json()['access_token']}"}}


def book(client, people, weeks_ahead=0):
    body = {"professor_id": people["professor"].id, "slot_id": people["professor"].slots[0].id,
            "requested_date": (next_date_on(0) + timedelta(weeks=weeks_ahead)).isoformat(),
            "subject": "SQL", "topic": "Joins", "description": "Stuck on outer joins"}
    return client.post("/api/appointments", headers=people["student"], json=body).json()["id"]


def act(client, people, appointment_id, action, note=None):
    who = people["student"] if action == "cancel" else people["prof_login"]
    return client.post(f"/api/appointments/{appointment_id}/{action}", headers=who, json={"note": note})


def my_log(client, people, group=None):
    url = "/api/admin/log" + (f"?group={group}" if group else "")
    return [e for e in client.get(url, headers=people["admin"]).json() if e["professor_name"] == "Prof Log"]


def test_each_step_is_logged_newest_first(client, people):
    appointment_id = book(client, people)
    act(client, people, appointment_id, "approve", "Room 204")
    act(client, people, appointment_id, "complete")
    log = my_log(client, people)
    assert [e["kind"] for e in log] == ["completed", "approved", "requested"]
    approved = log[1]
    assert (approved["student_name"], approved["subject"], approved["topic"], approved["detail"]) == \
           ("Test Student", "SQL", "Joins", "Room 204")
    assert approved["created_at"]  # has a timestamp


def test_rejected_and_cancelled_are_logged(client, people):
    act(client, people, book(client, people), "reject", "Not this week")
    act(client, people, book(client, people, weeks_ahead=1), "cancel")
    kinds = {e["kind"] for e in my_log(client, people)}
    assert {"rejected", "cancelled"} <= kinds


def test_reports_and_reviews_are_logged_and_filters_work(client, people):
    appointment_id = book(client, people)
    act(client, people, appointment_id, "approve", "i will charge 2000rs")
    report = next(r for r in client.get("/api/admin/reports", headers=people["admin"]).json()
                  if r["appointment_id"] == appointment_id)
    client.post(f"/api/admin/reports/{report['id']}/review", headers=people["admin"])

    assert [e["kind"] for e in my_log(client, people, "reports")] == ["report_reviewed", "reported"]
    assert [e["kind"] for e in my_log(client, people, "appointments")] == ["requested"]


def test_log_keeps_names_after_the_professor_is_deleted(client, people):
    book(client, people)
    client.delete(f"/api/admin/professors/{people['professor'].id}", headers=people["admin"])
    assert my_log(client, people)[0]["professor_name"] == "Prof Log"


def test_rule_r10_only_the_admin_sees_the_log(client, people):
    for who in ("student", "prof_login"):
        assert client.get("/api/admin/log", headers=people[who]).status_code == 403


def test_older_appointments_are_filled_in_once_from_their_saved_dates(client, db, people):
    appointment_id = book(client, people)
    act(client, people, appointment_id, "approve", "See you")
    db.query(ActivityLog).delete()  # pretend the log didn't exist yet (the test is rolled back afterwards)
    db.flush()

    fill_in_older_history(db)
    entries = db.query(ActivityLog).filter_by(appointment_id=appointment_id).order_by(ActivityLog.created_at).all()
    appointment = db.get(Appointment, appointment_id)
    assert [e.kind for e in entries] == ["requested", "approved"]
    assert entries[0].created_at == appointment.created_at
    assert entries[1].detail == "See you"

    fill_in_older_history(db)  # a second run adds nothing
    assert db.query(ActivityLog).filter_by(appointment_id=appointment_id).count() == 2


def test_filling_in_handles_a_refused_booking_report_without_a_request(client, db, people):
    body = {"professor_id": people["professor"].id, "slot_id": people["professor"].slots[0].id,
            "requested_date": next_date_on(0).isoformat(), "subject": "SQL", "topic": "Joins",
            "description": "9882218"}
    assert client.post("/api/appointments", headers=people["student"], json=body).status_code == 400
    db.query(ActivityLog).delete()  # pretend the log didn't exist yet (rolled back afterwards)
    db.flush()

    fill_in_older_history(db)  # used to crash: this report has no request
    entry = db.query(ActivityLog).filter_by(kind="reported", professor_name="Prof Log").one()
    assert entry.appointment_id is None and "9882218" not in entry.detail
