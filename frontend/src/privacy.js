// Spots contact details in text that would be saved (rule R9). Same patterns as backend/app/privacy.py.

const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/;
// Half an email: "riya@", "@yahoo", "@ gmail" ("meet @ 5pm" is fine)
const PARTIAL_EMAIL = /\S*[A-Za-z0-9._%+-]@\S*|@\s*[A-Za-z]{2,}\S*/;
const EMAIL_WORDS = /\b(gmail|yahoo|hotmail|outlook|rediffmail|icloud|protonmail)\b|\bdot\s+com\b/i;
// 6 or more digits, with at most one space, dot or dash between them: "992828", "98 82 21 8"
const LONG_NUMBER = /\+?\d(?:[\s.-]?\d){5,}/;
// Real dates are allowed: "2026-10-30", "30/10/2026" (day 1-31, month 1-12)
const DAY = "(0?[1-9]|[12]\\d|3[01])";
const MONTH = "(0?[1-9]|1[0-2])";
const DATE = new RegExp(`\\b\\d{4}-${MONTH}-${DAY}\\b|\\b${DAY}[/.\\-]${MONTH}[/.\\-](\\d{4}|\\d{2})\\b`, "g");

// The warning to show while typing, or "" if the text is fine. Sending it anyway is refused and reported.
export function contactDetailsWarning(text) {
  if (!text) return "";
  const withoutDates = text.replace(DATE, " ");
  const found = [EMAIL, PARTIAL_EMAIL, EMAIL_WORDS, LONG_NUMBER].some((pattern) => pattern.test(withoutDates));
  return found
    ? "Please remove phone numbers, email addresses or long numbers. Describe your doubt in words. " +
      "If you send it anyway, it will be refused and reported to the admin."
    : "";
}
