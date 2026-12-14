# Routes for the booking flow: students request, cancel and clear past ones (F8, F9); professors approve, reject, complete (F10, F11, F21).
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.activity import log_event
from app.auth import get_current_user, require_role
from app.db import get_db
from app.models import Appointment, Professor, ScheduleSlot, User
from app.reports import check_text
from app.schemas import AppointmentCreate, AppointmentOut, BusyTime, DecisionIn

router = APIRouter(prefix="/api/appointments", tags=["appointments"])

# Rule R6: which status an appointment must be in before each action
ALLOWED_FROM = {"cancel": "pending", "approve": "pending", "reject": "pending", "complete": "approved"}
NEW_STATUS = {"cancel": "cancelled", "approve": "approved", "reject": "rejected", "complete": "completed"}
ACTIVE = ["pending", "approved"]  # statuses that hold a session (R5)
PAST = ["completed", "rejected", "cancelled"]  # statuses a student can clear from their list (F9)
SESSION_MINUTES = 30
SLOT_TAKEN = "That session is already booked on this date. Please choose another time or date."


def error(code: int, message: str) -> HTTPException:
    return HTTPException(status_code=code, detail=message)


def sessions_of(slot: ScheduleSlot) -> list[tuple[time, time]]:
    """F8: the 30-minute sessions inside a slot, e.g. 10:00-11:00 -> [(10:00, 10:30), (10:30, 11:00)].
    Leftover minutes are dropped; a slot shorter than 30 minutes is one session."""
    start, end = (datetime.combine(date.min, t) for t in (slot.start_time, slot.end_time))
    step = timedelta(minutes=SESSION_MINUTES)
    sessions = []
    while start + step <= end:
        sessions.append((start.time(), (start + step).time()))
        start += step
    return sessions or [(slot.start_time, slot.end_time)]


def busy_times(db: Session, slot_id: int, on: date) -> list[Appointment]:
    """Active bookings in a slot on a date (R5)."""
    return (db.query(Appointment)
            .filter(Appointment.slot_id == slot_id, Appointment.requested_date == on,
                    Appointment.status.in_(ACTIVE)).all())


def to_out(appointment: Appointment) -> AppointmentOut:
    return AppointmentOut(
        id=appointment.id, status=appointment.status, requested_date=appointment.requested_date,
        day_of_week=appointment.slot.day_of_week, start_time=appointment.start_time,
        end_time=appointment.end_time, help_type=appointment.help_type, subject=appointment.subject,
        topic=appointment.topic, description=appointment.description or "",
        professor_note=appointment.professor_note, professor_id=appointment.professor_id,
        professor_name=appointment.professor.name, professor_department=appointment.professor.department,
        student_id=appointment.student_id, student_name=appointment.student.full_name,
        has_review=appointment.review is not None, created_at=appointment.created_at,
    )


def load_appointment(db: Session, appointment_id: int) -> Appointment:
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise error(404, "Appointment not found")
    return appointment


def change_status(db: Session, appointment: Appointment, action: str, note: str | None = None) -> AppointmentOut:
    """Applies one step of the status flow (R6), or explains why it isn't allowed."""
    if appointment.status != ALLOWED_FROM[action]:
        raise error(409, f"You can't {action} an appointment that is {appointment.status}")
    appointment.status = NEW_STATUS[action]
    if note:
        appointment.professor_note = note
    log_event(db, NEW_STATUS[action], appointment, note)  # F22: e.g. "approved", with the note
    db.commit()
    db.refresh(appointment)
    return to_out(appointment)


# --- Student: request (F8) ---

@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def request_appointment(body: AppointmentCreate, db: Session = Depends(get_db),
                        student: User = Depends(require_role("student"))):
    """F8: rules R1 (students only), R3 (available), R4 (valid date and session), R5 (no double-booking)."""
    professor = db.get(Professor, body.professor_id)
    if professor is None:
        raise error(404, "Professor not found")
    # R9 (F21): contact details are refused and reported to the admin
    check_text(db, [body.subject, body.topic, body.description], writer=student, professor=professor,
               context=f"Booking request: {body.subject}: {body.topic}", student_name=student.full_name,
               subject=body.subject, topic=body.topic, session_date=body.requested_date)
    if not professor.is_available:
        raise error(409, "This professor isn't taking requests right now")

    slot = db.get(ScheduleSlot, body.slot_id)
    if slot is None or slot.professor_id != professor.id:
        raise error(400, "Please choose one of this professor's time slots")
    if body.requested_date < date.today():
        raise error(400, "The date can't be in the past")
    if body.requested_date.weekday() != slot.day_of_week:  # Python: Monday = 0, same as our slots
        raise error(400, "The date must fall on the slot's day of the week")

    sessions = dict(sessions_of(slot))  # start -> end
    start = body.start_time or next(iter(sessions))
    if start not in sessions:
        raise error(400, "Please choose one of the 30-minute sessions in this slot")
    end = sessions[start]
    if body.requested_date == date.today() and start <= datetime.now().time():
        raise error(400, "That session has already started. Please choose a later time.")
    # R5: any overlap counts, so an older booking of the whole slot still blocks every session in it
    if any(start < other.end_time and end > other.start_time for other in busy_times(db, slot.id, body.requested_date)):
        raise error(409, SLOT_TAKEN)

    appointment = Appointment(student_id=student.id, status="pending", start_time=start, end_time=end,
                              **body.model_dump(exclude={"start_time"}))
    db.add(appointment)
    try:
        db.flush()  # gives the appointment its id (and runs the double-booking safety net) before logging it
        log_event(db, "requested", appointment, appointment.description)
        db.commit()
    except IntegrityError:  # two students booking the same session at the same moment (database rule R5)
        db.rollback()
        raise error(409, SLOT_TAKEN)
    db.refresh(appointment)
    return to_out(appointment)


@router.get("/taken", response_model=list[BusyTime])
def taken_sessions(slot_id: int, on: date = Query(alias="date"), db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    """F8: the booked times in a slot on a date, so the form can grey them out. Times only, no names."""
    return [BusyTime(start_time=a.start_time, end_time=a.end_time) for a in busy_times(db, slot_id, on)]


# --- Both roles: my list (F9, F10) ---

@router.get("/mine", response_model=list[AppointmentOut])
def my_appointments(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Students see their own requests; professors see requests made to them. Pending first, then by date."""
    query = db.query(Appointment).options(
        joinedload(Appointment.slot), joinedload(Appointment.professor),
        joinedload(Appointment.student), joinedload(Appointment.review))
    if user.role == "professor":
        if user.professor is None:
            return []
        query = query.filter(Appointment.professor_id == user.professor.id)
    else:
        query = query.filter(Appointment.student_id == user.id, Appointment.cleared_by_student.is_(False))

    pending_first = case((Appointment.status == "pending", 0), (Appointment.status == "approved", 1), else_=2)
    appointments = query.order_by(pending_first, Appointment.requested_date, Appointment.id).all()
    return [to_out(a) for a in appointments]


# --- Student: cancel (F9) ---

@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel(appointment_id: int, db: Session = Depends(get_db), student: User = Depends(require_role("student"))):
    appointment = load_appointment(db, appointment_id)
    if appointment.student_id != student.id:
        raise error(403, "This isn't your appointment")
    return change_status(db, appointment, "cancel")


# --- Student: clear past appointments from my list (F9). Hidden for the student only; nothing is deleted ---

@router.post("/clear-past")
def clear_all_past(db: Session = Depends(get_db), student: User = Depends(require_role("student"))):
    cleared = (db.query(Appointment)
               .filter(Appointment.student_id == student.id, Appointment.status.in_(PAST),
                       Appointment.cleared_by_student.is_(False))
               .update({Appointment.cleared_by_student: True}, synchronize_session=False))
    db.commit()
    return {"cleared": cleared}


@router.post("/{appointment_id}/clear", status_code=status.HTTP_204_NO_CONTENT)
def clear_one(appointment_id: int, db: Session = Depends(get_db), student: User = Depends(require_role("student"))):
    appointment = load_appointment(db, appointment_id)
    if appointment.student_id != student.id:
        raise error(403, "This isn't your appointment")
    if appointment.status not in PAST:
        raise error(409, f"Only past appointments can be cleared, and this one is {appointment.status}")
    appointment.cleared_by_student = True
    db.commit()


# --- Professor: approve / reject / complete (F10, F11, rule R2) ---

def own_appointment(db: Session, appointment_id: int, professor_user: User) -> Appointment:
    appointment = load_appointment(db, appointment_id)
    if professor_user.professor is None or appointment.professor_id != professor_user.professor.id:
        raise error(403, "This request was made to another professor")
    return appointment


def check_note(db: Session, appointment: Appointment, professor_user: User, note: str | None) -> None:
    """R9/R11 (F21): a note with contact details or a payment request is refused and reported to the admin."""
    check_text(db, [note], writer=professor_user, professor=appointment.professor,
               context=f"Note on request: {appointment.subject}: {appointment.topic}",
               student_name=appointment.student.full_name, subject=appointment.subject, topic=appointment.topic,
               session_date=appointment.requested_date, appointment=appointment, check_payment=True)


@router.post("/{appointment_id}/approve", response_model=AppointmentOut)
def approve(appointment_id: int, body: DecisionIn | None = None, db: Session = Depends(get_db),
            professor: User = Depends(require_role("professor"))):
    note = body.note if body else None
    appointment = own_appointment(db, appointment_id, professor)
    check_note(db, appointment, professor, note)
    return change_status(db, appointment, "approve", note)


@router.post("/{appointment_id}/reject", response_model=AppointmentOut)
def reject(appointment_id: int, body: DecisionIn | None = None, db: Session = Depends(get_db),
           professor: User = Depends(require_role("professor"))):
    note = body.note if body else None
    appointment = own_appointment(db, appointment_id, professor)
    check_note(db, appointment, professor, note)
    return change_status(db, appointment, "reject", note)


@router.post("/{appointment_id}/complete", response_model=AppointmentOut)
def complete(appointment_id: int, db: Session = Depends(get_db), professor: User = Depends(require_role("professor"))):
    return change_status(db, own_appointment(db, appointment_id, professor), "complete")
