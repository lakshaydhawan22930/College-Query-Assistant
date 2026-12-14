# Integration tests: the real PostgreSQL tables accept good data and reject data that breaks the spec rules.
from datetime import date, time

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Appointment, Professor, Review, ScheduleSlot, User
from app.passwords import hash_password


@pytest.fixture
def people(db):
    """A fresh student, professor and slot for each test (rolled back afterwards)."""
    student = User(username="test_student", full_name="Test Student", role="student", password_hash=hash_password("x"))
    prof_user = User(username="test_prof", full_name="Test Prof", role="professor", password_hash=hash_password("x"))
    professor = Professor(user=prof_user, name="Test Prof", qualification="PhD", specialization="Testing",
                          department="Computer Science", languages=["English"])
    slot = ScheduleSlot(professor=professor, day_of_week=0, start_time=time(10), end_time=time(11))
    db.add_all([student, professor, slot])
    db.flush()
    return student, professor, slot


def make_appointment(student, professor, slot, status="pending"):
    return Appointment(student_id=student.id, professor_id=professor.id, slot_id=slot.id,
                       requested_date=date(2030, 1, 7), start_time=time(10), end_time=time(10, 30),
                       help_type="exam", subject="DSA", topic="Recursion", description="Help please", status=status)


def must_be_rejected(db, row):
    """Adds a row and checks the database refuses it."""
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.add(row)
            db.flush()


def test_valid_appointment_is_saved_as_pending(db, people):
    appointment = make_appointment(*people)
    db.add(appointment)
    db.flush()
    assert appointment.id is not None
    assert appointment.status == "pending"


def test_unknown_role_is_rejected(db):
    must_be_rejected(db, User(username="hacker", full_name="X", role="superuser", password_hash="x"))


def test_duplicate_username_is_rejected(db, people):
    must_be_rejected(db, User(username="test_student", full_name="Copy", role="student", password_hash="x"))


def test_slot_ending_before_it_starts_is_rejected(db, people):
    _, professor, _ = people
    must_be_rejected(db, ScheduleSlot(professor_id=professor.id, day_of_week=1, start_time=time(12), end_time=time(11)))


def test_unknown_status_is_rejected(db, people):
    must_be_rejected(db, make_appointment(*people, status="maybe"))


def test_rule_r5_double_booking_is_rejected(db, people):
    db.add(make_appointment(*people))
    db.flush()
    must_be_rejected(db, make_appointment(*people))


def test_slot_can_be_booked_again_after_a_cancellation(db, people):
    db.add(make_appointment(*people, status="cancelled"))
    db.add(make_appointment(*people))
    db.flush()  # no error: cancelled bookings don't block the slot


def test_rating_outside_1_to_5_is_rejected(db, people):
    student, professor, _ = people
    appointment = make_appointment(*people, status="completed")
    db.add(appointment)
    db.flush()
    must_be_rejected(db, Review(appointment_id=appointment.id, student_id=student.id, professor_id=professor.id,
                                rating=6, subject="DSA", topic="Recursion"))


def test_rule_r7_second_review_for_same_appointment_is_rejected(db, people):
    student, professor, _ = people
    appointment = make_appointment(*people, status="completed")
    db.add(appointment)
    db.flush()
    review = dict(appointment_id=appointment.id, student_id=student.id, professor_id=professor.id,
                  rating=5, subject="DSA", topic="Recursion")
    db.add(Review(**review))
    db.flush()
    must_be_rejected(db, Review(**review))


def test_tables_live_in_the_app_schema_not_public(db):
    from app import config
    assert User.__table__.schema == config.DB_SCHEMA
    assert config.DB_SCHEMA != "public"
