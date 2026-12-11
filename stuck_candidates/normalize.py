"""Normalize one whole export so slash dates can use evidence from any row."""
from dataclasses import dataclass
from datetime import date
import re
from typing import Literal

from .config import match_key
from .loader import RawRecord


@dataclass(frozen=True)
class Issue:
    line: int
    code: str
    message: str


@dataclass(frozen=True)
class StatusDate:
    value: date | None
    basis: Literal["explicit", "file_order", "configured_default", "unresolved"]


@dataclass
class NormalizedRecord:
    source: RawRecord
    candidate_name: str
    email: str
    job_title: str
    hiring_manager: str
    status: str | None
    status_date: StatusDate
    assessment_score: str
    issues: list[Issue]


MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def slash_options(text):
    match = re.fullmatch(r"([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})", text)
    options = {}
    if match:
        first, second, year = map(int, match.groups())
        for order, month, day in (("day-first", second, first), ("month-first", first, second)):
            try:
                options[order] = date(year, month, day)
            except ValueError:
                continue
    return options


def explicit_date(text):
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return date.fromisoformat(text)
    match = re.fullmatch(r"([0-9]{1,2}) ([a-z]{3}) ([0-9]{4})", text.lower())
    if match:
        day, month, year = match.groups()
        return date(int(year), MONTHS.index(month) + 1, int(day))
    raise ValueError


def interpret_date(text, options, evidence, default, line, issues):
    if not text:
        issues.append(Issue(line, "missing_date", "Status Date is blank. Check the application."))
    elif options:
        if len(set(options.values())) == 1:
            return StatusDate(next(iter(options.values())), "explicit")
        if len(evidence) < 2:
            if evidence:
                order = next(iter(evidence))
                basis = "file_order"
                explanation = "Other dates in this file support"
            else:
                order = default
                basis = "configured_default"
                explanation = "No date establishes the order, so the settings supply"
            value = options[order]
            issues.append(Issue(line, basis, f'Read "{text}" as {value}. {explanation} {order} order.'))
            return StatusDate(value, basis)
        issues.append(Issue(line, "conflicting_date_order",
                            f'Check "{text}" manually. This file uses both month-first and day-first dates.'))
    else:
        try:
            return StatusDate(explicit_date(text), "explicit")
        except ValueError:
            issues.append(Issue(line, "invalid_date", f'Couldn’t read "{text}" as a date. Check the application.'))
    return StatusDate(None, "unresolved")


def normalize(records: list[RawRecord], config: dict) -> list[NormalizedRecord]:
    date_texts = [" ".join(row.values["status_date"].split()) for row in records]
    options = {text: slash_options(text) for text in set(date_texts)}
    evidence = {order for choices in options.values() if len(choices) == 1 for order in choices}
    raw_statuses = config["status_mapping"]
    statuses = {match_key(name): value for name, value in raw_statuses.items()}
    result = []
    for raw, text in zip(records, date_texts):
        issues = []
        fields = {key: " ".join(value.split()) for key, value in raw.values.items()}
        fields["email"] = fields["email"].lower()
        for key, value in fields.items():
            if value != raw.values[key]:
                label = config["column_aliases"][key][0]
                issues.append(Issue(raw.line, "cleaned_text", f'Cleaned spacing or capitalization in {label}.'))
        label = fields.pop("status")
        status = statuses.get(match_key(label))
        if not status:
            message = f'Unrecognized status "{label}". Check the application.' if label else "Status is blank. Check the application."
            issues.append(Issue(raw.line, "unknown_status" if label else "missing_status", message))
        elif label not in raw_statuses:
            issues.append(Issue(raw.line, "status_case", f'Matched "{label}" using the configured status spelling.'))
        for key in ("candidate_name", "email", "job_title"):
            if not fields[key]:
                heading = config["column_aliases"][key][0]
                issues.append(Issue(raw.line, f"missing_{key}", f"{heading} is blank. Check the application."))
        if not fields["hiring_manager"]:
            issues.append(Issue(raw.line, "missing_manager", "Hiring Manager is blank. Follow-ups go to Unassigned."))
        fields.pop("status_date")
        parsed = interpret_date(text, options[text], evidence, config["default_slash_order"], raw.line, issues)
        result.append(NormalizedRecord(raw, **fields, status=status, status_date=parsed, issues=issues))
    return result
