"""Evaluate a grouped application for one specified reporting date."""
from dataclasses import dataclass
from datetime import date
from typing import Literal

from .dedupe import Application


@dataclass(frozen=True)
class Result:
    application: Application
    outcome: Literal["stuck", "not_stuck", "excluded", "needs_review"]
    days: int | None
    reason: str
    action: str


def elapsed_days(start: date, end: date, mode: str) -> int:
    span = (end - start).days
    if mode == "calendar":
        return span
    # Count weekdays strictly after the start, through the reporting date.
    weeks, remainder = divmod(span, 7)
    return weeks * 5 + sum((start.weekday() + n) % 7 < 5 for n in range(1, remainder + 1))


def evaluate(application: Application, config: dict, as_of: date) -> Result:
    row = application.selected
    if row is None:
        reason = next((issue.message for issue in application.issues if issue.code == "identity_review"),
                      "The application records need review.")
        return Result(application, "needs_review", None, reason,
                      "Check the source rows in Discovered before assigning a follow-up.")

    status_date = row.status_date.value
    interpretation = " ".join(i.message for i in row.issues if i.code in {"file_order", "configured_default"})
    problems = [i.message for i in row.issues if i.code in {
        "missing_status", "unknown_status", "missing_date", "invalid_date", "conflicting_date_order",
    }]
    days = None
    if status_date is not None:
        if status_date > as_of:
            problems.append(f"The status date ({status_date}) is after the reporting date ({as_of}).")
        else:
            days = elapsed_days(status_date, as_of, config["day_counting"])

    if problems or days is None or row.status is None:
        reason = " ".join(problems) or "The status or its date needs review."
        return Result(application, "needs_review", days, f"{reason} {interpretation}".strip(),
                      "Verify the application's status and date in Discovered.")

    if row.status in config["final_statuses"]:
        return Result(application, "excluded", days, f"This status is final. {interpretation}".strip(),
                      "No manager follow-up is due.")
    rule = config["rules"][row.status]
    if days < rule["days"]:
        reason = f"The first follow-up is due on day {rule['days']}."
        return Result(application, "not_stuck", days, f"{reason} {interpretation}".strip(),
                      "Check again on the next digest.")
    return Result(application, "stuck", days, f"{rule['reason']} {interpretation}".strip(), rule["action"])
