from datetime import date

import pytest

from stuck_candidates.config import load_config
from stuck_candidates.loader import RawRecord, load_csv
from stuck_candidates.normalize import normalize


def sample_dates(*dates, order="month-first", **changes):
    config = load_config()
    config["default_slash_order"] = order
    records = []
    for line, text in enumerate(dates, 2):
        values = dict(candidate_name="Lee", email="lee@example.com", status="Rejected",
                      job_title="Plumber", assessment_score="", hiring_manager="Dana", status_date=text)
        values.update(changes)
        records.append(RawRecord(line, values, {}))
    return normalize(records, config)


@pytest.mark.parametrize("text", ["2024-02-29", "29 Feb 2024", "29/2/2024", "2/29/2024"])
def test_unambiguous_dates(text):
    row, = sample_dates(text)
    assert row.status_date.value == date(2024, 2, 29)
    assert row.status_date.basis == "explicit"
    assert not row.issues


@pytest.mark.parametrize(("order", "month"), [("month-first", 3), ("day-first", 4)])
def test_configured_assumption(order, month):
    row, invalid = sample_dates("03/04/2026", "31/02/2026", order=order)
    assert row.status_date.value.month == month
    assert row.status_date.basis == "configured_default"
    assert row.issues[0].code == "configured_default"
    assert row.issues[0].line == 2 and order in row.issues[0].message
    assert invalid.status_date.value is None


@pytest.mark.parametrize(("later", "month"), [("13/02/2026", 4), ("02/14/2026", 3)])
def test_whole_file_evidence(later, month):
    row, _ = sample_dates("03/04/2026", later)
    assert row.status_date.value.month == month
    assert row.status_date.basis == row.issues[0].code == "file_order"


def test_conflicting_orders_only_block_dates_with_two_meanings():
    rows = sample_dates("03/04/2026", "13/02/2026", "02/14/2026", "02/02/2026")
    assert rows[0].status_date.value is None
    assert rows[0].status_date.basis == "unresolved"
    assert rows[0].issues[0].code == "conflicting_date_order"
    assert [r.status_date.value.day for r in rows[1:]] == [13, 14, 2]


@pytest.mark.parametrize(("text", "code"), [("", "missing_date"), ("never", "invalid_date"),
                                           ("2026-02-29", "invalid_date")])
def test_bad_date_retains_row(text, code):
    row, = sample_dates(text)
    assert row.status_date.value is None
    assert row.issues[0].code == code
    assert row.source.values["status_date"] == text


@pytest.mark.parametrize("status", ["Unlisted", ""])
def test_unknown_and_blank_status(status):
    row, = sample_dates("2026-12-01", status=status)
    assert row.status is None and row.source.values["status"] == status
    assert row.issues[0].code == ("unknown_status" if status else "missing_status")


def test_cleaning_keeps_original():
    row, = sample_dates("2026-12-01", status="  NEW   Candidate ", email=" LEE@example.com ",
                        candidate_name=" Lee   Smith ", hiring_manager=" ")
    assert (row.status, row.email, row.candidate_name) == ("new_candidate", "lee@example.com", "Lee Smith")
    assert row.source.values["candidate_name"] == " Lee   Smith "
    assert {issue.code for issue in row.issues} == {"cleaned_text", "missing_manager", "status_case"}
    assert all(issue.line == row.source.line for issue in row.issues)


def test_sample_preserves_all_lines_and_date_provenance():
    config = load_config()
    records = normalize(load_csv("data/sample_export.csv", config).records, config)
    assert [r.source.line for r in records] == list(range(2, 49))
    assert sum(r.status_date.value is None for r in records) == 5
    inferred, = [r for r in records if r.status_date.basis == "file_order"]
    assert inferred.status_date.value == date(2026, 11, 12)


def test_missing_identity_fields_are_reported():
    row, = sample_dates("2026-12-01", candidate_name="", email="", job_title="")
    assert {i.code for i in row.issues} == {"missing_candidate_name", "missing_job_title", "missing_email"}
