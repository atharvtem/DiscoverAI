# Project Brief: Stuck Candidates Digest

## The customer
A 60-person home services company (HVAC, plumbing, electrical and office roles) that hires through **Discovered**, a hiring platform.

## Their request (verbatim)
> "Every Monday our office manager exports last week's applicants from Discovered to a spreadsheet, then spends two hours figuring out which candidates are stuck: who finished the assessment but nobody called, who was invited to interview but never booked, and who has been sitting in one status for more than a week. Then she emails each hiring manager their list. Can you make this go away?"

## The real problem
The office manager loses about 2 hours every week to a repetitive judgment task, and candidates fall through the cracks while she does it. Success means she runs **one command** on Monday and gets **ready-to-send emails for each hiring manager**, and she can **trust that nothing was missed**.

## Users
- **Office manager** (runs the tool): non-technical, probably on Windows. Must be able to follow the README without help.
- **Hiring managers** (receive the emails): busy, in the field. Their list must be short, clear and actionable.

## What to build
A command-line tool that:
1. **Reads** the weekly CSV export from Discovered.
2. **Cleans and normalizes** it: column names, dates, statuses, duplicates.
3. **Finds stuck candidates** using rules defined in `DONE.md` (written in Phase 2) with thresholds in `config.toml`.
4. **Produces output** for each hiring manager: every stuck candidate, **why** they're stuck, **how many days** they've been stuck, and the **suggested next action**.
5. **Reports data problems** in plain English, so nothing is silently dropped.

## Output decision (current)
- **One `.eml` email draft per hiring manager.** The office manager already sends these lists by email, so the tool produces exactly a draft for her to review and send. Opening, editing, and sending in the customer’s email client still require verification.
- **One `summary.html`**: an at-a-glance overview of all managers plus the data-quality report, viewable in any browser.
- Candidates with **no hiring manager** go to an "Unassigned" list addressed to the office manager. They are never dropped.
- Manager email addresses come from `config.toml`. If one is missing, the draft is still produced with a blank "To" line and a warning.

## Input
- Sample file: `data/sample_export.csv`. **Do not modify it.**
- Columns in the sample: Candidate Name, Email, Job Title, Hiring Manager, Status, Status Date, Assessment Score.
- Real exports may differ in column order, naming and content.

## Robustness requirements (from the customer brief)
The tool must cope with each of the following **and tell the user about it**:
- Missing or blank fields (no hiring manager, no status date)
- Dates in more than one format
- Duplicate candidates, and the same person applying to two jobs
- Columns in a different order, or an extra column the tool has never seen
- An empty file, and a very large file (10,000+ rows)

Also handle: Excel encodings (UTF-8 BOM, cp1252), stray whitespace, inconsistent capitalization, unknown status values, and a missing required column (clear error, no crash).

## Constraints
- Python 3.11+, standard library only at runtime; `pytest` for tests.
- Must install and run **on a fresh machine in under 10 minutes** following the README.
- Deterministic: an `--as-of YYYY-MM-DD` option sets "today" for day counts. It defaults to the current date.
- Thresholds, status meanings, column aliases and manager emails live in `config.toml`.
- Made-up data only.

## Deliverables (the FDE submits these)
1. Repository with code and an office-manager-friendly `README.md`
2. `DONE.md`: definition of "stuck" and of done, plus questions for the customer
3. `evidence/`: test output and run output against normal and messy input
4. `logs/`: raw agent session logs (Codex sessions; the FDE handles this)
5. `NOTE.md`: half a page on what to build next and what's reusable across ~200 customers

## How the work will be judged (keep these in mind)
Problem framing · Agent direction · Self-verification with evidence · Robustness (no crashes, no silent data loss) · Plain-English communication · Response to feedback · Reuse thinking.

## Intended repo layout
```
README.md            office-manager instructions
DONE.md              definition of stuck/done + customer questions
NOTE.md              next steps + reuse
AGENTS.md            agent working rules (auto-loaded by Codex)
PROJECT_BRIEF.md     this file
PLAN.md              phased build plan
config.toml          thresholds, statuses, column aliases, manager emails
stuck_candidates/    package (loader, normalize, dedupe, rules, report, render, cli)
tests/               tests + fixtures/
data/                sample_export.csv (read-only)
docs/                data_profile.md, DECISIONS.md
evidence/            captured test and run output
output/              generated files (git-ignored)
```
