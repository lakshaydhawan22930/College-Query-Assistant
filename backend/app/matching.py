# Chatbot matching (spec section 6): picks the professors that fit a student's message. No AI involved.
import re
from dataclasses import dataclass
from datetime import date, timedelta

from app.schemas import ProfessorOut

MAX_RESULTS = 5

FILLER_WORDS = {
    "me", "my", "an", "the", "and", "or", "of", "to", "in", "on", "for", "with", "at", "is",
    "are", "am", "be", "who", "what", "which", "can", "could", "would", "should", "do", "does", "need",
    "help", "want", "please", "any", "some", "someone", "professor", "professors", "prof", "dr", "teacher",
    "about", "this", "that", "it", "get", "find", "there", "stuck", "struggling", "understand",
    # greetings and small talk: a message made only of these isn't a study question (spec section 6, step 0b)
    "hello", "hi", "hii", "hey", "hiya", "thanks", "thank", "thankyou", "ok", "okay", "good", "morning",
    "afternoon", "evening", "bye", "you", "how", "fine",
}
AVAILABILITY_WORDS = {"free", "available", "availability", "now", "slot", "slots"}
RATING_WORDS = {"best", "top", "rated", "rating", "ratings", "review", "reviews", "highest"}
DAY_NUMBERS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}


@dataclass
class Request:
    """What we understood from the student's message."""
    keywords: list[str]
    wants_available: bool
    day: int | None  # 0 = Monday ... 6 = Sunday, or None if no day was named
    wants_ratings: bool


@dataclass
class MatchResult:
    professors: list[ProfessorOut]
    exact: bool  # False when nothing matched and we fell back to "available professors"
    request: Request


def words_of(text: str) -> list[str]:
    """'React.js & C++!' -> ['react', 'js', 'c++']"""
    return re.findall(r"[a-z0-9+#]+", text.lower())


def understand(message: str, today: date) -> Request:
    """Step 1 and 2: keywords, plus whether the student asked about availability, a day or ratings."""
    words = words_of(message)
    day = None
    for word in words:
        if word in DAY_NUMBERS:
            day = DAY_NUMBERS[word]
        elif word == "today":
            day = today.weekday()
        elif word == "tomorrow":
            day = (today + timedelta(days=1)).weekday()
    return Request(
        # Single letters ("i", the "m" of "i'm") are never useful keywords
        keywords=[w for w in words if len(w) > 1 and w not in FILLER_WORDS],
        wants_available=any(w in AVAILABILITY_WORDS for w in words),
        day=day,
        wants_ratings=any(w in RATING_WORDS for w in words),
    )


def score(professor: ProfessorOut, keywords: list[str]) -> int:
    """Step 3: +3 per keyword in the name, +2 in specialization, +1 in department, +1 for a language spoken."""
    # Whole words only, so "java" doesn't match "javascript"
    name, specialization, department = (set(words_of(text)) for text in
                                         (professor.name, professor.specialization, professor.department))
    languages = {language.lower() for language in professor.languages}
    total = 0
    for keyword in keywords:
        total += 3 * (keyword in name) + 2 * (keyword in specialization) + (keyword in department)
    if languages & set(keywords):
        total += 1
    return total


def passes_filters(professor: ProfessorOut, request: Request) -> bool:
    """Availability and day filters: only professors who can actually be booked then."""
    if request.wants_available or request.day is not None:
        if not professor.is_available:
            return False
    if request.day is not None:
        return any(slot.day_of_week == request.day for slot in professor.slots)
    return True


def match_professors(message: str, professors: list[ProfessorOut], today: date) -> MatchResult:
    """Step 4: choose and order the professors to show (at most 5)."""
    return match_request(understand(message, today), professors)


def match_request(request: Request, professors: list[ProfessorOut]) -> MatchResult:
    """Step 4 for a question that's already understood (by the rules, or by Gemini in step 4b)."""
    candidates = [p for p in professors if passes_filters(p, request)]
    scores = {p.id: score(p, request.keywords) for p in candidates}

    chosen = [p for p in candidates if scores[p.id] > 0]
    asked_something_general = request.wants_available or request.day is not None or request.wants_ratings
    if not chosen and asked_something_general:
        chosen = candidates  # "who is free on Friday?" has no subject, so everyone who passes the filters counts

    def order(p: ProfessorOut):
        rating = p.average_rating or 0
        if request.wants_ratings:
            return (p.is_available, rating, p.review_count, scores[p.id])
        return (p.is_available, scores[p.id], rating)

    chosen.sort(key=order, reverse=True)
    if chosen:
        return MatchResult(chosen[:MAX_RESULTS], exact=True, request=request)

    available = [p for p in professors if p.is_available]
    available.sort(key=lambda p: (p.average_rating or 0, p.review_count), reverse=True)
    return MatchResult(available[:MAX_RESULTS], exact=False, request=request)


# --- Step 4b helpers: what exists in the database, and Gemini's understanding checked against it ---

def subjects_of(professor: ProfessorOut) -> list[str]:
    """'Java , C++' -> ['Java', 'C++']"""
    return [s.strip() for s in professor.specialization.split(",") if s.strip()]


def catalogue(professors: list[ProfessorOut]) -> dict[str, dict[str, list[str]]]:
    """What students can ask about: {"subjects": {"SQL": ["Dr. Shayra Sethi"]}, "departments": {...}, "languages": {...}}"""
    lists = {"subjects": {}, "departments": {}, "languages": {}}
    for p in sorted(professors, key=lambda p: p.name):
        label = p.name if p.is_available else f"{p.name} (not taking requests)"
        for subject in subjects_of(p):
            lists["subjects"].setdefault(subject, []).append(label)
        lists["departments"].setdefault(p.department, []).append(label)
        for language in p.languages:
            lists["languages"].setdefault(language, []).append(label)
    return {kind: dict(sorted(items.items(), key=lambda item: item[0].lower())) for kind, items in lists.items()}


def request_from_choices(subjects: list[str], day: str | None, available_only: bool, best_rated: bool,
                         language: str | None, known: dict[str, dict[str, list[str]]], today: date) -> Request:
    """Turns Gemini's understanding into a Request, keeping only values that really exist (unknown ones are dropped)."""
    real_subjects = {s.lower(): s for s in known["subjects"]}
    real_languages = {l.lower(): l for l in known["languages"]}
    chosen = [real_subjects[s.strip().lower()] for s in subjects if s.strip().lower() in real_subjects]
    language = real_languages.get((language or "").strip().lower())
    day_request = understand(day or "", today)  # reuses the rules for "friday", "today", "tomorrow"
    return Request(
        keywords=[w for w in words_of(" ".join(chosen + [language or ""])) if len(w) > 1],
        wants_available=available_only, day=day_request.day, wants_ratings=best_rated,
    )
