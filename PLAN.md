# Build Plan: Stuck Candidates Digest

Work through these phases in order, **one at a time**. After each phase, write a Phase Report (see `AGENTS.md`) and stop. The FDE reviews the phase, commits it and tells you to continue.

Every phase lists:
- **Goal:** why the phase exists
- **Tasks:** what to do
- **Done when:** acceptance criteria you must show evidence for
- **Not in this phase:** scope guard

---

## Phase 0: Repo skeleton

**Goal:** a clean, runnable empty project so later diffs stay small and focused.

**Tasks**
- Create the layout from `PROJECT_BRIEF.md`: `stuck_candidates/` (package with `__init__.py` and `__main__.py`), `tests/`, `tests/fixtures/`, `docs/`, `evidence/`, `data/`.
- Make sure `data/sample_export.csv` is in place. Don't edit it.
- Add `pyproject.toml` (name, Python ≥ 3.11, `pytest` as an optional dev dependency, a console script entry point `stuck-candidates`).
- Add `.gitignore` (Python caches, virtualenvs, `output/`).
- Add one smoke test proving that `python -m stuck_candidates --help` runs.
- Create an empty `docs/DECISIONS.md` with a header and table format.

**Done when:** `pytest` passes and `python -m stuck_candidates --help` prints usage.
**Not in this phase:** any business logic.

---

## Phase 1: Profile the data (no tool code)

**Goal:** understand the real data before deciding any rules. Profile it *blind*: report what you find, don't assume.

**Tasks**
- Write a throwaway script `scripts/profile_csv.py` (standard library only) and run it on `data/sample_export.csv`.
- Write `docs/data_profile.md` covering:
  - row count, columns, and blank count per column
  - every distinct value per column with low cardinality (status, job, manager) with counts
  - every date format found, with counts, and whether day/month order can be determined from the data
  - date range (earliest and latest status date) and what that implies about the export window
  - duplicates: exact duplicate rows, same person + same job with different data, same person across different jobs
  - how people should be identified (name vs. email) and why
  - relationships between columns (for example: is a blank field random, or does it follow a pattern?)
  - anything that looks inconsistent or surprising
- End with **Implications for the design** and **Questions for the customer**.

**Done when:** every claim in the profile is backed by script output in the report.
**Not in this phase:** rules, thresholds or tool code. The FDE will review your findings and may correct them.

---

## Phase 2: Definition of done + config (drafts for the FDE)

**Goal:** turn the profile into an explicit definition of "stuck" that the FDE will own and rewrite.

**Tasks**
- Draft `DONE.md`:
  - **Stuck rules:** a table of status → threshold in days → reason (plain English) → suggested next action. Include which statuses are final and never stuck.
  - **Day counting:** calendar or business days (pick one, explain why, make it configurable), the `--as-of` date, and what happens with a missing status date.
  - **Who gets what:** routing by hiring manager, the Unassigned list, how duplicates are handled.
  - **Definition of done** for the tool as a whole (as a checklist).
  - **Assumptions** and **Questions for the customer**.
- Draft `config.toml` with: column aliases, status mapping (raw text → canonical status, case-insensitive), thresholds, final statuses, day-counting mode, manager email map (placeholder `example.com` addresses), office manager name and email, and the stale-export warning threshold.
- Log every judgment call in `docs/DECISIONS.md`.

**Done when:** every status found in Phase 1 appears in `DONE.md` and `config.toml`, and every customer question from Phase 1 is either answered by an assumption or listed as open.
**Not in this phase:** code. **The FDE will edit these files before the next phase. Re-read them before Phase 3.**

---

## Phase 3: Config loader + CSV loader

**Goal:** get any reasonable export into a list of raw records, or fail with a clear message.

**Tasks**
- `config.py`: load and validate `config.toml` using `tomllib`. Report bad config with a plain-English message.
- `loader.py`:
  - Read the file with encoding fallback: UTF-8 with BOM → UTF-8 → cp1252. Record which encoding was used and include an informational note when cp1252 fallback is used.
  - Match headers to canonical fields using the config aliases (case- and whitespace-insensitive), regardless of column order.
  - Keep unknown extra columns and report them as an info note ("Ignored column: 'Source'"), not an error.
  - Missing required column → a clear error that lists the columns found.
  - Empty file, or a header with no rows → a clean "no candidates found" result, not a crash.
  - Keep each row's original line number for reporting.
  - Missing Hiring Manager column → continue processing, treat managers as unassigned and report a prominent warning.
- Tests for each case above, with small fixtures.

**Done when:** all loader tests pass, and loading the sample gives the expected row count.
**Not in this phase:** date parsing, status mapping, dedupe.

---

## Phase 4: Normalization (dates, statuses, text)

**Goal:** turn raw strings into clean, typed values and record every problem.

**Tasks**
- `normalize.py`:
  - Trim whitespace and collapse internal spaces. Normalize email to lowercase.
  - Map statuses through the config. An unknown status is kept, flagged, and **never** stuck or dropped silently.
  - **Date parsing:** support at least ISO (`2026-11-10`), `12 Nov 2026`, and slash formats. For slash dates, determine day/month order **per file** from unambiguous values (a part above 12). If the file gives no evidence, use the configured default and flag each ambiguous date.
  - A missing or unparseable date is flagged with the reason; the row is kept.
  - Every issue gets a code, a plain-English message and the row number.
- Tests: each date format, file-level order detection (both directions plus the no-evidence case), blanks, garbage dates, unknown statuses, odd capitalization and whitespace. Include a file with evidence for both slash-date orders (such as 13/02/2026 and 02/14/2026). Verify that a date with two possible meanings (such as 03/04/2026) is flagged for manual review and left unresolved.

**Done when:** tests pass; running on the sample lists every issue found, with counts.
**Not in this phase:** dedupe, rules.

---

## Phase 5: Duplicates and identity

**Goal:** count each application once and never hide a conflict.

**Tasks**
- `dedupe.py`, keyed on **email + job title** (normalized):
  - Exact duplicate rows → keep one; report "merged N identical rows".
  - Same key with different data → show both versions and their source lines. If New candidate follows an interview or offer, route the group to manual review even when the dates clearly establish order. Also use manual review when tied or missing dates prevent a reliable choice. Keep these groups out of automatic manager follow-up until resolved.
  - When distinct versions name different nonblank hiring managers, require manual review before choosing a recipient. Compare names without regard to capitalization or spacing.
  - For other conflicts with a clear latest status date, retain the latest row and flag the conflict. Test the two observed returns to New candidate and verify that neither produces an automatic follow-up.
  - Same person on different jobs → separate applications, not duplicates. Optionally note it as info.
  - Rows with no email → fall back to name + job and flag that the match is weaker. If the group contains multiple distinct versions after counting exact copies, require manual review.
  - Track exact duplicate rows separately from additional conflicting source rows. Grouping conflicting records must not imply that they have been resolved.
- Tests for each case.

**Done when:** tests pass; the Phase Report shows every duplicate group found in the sample and what happened to it.
**Not in this phase:** rules.

---

## Phase 6: Rules engine (tests first)

**Goal:** decide, for each application, whether it's stuck, why, for how long, and what to do next, exactly as `DONE.md` says.

**Tasks**
- **First** write `tests/test_rules.py` from `DONE.md`: one test per rule, plus boundaries (exactly at the threshold, one day under), final statuses that are old, missing dates, unknown statuses, and calendar vs. business days. Show the failing run.
- Then implement `rules.py`: pure functions taking normalized records, config and the `as_of` date, returning a result per application: `stuck | not_stuck | excluded | needs_review` plus the reason, days in status and suggested action.
- Applications with a missing date are `needs_review` (they can't be measured), never silently treated as not stuck.

**Done when:** a failing test run and then a passing one are both shown in the report; every row in the `DONE.md` rules table has a test.
**Not in this phase:** output files.

---

## Phase 7: Data-quality report + reconciliation

**Goal:** make "nothing was silently lost" provable on every run.

**Tasks**
- `report.py`: gather every issue from loading, normalization, dedupe and rules into one structured data-quality report, grouped by type, in plain English, with row numbers.
- Reconciliation:
  rows read = exact duplicates removed
  + additional conflicting source rows
  + stuck + not stuck + excluded + needs review.
  Stop with a clear error if reconciliation fails.
- Example summary: 47 rows read · 1 exact duplicate removed · 2 conflicting source rows grouped · 15 stuck · 16 not stuck · 4 excluded · 9 need review.
- **Stale export check:** warn if the newest status date is more than the configured number of days before `--as-of`.
- Tests, including a deliberately broken pipeline that proves the reconciliation check fires.

**Done when:** tests pass; the summary line for the sample is shown in the report.
**Not in this phase:** emails, HTML.

---

## Phase 8: Output: email drafts + summary page

**Goal:** produce exactly what the office manager sends.

**Tasks**
- `render.py`:
  - One `.eml` per hiring manager using the `email` standard library, marked as an unsent draft (`X-Unsent: 1`). To: from config (blank + warning if missing); Subject: `Stuck candidates for <Manager> — week of <date>`. Body in plain text **and** simple HTML: a short friendly opener, then a table sorted by days stuck (descending) with Candidate, Job, Status, Days stuck, Why, Next action, and Assessment score if present. One line of contact info per candidate.
  - Managers with zero stuck candidates: by default no email, but list them in the summary (configurable).
  - `Unassigned.eml` addressed to the office manager for candidates without a hiring manager, explaining why they're there.
  - `summary.html`: a self-contained page (inline CSS, no external assets) with the run summary line, one section per manager, and the full data-quality report. It must print well.
  - All output goes in `output/<as-of date>/` and doesn't overwrite earlier runs.
- Tests: snapshot or golden-file tests for one `.eml` and the summary, and HTML escaping of names (for example `O'Brien <test>`).
- Include a dedicated manual-review section in summary.html
  with candidate name, job, review reason, source row numbers
  and suggested next action.

**Done when:** tests pass; the Phase Report includes the text of one generated email and the path of the summary page.
**Not in this phase:** CLI polish.

---

## Phase 9: CLI + end-to-end

**Goal:** one command does everything.

**Tasks**
- `cli.py`: `python -m stuck_candidates <file.csv> [--as-of YYYY-MM-DD] [--config config.toml] [--out output/] [--debug]`.
- If no file is given, pick the newest `.csv` in an `exports/` folder next to the tool (this makes "drop the file in the folder and double-click" possible) and say which file it used.
- Print the run summary line, warnings and where the output went. Clean exit codes: 0 ok, 1 input problem, 2 internal error.
- Add `run.bat` (Windows) and `run.sh` (Mac) wrappers that run the tool on the newest export and open the summary page.
- End-to-end tests: sample in → expected files out; determinism (two runs give byte-identical output).

**Done when:** an end-to-end run on the sample with `--as-of 2026-11-30` is shown, plus a passing determinism test.

---

## Phase 10: Messy fixtures + stress test  **[parallel]**

**Goal:** prove robustness against everything the customer brief lists, plus things it doesn't.

**Tasks (split into independent pieces)**
- **A. Fixture generator** `scripts/make_fixtures.py` (seeded, deterministic) creating: shuffled columns, renamed headers, an unknown extra column, blank managers, blank dates, mixed and garbage dates, day-first slash dates, exact and conflicting duplicates, the same person on several jobs, an unknown status, cp1252 and BOM encodings, header-only and zero-byte files, a missing required column, and a **15,000-row** file.
- **B. Tests** `tests/test_messy_inputs.py`: run the full pipeline on every fixture. It must not crash and must reconcile, and each test asserts the expected warning appears.
- **C. Performance:** time the 15k-row run and record the result.
- Include a fixture with the Hiring Manager column entirely
  absent. Verify that processing succeeds, the warning is
  displayed and stuck applications are routed to Unassigned.

**Done when:** all fixtures pass; the 15k run time is recorded in the Phase Report.

---

## Phase 11: README + fresh-machine test

**Goal:** the office manager can install and run this alone in under 10 minutes.

**Tasks**
- `README.md`, written for a non-technical reader on Windows (Mac notes second):
  1. What this does (3 lines)
  2. One-time setup: install Python (with the "Add to PATH" checkbox), download the tool
  3. Every Monday: export from Discovered → put the file in `exports/` → double-click `run.bat` → review and send the drafts
  4. What the summary means, including the data-quality section
  5. Changing settings (thresholds, manager emails) in `config.toml`, with examples
  6. Troubleshooting: the 5 most likely error messages and what to do about each
  - Keep .eml drafts as the primary workflow. If a draft fails to open or repeatedly opens, use summary.html: find the manager, copy only that manager’s follow-up table into a new email, enter the verified recipient, review, and send. Describe client compatibility only for workflows actually verified.
  - A short developer section at the bottom (tests, layout).
- **Fresh-clone test:** clone the repo into a temporary folder, follow the README *word for word*, time it, and report every step that was unclear or failed. Fix the README.

**Done when:** the fresh-clone run succeeds and the timing and friction points are in the Phase Report.

---

## Phase 12: Evidence + note drafts

**Goal:** give reviewers proof, not claims.

**Tasks**
- Save to `evidence/`: the full `pytest -v` output, the run output on the sample, the run output on the messiest fixture, the 15k timing, a sample `.eml` and `summary.html`, and the fresh-clone log.
- `evidence/README.md`: an index of what each file proves.
- Draft `NOTE.md` (half a page): what to build next, and what's reusable across ~200 customers. **The FDE will rewrite this in their own words.**

**Done when:** every claim in `README.md` and `DONE.md` is backed by something in `evidence/`.

---

## Phase 13: Final self-audit

**Goal:** catch what everything else missed.

**Tasks**
- Re-read `PROJECT_BRIEF.md`. For each requirement and robustness item, point to the code, test and evidence that covers it. Output this as a table.
- List known limitations honestly.
- Review `docs/DECISIONS.md`: are the open questions still open?

**Done when:** the table has no gaps, or every gap is explicitly listed as a known limitation.

---

## After submission: feedback round

When the FDE pastes reviewer feedback:
1. Make a table: each point → agree / partially agree / disagree → planned change or reasoning. **Don't start coding until the FDE approves the table.**
2. Then work through the agreed changes as small phases (F1, F2, …), each with its own Phase Report and commit message.
3. Keep `FEEDBACK_RESPONSE.md` up to date: point → what changed → commit → or why not.
