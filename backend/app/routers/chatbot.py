# Route for the chatbot (F14, F15): our code finds the facts (professors, or the list of subjects), Gemini writes
# the answer. Gemini also helps understand questions our rules can't (spec section 6, step 4b).
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, selectinload

from app import gemini
from app.auth import require_role
from app.db import get_db
from app.matching import catalogue, match_request, request_from_choices, understand
from app.models import Professor, User
from app.moderation import asks_for_payment
from app.privacy import remove_personal_info
from app.routers.professors import rating_stats, to_professor_out
from app.schemas import ChatIn, ChatOut, ProfessorOut

router = APIRouter(prefix="/api", tags=["chatbot"])

MATCH_REPLY = "Here are professors who match your request."
NO_MATCH_REPLY = "I couldn't find an exact match, but here are professors who are available."
# Spec section 6, step 0b: replies for messages that aren't study questions (no Gemini call, no cards)
PAYMENT_REPLY = ("Help sessions in this app are free, and payments aren't part of it. Tell me what you'd like help "
                 "with, for example: \"I need help with SQL joins\".")
GREETING_REPLY = ("Hi! I can help you find the right professor. Tell me a subject or topic, a day you're free, or a "
                  "language you prefer, for example: \"Who is free on Friday?\"")
OFF_TOPIC_MARKER = "OFF_TOPIC:"  # Gemini starts its reply with this when the message isn't about study help
# Step 4b: what the student can ask a list of -> (key in the catalogue, heading for the answer)
LISTS = {"list_subjects": ("subjects", "Subjects you can get help with"),
         "list_departments": ("departments", "Departments"),
         "list_languages": ("languages", "Languages professors teach in")}


def not_a_study_question(reply: str, removed: bool, used_ai: bool = False) -> ChatOut:
    return ChatOut(reply=reply, professors=[], used_ai=used_ai, removed_personal_info=removed, off_topic=True)


def list_answer(message: str, kind: str, professors: list[ProfessorOut], removed: bool) -> ChatOut:
    """Step 4b: the real list from the database (each item with its professors); Gemini frames the answer."""
    key, heading = LISTS[kind]
    items = catalogue(professors)[key]
    lines = [f"{item}: {', '.join(names)}" for item, names in items.items()]
    ai_reply = gemini.write_list_reply(message, heading, lines)
    plain = f"{heading}: {', '.join(items)}. Ask about any of them, for example: \"I need help with SQL joins\"."
    return ChatOut(reply=ai_reply or plain, professors=[], used_ai=ai_reply is not None, removed_personal_info=removed)


@router.post("/chat", response_model=ChatOut)
def chat(body: ChatIn, db: Session = Depends(get_db), student: User = Depends(require_role("student"))):
    """F14: students only. F15: if Gemini isn't set up or fails, the cards still come back with a plain reply."""
    # R9: emails and phone numbers are removed first, so they never reach matching or Gemini
    message, removed = remove_personal_info(body.message)
    today = date.today()

    # Step 0b: money talk, or only a greeting, gets a fixed reply (saves the Gemini quota)
    if asks_for_payment(message):
        return not_a_study_question(PAYMENT_REPLY, removed)
    request = understand(message, today)
    if not (request.keywords or request.wants_available or request.day is not None or request.wants_ratings):
        return not_a_study_question(GREETING_REPLY, removed)

    rows = db.query(Professor).options(selectinload(Professor.slots)).all()
    stats = rating_stats(db, [p.id for p in rows])
    professors = [to_professor_out(p, stats) for p in rows]
    match = match_request(request, professors)

    # Step 4b: the rules didn't understand it, so Gemini is asked what the student wants (one extra request)
    if not match.exact:
        known = catalogue(professors)
        wants = gemini.understand_question(message, list(known["subjects"]), list(known["languages"]))
        if wants and wants.kind == "off_topic":
            return not_a_study_question(wants.reply or GREETING_REPLY, removed, used_ai=True)
        if wants and wants.kind in LISTS:
            return list_answer(message, wants.kind, professors, removed)
        if wants:  # find_professor: match again with what Gemini understood (checked against the database)
            match = match_request(request_from_choices(wants.subjects, wants.day, wants.available_only,
                                                       wants.best_rated, wants.language, known, today), professors)

    ai_reply = gemini.write_reply(message, match.professors, match.exact)
    if ai_reply and ai_reply.lstrip().upper().startswith(OFF_TOPIC_MARKER):
        # Gemini says this isn't about study help: show its short answer, but no professor cards
        answer = ai_reply.lstrip()[len(OFF_TOPIC_MARKER):].strip()
        return not_a_study_question(answer or GREETING_REPLY, removed, used_ai=True)

    plain_reply = MATCH_REPLY if match.exact else NO_MATCH_REPLY
    return ChatOut(reply=ai_reply or plain_reply, professors=match.professors, used_ai=ai_reply is not None,
                   removed_personal_info=removed)
