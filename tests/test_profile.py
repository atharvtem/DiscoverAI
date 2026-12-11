from pathlib import Path
import subprocess
import sys


def test_profile_evidence_matches_reference_sample():
    result = subprocess.run(
        [sys.executable, "scripts/profile_csv.py"], check=True, text=True, capture_output=True
    )
    report = Path("docs/data_profile.md").read_text(encoding="utf-8")
    evidence = report.split("```text\n", 1)[1].split("```", 1)[0]
    assert result.stdout == evidence
