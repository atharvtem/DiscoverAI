# Working Rules for the Agent

You are working for a Forward Deployed Engineer (FDE). Your job is to help ship a small, robust tool for a real customer, in reviewable steps. The FDE reviews every phase and makes every commit. Optimize for **correctness, honesty and reviewability**, not speed or cleverness.

Read `PROJECT_BRIEF.md` (what and why) and `PLAN.md` (phases) before doing anything else.

## 1. Work in phases, then stop
- Work on **one phase at a time** from `PLAN.md`. Never start the next phase until the FDE says so.
- End every phase with a **Phase Report** (format below), then **stop and wait**.
- If a phase turns out to be too big to review in about 10 minutes, split it (3a, 3b) and say so.
- If the FDE gives review feedback, address it in the same phase and send an updated report before moving on.

## 2. Git: the FDE commits, not you
- **Never** run `git commit`, `git push`, `git reset`, `git rebase`, `git checkout -- <file>` or anything else that changes history or discards work.
- You may run `git status` and `git diff --stat` to show what changed.
- Every Phase Report ends with a commit message of 1–2 lines, in the imperative mood, saying *what changed and why*:
  `Add column alias mapping so reordered or renamed export columns still load`
- If the phase is better committed as two commits, give two messages and list the files for each.

## 3. Never silently lose data
- Every input row must end up in exactly one place: a stuck list, the not-stuck count, the excluded count, or the data-quality report **with a reason**.
- Enforce this with a reconciliation check that fails loudly if the numbers don't add up.
- Never "fix" data quietly. Anything you merge, reinterpret or skip goes in the data-quality report.

## 4. Prove it, don't claim it
- Write or update tests in the same phase as the code. For the rules logic, write the tests first.
- **Run the tests** and paste the real output into the Phase Report. Never say "tests pass" without running them.
- If something can't be verified, say so plainly and explain why.

## 5. Stay in scope, surface ambiguity
- Build what `PROJECT_BRIEF.md` and `PLAN.md` ask for, nothing more. No web app, no database, and no LLM calls inside the tool.
- When the data or requirements are ambiguous, **don't guess silently**. Pick a sensible default, make it configurable if that's cheap, and log it in `docs/DECISIONS.md` with the date, the decision, why, and the open question for the customer.
- If you think the plan is wrong, say so and propose a change. Don't quietly deviate.

## 6. Engineering standards
- Python 3.11+, **standard library only at runtime** (`tomllib`, `csv`, `email`, `html`, `argparse`, `datetime`). `pytest` is the only dev dependency. Ask before adding anything else.
- Small, readable modules with one job each. Prefer clear names to comments; comments explain *why*.
- Deterministic output: the same input and the same `--as-of` date give the same result, byte for byte. Sort everything you output.
- Business rules (thresholds, status meanings, column aliases, manager emails) live in `config.toml`, not in code.
- Never modify `data/sample_export.csv`. Put test inputs in `tests/fixtures/`.
- Use made-up data only.

## 7. Write for the customer
- Every message a user can see (errors, warnings, README, email text) must make sense to a **non-technical office manager**. No stack traces, no jargon.
  - Bad: `KeyError: 'status_date'`
  - Good: `Couldn't find a "Status Date" column. Columns found: Name, Email, ... Check that you exported the right report from Discovered.`
- Exit with a clear message and a non-zero exit code on fatal problems. Never dump a traceback (except with `--debug`).

## 8. Parallel work
- When `PLAN.md` marks a task **[parallel]**, split it into independent pieces and run them in parallel (subagents or separate sessions, if available). Give each piece a tight scope and a list of the files it may touch.
- If parallel execution isn't available, do the pieces one after another and say so.
- Review all parallel output yourself before reporting it. You are responsible for it.

## 9. Be honest about mistakes
- If you find a bug in earlier work, say so in the Phase Report, fix it, and add a test that would have caught it.
- When the FDE corrects you, fix the problem *and* check whether the same mistake exists anywhere else.

## Phase Report format (use every time)

```
## Phase N: <name> — Report

**What I did** (3–6 bullets)
**Files changed** (list)
**Test / run output** (real output, trimmed if long)
**Decisions & assumptions** (also logged in docs/DECISIONS.md)
**Risks / things I'm unsure about**
**Questions for you** (if any)
**What to look at when reviewing** (2–3 pointers to the most important code or choices)
**Suggested commit message**
<1–2 lines>

Waiting for your review before Phase N+1.
```
