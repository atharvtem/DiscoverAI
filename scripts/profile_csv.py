"""Inspect the reference sample. Run from the project root."""
import csv
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


def profile_dates(rows):
    values = [row["Status Date"] for row in rows if row["Status Date"]]
    slash = [value for value in values if "/" in value]
    first_large = sum(int(value.split("/")[0]) > 12 for value in slash)
    second_large = sum(int(value.split("/")[1]) > 12 for value in slash)
    print(f"Slash dates with first part >12: {first_large}; second part >12: {second_large}")
    print("Slash values:", sorted(Counter(slash).items()))
    formats = Counter()
    parsed = []
    for value in values:
        if "/" in value:
            formats["slash"] += 1
            if bool(first_large) == bool(second_large):
                continue
            pattern = "%d/%m/%Y" if first_large else "%m/%d/%Y"
        else:
            pattern = "%Y-%m-%d" if "-" in value else "%d %b %Y"
            formats[pattern] += 1
        parsed.append(datetime.strptime(value, pattern).date())
    print("Date formats:", sorted(formats.items()))
    if parsed:
        print(f"Parsed {len(parsed)} of {len(values)} present dates: {min(parsed)} through {max(parsed)}")


def main():
    with Path("data/sample_export.csv").open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        columns = reader.fieldnames
        rows = list(reader)
    print(f"Rows: {len(rows)}")
    for column in columns:
        counts = Counter(row[column] for row in rows)
        print(f"{column}: {counts['']} blank")
        if column in {"Status", "Job Title", "Hiring Manager", "Assessment Score"}:
            for value, count in sorted(counts.items()):
                print(f"  {value or '(blank)'}: {count}")
    profile_dates(rows)
    applications = defaultdict(list)
    jobs = defaultdict(set)
    emails = defaultdict(set)
    for line, row in enumerate(rows, 2):
        email, job = row["Email"], row["Job Title"]
        jobs[email].add(job)
        emails[row["Candidate Name"]].add(email)
        applications[email, job].append((line, row))
    print(f"Distinct names: {len(emails)}, emails: {len(jobs)}, email/job pairs: {len(applications)}")
    print("Names with multiple emails:", sum(len(group) > 1 for group in emails.values()))
    for email, titles in sorted(jobs.items()):
        if len(titles) > 1:
            print(f"Multiple jobs: {email}: {', '.join(sorted(titles))}")
    for key, group in sorted(applications.items()):
        if len(group) > 1:
            differing = [col for col in columns if len({r[col] for _, r in group}) > 1]
            print(f"Repeated pair {key}:")
            for line, row in group:
                print(f"  line {line}: {[(col, row[col]) for col in differing] or 'identical'}")
    assignments = Counter((r["Job Title"], r["Hiring Manager"]) for r in rows)
    for (job, manager), count in sorted(assignments.items()):
        print(f"Job/manager: {job}, {manager or '(blank)'}: {count}")
    status_totals = Counter(r["Status"] for r in rows)
    scored = Counter(r["Status"] for r in rows if r["Assessment Score"].strip())
    for status, total in sorted(status_totals.items()):
        print(f"Score present: {status}: {scored[status]} of {total}")
    missing = Counter(r["Status"] for r in rows if not r["Status Date"])
    print("Blank Status Date by status:", sorted(missing.items()))


if __name__ == "__main__":
    main()
