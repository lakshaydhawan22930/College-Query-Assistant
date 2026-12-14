# Routes for reviews: a student rates a completed appointment (F12), and anyone logged in reads a professor's reviews (F13).
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user, require_role
from app.db import get_db
from app.models import Appointment, Professor, Review, User
from app.reports import check_text
from app.schemas import ReviewCreate, ReviewOut

router = APIRouter(prefix="/api", tags=["reviews"])

ALREADY_REVIEWED = "You have already reviewed this appointment"


def error(code: int, message: str) -> HTTPException:
    return HTTPException(status_code=code, detail=message)


def to_out(review: Review) -> ReviewOut:
    return ReviewOut(
        id=review.id, appointment_id=review.appointment_id, professor_id=review.professor_id,
        rating=review.rating, subject=review.subject, topic=review.topic, comment=review.comment,
        student_name=review.student.full_name, created_at=review.created_at,
    )


@router.post("/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(body: ReviewCreate, db: Session = Depends(get_db),
                  student: User = Depends(require_role("student"))):
    """F12: rules R1 (students only) and R7 (own completed appointment, only one review)."""
    appointment = db.get(Appointment, body.appointment_id)
    if appointment is None:
        raise error(404, "Appointment not found")
    if appointment.student_id != student.id:
        raise error(403, "This isn't your appointment")
    # R9 (F21): contact details are refused and reported to the admin
    check_text(db, [body.subject, body.topic, body.comment], writer=student, professor=appointment.professor,
               context=f"Review of {appointment.subject}: {appointment.topic}", student_name=student.full_name,
               subject=body.subject, topic=body.topic, session_date=appointment.requested_date,
               appointment=appointment)
    if appointment.status != "completed":
        raise error(409, "You can review a session only after the professor marks it completed")
    if appointment.review is not None:
        raise error(409, ALREADY_REVIEWED)

    review = Review(student_id=student.id, professor_id=appointment.professor_id,
                    **body.model_dump())
    review.comment = review.comment or None  # an empty comment is saved as "no comment"
    db.add(review)
    try:
        db.commit()
    except IntegrityError:  # the same review sent twice at the same moment (database rule R7)
        db.rollback()
        raise error(409, ALREADY_REVIEWED)
    db.refresh(review)
    return to_out(review)


@router.get("/professors/{professor_id}/reviews", response_model=list[ReviewOut])
def list_reviews(professor_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """F13: a professor's reviews, newest first."""
    if db.get(Professor, professor_id) is None:
        raise error(404, "Professor not found")
    reviews = (db.query(Review).options(joinedload(Review.student))
               .filter(Review.professor_id == professor_id)
               .order_by(Review.created_at.desc(), Review.id.desc()).all())
    return [to_out(r) for r in reviews]
