# Finds contact details (rule R9): removes them from chat messages, and spots them in text that would be saved.
# Same patterns as frontend/src/privacy.js.
import re

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Half an email: "riya@", "@yahoo", "@ gmail". ("meet @ 5pm" is fine: nothing email-like next to the @)
PARTIAL_EMAIL = re.compile(r"\S*[A-Za-z0-9._%+-]@\S*|@\s*[A-Za-z]{2,}\S*")
EMAIL_WORDS = re.compile(r"\b(gmail|yahoo|hotmail|outlook|rediffmail|icloud|protonmail)\b|\bdot\s+com\b", re.IGNORECASE)
# 6 or more digits, with at most one space, dot or dash between them: "992828", "98 82 21 8", "+91 98765-43210"
LONG_NUMBER = re.compile(r"\+?\d(?:[\s.\-]?\d){5,}")
# Real dates are allowed: "2026-10-30", "30/10/2026", "30.10.26" (day 1-31 and month 1-12, so "98-82-218" isn't one)
DAY, MONTH = r"(0?[1-9]|[12]\d|3[01])", r"(0?[1-9]|1[0-2])"
DATE = re.compile(rf"\b\d{{4}}-{MONTH}-{DAY}\b|\b{DAY}[/.\-]{MONTH}[/.\-](\d{{4}}|\d{{2}})\b")

CONTACT_DETAILS_MESSAGE = ("Please remove phone numbers, email addresses or long numbers. "
                           "Describe your doubt in words. This was reported to the admin.")


def contains_personal_info(text: str | None) -> bool:
    """True if the text has contact details (see R9). Used to refuse text that would be saved."""
    if not text:
        return False
    without_dates = DATE.sub(" ", text)
    return any(pattern.search(without_dates) for pattern in (EMAIL, PARTIAL_EMAIL, EMAIL_WORDS, LONG_NUMBER))


def remove_personal_info(text: str) -> tuple[str, bool]:
    """('mail me at a@b.com, 992828', ...) -> ('mail me at [email removed], [phone removed]', True).
    The bool says whether anything was removed. Dates are kept as they are."""
    dates = [match.group() for match in DATE.finditer(text)]
    cleaned = DATE.sub("\x00", text)  # put dates aside so their digits aren't removed
    cleaned = EMAIL.sub("[email removed]", cleaned)
    cleaned = PARTIAL_EMAIL.sub("[email removed]", cleaned)
    cleaned = EMAIL_WORDS.sub("[email removed]", cleaned)
    cleaned = LONG_NUMBER.sub("[phone removed]", cleaned)
    for date in dates:
        cleaned = cleaned.replace("\x00", date, 1)  # put the dates back
    return cleaned, cleaned != text
