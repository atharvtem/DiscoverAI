# Evidence for the Monday hiring digest

Start with the [office manager’s sample summary](sample/summary.html). Under **Applications to check**, find Rosa Lopez’s Plumber application. Rows 6 and 48 disagree. The summary keeps both versions available for review. The manager drafts contain only applications eligible for follow-up.

## Verified runs

The test, reference, messy and stress runs were refreshed for the Phase 13 notice corrections on an Apple Silicon Mac with Python 3.11.15. The input-error examples and fresh-copy checks are earlier captures. All applicants and recipients in the saved outputs are fictional. The absolute paths in the run logs identify the original test machine. Use the relative links here to open the saved copies.

| Evidence | What it shows |
| --- | --- |
| [Full verbose test run](pytest.txt) | All 151 tests passed. The file lists each test case, its outcome and the runtime environment. |
| [Input error examples](input-errors.txt) | A missing required column and a location where drafts cannot be saved both give a corrective message and exit code 1. |
| [Reference export run](sample-run.txt) | For November 30, 47 input rows reconcile to 44 applications, one extra exact copy and two additional conflicting rows. There are 21 follow-ups, 12 below threshold, four excluded and seven for manual review. |
| [Summary](sample/summary.html) and drafts for [Dana Wu](sample/Manager-001-Dana-Wu.eml), [Mike Torres](sample/Manager-002-Mike-Torres.eml) and [Unassigned](sample/Unassigned.eml) | Complete files from that same run. The drafts contain 12, four and five candidate entries respectively. The summary links all three and warns that the addresses are placeholders. |
| [Messy export run](messy-run.txt) | A fictional depot customer uses different headers, statuses, recipients and a four-day trial reminder. Eight input rows produce one follow-up and three manual-review applications. The log explains reordered columns, mixed date formats and Ana Field’s separate jobs. It also identifies the duplicate, date interpretation, missing manager and unresolved records by source line. |
| [15,000-row run and timing](stress-run.txt) | One full CLI invocation took 0.51 seconds of wall time on this Mac, from process start through writing drafts and summary. Fixture generation was outside the timed command. Each of the four outcome groups contained 3,750 applications. |
| [Fresh-copy log and FDE walkthrough](fresh-clone.txt) | An automated Mac run used an existing Python installation. Separately, the FDE extracted a fresh copy, changed the recipients, copied the sample export, double-clicked run.command in Finder and observed the summary open. Total human onboarding time was unmeasured. |

## Where to check the behavior

Use the filenames below as search terms in the [verbose results](pytest.txt). Each test’s inputs and assertions are in [tests](../tests/).

| README or definition-of-done claim | Evidence to inspect |
| --- | --- |
| Select the latest CSV, accept a reporting date, explain input failures, preserve earlier runs | `test_cli.py` exercises command-line entry points, exit codes, launcher handoff and complete reruns. The fresh-copy log adds a Finder walkthrough. |
| Recognize headings and encodings, handle empty files, preserve extra fields, continue without a manager column | `test_loader.py`, `test_config.py` and `test_messy_inputs.py`. The latter checks the Unassigned recipient and candidate contents through the real CLI. |
| Clean text, interpret slash dates with visible evidence, flag unknown or missing values | `test_normalize.py` and `test_profile.py`. The reference and messy run logs show opposite slash-date orders. |
| Preserve separate jobs, exact copies, conflicts and uncertain identity or ownership | `test_dedupe.py` exercises missing email, different owners and returns to New candidate. The saved summary shows both conflicting sample applications. |
| Apply configured status thresholds, final statuses, calendar or weekday counting, and manual review | `test_rules.py` covers each threshold at one day below, on the first eligible day and above it. It also covers unusable dates, old final statuses and unresolved groups. `test_messy_inputs.py` changes a trial reminder from day four to day five and checks the same application again. |
| Account for each input row once, keep warnings separate and warn about old activity | `test_report.py` includes a deliberately duplicated line hiding an omitted line, altered sources, multiple issues on one application and the activity-age boundary. |
| Prepare recipient-specific drafts and a self-contained summary with review reasons, next actions and source rows | `test_render.py` checks the email contents, HTML escaping, missing and placeholder recipients, and byte-identical reruns. Open the saved summary for the layout and its per-manager tables. |

## Assumptions and limits

The [brief](../PROJECT_BRIEF.md) describes the office manager’s weekly task and estimated two-hour burden. Time saved after adoption has not been measured. The [definition of done](../DONE.md) identifies proposed follow-up days, status meanings and open customer questions. The tests prove how the tool applies those choices. The [sample profile](../docs/data_profile.md) documents the fields actually supplied, including the absence of call history, booking details, application IDs and export-generation time. Export coverage remains a customer question.

The stress timing is a single processing measurement. The under-ten-minute first-time setup target still requires a timed human walkthrough. Windows installation and double-click operation, printing on the customer’s equipment, and editing and sending a draft in the customer’s email client remain unverified. The FDE’s earlier Mac email attempt repeatedly opened drafts. The README gives a manual fallback using one manager’s table. No delivery or send test is claimed.

## Reproduce the captures

From the project folder with the development environment active:

```sh
python -m pytest -v
python -m stuck_candidates data/sample_export.csv --as-of 2026-11-30 --out output/phase12-sample
python scripts/make_fixtures.py output/phase12-fixtures
python -m stuck_candidates output/phase12-fixtures/messy.csv --config tests/fixtures/depot.toml --as-of 2026-12-14 --out output/phase12-messy
/usr/bin/time -p python -m stuck_candidates output/phase12-fixtures/stress.csv --config tests/fixtures/depot.toml --as-of 2026-12-14 --out output/phase12-stress
```

The final timing command is for macOS. The SHA-256 of the read-only reference CSV at capture was `2979749304a2b496d97b8d29f465f7c60d8818a4cd82e7e2b51e553189914151`.
