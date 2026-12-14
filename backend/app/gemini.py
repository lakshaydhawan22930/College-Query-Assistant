# Asks Google Gemini to understand a question (step 4b) and to write short, friendly answers from facts our code
# chose (spec section 6, F15). Every function returns None on any problem, so the chatbot can fall back.
import logging
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app import config
from app.schemas import ProfessorOut

logger = logging.getLogger(__name__)

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
TIMEOUT_MS = 15_000  # give up after 15 seconds and show the plain reply instead

INSTRUCTIONS = """You help college students choose a professor for a help session.
Rules:
- Recommend ONLY professors from the list you are given. Never mention anyone else.
- Keep the reply under 120 words, in a friendly tone, as plain text (no markdown, no tables).
- If the student asked about days, times or availability, mention the matching free slots.
- If the student asked about ratings or reviews, mention the ratings. Never invent ratings or times.
- End with one or two things the student could ask in the session.
- Never ask for or repeat personal details (emails, phone numbers, addresses). Bookings happen in the app.
- If the student's message is NOT about getting study help (a subject, topic, exam, or finding/booking a professor),
  start your reply with exactly "OFF_TOPIC:" and then write one short, polite sentence saying you can only help find
  professors for study help, with one example question. Do not recommend anyone in that case."""

UNDERSTAND_INSTRUCTIONS = """You read a college student's message in a professor-booking app and say what they want.
Answer only with the JSON shape you are given.
- kind: "find_professor" (they want help or a professor for something), "list_subjects", "list_departments" or
  "list_languages" (they ask what the app offers), or "off_topic" (anything else, incl. payments or chit-chat).
- subjects: ONLY names copied exactly from the subject list you are given, the closest match for what they need
  (e.g. "pointers" -> "C++", "chmod" -> "Linux", "joins" -> "SQL"). Empty if none fits.
- day: a weekday name ("Monday" ... "Sunday"), "today" or "tomorrow" if they named one, else null.
- available_only: true if they ask who is free or available. best_rated: true if they ask for the best or top rated.
- language: a language they want to be taught in, else null.
- reply: only for "off_topic": one short polite sentence saying you can help find professors and see the subjects,
  departments and languages on offer, with one example question. Never repeat personal details."""

LIST_INSTRUCTIONS = """You answer a college student's question about what the professor-booking app offers.
Rules:
- Use ONLY the facts you are given. Never add subjects, departments, languages or professors that aren't listed.
- Plain text, friendly, under 120 words. You may group or summarise, but keep every item from the list.
- Mention professors marked "(not taking requests)" as currently unavailable.
- End with one example question they could ask next, e.g. "I need help with SQL joins".
- Never ask for or repeat personal details."""


class Understanding(BaseModel):
    """Step 4b: what Gemini thinks the student wants. Our code checks every value before using it."""
    kind: Literal["find_professor", "list_subjects", "list_departments", "list_languages", "off_topic"]
    subjects: list[str] = Field(default_factory=list)
    day: str | None = None
    available_only: bool = False
    best_rated: bool = False
    language: str | None = None
    reply: str | None = None


def ask_gemini(contents: str, instructions: str, **settings):
    """One request to Gemini. Returns the response, or None if Gemini isn't set up or anything goes wrong."""
    if not config.GEMINI_API_KEY:
        return None
    try:
        client = genai.Client(api_key=config.GEMINI_API_KEY, http_options=types.HttpOptions(timeout=TIMEOUT_MS))
        return client.models.generate_content(
            model=config.GEMINI_MODEL, contents=contents,
            config=types.GenerateContentConfig(system_instruction=instructions, **settings),
        )
    except Exception as error:  # quota used up (429), bad key, timeout, no internet... all mean "use the fallback"
        # Only the error type and code are logged: never the key, the prompt or the student's message
        logger.warning("Gemini unavailable, using the plain reply (%s %s)", type(error).__name__,
                       getattr(error, "code", ""))
        return None


def text_of(response) -> str | None:
    """The reply text, or None (and the reason in the terminal) if Gemini sent back nothing."""
    if response is None:
        return None
    text = (response.text or "").strip()
    if not text:
        # e.g. blocked by Google's safety filter, or the answer ran out of room: say why in the terminal
        candidates = getattr(response, "candidates", None) or []
        finish = getattr(candidates[0], "finish_reason", None) if candidates else None
        logger.warning("Gemini sent back no text, using the plain reply (reason: %s)", finish or "unknown")
    return text or None


# --- Step 4b: understand the question ---

def understand_question(message: str, subjects: list[str], languages: list[str]) -> Understanding | None:
    """Gemini says what the student wants, in a fixed JSON shape; None if it can't be understood."""
    contents = (f"Student's message: {message}\n\nSubjects that exist: {', '.join(subjects)}\n"
                f"Languages professors teach in: {', '.join(languages)}")
    response = ask_gemini(contents, UNDERSTAND_INSTRUCTIONS, response_mime_type="application/json",
                          response_schema=Understanding, max_output_tokens=300)
    text = text_of(response)
    if not text:
        return None
    try:
        return Understanding.model_validate_json(text)
    except ValueError:
        logger.warning("Gemini's understanding wasn't in the expected shape, using the rules instead")
        return None


# --- Step 5: write the answer ---

def describe(professor: ProfessorOut) -> str:
    """One line per professor, with only the facts Gemini is allowed to use."""
    if professor.review_count:
        rating = f"rated {professor.average_rating}/5 from {professor.review_count} review(s)"
    else:
        rating = "no reviews yet"
    slots = ", ".join(f"{DAY_NAMES[s.day_of_week]} {s.start_time:%H:%M}-{s.end_time:%H:%M}" for s in professor.slots)
    availability = "taking requests" if professor.is_available else "NOT taking requests right now"
    return (f"- {professor.name} | teaches: {professor.specialization} | department: {professor.department} | "
            f"languages: {', '.join(professor.languages)} | {availability} | {rating} | "
            f"free slots: {slots or 'none listed'}")


def build_prompt(message: str, professors: list[ProfessorOut], exact: bool) -> str:
    note = "" if exact else "\nNo professor matched the request exactly; these are professors who are available.\n"
    lines = "\n".join(describe(p) for p in professors)
    return f"Student's message: {message}\n{note}\nProfessors you may recommend:\n{lines}"


def write_reply(message: str, professors: list[ProfessorOut], exact: bool) -> str | None:
    """Gemini's recommendation about the chosen professors, or None (the caller then falls back)."""
    if not professors:
        return None
    return text_of(ask_gemini(build_prompt(message, professors, exact), INSTRUCTIONS, max_output_tokens=1024))


def write_list_reply(message: str, heading: str, lines: list[str]) -> str | None:
    """Gemini frames an answer about what the app offers (subjects, departments, languages) from the real list."""
    contents = f"Student's message: {message}\n\n{heading}:\n" + "\n".join(f"- {line}" for line in lines)
    return text_of(ask_gemini(contents, LIST_INSTRUCTIONS, max_output_tokens=1024))
