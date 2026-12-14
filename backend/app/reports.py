# Refuses text with contact details (R9) or a payment request (R11) and reports the attempt to the admin (F21).
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.activity import log_entry
from app.models import Appointment, Professor, Report, User
from app.moderation import PAYMENT_MESSAGE, asks_for_payment
from app.privacy import CONTACT_DETAILS_MESSAGE, contains_personal_info, remove_personal_info


def check_text(db: Session, texts: list[str | None], *, writer: User, professor: Professor, context: str,
               student_name: str, subject: str, topic: str, session_date, appointment: Appointment | None = None,
               check_payment: bool = False) -> None:
    """If any of the texts has contact details (or, for a professor's note, a payment request): save a report with
    the details hidden, add it to the log history, and refuse with 400. Otherwise do nothing."""
    text = " · ".join(t for t in texts if t)
    if contains_personal_info(text):
        reason, message = "contact_details", CONTACT_DETAILS_MESSAGE
    elif check_payment and asks_for_payment(text):
        reason, message = "payment", PAYMENT_MESSAGE
    else:
        return

    hidden, _ = remove_personal_info(text)  # the admin learns what happened, but never sees the number or email
    # The same text sent again (e.g. a double click) is reported only once
    already = db.query(Report).filter_by(user_id=writer.id, reason=reason, message=hidden, reviewed=False).first()
    if not already:
        db.add(Report(professor_id=professor.id, appointment_id=appointment.id if appointment else None,
                      user_id=writer.id, reason=reason, context=remove_personal_info(context)[0], message=hidden))
        log_entry(db, "reported", professor_name=professor.name, student_name=student_name,
                  subject=remove_personal_info(subject)[0], topic=remove_personal_info(topic)[0],
                  session_date=session_date, appointment_id=appointment.id if appointment else None, detail=hidden)
        db.commit()
    raise HTTPException(status_code=400, detail=message)
