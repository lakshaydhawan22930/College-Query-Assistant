# Integration tests for reviews (F12, F13), rule R7 and the average rating on professor pages.
from datetime import date, time, timedelta

import pytest

from app.models import Appointment
from conftest import auth_header


@pytest.fixture
def world(client, db, make_professor, make_student):
    """One professor, two students, and appointments for student 1 in each status that matters."""
    prof = make_professor("t_prof_r", name="Prof R", slots=[(0, "10:00", "11:00")])
    other_prof = make_professor("t_prof_other", name="Prof Other")
    stu1 = make_student("t_stu_r1")
    make_student("t_stu_r2")

    def appointment(status, days_ago):
        appt = Appointment(student_id=stu1.id, professor_id=prof.id, slot_id=prof.slots[0].id,
                           requested_date=date.today() - timedelta(days=days_ago),
                           start_time=time(10), end_time=time(10, 30), help_type="subject",
                           subject="Algorithms", topic="Sorting", status=status)
        db.add(appt)
        db.flush()
        return appt

    return {
        "prof": prof, "other_prof": other_prof,
        "completed": appointment("completed", 7), "completed_2": appointment("completed", 14),
        "approved": appointment("approved", 21), "pending": appointment("pending", 28),
        "stu1": auth_header(client, "t_stu_r1"), "stu2": auth_header(client, "t_stu_r2"),
        "prof_login": auth_header(client, "t_prof_r"),
    }


def review(client, world, appointment="completed", who="stu1", **changes):
    body = {"appointment_id": world[appointment].id, "rating": 4, "subject": "Algorithms",
            "topic": "Sorting", "comment": "Clear explanations"}
    return client.post("/api/reviews", headers=world[who], json={**body, **changes})


def professor_rating(client, world):
    body = client.get(f"/api/professors/{world['prof'].id}", headers=world["stu1"]).json()
    return body["average_rating"], body["review_count"]


# --- F12: create ---

def test_student_reviews_a_completed_appointment(client, world):
    response = review(client, world)
    assert response.status_code == 201
    body = response.json()
    assert body["rating"] == 4
    assert body["professor_id"] == world["prof"].id
    assert body["student_name"] == "Test Student"


def test_appointment_shows_has_review_after_reviewing(client, world):
    review(client, world)
    mine = client.get("/api/appointments/mine", headers=world["stu1"]).json()
    reviewed = next(a for a in mine if a["id"] == world["completed"].id)
    assert reviewed["has_review"] is True


def test_comment_is_optional(client, world):
    response = review(client, world, comment=None)
    assert response.status_code == 201
    assert response.json()["comment"] is None


def test_rule_r1_professor_cannot_review(client, world):
    assert review(client, world, who="prof_login").status_code == 403


def test_rule_r7_cannot_review_someone_elses_appointment(client, world):
    assert review(client, world, who="stu2").status_code == 403


@pytest.mark.parametrize("status", ["approved", "pending"])
def test_rule_r7_cannot_review_before_completed(client, world, status):
    response = review(client, world, appointment=status)
    assert response.status_code == 409
    assert "completed" in response.json()["detail"]


def test_rule_r7_only_one_review_per_appointment(client, world):
    assert review(client, world).status_code == 201
    second = review(client, world, rating=1)
    assert second.status_code == 409
    assert "already reviewed" in second.json()["detail"]


def test_missing_appointment_is_404(client, world):
    response = client.post("/api/reviews", headers=world["stu1"],
                           json={"appointment_id": 999999, "rating": 5, "subject": "A", "topic": "B"})
    assert response.status_code == 404


@pytest.mark.parametrize("rating", [0, 6])
def test_rating_must_be_between_1_and_5(client, world, rating):
    assert review(client, world, rating=rating).status_code == 400


def test_rule_r9_review_comment_with_contact_details_is_refused(client, world):
    response = review(client, world, comment="Great! Reach me at riya@gmail.com or 9876543210")
    assert response.status_code == 400
    assert "Please remove phone numbers" in response.json()["detail"]


def test_comment_longer_than_500_characters_is_rejected(client, world):
    assert review(client, world, comment="x" * 501).status_code == 400


def test_review_needs_a_login(client, world):
    response = client.post("/api/reviews", json={"appointment_id": world["completed"].id, "rating": 5,
                                                 "subject": "A", "topic": "B"})
    assert response.status_code == 401


# --- F13: list, and the average rating on the professor pages ---

def test_reviews_are_listed_newest_first(client, world):
    first = review(client, world, appointment="completed", rating=5).json()
    second = review(client, world, appointment="completed_2", rating=2).json()
    response = client.get(f"/api/professors/{world['prof'].id}/reviews", headers=world["stu2"])
    assert response.status_code == 200
    assert [r["id"] for r in response.json()] == [second["id"], first["id"]]


def test_professor_with_no_reviews_has_an_empty_list(client, world):
    response = client.get(f"/api/professors/{world['other_prof'].id}/reviews", headers=world["stu1"])
    assert response.json() == []


def test_reviews_of_missing_professor_is_404(client, world):
    assert client.get("/api/professors/999999/reviews", headers=world["stu1"]).status_code == 404


def test_average_rating_changes_after_a_review(client, world):
    assert professor_rating(client, world) == (None, 0)
    review(client, world, appointment="completed", rating=5)
    assert professor_rating(client, world) == (5.0, 1)
    review(client, world, appointment="completed_2", rating=2)
    assert professor_rating(client, world) == (3.5, 2)


def test_average_rating_shows_in_the_professor_list(client, world):
    review(client, world, rating=3)
    professors = client.get("/api/professors", headers=world["stu1"]).json()
    listed = next(p for p in professors if p["id"] == world["prof"].id)
    assert (listed["average_rating"], listed["review_count"]) == (3.0, 1)
