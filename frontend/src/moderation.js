// Spots professor notes that ask students for money (rule R11). Same patterns as backend/app/moderation.py.

const AMOUNT = /(₹|\$|\brs\.?|\binr\b|\busd\b|\brupees?\b|\bdollars?\b)\s*\d|\d[\d,]*\s*(\/-|₹|\$|rs\b|rs\.|inr\b|usd\b|rupees?\b|dollars?\b)/i;
// "charge" only in payment phrases, so "electric charge" and "in charge of" are fine; "pay attention" too
const PAYMENT_WORDS = /\b(fees?|payments?|money|cash|upi|paytm|g\s?pay|google\s+pay|phone\s?pe|bribe|rupees?)\b|\b(will|would|must|to)\s+charge\b|\bcharg(e|es|ing)\s+(you|for)\b/i;

// The warning to show while typing, or "" if the note is fine. Sending it anyway is refused and reported.
export function paymentWarning(text) {
  return text && (AMOUNT.test(text) || PAYMENT_WORDS.test(text))
    ? "Notes can't ask students for payment. If you send this, it will be refused and reported to the admin."
    : "";
}
