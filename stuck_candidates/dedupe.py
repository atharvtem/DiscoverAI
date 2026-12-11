"""Group source records by application and retain every version for review."""
from collections import defaultdict
from dataclasses import dataclass

from .config import match_key
from .normalize import Issue, NormalizedRecord


@dataclass
class Application:
    records: list[NormalizedRecord]
    selected: NormalizedRecord | None
    exact_duplicates: int
    additional_conflicting_rows: int
    issues: list[Issue]


def identity(row):
    job = match_key(row.job_title)
    if job and row.email:
        return ("email", row.email, job)
    if job and row.candidate_name:
        return ("name", match_key(row.candidate_name), job)
    return ("line", row.source.line)


def choose_version(versions, prior_stages):
    if len(versions) == 1:
        return versions[0], None

    reasons = []
    if not versions[0].email:
        reasons.append("Confirm these records belong to the same person. They share only a name and job.")
    managers = {match_key(row.hiring_manager) for row in versions if row.hiring_manager}
    if len(managers) > 1:
        reasons.append("The records name different hiring managers. Confirm who owns the application.")
    if reasons:
        return None, " ".join(reasons)

    for row in versions:
        if row.status_date.value is None or row.status_date.basis == "configured_default":
            return None, "Check the status dates. A date is missing, unreadable, or based on the default date order."

    prior_dates = [r.status_date.value for r in versions if r.status in prior_stages]
    if prior_dates:
        first_prior = min(prior_dates)
        if any(r.status == "new_candidate" and r.status_date.value > first_prior for r in versions):
            return None, "Check the application history. New candidate follows an interview or offer."

    latest = max(r.status_date.value for r in versions)
    winners = [r for r in versions if r.status_date.value == latest]
    if len(winners) > 1:
        return None, "Check the application history. Different records share the latest status date."
    return winners[0], None


def deduplicate(records: list[NormalizedRecord], config: dict) -> list[Application]:
    groups = defaultdict(list)
    for row in sorted(records, key=lambda record: record.source.line):
        groups[identity(row)].append(row)

    applications = []
    for key, group in groups.items():
        first_line = group[0].source.line
        issues = []
        copies = defaultdict(list)
        for row in group:
            source = row.source
            signature = (frozenset(source.values.items()), frozenset(source.extras.items()), source.cell_count)
            copies[signature].append(row)
        versions = []
        for identical in copies.values():
            versions.append(identical[0])
            if len(identical) > 1:
                lines = ", ".join(str(r.source.line) for r in identical)
                issues.append(Issue(identical[0].source.line, "exact_duplicate",
                                    f"Merged {len(identical)} identical rows (lines {lines})."))
        selected, reason = choose_version(versions, config["duplicate_review"]["new_candidate_after"])
        if key[0] == "line":
            selected = None
            reason = "Check the name, email, and job. There is too little information to identify the application."
        elif key[0] == "name":
            issues.append(Issue(first_line, "weak_identity",
                                "Email is blank. Confirm the application identified by name and job."))
        if reason:
            issues.append(Issue(first_line, "identity_review", reason))
        elif len(versions) > 1:
            issues.append(Issue(first_line, "conflicting_records",
                                f"Records differ. Used the latest status date on line {selected.source.line}."))
        applications.append(Application(group, selected, len(group) - len(versions), len(versions) - 1, issues))
    return applications
