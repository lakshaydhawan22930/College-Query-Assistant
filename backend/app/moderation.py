# Spots professor notes that ask students for money (rule R11, F21). Same patterns as frontend/src/moderation.js.
import re

# An amount with a currency: "2000rs", "500/-", "₹500", "Rs. 300", "300 rupees", "INR 500", "$50", "2000 dollars"
AMOUNT = re.compile(
    r"(₹|\$|\brs\.?|\binr\b|\busd\b|\brupees?\b|\bdollars?\b)\s*\d"
    r"|\d[\d,]*\s*(/-|₹|\$|rs\b|rs\.|inr\b|usd\b|rupees?\b|dollars?\b)",
    re.IGNORECASE,
)
# Payment words. "charge" only in payment phrases ("will charge", "charge you"), so "electric charge" and
# "in charge of" are fine; "pay attention" is fine too
PAYMENT_WORDS = re.compile(
    r"\b(fees?|payments?|money|cash|upi|paytm|g\s?pay|google\s+pay|phone\s?pe|bribe|rupees?)\b"
    r"|\b(will|would|must|to)\s+charge\b|\bcharg(e|es|ing)\s+(you|for)\b",
    re.IGNORECASE,
)

PAYMENT_MESSAGE = "Notes can't ask students for payment. This was reported to the admin."


def asks_for_payment(text: str | None) -> bool:
    """True if a note mentions an amount of money or a payment word."""
    return bool(text) and bool(AMOUNT.search(text) or PAYMENT_WORDS.search(text))
