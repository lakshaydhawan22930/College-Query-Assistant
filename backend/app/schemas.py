# Shapes of the data the API receives and sends back; FastAPI checks them automatically.
import unicodedata
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator



def is_name_character(ch: str) -> bool:
    """A letter in any language (L), an accent or Hindi vowel sign (M), a space, or . ' -"""
    return unicodedata.category(ch)[0] in "LM" or ch in " .'-"


class SignupIn(BaseModel):
    """F1: what a student sends to create an account."""
    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,30}$",
                          description="3-30 letters, digits or _")
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("full_name")
    @classmethod
    def check_and_capitalize(cls, name):
        """Letters (any language), spaces and . ' - only. Then 'sidhant suri' -> 'Sidhant Suri'
        (only first letters change, so 'McDonald' stays as typed)."""
        if not all(is_name_character(ch) for ch in name):
            raise ValueError("Invalid name: use letters only (spaces, . ' and - are fine)")
        return " ".join(word[:1].upper() + word[1:] for word in name.split())


class LoginIn(BaseModel):
    """F2: username + password."""
    username: str = Field(max_length=30)
    password: str = Field(max_length=72)


class UserOut(BaseModel):
    """Public info about a user (never the password hash)."""
    id: int
    username: str
    full_name: str
    role: str
    professor_id: int | None = None  # set only for professors


class TokenOut(BaseModel):
    """Sent back after login/sign-up: the token to use from now on, plus who you are."""
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Professors and schedule (Phase 4) ---

class SlotIn(BaseModel):
    """F7: a weekly time slot, e.g. Monday (0) 10:00-11:00."""
    day_of_week: int = Field(ge=0, le=6, description="0 = Monday ... 6 = Sunday")
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class SlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    day_of_week: int
    start_time: time
    end_time: time


class ProfessorOut(BaseModel):
    """F4/F5: everything a student sees about a professor."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    qualification: str
    specialization: str
    department: str
    languages: list[str]
    is_available: bool
    slots: list[SlotOut] = []
    average_rating: float | None = None  # filled in from reviews (Phase 6)
    review_count: int = 0


def clean_language_list(languages: list[str]) -> list[str]:
    """Trim spaces, drop blanks and duplicates: [' Hindi', 'hindi', ''] -> ['Hindi']."""
    cleaned = []
    for language in languages:
        language = language.strip()
        if language and language.lower() not in [c.lower() for c in cleaned]:
            cleaned.append(language)
    if not cleaned:
        raise ValueError("Add at least one language")
    return cleaned


class ProfessorUpdate(BaseModel):
    """F6: a professor edits their own profile. Only the fields sent are changed."""
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(None, min_length=1, max_length=100)
    qualification: str | None = Field(None, min_length=1, max_length=150)
    specialization: str | None = Field(None, min_length=1, max_length=200)
    department: str | None = Field(None, min_length=1, max_length=100)
    languages: list[str] | None = Field(None, min_length=1, max_length=10)
    is_available: bool | None = None

    @field_validator("languages")
    @classmethod
    def clean_languages(cls, languages):
        return None if languages is None else clean_language_list(languages)


# --- Appointments (Phase 5) ---

class AppointmentCreate(BaseModel):
    """F8: what a student sends to request a session."""
    model_config = ConfigDict(str_strip_whitespace=True)

    professor_id: int
    slot_id: int
    requested_date: date
    start_time: time | None = None  # the 30-minute session inside the slot; None = the slot's first session
    help_type: Literal["exam", "subject"] = "subject"  # the form no longer asks for it (spec F8)
    subject: str = Field(min_length=1, max_length=100)
    topic: str = Field(min_length=1, max_length=150)
    description: str = Field("", max_length=1000)



class BusyTime(BaseModel):
    """F8: a booked stretch of a slot (times only, never who booked it), so the form can grey out taken sessions."""
    start_time: time
    end_time: time


class DecisionIn(BaseModel):
    """F10: optional note from the professor when approving or rejecting."""
    model_config = ConfigDict(str_strip_whitespace=True)

    note: str | None = Field(None, max_length=500)



class AppointmentOut(BaseModel):
    """One appointment, with the names and times already filled in for the screens."""
    id: int
    status: str
    requested_date: date
    day_of_week: int
    start_time: time
    end_time: time
    help_type: str
    subject: str
    topic: str
    description: str
    professor_note: str | None
    professor_id: int
    professor_name: str
    professor_department: str
    student_id: int
    student_name: str
    has_review: bool
    created_at: datetime


# --- Reviews (Phase 6) ---

class ReviewCreate(BaseModel):
    """F12: a student rates a completed appointment. Subject and topic come pre-filled from it."""
    model_config = ConfigDict(str_strip_whitespace=True)

    appointment_id: int
    rating: int = Field(ge=1, le=5, description="1 to 5 stars")
    subject: str = Field(min_length=1, max_length=100)
    topic: str = Field(min_length=1, max_length=150)
    comment: str | None = Field(None, max_length=500)



class ReviewOut(BaseModel):
    """F13: one review as shown on a professor's page."""
    id: int
    appointment_id: int
    professor_id: int
    rating: int
    subject: str
    topic: str
    comment: str | None
    student_name: str
    created_at: datetime


# --- Chatbot (Phase 7) ---

class ChatIn(BaseModel):
    """F14: what the student types. It is never stored or logged."""
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=500)


class ChatOut(BaseModel):
    """Spec section 6: the reply text, the professor cards, and whether Gemini wrote the text."""
    reply: str
    professors: list[ProfessorOut]
    used_ai: bool
    removed_personal_info: bool = False  # R9: an email or phone number was taken out of the message
    off_topic: bool = False  # not a study question: no cards, and no "Simple reply" note (spec section 6)


# --- Admin (Phase 9) ---

class AdminProfessorCreate(BaseModel):
    """F17: everything the admin types to add a professor: their login and their profile, plus optional slots."""
    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,30}$", description="3-30 letters, digits or _")
    password: str = Field(min_length=8, max_length=72)
    name: str = Field(min_length=1, max_length=100)
    qualification: str = Field(min_length=1, max_length=150)
    specialization: str = Field(min_length=1, max_length=200)
    department: str = Field(min_length=1, max_length=100)
    languages: list[str] = Field(min_length=1, max_length=10)
    is_available: bool = True
    slots: list[SlotIn] = Field([], max_length=14)

    @field_validator("languages")
    @classmethod
    def clean_languages(cls, languages):
        return clean_language_list(languages)


class PasswordResetIn(BaseModel):
    """F19: the professor's new password."""
    password: str = Field(min_length=8, max_length=72)


class AdminProfessorOut(ProfessorOut):
    """A professor as the admin sees them: the profile plus the login it belongs to."""
    username: str
    login_role: str  # should be "professor"; anything else means the profile is linked to the wrong login


class ReportOut(BaseModel):
    """F21: one refused text, as the admin sees it."""
    id: int
    reason: str  # "contact_details" or "payment"
    message: str  # contact details hidden
    reviewed: bool
    created_at: datetime
    professor_id: int
    professor_name: str
    written_by: str  # the student or professor who wrote it
    written_by_role: str
    context: str  # e.g. "Booking request: SQL: Joins"
    appointment_id: int | None


class LogEntryOut(BaseModel):
    """F22: one entry in the admin's log history."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    appointment_id: int | None
    professor_name: str
    student_name: str
    subject: str
    topic: str
    session_date: date
    detail: str | None
    created_at: datetime
