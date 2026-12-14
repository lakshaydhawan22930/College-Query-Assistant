# Routes for browsing professors (F4, F5) and for professors editing their own profile and schedule (F6, F7).
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user, require_role
from app.db import get_db
from app.models import Appointment, Professor, Review, ScheduleSlot, User
from app.schemas import ProfessorOut, ProfessorUpdate, SlotIn, SlotOut

router = APIRouter(prefix="/api/professors", tags=["professors"])


def rating_stats(db: Session, professor_ids: list[int]) -> dict[int, tuple[float, int]]:
    """Average rating and number of reviews for each professor (one query for all of them)."""
    if not professor_ids:
        return {}
    rows = (db.query(Review.professor_id, func.avg(Review.rating), func.count(Review.id))
            .filter(Review.professor_id.in_(professor_ids))
            .group_by(Review.professor_id).all())
    return {professor_id: (round(float(average), 1), count) for professor_id, average, count in rows}


def to_professor_out(professor: Professor, stats: dict) -> ProfessorOut:
    result = ProfessorOut.model_validate(professor)
    # Always show the week in order (Monday first), even for slots added in this same request
    result.slots.sort(key=lambda slot: (slot.day_of_week, slot.start_time))
    result.average_rating, result.review_count = stats.get(professor.id, (None, 0))
    return result


def my_professor_profile(user: User) -> Professor:
    if user.professor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Your professor profile is missing")
    return user.professor


# --- Browsing (any logged-in user) ---

@router.get("", response_model=list[ProfessorOut])
def list_professors(department: str | None = None, language: str | None = None,
                    available: bool | None = None, q: str | None = None,
                    db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """F4: all professors, optionally filtered. Available professors come first."""
    query = db.query(Professor).options(selectinload(Professor.slots))
    if department:
        query = query.filter(Professor.department == department)
    if language:
        query = query.filter(Professor.languages.any(language))
    if available is not None:
        query = query.filter(Professor.is_available == available)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(or_(Professor.name.ilike(pattern), Professor.specialization.ilike(pattern)))

    professors = query.order_by(Professor.is_available.desc(), Professor.name).all()
    stats = rating_stats(db, [p.id for p in professors])
    return [to_professor_out(p, stats) for p in professors]


@router.get("/{professor_id}", response_model=ProfessorOut)
def get_professor(professor_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """F5: one professor with their weekly schedule and rating."""
    professor = db.get(Professor, professor_id)
    if professor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Professor not found")
    return to_professor_out(professor, rating_stats(db, [professor.id]))


# --- A professor managing their own profile (professors only) ---

@router.put("/me", response_model=ProfessorOut)
def update_my_profile(body: ProfessorUpdate, db: Session = Depends(get_db),
                      user: User = Depends(require_role("professor"))):
    """F6: change any profile field that was sent; every change is saved straight to the database."""
    professor = my_professor_profile(user)
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(professor, field, value)
    if body.name:
        user.full_name = body.name  # the login account shows the same name (top bar, requests)
    db.commit()
    db.refresh(professor)
    return to_professor_out(professor, rating_stats(db, [professor.id]))


@router.post("/me/slots", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
def add_my_slot(body: SlotIn, db: Session = Depends(get_db), user: User = Depends(require_role("professor"))):
    """F7: add a weekly slot. Slots on the same day may not overlap."""
    return add_slot(db, my_professor_profile(user), body)


def check_no_overlap(existing_slots, new_slot: SlotIn, ignore_id: int | None = None) -> None:
    """F7: slots on the same day may not overlap (409). ignore_id skips the slot being edited."""
    for slot in existing_slots:
        if slot.id is not None and slot.id == ignore_id:
            continue
        same_day = slot.day_of_week == new_slot.day_of_week
        overlaps = new_slot.start_time < slot.end_time and new_slot.end_time > slot.start_time
        if same_day and overlaps:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This slot overlaps one already there")


def add_slot(db: Session, professor: Professor, body: SlotIn) -> ScheduleSlot:
    """Saves a new weekly slot for a professor (used by the professor, F7, and by the admin, F20)."""
    check_no_overlap(professor.slots, body)
    slot = ScheduleSlot(professor_id=professor.id, **body.model_dump())
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


def unused_slot(db: Session, professor: Professor, slot_id: int, action: str) -> ScheduleSlot:
    """The professor's slot, if it has no appointments yet. Booked slots can't change: bookings depend on them."""
    slot = db.get(ScheduleSlot, slot_id)
    if slot is None or slot.professor_id != professor.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Slot not found")
    if db.query(Appointment).filter_by(slot_id=slot.id).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail=f"This slot has appointments, so it can't be {action}")
    return slot


def change_slot(db: Session, professor: Professor, slot_id: int, body: SlotIn) -> ScheduleSlot:
    """F20: new day or times for an unused slot (no overlap with the professor's other slots)."""
    slot = unused_slot(db, professor, slot_id, "changed")
    check_no_overlap(professor.slots, body, ignore_id=slot.id)
    for field, value in body.model_dump().items():
        setattr(slot, field, value)
    db.commit()
    db.refresh(slot)
    return slot


def remove_slot(db: Session, professor: Professor, slot_id: int) -> None:
    """F7/F20: delete an unused slot."""
    db.delete(unused_slot(db, professor, slot_id, "removed"))
    db.commit()


@router.delete("/me/slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_slot(slot_id: int, db: Session = Depends(get_db), user: User = Depends(require_role("professor"))):
    """F7: remove one of your own slots (not one that already has appointments)."""
    remove_slot(db, my_professor_profile(user), slot_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
