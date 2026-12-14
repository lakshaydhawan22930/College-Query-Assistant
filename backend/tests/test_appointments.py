# Integration tests for the booking flow (F8-F11, incl. 30-minute sessions) and rules R1-R6.
from datetime import date, time, timedelta

import pytest

from app.models import Appointment, ScheduleSlot, User
from app.routers.appointments import sessions_of
from conftest import auth_header


def next_date_on(weekday: int) -> date:
    """The next date (after today) that falls on this weekday (0 = Monday)."""
    days_ahead = (weekday - date.today().weekday()) % 7 or 7
    return date.today() + timedelta(days=days_ahead)


@pytest.fixture
def world(client, make_professor, make_student):
    """One available professor with a Monday slot, one unavailable professor, two students, and their logins."""
    prof = make_professor("t_prof_a", name="Prof A", slots=[(0, "10:00", "11:00")])
    off = make_professor("t_prof_off", name="Prof Off", is_available=False, slots=[(1, "09:00", "10:00")])
    make_professor("t_prof_b", name="Prof B", slots=[(2, "09:00", "10:00")])
    make_student("t_stu1")
    make_student("t_stu2")
    return {
        "prof": prof, "off": off, "slot": prof.slots[0],
        "stu1": auth_header(client, "t_stu1"), "stu2": auth_header(client, "t_stu2"),
        "prof_login": auth_header(client, "t_prof_a"), "prof_b_login": auth_header(client, "t_prof_b"),
    }


def request_body(world, **changes):
    body = {"professor_id": world["prof"].id, "slot_id": world["slot"].id,
            "requested_date": next_date_on(0).isoformat(), "help_type": "exam",
            "subject": "Data Structures", "topic": "Recursion", "description": "Struggling with base cases"}
    return {**body, **changes}


def book(client, world, who="stu1", **changes):
    return client.post("/api/appointments", headers=world[who], json=request_body(world, **changes))


# --- F8: request ---

def test_student_books_a_slot_and_it_starts_pending(client, world):
    response = book(client, world)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending"
    assert body["professor_name"] == "Prof A"
    assert body["start_time"] == "10:00:00"
    assert body["has_review"] is False


def test_rule_r1_professor_cannot_book(client, world):
    response = client.post("/api/appointments", headers=world["prof_b_login"], json=request_body(world))
    assert response.status_code == 403


def test_rule_r3_unavailable_professor_cannot_be_booked(client, world):
    response = book(client, world, professor_id=world["off"].id, slot_id=world["off"].slots[0].id,
                    requested_date=next_date_on(1).isoformat())
    assert response.status_code == 409


def test_rule_r4_past_date_is_rejected(client, world):
    last_monday = next_date_on(0) - timedelta(days=14)
    assert book(client, world, requested_date=last_monday.isoformat()).status_code == 400


def test_rule_r4_date_must_match_the_slot_day(client, world):
    tuesday = next_date_on(1)
    response = book(client, world, requested_date=tuesday.isoformat())
    assert response.status_code == 400
    assert "day of the week" in response.json()["detail"]


def test_slot_of_another_professor_is_rejected(client, world):
    response = book(client, world, slot_id=world["off"].slots[0].id)
    assert response.status_code == 400


def test_rule_r5_same_session_and_date_cannot_be_double_booked(client, world):
    book(client, world, who="stu1")
    assert book(client, world, who="stu2").status_code == 409


# --- F8: 30-minute sessions inside a slot (the world's slot is Monday 10:00-11:00) ---

def test_no_session_chosen_means_the_first_30_minutes(client, world):
    body = book(client, world).json()
    assert (body["start_time"], body["end_time"]) == ("10:00:00", "10:30:00")


def test_two_students_book_different_sessions_of_the_same_slot(client, world):
    assert book(client, world, who="stu1", start_time="10:00").status_code == 201
    second = book(client, world, who="stu2", start_time="10:30")
    assert second.status_code == 201
    assert (second.json()["start_time"], second.json()["end_time"]) == ("10:30:00", "11:00:00")


@pytest.mark.parametrize("start", ["10:15", "11:00", "09:30"])
def test_a_time_that_isnt_one_of_the_slots_sessions_is_400(client, world, start):
    assert book(client, world, start_time=start).status_code == 400


def test_rule_r5_an_older_whole_slot_booking_blocks_every_session(client, world, db):
    whole_slot = Appointment(student_id=db.query(User).filter_by(username="t_stu1").one().id,
                             professor_id=world["prof"].id, slot_id=world["slot"].id, requested_date=next_date_on(0),
                             start_time=time(10), end_time=time(11), help_type="subject", subject="SQL", topic="Joins")
    db.add(whole_slot)
    db.flush()
    assert book(client, world, who="stu2", start_time="10:30").status_code == 409


def test_taken_lists_booked_times_only_and_skips_cancelled(client, world):
    first = book(client, world, who="stu1", start_time="10:00").json()
    book(client, world, who="stu2", start_time="10:30")
    client.post(f"/api/appointments/{first['id']}/cancel", headers=world["stu1"])
    response = client.get("/api/appointments/taken", headers=world["stu1"],
                          params={"slot_id": world["slot"].id, "date": next_date_on(0).isoformat()})
    assert response.status_code == 200
    assert response.json() == [{"start_time": "10:30:00", "end_time": "11:00:00"}]  # no names (R9)


@pytest.mark.parametrize("start, end, expected", [
    ("10:00", "12:00", ["10:00", "10:30", "11:00", "11:30"]),
    ("10:00", "11:15", ["10:00", "10:30"]),  # the leftover 15 minutes aren't bookable
    ("10:00", "10:20", ["10:00"]),  # shorter than 30 minutes: the whole slot is one session
])
def test_sessions_of_splits_a_slot_into_30_minute_sessions(start, end, expected):
    slot = ScheduleSlot(day_of_week=0, start_time=time.fromisoformat(start), end_time=time.fromisoformat(end))
    assert [s.strftime("%H:%M") for s, _ in sessions_of(slot)] == expected


def test_slot_frees_up_after_rejection(client, world):
    appointment_id = book(client, world, who="stu1").json()["id"]
    client.post(f"/api/appointments/{appointment_id}/reject", headers=world["prof_login"], json={})
    assert book(client, world, who="stu2").status_code == 201


def test_help_type_is_optional_and_defaults_to_subject(client, world):
    body = request_body(world)
    del body["help_type"]  # the booking form no longer sends it (F8)
    response = client.post("/api/appointments", headers=world["stu1"], json=body)
    assert response.status_code == 201
    assert response.json()["help_type"] == "subject"


@pytest.mark.parametrize("changes", [
    {"description": "pls revert back . my mobile number is 9993333133"},
    {"description": "mail me at student@gmail.com"},
    {"topic": "call +91 98765 43210"},
])
def test_rule_r9_contact_details_in_a_booking_are_refused(client, world, changes):
    response = book(client, world, **changes)
    assert response.status_code == 400
    assert "Please remove phone numbers" in response.json()["detail"]


def test_rule_r9_professor_note_with_contact_details_is_refused(client, world):
    appointment_id = book(client, world).json()["id"]
    response = client.post(f"/api/appointments/{appointment_id}/approve", headers=world["prof_login"],
                           json={"note": "Call me on 98765 43210"})
    assert response.status_code == 400


def test_bad_help_type_is_400(client, world):
    assert book(client, world, help_type="homework").status_code == 400


# --- F9 / F10: lists ---

def test_each_side_sees_the_right_list(client, world):
    book(client, world, who="stu1")
    assert len(client.get("/api/appointments/mine", headers=world["stu1"]).json()) == 1
    assert len(client.get("/api/appointments/mine", headers=world["stu2"]).json()) == 0
    assert len(client.get("/api/appointments/mine", headers=world["prof_login"]).json()) == 1
    assert len(client.get("/api/appointments/mine", headers=world["prof_b_login"]).json()) == 0


# --- F10 / F11: approve, reject, complete (R2, R6) ---

def test_full_flow_pending_approved_completed(client, world):
    appointment_id = book(client, world).json()["id"]
    approved = client.post(f"/api/appointments/{appointment_id}/approve", headers=world["prof_login"],
                           json={"note": "Bring your notes"})
    assert approved.json()["status"] == "approved"
    assert approved.json()["professor_note"] == "Bring your notes"
    completed = client.post(f"/api/appointments/{appointment_id}/complete", headers=world["prof_login"])
    assert completed.json()["status"] == "completed"


def test_rule_r2_other_professor_cannot_approve(client, world):
    appointment_id = book(client, world).json()["id"]
    response = client.post(f"/api/appointments/{appointment_id}/approve", headers=world["prof_b_login"], json={})
    assert response.status_code == 403


def test_rule_r2_student_cannot_approve(client, world):
    appointment_id = book(client, world).json()["id"]
    response = client.post(f"/api/appointments/{appointment_id}/approve", headers=world["stu1"], json={})
    assert response.status_code == 403


def test_rule_r6_cannot_complete_a_pending_request(client, world):
    appointment_id = book(client, world).json()["id"]
    response = client.post(f"/api/appointments/{appointment_id}/complete", headers=world["prof_login"])
    assert response.status_code == 409


def test_rule_r6_cannot_approve_after_rejecting(client, world):
    appointment_id = book(client, world).json()["id"]
    client.post(f"/api/appointments/{appointment_id}/reject", headers=world["prof_login"], json={})
    response = client.post(f"/api/appointments/{appointment_id}/approve", headers=world["prof_login"], json={})
    assert response.status_code == 409


# --- F9: cancel ---

def test_student_cancels_a_pending_request(client, world):
    appointment_id = book(client, world).json()["id"]
    response = client.post(f"/api/appointments/{appointment_id}/cancel", headers=world["stu1"])
    assert response.json()["status"] == "cancelled"


def test_student_cannot_cancel_someone_elses_request(client, world):
    appointment_id = book(client, world, who="stu1").json()["id"]
    assert client.post(f"/api/appointments/{appointment_id}/cancel", headers=world["stu2"]).status_code == 403


def test_cannot_cancel_after_approval(client, world):
    appointment_id = book(client, world).json()["id"]
    client.post(f"/api/appointments/{appointment_id}/approve", headers=world["prof_login"], json={})
    assert client.post(f"/api/appointments/{appointment_id}/cancel", headers=world["stu1"]).status_code == 409


def test_missing_appointment_is_404(client, world):
    assert client.post("/api/appointments/999999/cancel", headers=world["stu1"]).status_code == 404


# --- F9: clear past appointments (hidden for the student only) ---

def ids_in_list(client, headers):
    return [a["id"] for a in client.get("/api/appointments/mine", headers=headers).json()]


def test_student_clears_a_past_appointment_and_only_they_stop_seeing_it(client, world):
    appointment_id = book(client, world).json()["id"]
    client.post(f"/api/appointments/{appointment_id}/reject", headers=world["prof_login"], json={})
    assert client.post(f"/api/appointments/{appointment_id}/clear", headers=world["stu1"]).status_code == 204
    assert appointment_id not in ids_in_list(client, world["stu1"])
    assert appointment_id in ids_in_list(client, world["prof_login"])  # the professor still has it


def test_a_pending_appointment_cannot_be_cleared(client, world):
    appointment_id = book(client, world).json()["id"]
    assert client.post(f"/api/appointments/{appointment_id}/clear", headers=world["stu1"]).status_code == 409


def test_student_cannot_clear_someone_elses_appointment(client, world):
    appointment_id = book(client, world, who="stu1").json()["id"]
    client.post(f"/api/appointments/{appointment_id}/cancel", headers=world["stu1"])
    assert client.post(f"/api/appointments/{appointment_id}/clear", headers=world["stu2"]).status_code == 403


def test_clear_all_hides_past_appointments_but_keeps_upcoming_ones(client, world):
    past_id = book(client, world, start_time="10:00").json()["id"]
    client.post(f"/api/appointments/{past_id}/cancel", headers=world["stu1"])
    pending_id = book(client, world, start_time="10:30").json()["id"]
    response = client.post("/api/appointments/clear-past", headers=world["stu1"])
    assert response.json() == {"cleared": 1}
    assert ids_in_list(client, world["stu1"]) == [pending_id]


def test_professor_cannot_clear(client, world):
    assert client.post("/api/appointments/clear-past", headers=world["prof_login"]).status_code == 403
