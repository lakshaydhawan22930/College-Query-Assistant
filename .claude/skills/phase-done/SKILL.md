---
name: phase-done
description: Marks a build phase as completed in docs/plan.md — ticks its checklist, adds a row to the Progress log, and moves the "Current phase" line to the next phase. Use right after a phase's work is finished and verified, or when the user says a phase is done / asks to update the plan.
allowed-tools: Read, Edit
---

# Phase Done

Keep `docs/plan.md` in sync with reality as soon as a phase is finished.

## Steps
1. **Check it's really done.** Read the phase's checklist in `docs/plan.md`. Every box must be ticked, tests must pass (`pytest -q` in `backend/`), and its **Check:** line must have been verified. If something is still open, list it for the user and don't mark the phase done.
2. **Tick the boxes** `- [ ]` → `- [x]` for the work that was completed in this phase.
3. **Progress log** (the table under `## ✅ Progress log`):
   - Set this phase's row to `✅ Done`, with today's date and a short note (what was built, the test count, anything the user did themselves).
   - Set the next phase's row to `⏳ Next`, adding the row if it's missing.
4. **Current phase line** (line 6, read by the `phase-banner` hook): `**Current phase: N, <Name> (Phase N-1 done)**`.
5. **Tell the user** in one line: "Phase X marked done in plan.md. Next: Phase Y."

## Rules
- Only edit `docs/plan.md`.
- Never mark a phase done when its tests are failing.
