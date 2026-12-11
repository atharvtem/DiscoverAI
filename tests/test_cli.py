import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from stuck_candidates import cli
from stuck_candidates.report import ReconciliationError

ROOT = Path(__file__).resolve().parents[1]


def test_module_help_prints_usage():
    result = subprocess.run(
        [sys.executable, "-m", "stuck_candidates", "--help"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert "usage: stuck-candidates" in result.stdout
    assert result.stderr == ""


def run_cli(folder, *args):
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    return subprocess.run([sys.executable, "-m", "stuck_candidates", *map(str, args)],
                          cwd=folder, env=env, capture_output=True, text=True)


def test_sample_end_to_end_and_identical_reruns(tmp_path):
    out = tmp_path / "Monday drafts"
    args = (ROOT / "data/sample_export.csv", "--as-of", "2026-11-30",
            "--config", ROOT / "config.toml", "--out", out)
    runs = []
    for _ in range(2):
        result = run_cli(tmp_path, *args)
        assert result.returncode == 0, result.stderr
        assert "21 stuck · 12 not stuck · 4 excluded · 7 need review" in result.stdout
        assert "Replace example.com" in result.stdout
        summary = Path(result.stdout.splitlines()[-1])
        assert summary.is_file() and summary.parent.parent == out / "2026-11-30"
        runs.append(summary.parent)
    assert runs[0] != runs[1]
    def files(folder):
        return {p.name: p.read_bytes() for p in folder.iterdir()}
    assert files(runs[0]) == files(runs[1])
    assert len(list(runs[0].glob("*.eml"))) == 3


def test_default_picks_newest_export_and_reports_it(tmp_path):
    shutil.copy(ROOT / "config.toml", tmp_path)
    folder = tmp_path / "exports"
    folder.mkdir()
    older = folder / "z.csv"
    older.write_text("wrong header")
    os.utime(older, (1, 1))
    newest = folder / "Monday export.CSV"
    shutil.copy(ROOT / "tests/fixtures/render.csv", newest)
    (folder / "notes.txt").touch()
    result = run_cli(tmp_path)
    assert result.returncode == 0, result.stderr
    assert str(newest) in result.stdout and "1 row read" in result.stdout
    assert Path(result.stdout.splitlines()[-1]).parent.parent.name == date.today().isoformat()


@pytest.mark.parametrize(("args", "message"), [
    ([], "Save the Discovered export there"),
    (["missing.csv"], "Check its location"),
    (["--as-of", "2026-02-30"], "YYYY-MM-DD"),
    (["--unknown"], "--help"),
    (["absent.csv", "--config", "absent.toml"], "Check the file location"),
])
def test_input_errors_give_next_step(tmp_path, args, message):
    shutil.copy(ROOT / "config.toml", tmp_path)
    result = run_cli(tmp_path, *args)
    assert result.returncode == 1
    assert message in result.stderr and "Traceback" not in result.stderr
    assert not (tmp_path / "output").exists()


def test_internal_error_exit_and_debug(monkeypatch, capsys):
    def broken(*args):
        raise ReconciliationError("Stopped before preparing the digest. Check the source rows.")
    monkeypatch.setattr(cli, "build_report", broken)
    args = [str(ROOT / "tests/fixtures/render.csv")]
    assert cli.main(args) == 2
    assert "Check the source rows" in capsys.readouterr().err
    with pytest.raises(ReconciliationError):
        cli.main(args + ["--debug"])


@pytest.mark.skipif(os.name == "nt", reason="Tests the macOS shell launcher")
def test_launcher_opens_exact_summary(tmp_path):
    # Substitute a browser so this test never opens a GUI or sends mail.
    browser = tmp_path / "browser"
    browser.write_text('#!/bin/sh\necho "$1" > "$DIGEST_TEST_URL"\n')
    browser.chmod(0o755)
    capture = tmp_path / "url"
    env = {**os.environ, "BROWSER": str(browser), "DIGEST_TEST_URL": str(capture)}
    result = subprocess.run([ROOT / "run.command", ROOT / "tests/fixtures/render.csv", "--out",
                             tmp_path / "drafts", "--as-of", "2026-11-30"],
                            cwd=tmp_path, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    summary = Path(result.stdout.splitlines()[-1])
    assert summary.is_file() and capture.read_text().strip() == summary.as_uri()
