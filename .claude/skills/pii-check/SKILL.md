---
name: pii-check
description: Scans the College Query Assistant code for personal data or secrets that could leak — email/phone fields being stored, passwords/tokens/keys being logged, printed or returned by the API, secrets hard-coded — and writes output-reports/PII_CHECK.md. Use at the end of each phase, or when the user asks for a privacy, PII or secrets check.
allowed-tools: Grep, Glob, Read, Write
---

# PII Check

This checks spec rules **R8** (no passwords, tokens or keys logged or returned) and **R9** (no emails or phone numbers stored). Scan `backend/` and `frontend/src/`; skip `venv/`, `node_modules/` and `dist/`. **Never open `.env`.**

## Checks (use Grep, then Read the hits to judge them)
| # | Look for | Pattern ideas | Problem if… |
|---|---|---|---|
| 1 | Email or phone fields | `email`, `phone`, `mobile`, `contact` in `models.py`, `schemas.py`, forms | It's a column, a schema field or a form input (R9) |
| 2 | Secrets in logs | `print(`, `logging.`, `logger.`, `console.log` near `password`, `token`, `key`, `secret` | A secret value could reach a log or the console |
| 3 | Secrets in API responses | `password_hash`, `password`, `JWT_SECRET`, `GEMINI_API_KEY` in response schemas (`*Out`) or return values | Anything sensitive could be sent to the browser |
| 4 | Hard-coded secrets | `AIza`, `postgresql://user:pass@`, `JWT_SECRET =` with a literal | A real secret sits in code (only `.env` may hold them) |
| 5 | Token storage | `localStorage` use in `frontend/src` | Storing the token itself is fine for this demo. Flag anything else sensitive stored there |
| 6 | Error messages | `detail=` strings | An error reveals whether a username exists, or contains internal data |

Placeholders (`YOUR_PASSWORD`), test passwords like `"testpass123"`, and demo passwords labelled as such in `README.md` are **OK**; note them as "accepted".

## Report
Write `output-reports/PII_CHECK.md`, appending a section with today's date and phase:
- A table: `# | check | result (✅/⚠️/❌) | file:line | note`
- A one-line verdict.

In chat, say only the verdict and any ❌ items. Fix clear ❌ issues right away, if they're inside the current task's scope.
