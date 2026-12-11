import pytest

from stuck_candidates.config import load_config
from stuck_candidates.dedupe import deduplicate
from stuck_candidates.loader import RawRecord, load_csv
from stuck_candidates.normalize import normalize


def group(*changes):
    config = load_config()
    rows = []
    for line, change in enumerate(changes, 2):
        values = dict(candidate_name="Lee", email="lee@example.com", job_title="Plumber",
                      hiring_manager="Dana", status="New candidate", status_date="2026-11-10",
                      assessment_score="")
        rows.append(RawRecord(line, values | change, {}))
    return deduplicate(normalize(rows, config), config)


def test_exact_and_conflicting_counts_are_disjoint():
    app, = group({}, {}, {"status": "Send Assessment", "status_date": "2026-11-11"})
    assert (app.exact_duplicates, app.additional_conflicting_rows) == (1, 1)
    assert app.selected.source.line == 4
    assert [r.source.line for r in app.records] == [2, 3, 4]
    assert [i.code for i in app.issues] == ["exact_duplicate", "conflicting_records"]


@pytest.mark.parametrize("date", ["2026-11-10", "", "04/03/2026"])
def test_uncertain_conflict_stays_open(date):
    app, = group({}, {"status": "Offer Sent", "status_date": date})
    assert app.selected is None
    assert app.issues[-1].code == "identity_review"


def test_intermediate_return_to_new_is_preserved():
    app, = group({"status": "Interview Scheduled"}, {"status_date": "2026-11-12"},
                 {"status": "Offer Sent", "status_date": "2026-11-15"})
    assert app.selected is None


def test_weak_matches_stay_separate_from_email_and_other_jobs():
    apps = group({}, {"email": ""}, {"email": "", "candidate_name": " LEE "},
                 {"job_title": "Electrician"}, {"email": "another@example.com"})
    assert [len(app.records) for app in apps] == [1, 2, 1, 1]
    assert any(i.code == "weak_identity" for i in apps[1].issues)
    assert apps[1].exact_duplicates == 0


@pytest.mark.parametrize("change", [{"job_title": ""}, {"candidate_name": "", "email": ""}])
def test_unidentifiable_rows_remain_individual(change):
    apps = group(change, change)
    assert len(apps) == 2
    assert all(a.selected is None and a.exact_duplicates == 0 for a in apps)


def test_cells_outside_normalized_values_still_count(tmp_path):
    path = tmp_path / "rows.csv"
    path.write_text("Candidate Name,Email,Job Title,Status,Status Date,Source\n"
                    "Lee,lee@example.com,Plumber,Rejected,2026-11-10\n"
                    "Lee,lee@example.com,Plumber,Rejected,2026-11-10,\n"
                    "Lee,lee@example.com,Plumber,Rejected,2026-11-10,Referral\n")
    config = load_config()
    app, = deduplicate(normalize(load_csv(path, config).records, config), config)
    assert app.selected is None
    assert (app.exact_duplicates, app.additional_conflicting_rows) == (0, 2)
    assert app.records[-1].source.extras == {"Source": "Referral"}


def test_profiled_groups_preserve_every_source():
    config = load_config()
    source = load_csv("data/sample_export.csv", config).records
    apps = deduplicate(normalize(source, config), config)
    groups = {tuple(r.source.line for r in a.records): a for a in apps if len(a.records) > 1}
    assert len(apps) == 44
    assert sorted(r.source.line for a in apps for r in a.records) == list(range(2, 49))
    assert set(groups) == {(5, 47), (6, 48), (24, 25)}
    assert groups[5, 47].selected.source.line == 5
    for lines in [(6, 48), (24, 25)]:
        app = groups[lines]
        assert app.selected is None
        assert app.additional_conflicting_rows == 1
        assert "New candidate follows" in app.issues[-1].message


def test_different_managers_require_review_even_with_clear_latest_date():
    app, = group({}, {"hiring_manager": "Mike", "status_date": "2026-11-11"},
                 {"hiring_manager": "", "status_date": "2026-11-12"})
    assert app.selected is None
    assert any("hiring manager" in i.message.lower() for i in app.issues)
    assert [r.source.line for r in app.records] == [2, 3, 4]


@pytest.mark.parametrize("manager", ["", "  DANA  "])
def test_only_distinct_nonblank_managers_block_selection(manager):
    app, = group({}, {"hiring_manager": manager, "status_date": "2026-11-11"})
    assert app.selected.source.line == 3


def test_distinct_name_only_records_need_review_despite_clear_date_order():
    app, = group({"email": ""}, {"email": ""}, {"email": "", "status_date": "2026-11-11"})
    assert app.selected is None
    assert (app.exact_duplicates, app.additional_conflicting_rows) == (1, 1)
    assert any(i.code == "identity_review" and "same person" in i.message for i in app.issues)


@pytest.mark.parametrize("count", [1, 2])
def test_single_distinct_name_only_record_can_proceed_with_warning(count):
    app, = group(*[{"email": ""}] * count)
    assert app.selected.source.line == 2
    assert any(i.code == "weak_identity" for i in app.issues)
    assert (app.exact_duplicates, app.additional_conflicting_rows) == (count - 1, 0)
