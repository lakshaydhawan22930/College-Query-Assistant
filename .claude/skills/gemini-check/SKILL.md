---
name: gemini-check
description: Checks that the College Query Assistant's Gemini setup works — key present (without showing it), model name, and one tiny live request — and explains errors like an invalid key (400), wrong model (404) or free-tier limit (429) in plain words. Use when the user asks whether Gemini or the chatbot AI is working, after adding or changing the Gemini key or model, or when the chatbot shows "Simple reply".
allowed-tools: PowerShell, Read
---

# Gemini Check

The chatbot works without Gemini (spec F15), so a broken key is easy to miss: the student just sees "Simple reply". This skill checks the real setup.

## Rules
- **Never open, print or edit `backend/.env`.** The script reads the settings through `app/config.py` and only says whether the key is set, never its value.
- It makes **one** small request, so it costs one request of the free-tier quota. Don't run it in a loop.

## Step 1: Run
From `backend/`:
```powershell
.\venv\Scripts\python.exe ..\.claude\skills\gemini-check\scripts\check_gemini.py
```

## Step 2: Report
Tell the user the 3–4 lines it printed (key set yes/no, model, reply or error) and the `RESULT` line. If it isn't working, add what to change:
| Error | Meaning | What the user does |
|---|---|---|
| key set: NO | No key in `.env` | Add `GEMINI_API_KEY=...` to `backend/.env` (free at https://aistudio.google.com/apikey), then restart the backend |
| 400 / 401 | Key invalid | Copy the key again or make a new one |
| 403 | Project not allowed | Check the key's project in AI Studio |
| 404 | Unknown model | Set `GEMINI_MODEL=gemini-3.5-flash-lite` (or another current free Flash model) |
| 429 | Free-tier limit reached | Wait a minute, or until midnight Pacific time for the daily limit. Limits: https://aistudio.google.com/rate-limit |

Remind the user that `.env` changes need a backend restart (`fastapi dev` only reloads on code changes).
