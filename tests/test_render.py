from concurrent.futures import ThreadPoolExecutor
from datetime import date
from email import policy
from email.parser import BytesParser
from html import escape
from pathlib import Path

import pytest

from stuck_candidates.config import load_config
from stuck_candidates.dedupe import deduplicate
from stuck_candidates.loader import load_csv
from stuck_candidates.normalize import normalize
from stuck_candidates.render import write_outputs
from stuck_candidates.report import build_report
from stuck_candidates.rules import evaluate


AS_OF = date(2026, 11, 30)
FIXTURES = Path("tests/fixtures")


def inputs(path):
    config = load_config()
    data = load_csv(path, config)
    apps = deduplicate(normalize(data.records, config), config)
    results = [evaluate(a, config, AS_OF) for a in apps]
    return build_report(data, results, config, AS_OF), config


def email_at(path):
    return BytesParser(policy=policy.default).parsebytes(path.read_bytes())


def test_golden_outputs_and_escaping(tmp_path):
    report, config = inputs(FIXTURES / "render.csv")
    summary = write_outputs(report, config, AS_OF, tmp_path)
    eml, = summary.parent.glob("*.eml")
    assert eml.read_bytes() == (FIXTURES / "expected-draft.eml").read_bytes()
    assert summary.read_bytes() == (FIXTURES / "expected-summary.html").read_bytes()
    message = email_at(eml)
    assert message["X-Unsent"] == "1"
    assert message["To"] == "dana.wu@example.com"
    assert message["Subject"] == "Stuck candidates for Dana Wu — week of 2026-11-30"
    assert "O'Brien <test>" in message.get_body(("plain",)).get_content()
    for html in [summary.read_text(), message.get_body(("html",)).get_content()]:
        assert "O&#x27;Brien &lt;test&gt;" in html and "<test>" not in html
    assert "Mike Torres (0)" in summary.read_text()


def test_unassigned_sorting_manual_review_and_quality(tmp_path):
    report, config = inputs("data/sample_export.csv")
    summary = write_outputs(report, config, AS_OF, tmp_path)
    html = summary.read_text()
    assert report.summary in html
    assert "Applications to check (7)" in html
    assert "Source rows: 6, 48" in html and "Source rows: 24, 25" in html
    for issues in report.issues.values():
        assert all(escape(i.message) in html for i in issues)
    unassigned = email_at(summary.parent / "Unassigned.eml")
    assert unassigned["To"] == config["office_manager"]["email"]
    assert "assign an owner" in unassigned.get_body(("plain",)).get_content()
    for path in summary.parent.glob("*.eml"):
        body = email_at(path).get_body(("plain",)).get_content()
        ages = [int(s.split(": ")[1]) for s in body.splitlines() if s.startswith("Calendar days in status:")]
        assert ages == sorted(ages, reverse=True)
        assert "Candidate: Tara Reyes" not in body
        assert "Candidate: Rosa Lopez\n" + "Contact: rosa.lopez@example.com\nJob: Plumber" not in body.replace("\r\n", "\n")


def test_recipient_warning_and_zero_option(tmp_path):
    report, config = inputs(FIXTURES / "render.csv")
    config["manager_emails"]["Dana Wu"] = ""
    config["email_managers_with_no_followups"] = True
    summary = write_outputs(report, config, AS_OF, tmp_path)
    messages = [email_at(p) for p in sorted(summary.parent.glob("*.eml"))]
    assert len(messages) == 2 and str(messages[0]["To"]) == ""
    assert "Add a recipient to the draft for Dana Wu before sending." in summary.read_text()
    assert "no follow-ups are due" in messages[1].get_body(("plain",)).get_content()


def test_concurrent_reruns_preserve_prior_drafts(tmp_path):
    report, config = inputs(FIXTURES / "render.csv")
    with ThreadPoolExecutor(2) as pool:
        summaries = list(pool.map(lambda _: write_outputs(report, config, AS_OF, tmp_path), range(2)))
    assert summaries[0].parent != summaries[1].parent
    def contents(summary):
        return {p.name: p.read_bytes() for p in summary.parent.iterdir()}
    assert contents(summaries[0]) == contents(summaries[1])


@pytest.mark.parametrize(("manager", "office", "warn"), [
    ("dana@EXAMPLE.COM", "office@company.test", True),
    ("dana@company.test", "office@example.com", True),
    ("dana@notexample.com", "office@company.test", False),
])
def test_placeholder_warning_before_drafts(tmp_path, manager, office, warn):
    report, config = inputs(FIXTURES / "render.csv")
    config["manager_emails"] = {"Dana Wu": manager}
    config["office_manager"]["email"] = office
    html = write_outputs(report, config, AS_OF, tmp_path).read_text()
    notice = "Replace example.com recipient addresses before sending."
    assert (notice in html) == warn
    if warn:
        assert html.index(notice) < html.index('href="Manager-')
        assert (manager if manager.lower().endswith("@example.com") else office) in html.split(notice)[1].split("</aside>")[0]
