from pathlib import Path

import pytest

from stuck_candidates.config import ConfigError, load_config, validate


@pytest.mark.parametrize(("original", "replacement", "message"), [
    ('"calendar"', '"daily"', "day_counting"),
    ('"month-first"', '"auto"', "default_slash_order"),
    ("= 14", "= -1", "whole number"),
    ("= false", '= "false"', "true or false"),
    ('["Assessment Score"]', '[" EMAIL  Address "]', "two fields"),
    ("days = 3", "days = true", "whole number"),
    ('["rejected"]', '["unknown"]', "mapped status"),
    ('["interview_requested",', '["unknown",', "recognized statuses"),
    ('[office_manager]', '[office]', "office_manager"),
    ('"office.manager@example.com"', '"missing"', "email address"),
    ('["Candidate Name", "Applicant Name"]', '[]', "at least one"),
])
def test_invalid_setting_names_the_problem(tmp_path, original, replacement, message):
    path = tmp_path / "settings.toml"
    path.write_text(Path("config.toml").read_text().replace(original, replacement))
    with pytest.raises(ConfigError, match=message):
        load_config(path)


@pytest.mark.parametrize("contents", [None, b"[broken", b"\xff"])
def test_unreadable_settings(tmp_path, contents):
    path = tmp_path / "settings.toml"
    if contents is not None:
        path.write_bytes(contents)
    with pytest.raises(ConfigError, match="Couldn’t read settings"):
        load_config(path)


def test_missing_manager_address_is_allowed(tmp_path):
    path = tmp_path / "settings.toml"
    path.write_text(Path("config.toml").read_text().replace("dana.wu@example.com", ""))
    assert load_config(path)["manager_emails"]["Dana Wu"] == ""


ESSENTIAL = ["candidate_name", "email", "job_title", "status", "status_date"]


@pytest.mark.parametrize("columns", [
    [],
    *[[name for name in ESSENTIAL if name != omitted] for omitted in ESSENTIAL],
    ESSENTIAL + ["hiring_manager"],
    ESSENTIAL + ["assessment_score"],
])
def test_required_columns_contract(columns):
    settings = load_config()
    settings["required_columns"] = columns
    with pytest.raises(ConfigError, match="required_columns"):
        validate(settings)
