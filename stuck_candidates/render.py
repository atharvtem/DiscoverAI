"""Write reviewable manager drafts and the office manager's printable summary."""
from collections import defaultdict
from datetime import date
from email.message import EmailMessage
from email.policy import SMTP
from html import escape
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .config import match_key
from .report import Report


CSS = """
body { font: 16px/1.5 system-ui, sans-serif; color: #18312e; margin: 2rem auto; max-width: 78rem; padding: 0 1rem }
h1, h2, h3 { line-height: 1.2 } section { margin-top: 2rem }
table { width: 100%; border-collapse: collapse; margin: .6rem 0 1.5rem }
th, td { text-align: left; vertical-align: top; border-bottom: 1px solid #bccbc7; padding: .5rem; overflow-wrap: anywhere }
th { background: #eaf1ee } a { color: #07584c }
aside { border: 2px solid #825600; padding: .8rem 1rem; background: #fff6db }
@media print { body { margin: 0; font-size: 10pt } tr { break-inside: avoid } h2,h3 { break-after: avoid } }
"""


ISSUE_TITLES = {
    "identity_review": "Applications with conflicting or incomplete details",
    "weak_identity": "Matches based on name and job",
    "file_order": "Dates interpreted using other dates in the file",
    "configured_default": "Dates interpreted using the default setting",
    "exact_duplicate": "Identical rows",
    "conflicting_records": "Different records for the same application",
    "status_case": "Status spelling matched",
    "column_alias": "Alternate column names",
    "encoding_fallback": "Windows text format",
    "short_row": "Rows that ended early",
    "old_activity": "Age of recorded activity",
}


def table(headers, rows):
    heads = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    body = []
    for cells in rows:
        body.append("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in cells) + "</tr>")
    return f"<table><thead><tr>{heads}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def followups(results, mode):
    headers = ["Candidate", "Contact", "Job", "Status", f"{mode.title()} days in status", "Why", "Next action"]
    scored = any(r.application.selected.assessment_score for r in results)
    if scored:
        headers.append("Assessment score")
    rows = []
    for result in results:
        row = result.application.selected
        cells = [row.candidate_name or "Name missing", row.email or "Check Discovered for contact details",
                 row.job_title, " ".join(row.source.values["status"].split()), str(result.days),
                 result.reason, result.action]
        if scored:
            cells.append(row.assessment_score or "—")
        rows.append(cells)
    return headers, rows


def draft(manager, recipient, opener, headers, rows, as_of):
    message = EmailMessage(policy=SMTP)
    message["X-Unsent"] = "1"
    message["To"] = recipient
    message["Subject"] = f"Stuck candidates for {manager} — week of {as_of}"
    entries = ["\n".join(f"{h}: {c}" for h, c in zip(headers, cells)) for cells in rows]
    message.set_content("\n\n".join([opener, *entries]), cte="quoted-printable")
    body = "<p>" + escape(opener) + "</p>"
    if rows:
        body += table(headers, rows)
    message.add_alternative(body, subtype="html", cte="quoted-printable")
    # Quoted-printable escapes literal equals signs, so this delimiter is safe.
    message.set_boundary("=_discovered_followups")
    return message.as_bytes()


def review_section(results):
    review = [r for r in results if r.outcome == "needs_review"]
    parts = [f'<section id="review"><h2>Applications to check ({len(review)})</h2>']
    for result in review:
        records = result.application.records
        first = result.application.selected or records[0]
        name = first.candidate_name or "Name missing"
        parts.append(f"<h3>{escape(name)} · {escape(first.job_title or 'Job missing')}</h3>")
        lines = ", ".join(str(r.source.line) for r in records)
        parts.append(f"<p>Source rows: {lines}<br>{escape(result.reason)}<br>"
                     f"<strong>Next step:</strong> {escape(result.action)}</p>")
    return "".join(parts) + "</section>"


def source_versions(result):
    rows = []
    for r in result.application.records:
        raw = r.source
        values = raw.values
        other = ", ".join(f"{k}: {v}" for k, v in sorted(raw.extras.items()))
        rows.append([raw.line, values["candidate_name"], values["email"], values["job_title"],
                     values["hiring_manager"], values["status"], values["status_date"],
                     values["assessment_score"], other])
    return table(["Row", "Candidate", "Email", "Job", "Manager", "Status", "Status date", "Score", "Other fields"], rows)


class OutputError(ValueError):
    """The requested output folder could not be written."""


def render_files(report, config, as_of, notices=None):
    files = {}
    names = {match_key(n): n for n in sorted(config["manager_emails"])}
    groups = defaultdict(list)
    for result in report.results:
        for record in result.application.records:
            if record.hiring_manager:
                names.setdefault(match_key(record.hiring_manager), record.hiring_manager)
        if result.outcome == "stuck":
            groups[match_key(result.application.selected.hiring_manager)].append(result)

    sections = []
    alerts = []
    for issues in report.issues.values():
        alerts.extend(i.message for i in issues if i.severity == "warning" and (i.line is None or i.line == 1))
    keys = sorted(names)
    if groups.get(""):
        keys.append("")
    for index, key in enumerate(keys, 1):
        name = names[key] if key else "Unassigned"
        results = sorted(groups[key], key=lambda r: (-r.days, r.application.selected.candidate_name.casefold(),
                                                      r.application.selected.job_title, r.application.selected.source.line))
        sections.append(f"<h3>{escape(name)} ({len(results)})</h3>")
        headers, rows = followups(results, config["day_counting"])
        if not rows and not config["email_managers_with_no_followups"]:
            sections.append("<p>No follow-ups due.</p>")
            continue
        recipient = config["manager_emails"].get(name, "") if key else config["office_manager"]["email"]
        if key:
            slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", name).strip("-")[:64]
            filename = f"Manager-{index:03}-{slug}.eml"
            opener = f"Hi {name}, please check the following applications." if rows else f"Hi {name}, no follow-ups are due."
        else:
            filename = "Unassigned.eml"
            opener = "These applications have no hiring manager listed. Please assign an owner for each follow-up."
        if not recipient:
            alerts.append(f"Add a recipient to the draft for {name} before sending.")
        files[filename] = draft(name, recipient, opener, headers, rows, as_of)
        sections.append(f'<p><a href="{filename}">Open draft for {escape(name)}</a></p>')
        if rows:
            sections.append(table(headers, rows))
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
             f"<title>Hiring follow-ups · {as_of}</title><style>{CSS}</style></head><body>",
             f"<h1>Hiring follow-ups · {as_of}</h1>",
             f'<p><a href="#managers">{report.counts["stuck"]} applications due for follow-up</a> · '
             f'<a href="#review">{report.counts["needs_review"]} applications to check</a></p>']
    recipients = [*config["manager_emails"].values(), config["office_manager"]["email"]]
    placeholders = sorted({address for address in recipients if address.casefold().endswith("@example.com")})
    if placeholders:
        parts.append('<aside aria-label="Recipient warning"><strong>Replace example.com recipient addresses before sending.</strong>'
                     '<br>Update these addresses in config.toml and run the digest again: '
                     + escape(", ".join(placeholders)) + "</aside>")
    if notices is not None:
        notices.extend(alerts)
        if placeholders:
            notices.append("Replace example.com recipient addresses in the settings and run again before sending.")
    for alert in alerts:
        parts.append(f"<p><strong>{escape(alert)}</strong></p>")
    parts.extend(['<section id="managers"><h2>Review and send drafts</h2>', *sections, "</section>",
                  review_section(report.results), "<section><h2>Export checks</h2>", f"<p>{escape(report.summary)}</p>"])
    for code, issues in report.issues.items():
        title = ISSUE_TITLES.get(code, code.replace("_", " ").capitalize())
        parts.append(f"<h3>{escape(title)} ({len(issues)})</h3><ul>")
        for issue in issues:
            where = f"Row {issue.line}: " if issue.line is not None else ""
            parts.append(f"<li>{where}{escape(issue.message)}</li>")
        parts.append("</ul>")
    for result in report.results:
        if result.application.additional_conflicting_rows:
            parts.append("<h3>Source records with different details</h3>" + source_versions(result))
    files["summary.html"] = ("\n".join(parts) + "</section></body></html>\n").encode()
    return files


def write_outputs(report: Report, config: dict, as_of: date, output_root="output", *, notices=None) -> Path:
    """Publish a complete run under the reporting date and return its summary path."""
    files = render_files(report, config, as_of, notices)
    parent = Path(output_root) / as_of.isoformat()
    try:
        parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=parent) as tmp:
            stage = Path(tmp) / "drafts"
            stage.mkdir()
            for name, content in files.items():
                (stage / name).write_bytes(content)
            number = 1
            while True:
                run = parent / f"run-{number:03}"
                if not run.exists():
                    try:
                        stage.rename(run)
                        return run / "summary.html"
                    except OSError:
                        if not run.exists():
                            raise
                number += 1
    except OSError as exc:
        raise OutputError(f'Couldn’t save the drafts in "{parent}". Check the folder and available space.') from exc
