# The 7 database tables (spec section 5), written as Python classes.
from datetime import date, datetime, time

from sqlalchemy import (
    ARRAY, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index,
    Integer, String, Text, Time, func, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

# Allowed values, kept in one place so routes and tests can reuse them
ROLES = ("student", "professor", "admin")
HELP_TYPES = ("exam", "subject")
STATUSES = ("pending", "approved", "rejected", "completed", "cancelled")
LOG_KINDS = ("requested",) + STATUSES[1:] + ("reported", "report_reviewed")  # activity log entries (F22)


def allowed_values(column, values):
    """Builds a SQL check like: status IN ('pending', 'approved', ...)."""
    quoted = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({quoted})"


class User(Base):
    """Everyone who can log in: students and professors."""
    __tablename__ = "users"
    __table_args__ = (CheckConstraint(allowed_values("role", ROLES), name="users_role_valid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))  # bcrypt hash, never the real password
    full_name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    professor: Mapped["Professor | None"] = relationship(back_populates="user")


class Professor(Base):
    """Profile of a professor (one per professor user)."""
    __tablename__ = "professors"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    qualification: Mapped[str] = mapped_column(String(150))
    specialization: Mapped[str] = mapped_column(String(200))
    department: Mapped[str] = mapped_column(String(100), index=True)
    languages: Mapped[list[str]] = mapped_column(ARRAY(String(50)), default=list)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))

    user: Mapped[User] = relationship(back_populates="professor")
    slots: Mapped[list["ScheduleSlot"]] = relationship(
        back_populates="professor", cascade="all, delete-orphan",
        order_by="(ScheduleSlot.day_of_week, ScheduleSlot.start_time)",
    )


class ScheduleSlot(Base):
    """A weekly time slot when a professor is free, e.g. Monday 10:00–11:00."""
    __tablename__ = "schedule_slots"
    __table_args__ = (
        CheckConstraint("day_of_week BETWEEN 0 AND 6", name="slots_day_valid"),  # 0 = Monday
        CheckConstraint("end_time > start_time", name="slots_end_after_start"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    professor_id: Mapped[int] = mapped_column(ForeignKey("professors.id", ondelete="CASCADE"), index=True)
    day_of_week: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)

    professor: Mapped[Professor] = relationship(back_populates="slots")


class Appointment(Base):
    """A student's request for a 30-minute session inside one slot on one date."""
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint(allowed_values("status", STATUSES), name="appointments_status_valid"),
        CheckConstraint(allowed_values("help_type", HELP_TYPES), name="appointments_help_type_valid"),
        CheckConstraint("char_length(description) <= 1000", name="appointments_description_length"),
        CheckConstraint("end_time > start_time", name="appointments_end_after_start"),
        # Rule R5 safety net: one active (pending/approved) booking per session (slot + date + start time)
        Index(
            "appointments_one_booking_per_session", "slot_id", "requested_date", "start_time", unique=True,
            postgresql_where=text("status IN ('pending', 'approved')"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    professor_id: Mapped[int] = mapped_column(ForeignKey("professors.id", ondelete="CASCADE"), index=True)
    slot_id: Mapped[int] = mapped_column(ForeignKey("schedule_slots.id", ondelete="RESTRICT"))
    requested_date: Mapped[date] = mapped_column(Date)
    start_time: Mapped[time] = mapped_column(Time)  # the booked session, e.g. 10:30-11:00 inside a 10:00-12:00 slot
    end_time: Mapped[time] = mapped_column(Time)
    help_type: Mapped[str] = mapped_column(String(20))
    subject: Mapped[str] = mapped_column(String(100))
    topic: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    professor_note: Mapped[str | None] = mapped_column(Text)
    # F9: the student cleared it from their Past list. Hidden from them only; nothing is deleted
    cleared_by_student: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    student: Mapped[User] = relationship()
    professor: Mapped[Professor] = relationship()
    slot: Mapped[ScheduleSlot] = relationship()
    review: Mapped["Review | None"] = relationship(back_populates="appointment")


class Review(Base):
    """A student's rating of a completed appointment (one per appointment, rule R7)."""
    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="reviews_rating_valid"),
        CheckConstraint("char_length(comment) <= 500", name="reviews_comment_length"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), unique=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    professor_id: Mapped[int] = mapped_column(ForeignKey("professors.id", ondelete="CASCADE"), index=True)
    rating: Mapped[int] = mapped_column(Integer)
    subject: Mapped[str] = mapped_column(String(100))
    topic: Mapped[str] = mapped_column(String(150))
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    appointment: Mapped[Appointment] = relationship(back_populates="review")
    student: Mapped[User] = relationship()


class Report(Base):
    """Text that was refused and reported to the admin (F21): contact details (R9) or a payment request (R11)."""
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    professor_id: Mapped[int] = mapped_column(ForeignKey("professors.id", ondelete="CASCADE"), index=True)
    # Empty for a refused booking (there is no request yet)
    appointment_id: Mapped[int | None] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))  # who wrote it
    reason: Mapped[str] = mapped_column(String(30), default="payment")  # "payment" or "contact_details"
    context: Mapped[str | None] = mapped_column(Text)  # e.g. "Booking request: SQL: Joins"
    message: Mapped[str] = mapped_column(Text)  # the refused text, with contact details hidden
    reviewed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    professor: Mapped[Professor] = relationship()
    appointment: Mapped[Appointment | None] = relationship()
    user: Mapped[User | None] = relationship()


class ActivityLog(Base):
    """One thing that happened (F22): an appointment step or a report. Names are copied in, and there are no
    links to other tables, so the history stays readable even after a professor or request is deleted."""
    __tablename__ = "activity_log"
    __table_args__ = (CheckConstraint(allowed_values("kind", LOG_KINDS), name="activity_log_kind_valid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(30))
    appointment_id: Mapped[int | None] = mapped_column(Integer)
    professor_name: Mapped[str] = mapped_column(String(100))
    student_name: Mapped[str] = mapped_column(String(100))
    subject: Mapped[str] = mapped_column(String(100))
    topic: Mapped[str] = mapped_column(String(150))
    session_date: Mapped[date] = mapped_column(Date)
    detail: Mapped[str | None] = mapped_column(Text)  # the professor's note or the reported message (no emails/phones)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
