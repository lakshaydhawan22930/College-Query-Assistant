---
name: api-tester
description: Runs the full College Query Assistant booking flow against the LIVE backend (sign up a throwaway student, request, double-booking and wrong-date checks, approve, complete, review, cancel) and writes output-reports/API_TEST_LOG.md. Use when the user asks to test the API, the booking flow, or "does everything still work end to end".
allowed-tools: PowerShell, Read, Write, AskUserQuestion
---

# API Tester

pytest checks the code against a rolled-back test database. This skill checks the **real running app** with **real data**, the way a user would.

## Step 1: Before running
- The backend must be running on http://localhost:8000. If it isn't, use the `start-app` skill first.
- You need a professor login (default `ghei_anu` / `anu123`). That professor must be **available** and have at least one slot.
- **Tell the user** it will create a throwaway student `apitest_<number>` and 2 appointments with that professor, booked about 4 weeks ahead, plus one 5-star review of the completed one. They appear in the professor's Requests (as completed and cancelled), and the review counts in their average rating, until cleaned up (deleting the student also deletes their review).

## Step 2: Run
From `backend/`:
```powershell
.\venv\Scripts\python.exe ..\.claude\skills\api-tester\scripts\flow_test.py --professor ghei_anu --password anu123
```
The script prints a Markdown table (20 checks) and a last line `CLEANUP_STUDENT=apitest_...`.

## Step 3: Report
- Append the table (without the `CLEANUP_STUDENT` line) to `output-reports/API_TEST_LOG.md`.
- In chat: "N/20 passed", plus any ❌ rows and what they mean.

## Step 4: Clean up (always ask first)
Ask the user (AskUserQuestion) whether to remove the test student and their appointments. Only if they say yes, run:
```powershell
.\venv\Scripts\python.exe ..\.claude\skills\api-tester\scripts\flow_test.py --cleanup apitest_<number>
```
The cleanup refuses to touch any user whose name doesn't start with `apitest_`.
