"""Run the Monday digest from a file or the exports folder."""
import argparse
from datetime import date
from pathlib import Path
import sys
import webbrowser

from .config import ConfigError, load_config
from .dedupe import deduplicate
from .loader import ExportError, load_csv
from .normalize import normalize
from .render import OutputError, write_outputs
from .report import ReconciliationError, build_report
from .rules import evaluate


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"Check the command: {message}. Run stuck-candidates --help for examples.\n")


def reporting_date(text):
    try:
        value = date.fromisoformat(text)
        if value.isoformat() == text:
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("enter a date as YYYY-MM-DD, for example 2026-11-30")


def newest_export(folder):
    try:
        candidates = [(p.stat().st_mtime_ns, p.name, p) for p in folder.glob("*")
                      if p.suffix.casefold() == ".csv" and p.is_file()]
    except OSError as exc:
        raise ExportError(f'Couldn’t read "{folder}". Check folder access or give the CSV file path.') from exc
    if not candidates:
        raise ExportError(f'No CSV export found in "{folder}". Save the Discovered export there and run again.')
    return max(candidates)[2]


def main(argv=None):
    parser = Parser(prog="stuck-candidates", description="Prepare hiring follow-up drafts from a Discovered export.",
                    epilog="Example: python -m stuck_candidates exports/applicants.csv --as-of 2026-11-30")
    parser.add_argument("file", nargs="?", type=Path, help="CSV export (defaults to the most recently modified CSV in exports)")
    parser.add_argument("--as-of", type=reporting_date, metavar="YYYY-MM-DD", help="reporting date (defaults to today)")
    parser.add_argument("--config", type=Path, help="settings file (default: config.toml)")
    parser.add_argument("--out", type=Path, help="folder for drafts and summary (default: output)")
    parser.add_argument("--open-summary", action="store_true", help="open the finished summary in your browser")
    parser.add_argument("--debug", action="store_true", help="show technical details if something goes wrong")
    args = parser.parse_args(argv)
    # Launchers run from the project. Installed commands can use a local settings folder.
    root = Path.cwd()
    project = Path(__file__).resolve().parent.parent
    if not (root / "config.toml").is_file() and (project / "config.toml").is_file():
        root = project
    try:
        path = args.file or newest_export(root / "exports")
        print(f"Using export: {path.resolve()}")
        as_of = args.as_of or date.today()
        config = load_config(args.config or root / "config.toml")
        export = load_csv(path, config)
        apps = deduplicate(normalize(export.records, config), config)
        results = [evaluate(app, config, as_of) for app in apps]
        report = build_report(export, results, config, as_of)
        notices = []
        summary = write_outputs(report, config, as_of, args.out or root / "output", notices=notices).resolve()
        print(f"Hiring follow-ups for {as_of}\n{report.summary}")
        for notice in notices:
            print(notice)
        for issues in report.issues.values():
            info = [i for i in issues if i.severity == "info"]
            if info:
                print(info[0].message)
                if len(info) > 1:
                    print(f"See Export checks for all {len(info)} notices of this kind.")
            warnings = [i for i in issues if i.severity == "warning" and i.line and i.line > 1]
            if warnings:
                first = warnings[0]
                print(f"Row {first.line}: {first.message}" + (f" ({len(warnings)} notices of this kind.)" if len(warnings) > 1 else ""))
        print(f"Review the drafts and applications needing a check here:\n{summary}")
        if args.open_summary:
            try:
                opened = webbrowser.open(summary.as_uri())
            except (OSError, webbrowser.Error):
                opened = False
            if not opened:
                print("Open the summary file shown above in your browser.")
        return 0
    except (ConfigError, ExportError, OutputError) as exc:
        if args.debug:
            raise
        print(exc, file=sys.stderr)
        return 1
    except Exception as exc:
        if args.debug:
            raise
        message = str(exc) if isinstance(exc, ReconciliationError) else (
            "The digest could not finish. Ask the person who maintains the tool to check this run.")
        print(message, file=sys.stderr)
        return 2
