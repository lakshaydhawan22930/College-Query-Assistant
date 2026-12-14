---
name: folder-report
description: Scans a folder and writes a FOLDER_REPORT.md summarizing its files (counts by type, total size, largest files). Use when the user asks for a folder report, a summary of what's in a directory, or "what files are in here".
allowed-tools: Read, Glob, Write, Bash(python *)
---

# Folder Report

Produce a short, readable report about the contents of a folder.

## Steps

1. **Pick the folder.** Use the folder the user named. If they didn't name one,
   use the current working directory.

2. **Gather the facts with the bundled script.** Run:

   ```
   python .claude/skills/folder-report/scripts/count_files.py "<folder>"
   ```

   It prints JSON with `total_files`, `total_size_kb`, `by_extension` and
   `largest_files`. Don't count files by hand; the script is faster and exact.

3. **Read the template.** Open `.claude/skills/folder-report/templates/report_template.md`
   and fill in its placeholders using the JSON from step 2.

4. **Add one insight.** Under "Observations", write 1–3 plain-English sentences
   about what the folder seems to be for (e.g. "Mostly Python scripts, looks like
   a learning project"). You may use Glob or Read to peek at a file or two if it helps.

5. **Save the report** as `output-reports/FOLDER_REPORT.md` inside the scanned folder
   (create the `output-reports/` folder if it doesn't exist).

6. **Tell the user** in 2–3 lines: where the report is and the headline numbers.

## Rules

- Never modify or delete any file other than `output-reports/FOLDER_REPORT.md`.
- If the script fails (for example, Python isn't installed), say so and fall back
  to using Glob to list files, noting in the report that sizes are unavailable.
