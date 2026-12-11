"""Generate repeatable exports from a fictional delivery company's hiring system."""
import argparse
import csv
from pathlib import Path
import random


HEADERS = ("Person", "Mailbox", "Vacancy", "Lead", "Step", "Changed")


def write_csv(path, headers, rows, *, encoding="utf-8"):
    with path.open("w", encoding=encoding, newline="") as output:
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(rows)


def generate(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    manager = "Noor Bell"

    messy_headers = ("Changed", "Vacancy", "Channel", "Lead", "Mailbox", "Person", "Step")
    ana = ("10/12/2026", "Depot Clerk", "Referral", "", "ana.field@example.test", "Ana Field", "Trial done")
    messy_rows = [
        ana,
        ana,
        ("2026-12-13", "Courier", "Walk-in", manager, "ana.field@example.test", "Ana Field", "Joined queue"),
        ("13/12/2026", "Depot Clerk", "Referral", manager, "bo.reed@example.test", "Bo Reed", "Trial done"),
        ("bad date", "Depot Clerk", "Referral", manager, "bo.reed@example.test", "Bo Reed", "Joined queue"),
        ("01 Dec 2026", "Courier", "Walk-in", manager, "cy.vale@example.test", "Cy Vale", "Closed"),
        ("2026-12-01", "Courier", "Website", manager, "di.park@example.test", "Di Park", "Paused"),
        ("", "Courier", "Website", manager, "em.day@example.test", "Em Day", "Trial done"),
    ]
    write_csv(destination / "messy.csv", messy_headers, messy_rows, encoding="utf-8-sig")

    write_csv(destination / "missing-manager.csv", ("Person", "Mailbox", "Vacancy", "Step", "Changed"),
              [("Kit Lane", "kit.lane@example.test", "Courier", "Trial done", "2026-12-10")])
    write_csv(destination / "windows.csv", HEADERS,
              [("  Renée Cole  ", "renee.cole@example.test", "Depot Clerk", manager, " TRIAL   DONE ", "2026-12-10")],
              encoding="cp1252")
    write_csv(destination / "header-only.csv", HEADERS, [])
    (destination / "empty.csv").write_bytes(b"")
    write_csv(destination / "missing-required.csv", HEADERS[:-1],
              [("Kit Lane", "kit.lane@example.test", "Courier", manager, "Trial done")])

    cohorts = (("Trial done", "2026-12-10"), ("Joined queue", "2026-12-13"),
               ("Closed", "2026-12-01"), ("Trial done", ""))
    ids = list(range(15000))
    random.Random(2718).shuffle(ids)
    rows = ((f"Applicant {i:05}", f"applicant{i:05}@example.test", "Depot Clerk", manager,
             *cohorts[i % len(cohorts)]) for i in ids)
    write_csv(destination / "stress.csv", HEADERS, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="folder for the generated test exports")
    args = parser.parse_args()
    try:
        generate(args.destination)
    except OSError:
        parser.exit(1, f"Couldn’t save the test exports to {args.destination}. Check folder access and space.\n")
