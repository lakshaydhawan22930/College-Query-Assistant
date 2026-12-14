# The admin's log history (F22): records each appointment step and report as it happens.
from sqlalchemy.orm import Session

from app.models import ActivityLog, Appointment, Report


def log_entry(db: Session, kind: str, *, professor_name: str, student_name: str, subject: str, topic: str,
              session_date, appointment_id: int | None = None, detail: str | None = None, at=None) -> None:
    """Adds one entry (saved with the caller's commit). Names are copied so they stay after deletions."""
    db.add(ActivityLog(
        kind=kind, appointment_id=appointment_id, professor_name=professor_name, student_name=student_name,
        subject=subject[:100], topic=topic[:150], session_date=session_date, detail=detail or None,
        **({"created_at": at} if at else {}),
    ))


def log_event(db: Session, kind: str, appointment: Appointment, detail: str | None = None, at=None) -> None:
    """An entry about an existing request (most entries)."""
    log_entry(db, kind, professor_name=appointment.professor.name, student_name=appointment.student.full_name,
              subject=appointment.subject, topic=appointment.topic, session_date=appointment.requested_date,
              appointment_id=appointment.id, detail=detail, at=at)


def fill_in_older_history(db: Session) -> None:
    """Runs at startup, once: if the log is still empty, add entries for appointments and reports made before
    the log existed, using their saved dates (when requested, and their current status at the last change)."""
    if db.query(ActivityLog).first() is not None:
        return
    for appointment in db.query(Appointment).all():
        log_event(db, "requested", appointment, appointment.description, at=appointment.created_at)
        if appointment.status != "pending":
            log_event(db, appointment.status, appointment, appointment.professor_note, at=appointment.updated_at)
    for report in db.query(Report).all():
        if report.appointment:
            log_event(db, "reported", report.appointment, report.message, at=report.created_at)
        else:
            # A refused booking has no request: describe it from the report itself
            log_entry(db, "reported", professor_name=report.professor.name,
                      student_name=report.user.full_name if report.user else "", subject=report.context or "",
                      topic="", session_date=report.created_at.date(), detail=report.message, at=report.created_at)
    db.commit()
