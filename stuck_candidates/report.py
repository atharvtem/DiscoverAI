"""Account for each original CSV record before returning a digest report."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date

from .config import match_key
from .dedupe import identity
from .issues import Issue
from .loader import Export
from .rules import Result


class ReconciliationError(RuntimeError):
    """The report could not account for the input safely."""


def check(condition, detail):
    if not condition:
        raise ReconciliationError(f"Stopped before preparing the digest. {detail} "
                                  "Ask the person who maintains the tool to check this run.")


@dataclass(frozen=True)
class RowAccount:
    application_line: int
    category: str


@dataclass
class Report:
    results: list[Result]
    rows: dict[int, RowAccount]
    issues: dict[str, list[Issue]]
    counts: Counter
    summary: str


def reconcile(export, results):
    originals = {r.line: r for r in export.records}
    check(len(originals) == len(export.records), "Two input records share a source line.")
    rows = {}
    identities = set()
    for result in results:
        app = result.application
        check(app.records, "An application has no source rows.")
        members = sorted(app.records, key=lambda r: r.source.line)
        key = identity(members[0])
        check(key not in identities and all(identity(r) == key for r in members),
              f"Check the application grouping at line {members[0].source.line}.")
        identities.add(key)
        check(result.outcome in {"stuck", "not_stuck", "excluded", "needs_review"},
              "An application has an unknown outcome.")
        check(app.selected is not None or result.outcome == "needs_review",
              "An unresolved application was counted outside manual review.")
        anchor = app.selected or members[0]
        check(any(r is anchor for r in members), "The chosen record is outside its application.")
        anchor_line = anchor.source.line
        versions = set()
        counts = Counter()
        # Account for the selected version first, even when its source line is later.
        members.remove(anchor)
        members.insert(0, anchor)
        for row in members:
            source = row.source
            line = source.line
            check(line not in rows, f"Line {line} was counted twice.")
            check(originals.get(line) == source, f"Line {line} does not match the input.")
            signature = source.cell_signature()
            if row is anchor:
                category = result.outcome
            elif signature in versions:
                category = "exact_duplicate"
            else:
                category = "conflicting_source"
            versions.add(signature)
            rows[line] = RowAccount(anchor_line, category)
            counts[category] += 1
        check((counts["exact_duplicate"], counts["conflicting_source"]) ==
              (app.exact_duplicates, app.additional_conflicting_rows),
              f"The duplicate or conflict counts disagree at line {anchor_line}.")
    missing = originals.keys() - rows.keys()
    check(not missing, f"Input lines are missing from the digest: {', '.join(map(str, sorted(missing)))}.")
    return dict(sorted(rows.items()))


def quantity(count, singular, plural):
    return f"{count} {singular if count == 1 else plural}"


def export_notices(results):
    formats = set()
    jobs_by_email = defaultdict(dict)
    first_by_email = {}
    for result in results:
        for row in result.application.records:
            if row.email and row.job_title:
                first_by_email.setdefault(row.email, row)
                jobs_by_email[row.email].setdefault(match_key(row.job_title), row.job_title)
            value = row.status_date.value
            if value is None:
                continue
            text = row.source.values["status_date"].strip()
            if "/" in text:
                first, second, _ = text.split("/")
                if int(first) == int(second):
                    formats.add("slash dates")
                else:
                    formats.add("month-first slash dates" if int(first) == value.month else "day-first slash dates")
            elif "-" in text:
                formats.add("year-month-day")
            else:
                formats.add("day with a written month")

    if any(label.endswith(" slash dates") for label in formats):
        formats.discard("slash dates")  # Equal day and month do not establish a second order.
    if len(formats) > 1:
        yield Issue(None, "mixed_date_formats",
                    "Status dates are written in several formats: " + ", ".join(sorted(formats)) + ".", "info")
    for email, jobs in jobs_by_email.items():
        if len(jobs) > 1:
            row = first_by_email[email]
            who = row.candidate_name or email
            yield Issue(row.source.line, "multiple_jobs",
                        f"{who} appears under several jobs: {', '.join(sorted(jobs.values()))}. "
                        "These jobs are treated as separate applications.", "info")


def build_report(export: Export, results: list[Result], config: dict, as_of: date) -> Report:
    rows = reconcile(export, results)
    counts = Counter(account.category for account in rows.values())
    ordered = sorted(results, key=lambda r: min(v.source.line for v in r.application.records))
    issues = [*export.issues, *export_notices(ordered)]
    newest = None
    for result in ordered:
        issues.extend(result.application.issues)
        for record in result.application.records:
            issues.extend(record.issues)
            value = record.status_date.value
            if value is None:
                continue
            if value > as_of:
                issues.append(Issue(record.source.line, "future_date",
                                    f"The status date ({value}) is after the reporting date ({as_of})."))
            elif newest is None or value > newest:
                newest = value
    if newest and (as_of - newest).days > config["stale_export_warning_days"]:
        issues.append(Issue(None, "old_activity",
                            f"The newest recorded status date is {newest}. Check that the export covers the applications you need."))
    groups = defaultdict(list)
    for issue in sorted(issues, key=lambda i: (i.code, i.line or 0, i.message)):
        groups[issue.code].append(issue)
    summary = " · ".join([
        quantity(len(rows), "row read", "rows read"),
        quantity(counts["exact_duplicate"], "exact duplicate removed", "exact duplicates removed"),
        quantity(counts["conflicting_source"], "conflicting source row grouped", "conflicting source rows grouped"),
        f"{counts['stuck']} stuck", f"{counts['not_stuck']} not stuck",
        f"{counts['excluded']} excluded", quantity(counts["needs_review"], "needs review", "need review"),
    ])
    return Report(ordered, rows, dict(groups), counts, summary)
