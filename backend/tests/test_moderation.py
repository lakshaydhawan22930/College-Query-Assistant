# Tests for payment requests in professor notes (F21, rule R11): spotted, refused, reported, reviewed by the admin.
from datetime import date, time

import pytest

from app.moderation import asks_for_payment
from app.models import Appointment, Report, User
from conftest import TEST_PASSWORD, TEST_PASSWORD_HASH, auth_header


@pytest.mark.parametrize("note", [
    "i will charge 2000rs", "I will charge you for this", "Fees: 500/-", "Rs. 300 per hour", "₹500 please",
    "300 rupees", "send money on UPI", "pay via GPay", "cash only", "Paytm me first",
    "2000 dollars i will charge", "$50 per hour", "fee is 20 USD",
])
def test_payment_requests_are_spotted(note):
    assert asks_for_payment(note)


@pytest.mark.parametrize("note", [
    "Pay attention to recursion", "I am in charge of the lab", "Electric charge: read chapter 5",
    "Room 204 at 1:15", "Bring 3 solved examples", "See you on 2026-10-30", None, "",
])
def test_normal_notes_are_fine(note):
    assert not asks_for_payment(note)


# --- Refused and reported (integration) ---

@pytest.fixture
def setup(client, db, make_professor, make_student):
    professor = make_professor("t_prof_pay", name="Prof Pay", slots=[(0, "10:00", "11:00")])
    student = make_student("t_stu_pay")
    appointment = Appointment(student_id=student.id, professor_id=professor.id, slot_id=professor.slots[0].id,
                              requested_date=date(2030, 1, 7), start_time=time(10), end_time=time(10, 30),
                              help_type="subject", subject="SQL", topic="Joins")
    db.add(appointment)
    db.add(User(username="t_admin_pay", full_name="Admin", role="admin", password_hash=TEST_PASSWORD_HASH))
    db.flush()
    admin_token = client.post("/api/auth/admin-login", json={"username": "t_admin_pay", "password": TEST_PASSWORD})
    return {"appointment": appointment, "professor": professor,
            "prof_login": auth_header(client, "t_prof_pay"), "stu_login": auth_header(client, "t_stu_pay"),
            "admin": {"Authorization": f"Bearer {admin_token.json()['access_token']}"}}


def decide(client, setup, action, note):
    return client.post(f"/api/appointments/{setup['appointment'].id}/{action}", headers=setup["prof_login"],
                       json={"note": note})


@pytest.mark.parametrize("action", ["approve", "reject"])
def test_rule_r11_payment_note_is_refused_and_reported(client, db, setup, action):
    response = decide(client, setup, action, "i will charge 2000rs")
    assert response.status_code == 400
    assert "reported to the admin" in response.json()["detail"]

    db.expire_all()
    assert db.get(Appointment, setup["appointment"].id).status == "pending"  # nothing was sent
    report = db.query(Report).filter_by(appointment_id=setup["appointment"].id).one()
    assert (report.professor_id, report.reason, report.message) == (setup["professor"].id, "payment", "i will charge 2000rs")


def test_the_same_note_sent_twice_is_reported_once(client, db, setup):
    decide(client, setup, "approve", "2000 dollars i will charge")
    second = decide(client, setup, "reject", "2000 dollars i will charge")  # e.g. a double click
    assert second.status_code == 400  # still refused
    assert db.query(Report).filter_by(appointment_id=setup["appointment"].id).count() == 1


def test_after_removing_the_payment_part_the_note_is_sent(client, setup):
    decide(client, setup, "approve", "i will charge 2000rs")
    response = decide(client, setup, "approve", "See you in room 204")
    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_normal_note_creates_no_report(client, db, setup):
    decide(client, setup, "approve", "Pay attention to joins before we meet")
    assert db.query(Report).filter_by(appointment_id=setup["appointment"].id).count() == 0


# --- The admin's Reports list ---

def test_admin_sees_the_report_and_marks_it_reviewed(client, setup):
    decide(client, setup, "reject", "Fees: 500/-")
    reports = client.get("/api/admin/reports", headers=setup["admin"]).json()
    mine = next(r for r in reports if r["appointment_id"] == setup["appointment"].id)
    assert mine["professor_name"] == "Prof Pay"
    assert (mine["written_by"], mine["written_by_role"]) == ("Prof Pay", "professor")
    assert mine["context"] == "Note on request: SQL: Joins"
    assert mine["reason"] == "payment"
    assert mine["message"] == "Fees: 500/-" and mine["reviewed"] is False

    reviewed = client.post(f"/api/admin/reports/{mine['id']}/review", headers=setup["admin"])
    assert reviewed.status_code == 200 and reviewed.json()["reviewed"] is True


def test_rule_r10_only_the_admin_sees_reports(client, setup):
    for who in ("prof_login", "stu_login"):
        assert client.get("/api/admin/reports", headers=setup[who]).status_code == 403


def test_reviewing_a_missing_report_is_404(client, setup):
    assert client.post("/api/admin/reports/999999/review", headers=setup["admin"]).status_code == 404


# --- Contact details are reported too (F21, R9) ---

def test_booking_with_a_short_number_is_refused_and_reported(client, db, setup):
    body = {"professor_id": setup["professor"].id, "slot_id": setup["professor"].slots[0].id,
            "requested_date": "2030-01-14", "subject": "SQL", "topic": "Joins", "description": "9882218"}
    response = client.post("/api/appointments", headers=setup["stu_login"], json=body)
    assert response.status_code == 400
    assert "reported to the admin" in response.json()["detail"]

    report = next(r for r in client.get("/api/admin/reports", headers=setup["admin"]).json()
                  if r["written_by"] == "Test Student")
    assert report["reason"] == "contact_details" and report["written_by_role"] == "student"
    assert report["context"] == "Booking request: SQL: Joins"
    assert report["appointment_id"] is None
    assert "9882218" not in report["message"]  # the admin never sees the number itself


def test_review_with_a_partial_email_is_refused_and_reported(client, db, setup):
    setup["appointment"].status = "completed"
    db.flush()
    response = client.post("/api/reviews", headers=setup["stu_login"], json={
        "appointment_id": setup["appointment"].id, "rating": 5, "subject": "SQL", "topic": "Joins",
        "comment": "Great! ping me @yahoo.com"})
    assert response.status_code == 400
    assert db.query(Report).filter_by(appointment_id=setup["appointment"].id, reason="contact_details").count() == 1


def test_professor_note_with_a_number_is_reported_as_contact_details(client, db, setup):
    decide(client, setup, "approve", "Call me on 98 82 21 8")
    report = db.query(Report).filter_by(appointment_id=setup["appointment"].id).one()
    assert report.reason == "contact_details" and "98 82" not in report.message


def test_reviewing_a_refused_booking_report_works(client, setup):
    body = {"professor_id": setup["professor"].id, "slot_id": setup["professor"].slots[0].id,
            "requested_date": "2030-01-14", "subject": "SQL", "topic": "Joins", "description": "riya@"}
    client.post("/api/appointments", headers=setup["stu_login"], json=body)
    report = next(r for r in client.get("/api/admin/reports", headers=setup["admin"]).json()
                  if r["written_by"] == "Test Student")
    assert client.post(f"/api/admin/reports/{report['id']}/review", headers=setup["admin"]).status_code == 200
