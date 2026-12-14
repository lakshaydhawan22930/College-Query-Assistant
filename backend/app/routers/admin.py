# Routes for the admin (F17-F22, rule R10): manage professors and slots, reset passwords, reports, log history.
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.auth import require_role
from app.db import get_db
from app.activity import log_entry
from app.models import ActivityLog, Appointment, Professor, Report, ScheduleSlot, User
from app.passwords import hash_password
from app.routers.professors import add_slot, change_slot, check_no_overlap, remove_slot, to_professor_out
from app.schemas import (
    AdminProfessorCreate, AdminProfessorOut, LogEntryOut, PasswordResetIn, ReportOut, SlotIn, SlotOut,
)

# Every route here needs the admin (R10), so the check is set once for the whole router
router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_role("admin"))])

USERNAME_TAKEN = "That username is already taken"


def to_admin_out(professor: Professor) -> AdminProfessorOut:
    profile = to_professor_out(professor, {})
    return AdminProfessorOut(**profile.model_dump(), username=professor.user.username,
                             login_role=professor.user.role)


def find_professor(db: Session, professor_id: int) -> Professor:
    professor = db.get(Professor, professor_id)
    if professor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Professor not found")
    return professor


@router.get("/professors", response_model=list[AdminProfessorOut])
def list_professors(db: Session = Depends(get_db)):
    """Every professor with the login they belong to, A to Z."""
    professors = (db.query(Professor).options(joinedload(Professor.user), selectinload(Professor.slots))
                  .order_by(Professor.name).all())
    return [to_admin_out(p) for p in professors]


@router.post("/professors", response_model=AdminProfessorOut, status_code=status.HTTP_201_CREATED)
def add_professor(body: AdminProfessorCreate, db: Session = Depends(get_db)):
    """F17: creates the login and the profile together (correctly linked), plus any first slots."""
    if db.query(User).filter_by(username=body.username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=USERNAME_TAKEN)

    professor = Professor(
        user=User(username=body.username, full_name=body.name, role="professor",
                  password_hash=hash_password(body.password)),
        name=body.name, qualification=body.qualification, specialization=body.specialization,
        department=body.department, languages=body.languages, is_available=body.is_available,
    )
    for new_slot in body.slots:
        check_no_overlap(professor.slots, new_slot)  # the first slots can't overlap each other either
        professor.slots.append(ScheduleSlot(**new_slot.model_dump()))

    db.add(professor)
    try:
        db.commit()
    except IntegrityError:  # the same username added twice at the same moment
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=USERNAME_TAKEN)
    db.refresh(professor)
    return to_admin_out(professor)


@router.delete("/professors/{professor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_professor(professor_id: int, db: Session = Depends(get_db)):
    """F18: appointments first (their reviews go with them), then the login, which removes the profile and slots.
    Appointments must go first: the database won't remove a slot that an appointment still uses."""
    professor = find_professor(db, professor_id)
    login = professor.user

    db.query(Appointment).filter_by(professor_id=professor.id).delete()
    if login.role == "professor":
        db.query(User).filter_by(id=login.id).delete()  # the database also removes the profile, slots and reviews
    else:
        # A profile linked to someone else's login by mistake: remove only the profile, never that person's account
        db.query(Professor).filter_by(id=professor.id).delete()
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/professors/{professor_id}/password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(professor_id: int, body: PasswordResetIn, db: Session = Depends(get_db)):
    """F19: gives the professor a new password (stored only as a bcrypt hash, rule R8)."""
    login = find_professor(db, professor_id).user
    if login.role != "professor":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="This profile is linked to a non-professor login. Delete it and add it again.")
    login.password_hash = hash_password(body.password)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/professors/{professor_id}/slots", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
def add_professor_slot(professor_id: int, body: SlotIn, db: Session = Depends(get_db)):
    """F20: same rule as a professor adding their own slot (no overlaps on the same day)."""
    return add_slot(db, find_professor(db, professor_id), body)


@router.put("/professors/{professor_id}/slots/{slot_id}", response_model=SlotOut)
def edit_professor_slot(professor_id: int, slot_id: int, body: SlotIn, db: Session = Depends(get_db)):
    """F20: change a slot's day or times (not if it already has appointments; no overlaps)."""
    return change_slot(db, find_professor(db, professor_id), slot_id, body)


@router.delete("/professors/{professor_id}/slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_professor_slot(professor_id: int, slot_id: int, db: Session = Depends(get_db)):
    """F20: remove a slot (not if it already has appointments)."""
    remove_slot(db, find_professor(db, professor_id), slot_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Reports: notes refused for asking students for payment (F21, rule R11) ---

def to_report_out(report: Report) -> ReportOut:
    # Reports from before students could be reported have no writer saved: those were professors' notes
    writer = report.user
    appointment = report.appointment
    context = report.context or (f"Note on request: {appointment.subject}: {appointment.topic}" if appointment else "")
    return ReportOut(
        id=report.id, reason=report.reason, message=report.message, reviewed=report.reviewed,
        created_at=report.created_at, professor_id=report.professor_id, professor_name=report.professor.name,
        written_by=writer.full_name if writer else report.professor.name,
        written_by_role=writer.role if writer else "professor",
        context=context, appointment_id=report.appointment_id,
    )


def log_report_reviewed(db: Session, report: Report) -> None:
    """F22: adds "report reviewed" to the log history."""
    appointment = report.appointment
    if appointment:
        student, subject, topic, day = (appointment.student.full_name, appointment.subject, appointment.topic,
                                        appointment.requested_date)
    else:
        # A refused booking has no request yet: describe it from the report itself
        student, subject, topic, day = report.user.full_name, report.context or "", "", report.created_at.date()
    log_entry(db, "report_reviewed", professor_name=report.professor.name, student_name=student, subject=subject,
              topic=topic, session_date=day, appointment_id=report.appointment_id, detail=report.message)


@router.get("/reports", response_model=list[ReportOut])
def list_reports(db: Session = Depends(get_db)):
    """F21: not-yet-reviewed reports first, then newest first."""
    reports = (db.query(Report)
               .options(joinedload(Report.professor), joinedload(Report.appointment), joinedload(Report.user))
               .order_by(Report.reviewed, Report.created_at.desc(), Report.id.desc()).all())
    return [to_report_out(r) for r in reports]


@router.post("/reports/{report_id}/review", response_model=ReportOut)
def mark_report_reviewed(report_id: int, db: Session = Depends(get_db)):
    """F21: the admin has looked at this report."""
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    if not report.reviewed:
        report.reviewed = True
        log_report_reviewed(db, report)  # F22
    db.commit()
    db.refresh(report)
    return to_report_out(report)


# --- Log history (F22) ---

LOG_GROUPS = {"appointments": ("requested", "approved", "rejected", "completed", "cancelled"),
              "reports": ("reported", "report_reviewed")}


@router.get("/log", response_model=list[LogEntryOut])
def log_history(group: str | None = None, limit: int = 500, db: Session = Depends(get_db)):
    """F22: everything that happened, newest first. group = "appointments" or "reports" to filter."""
    query = db.query(ActivityLog)
    if group in LOG_GROUPS:
        query = query.filter(ActivityLog.kind.in_(LOG_GROUPS[group]))
    return query.order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc()).limit(min(limit, 1000)).all()
