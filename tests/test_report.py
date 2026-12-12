from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from stuck_candidates.config import load_config
from stuck_candidates.dedupe import deduplicate
from stuck_candidates.loader import load_csv
from stuck_candidates.normalize import normalize
from stuck_candidates.report import ReconciliationError, build_report
from stuck_candidates.rules import evaluate


AS_OF = date(2026, 11, 30)
SAMPLE = Path("data/sample_export.csv")
HEADER = "Candidate Name,Email,Job Title,Status,Status Date"


def pipeline(path=SAMPLE):
    config = load_config()
    export = load_csv(path, config)
    apps = deduplicate(normalize(export.records, config), config)
    results = [evaluate(app, config, AS_OF) for app in apps]
    return export, results, config, AS_OF


def test_sample_row_accounting():
    report = build_report(*pipeline())
    assert list(report.rows) == list(range(2, 49))
    assert report.counts == dict(stuck=21, not_stuck=12, excluded=4, needs_review=7,
                                 exact_duplicate=1, conflicting_source=2)
    assert len(report.results) == 44
    assert report.rows[47].category == "exact_duplicate"
    assert report.rows[47].application_line == 5
    for first, additional in [(6, 48), (24, 25)]:
        assert report.rows[first].category == "needs_review"
        assert report.rows[additional].category == "conflicting_source"
        assert report.rows[additional].application_line == first
    assert len(report.issues["missing_manager"]) == 10
    assert len(report.issues["missing_date"]) == 5
    assert len(report.issues["identity_review"]) == 2


def test_equal_totals_do_not_hide_repeated_and_missing_source(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text(HEADER + "\n" + "Lee,lee@example.com,Plumber,Rejected,2026-11-01\n" * 3)
    export, results, config, as_of = pipeline(path)
    members = results[0].application.records
    members[2] = members[1]
    with pytest.raises(ReconciliationError, match="Line 3 was counted twice"):
        build_report(export, results, config, as_of)


def test_missing_or_changed_source_stops_report():
    export, results, config, as_of = pipeline()
    with pytest.raises(ReconciliationError, match="missing from the digest: 2"):
        build_report(export, results[1:], config, as_of)
    row = results[0].application.selected
    row.source = replace(row.source, extras={"Source": "different"})
    with pytest.raises(ReconciliationError, match="does not match the input"):
        build_report(export, results, config, as_of)


def test_swapped_counts_cannot_hide_wrong_row_category():
    export, results, config, as_of = pipeline()
    app = next(r.application for r in results if r.application.exact_duplicates)
    app.exact_duplicates, app.additional_conflicting_rows = 0, 1
    with pytest.raises(ReconciliationError, match="duplicate or conflict counts disagree"):
        build_report(export, results, config, as_of)


def test_multiple_issues_one_outcome_and_file_notes(tmp_path):
    path = tmp_path / "messy.csv"
    path.write_bytes((HEADER + ",Other\nRenée,r@example.com,Plumber,Unknown,2026-12-01\n").encode("cp1252"))
    report = build_report(*pipeline(path))
    assert report.counts == {"needs_review": 1}
    assert set(report.issues) == {"future_date", "unknown_status", "missing_manager", "missing_manager_column",
                                  "short_row", "extra_column", "encoding_fallback"}
    assert report.issues["short_row"][0].line == 2
    assert report.issues["encoding_fallback"][0].severity == "info"
    assert report.issues["missing_manager_column"][0].severity == "warning"


@pytest.mark.parametrize(("older", "warn"), [("2026-11-16", False), ("2026-11-15", True), ("", False)])
def test_activity_age_uses_newest_usable_date(tmp_path, older, warn):
    path = tmp_path / "dates.csv"
    path.write_text(HEADER + f"\nLee,a@example.com,Plumber,Rejected,{older}\n"
                    "Kim,b@example.com,Plumber,Rejected,2026-12-01\n")
    report = build_report(*pipeline(path))
    assert ("old_activity" in report.issues) == warn


def test_empty_export(tmp_path):
    path = tmp_path / "empty.csv"
    path.touch()
    report = build_report(*pipeline(path))
    assert not report.rows and not report.results
    assert "empty_export" in report.issues


@pytest.mark.parametrize(("field", "key"), [("values", "candidate_name"), ("extras", "Source")])
def test_downstream_cannot_edit_source_in_place(field, key):
    export, results, config, as_of = pipeline()
    source = results[0].application.selected.source
    original = dict(getattr(export.records[0], field))
    try:
        getattr(source, field)[key] = "changed"
    except TypeError:
        pass
    else:
        # Exercise reconciliation so a regression shows whether the edit escaped detection.
        build_report(export, results, config, as_of)
        pytest.fail(f"Reconciliation accepted an in-place edit to {field}")
    assert getattr(export.records[0], field) == original


def test_reordered_mixed_dates_and_separate_jobs_are_informational(tmp_path, capsys):
    from stuck_candidates.cli import main

    path = tmp_path / "audit.csv"
    path.write_text("Status,Status Date,Job Title,Hiring Manager,Email,Candidate Name,Assessment Score\n"
                    "Assessment Completed,2026-11-25,Plumber,Dana Wu,alex@example.test,Alex Example,\n"
                    "Assessment Completed,25 Nov 2026,Electrician,Dana Wu,ALEX@example.test,Alex Example,\n")
    args = pipeline(path)
    report = build_report(*args)
    assert report.counts == {"stuck": 2}
    codes = ("column_order", "mixed_date_formats", "multiple_jobs")
    notices = [report.issues[code][0] for code in codes]
    assert all(n.severity == "info" and len(report.issues[n.code]) == 1 for n in notices)
    assert "Alex Example" in notices[2].message and "separate applications" in notices[2].message
    assert main([str(path), "--as-of", AS_OF.isoformat(), "--out", str(tmp_path)]) == 0
    html = next(tmp_path.rglob("summary.html")).read_text()
    stdout = capsys.readouterr().out
    assert all(n.message in html and n.message in stdout for n in notices)


def test_optional_columns_and_same_names_do_not_create_false_notices(tmp_path):
    path = tmp_path / "ordinary.csv"
    path.write_text(HEADER + ",Source\n"
                    "Alex,a@example.test,Plumber,Rejected,2026-11-25,x\n"
                    "Alex,b@example.test,Courier,Rejected,2026-11-24,y\n"
                    "Alex,,Courier,Rejected,bad date,z\n")
    report = build_report(*pipeline(path))
    assert {"column_order", "mixed_date_formats", "multiple_jobs"}.isdisjoint(report.issues)


@pytest.mark.parametrize(("dates", "mixed"), [
    (("11/11/2026", "11/15/2026"), False),
    (("15/11/2026", "11/16/2026"), True),
])
def test_slash_date_orders_in_format_notice(tmp_path, dates, mixed):
    path = tmp_path / "slash.csv"
    path.write_text(HEADER + "\n" + "".join(
        f"Lee,{index}@example.test,Plumber,Rejected,{text}\n" for index, text in enumerate(dates)
    ))
    report = build_report(*pipeline(path))
    assert ("mixed_date_formats" in report.issues) == mixed
    assert report.counts == {"excluded": 2}
