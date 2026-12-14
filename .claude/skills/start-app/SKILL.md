---
name: start-app
description: Starts the College Query Assistant locally (FastAPI backend on port 8000 and React/Vite frontend on port 5173) and checks both respond. Use when the user asks to start, run, launch or open the app, or to check that a phase works in the browser.
allowed-tools: PowerShell, Read
---

# Start App

Start the backend and frontend in the background, then prove they are up. All paths are relative to the project root (the `College Query Assistant` folder) and must be quoted, because the folder name has spaces.

## Steps

1. **Check the setup.** Never open or print `backend/.env`; only test whether it exists.
   - `Test-Path backend\.env`: if it's missing, tell the user to copy `backend\.env.example` to `backend\.env` and fill it in, then stop.
   - `Test-Path backend\venv\Scripts\python.exe`: if it's missing, run
     `cd backend; python -m venv venv; .\venv\Scripts\python.exe -m pip install -r requirements.txt`.
   - `Get-Command npm`: if npm isn't found, say Node.js is not installed (https://nodejs.org, LTS version), start **only the backend**, and continue.
   - `Test-Path frontend\node_modules`: if it's missing and npm exists, run `cd frontend; npm install`.

2. **Check whether the app is already running** (so it isn't started twice):
   `Get-NetTCPConnection -LocalPort 8000,5173 -State Listen -ErrorAction SilentlyContinue`.
   Skip starting any port that is already listening.

3. **Start the backend** with `run_in_background: true`:
   `cd backend; .\venv\Scripts\fastapi.exe dev --port 8000`

4. **Start the frontend** (only if npm exists) with `run_in_background: true`:
   `cd frontend; npm run dev`

5. **Check that both respond.** Retry up to 10 times, about 2 seconds apart, until each answers:
   - Backend: `Invoke-RestMethod http://localhost:8000/health` must return `status = ok`.
   - Frontend: `(Invoke-WebRequest http://localhost:5173 -UseBasicParsing).StatusCode` must be `200`.
   If one never answers, read the end of its background output and explain the error in plain words. Common causes: a wrong `DATABASE_URL` password, Postgres not running, or a port already in use.

6. **Report** in a short table: each part, its URL, and ✅/❌. Also mention:
   - API docs (all endpoints, clickable): http://localhost:8000/docs
   - App: http://localhost:5173

## Rules
- Never read, print or edit `backend/.env`.
- Don't stop or kill processes you didn't start. If a port is taken by something else, tell the user.
