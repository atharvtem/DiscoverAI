"""Independent acceptance cases for a fictional depot's Monday export."""
import csv
from email import policy
from email.parser import BytesParser
from html import unescape
from pathlib import Path
import re
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "tests/fixtures/depot.toml"
GENERATOR = ROOT / "scripts/make_fixtures.py"


@pytest.fixture(scope="module")
def exports(tmp_path_factory):
    folder = tmp_path_factory.mktemp("depot")
    reference = ROOT / "data/sample_export.csv"
    original = reference.read_bytes()
    subprocess.run([sys.executable, str(GENERATOR), str(folder)], check=True, cwd=ROOT)
    yield folder
    assert reference.read_bytes() == original


def run_export(source, output, config=CONFIG):
    return subprocess.run(
        [sys.executable, "-m", "stuck_candidates", str(source), "--as-of", "2026-12-14",
         "--config", str(config), "--out", str(output)],
        cwd=ROOT, capture_output=True, text=True,
    )


def successful_run(source, output, expected, config=CONFIG):
    run = run_export(source, output, config)
    assert run.returncode == 0, run.stderr
    summary = Path(run.stdout.splitlines()[-1])
    html = unescape(summary.read_text(encoding="utf-8"))
    assert expected in run.stdout and expected in html
    return html, sorted(summary.parent.glob("*.eml"))


def read_draft(path):
    message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    return str(message["To"]), message.get_body(("plain",)).get_content()


def test_messy_applications(exports, tmp_path):
    # 14 Dec minus 10 Dec is exactly four days. The other job for the same
    # person is one day old. The two conflicting rows represent one review.
    expected = ("8 rows read · 1 exact duplicate removed · 1 conflicting source row grouped · "
                "1 stuck · 1 not stuck · 1 excluded · 3 need review")
    source = exports / "messy.csv"
    assert source.read_bytes().startswith(b"\xef\xbb\xbf")
    html, drafts = successful_run(source, tmp_path, expected)
    assert [p.name for p in drafts] == ["Unassigned.eml"]
    to, body = read_draft(drafts[0])
    assert to == "office@depot.test"
    assert [line for line in body.splitlines() if line.startswith("Candidate:")] == ["Candidate: Ana Field"]
    assert "Job: Depot Clerk" in body and "Calendar days in status: 4" in body
    assert "Next action: Check the trial notes and confirm the next step." in body
    assert "2026-12-10" in body and "day-first" in body

    review = html.split('<section id="review">')[1].split("</section>")[0]
    for name in ("Bo Reed", "Di Park", "Em Day"):
        assert name in review
    assert "Ana Field" not in review and "Cy Vale" not in review
    for detail in ('Ignored column: "Channel"', "Identical rows", "Source rows: 5, 6",
                   "Paused", "Status Date is blank", "Hiring Manager is blank"):
        assert detail in html


def test_configurable_threshold_on_same_export(exports, tmp_path):
    # In the Windows fixture the trial is four calendar days old. Raising the
    # depot rule to five days should leave this customer with no draft.
    custom = tmp_path / "five-day.toml"
    settings = CONFIG.read_text(encoding="utf-8").replace("assessment_completed = { days = 4,",
                                                         "assessment_completed = { days = 5,")
    custom.write_text(settings, encoding="utf-8")
    html, drafts = successful_run(exports / "windows.csv", tmp_path / "output",
                                  "0 stuck · 1 not stuck · 0 excluded · 0 need review", config=custom)
    assert "Windows-1252" in html and drafts == []


def test_missing_manager_routes_to_office(exports, tmp_path):
    html, drafts = successful_run(exports / "missing-manager.csv", tmp_path, "1 stuck · 0 not stuck · 0 excluded · 0 need review")
    assert "Hiring Manager column is missing" in html
    assert [p.name for p in drafts] == ["Unassigned.eml"]
    to, body = read_draft(drafts[0])
    assert to == "office@depot.test"
    assert "assign an owner" in body


def test_windows_encoding_and_manager_address(exports, tmp_path):
    html, drafts = successful_run(exports / "windows.csv", tmp_path, "1 stuck · 0 not stuck · 0 excluded · 0 need review")
    assert "Windows-1252" in html and "Renée Cole" in html
    for field in ("Person", "Step"):
        assert f"Row 2: Cleaned spacing or capitalization in {field}." in html
    assert 'Row 2: Matched "TRIAL DONE" using the configured status spelling.' in html
    draft, = drafts
    to, body = read_draft(draft)
    assert to == "noor@depot.test"
    assert "Candidate: Renée Cole" in body.splitlines() and "Calendar days in status: 4" in body


@pytest.mark.parametrize("filename", ["header-only.csv", "empty.csv"])
def test_empty_exports_are_explained(exports, tmp_path, filename):
    html, drafts = successful_run(exports / filename, tmp_path,
                                  "0 rows read · 0 exact duplicates removed · 0 conflicting source rows grouped · "
                                  "0 stuck · 0 not stuck · 0 excluded · 0 need review")
    assert "No candidates found." in html and drafts == []


def test_missing_required_column_stops_without_output(exports, tmp_path):
    output = tmp_path / "output"
    run = run_export(exports / "missing-required.csv", output)
    assert run.returncode == 1
    assert "Columns found:" in run.stderr and "Changed" in run.stderr
    assert "Check the report you exported" in run.stderr and "Traceback" not in run.stderr
    assert not output.exists()


def test_stress_export_recipients_and_review_rows(exports, tmp_path):
    # Independently read the four fixture cohorts, without calling application
    # normalization, grouping, date parsing, or rule evaluation.
    source = exports / "stress.csv"
    with source.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == len({r["Mailbox"] for r in rows}) == 15_000
    followups = sorted(r["Mailbox"] for r in rows if r["Step"] == "Trial done" and r["Changed"] == "2026-12-10")
    review_lines = [i for i, r in enumerate(rows, start=2) if r["Changed"] == ""]
    assert len(followups) == len(review_lines) == 3750
    html, drafts = successful_run(source, tmp_path,
                                 "15000 rows read · 0 exact duplicates removed · 0 conflicting source rows grouped · "
                                 "3750 stuck · 3750 not stuck · 3750 excluded · 3750 need review")
    contacts = []
    for draft in drafts:
        _, body = read_draft(draft)
        contacts.extend(line.removeprefix("Contact: ") for line in body.splitlines() if line.startswith("Contact: "))
    assert sorted(contacts) == followups
    review = html.split('<section id="review">')[1].split("</section>")[0]
    assert sorted(int(i) for i in re.findall(r"Source rows: (\d+)<", review)) == review_lines
    assert "Status Date is blank" in review


def test_fixture_generator_is_repeatable(exports, tmp_path):
    subprocess.run([sys.executable, str(GENERATOR), str(tmp_path)], check=True, cwd=ROOT)
    names = sorted(p.name for p in exports.glob("*.csv"))
    assert names == ["empty.csv", "header-only.csv", "messy.csv", "missing-manager.csv", "missing-required.csv",
                     "stress.csv", "windows.csv"]
    assert all((exports / name).read_bytes() == (tmp_path / name).read_bytes() for name in names)
