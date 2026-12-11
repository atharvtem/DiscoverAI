from datetime import date, timedelta

import pytest

from stuck_candidates.config import load_config
from stuck_candidates.dedupe import deduplicate
from stuck_candidates.loader import RawRecord, load_csv
from stuck_candidates.normalize import normalize


AS_OF = date(2026, 11, 30)


def evaluate_rows(*changes, as_of=AS_OF, config=None):
    from stuck_candidates.rules import evaluate

    config = config or load_config()
    base = dict(candidate_name="Lee", email="lee@example.com", job_title="Plumber",
                hiring_manager="Dana", status="Assessment Completed",
                status_date="2026-11-01", assessment_score="")
    rows = [RawRecord(i, base | change, {}) for i, change in enumerate(changes, 2)]
    app, = deduplicate(normalize(rows, config), config)
    return evaluate(app, config, as_of)


@pytest.mark.parametrize(("status", "threshold"), [
    ("New candidate", 8), ("Send Assessment", 8), ("Assessment Completed", 3),
    ("Interview Requested", 3), ("Interview Scheduled", 8), ("Offer Sent", 8),
])
@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_followup_boundary(status, threshold, offset):
    days = threshold + offset
    result = evaluate_rows(dict(status=status, status_date=(AS_OF - timedelta(days=days)).isoformat()))
    assert result.days == days
    assert result.outcome == ("not_stuck" if offset < 0 else "stuck")
    if offset >= 0:
        config = load_config()
        rule = config["rules"][config["status_mapping"][status]]
        assert (result.reason, result.action) == (rule["reason"], rule["action"])


def test_old_final_status_is_excluded():
    result = evaluate_rows(dict(status="Rejected"))
    assert (result.outcome, result.days) == ("excluded", 29)


@pytest.mark.parametrize("status", ["Rejected", "Offer Sent"])
@pytest.mark.parametrize("text", ["", "invalid", "2026-12-01"])
def test_unusable_dates_need_review_even_for_final_status(status, text):
    result = evaluate_rows(dict(status=status, status_date=text))
    assert result.outcome == "needs_review" and result.days is None
    assert result.reason and result.action


@pytest.mark.parametrize("status", ["", "Pending paperwork"])
def test_unknown_or_missing_status(status):
    assert evaluate_rows(dict(status=status)).outcome == "needs_review"


@pytest.mark.parametrize(("as_of", "mode", "days", "outcome"), [
    ("2026-11-27", "business", 0, "not_stuck"), ("2026-11-30", "calendar", 3, "stuck"),
    ("2026-11-30", "business", 1, "not_stuck"), ("2026-12-02", "business", 3, "stuck"),
    ("2026-12-07", "business", 6, "stuck"),
])
def test_day_zero_and_weekends(as_of, mode, days, outcome):
    config = load_config()
    config["day_counting"] = mode
    result = evaluate_rows(dict(status_date="2026-11-27"), config=config, as_of=date.fromisoformat(as_of))
    assert (result.days, result.outcome) == (days, outcome)


def test_config_controls_threshold_and_score_has_no_effect():
    config = load_config()
    config["rules"]["assessment_completed"]["days"] = 30
    for score in ("", "99"):
        assert evaluate_rows(dict(assessment_score=score), config=config).outcome == "not_stuck"


def test_unresolved_owner_blocks_even_two_overdue_versions():
    result = evaluate_rows({}, dict(hiring_manager="Mike", status_date="2026-11-02"))
    assert result.outcome == "needs_review" and result.days is None
    assert "different hiring managers" in result.reason
    assert [r.source.line for r in result.application.records] == [2, 3]


def test_default_date_assumption_visible_in_result():
    result = evaluate_rows(dict(status_date="03/04/2026"))
    assert result.outcome == "stuck"
    assert "month-first" in result.reason and "2026-03-04" in result.reason


def test_sample_regressions_have_one_review_result_each():
    from stuck_candidates.rules import evaluate

    config = load_config()
    rows = load_csv("data/sample_export.csv", config).records
    apps = deduplicate(normalize(rows, config), config)
    results = {tuple(r.source.line for r in a.records): evaluate(a, config, AS_OF) for a in apps}
    assert len(results) == 44
    for lines in [(6, 48), (24, 25)]:
        assert results[lines].outcome == "needs_review"
        assert "New candidate follows" in results[lines].reason
