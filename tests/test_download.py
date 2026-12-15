"""Exercise the Monday launcher from a clean ZIP of the checked-out commit."""
import hashlib
import os
import shutil
import subprocess
from datetime import date
from email import message_from_bytes, policy
from pathlib import Path
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def download(tmp_path):
    if "DIGEST_ZIP" not in os.environ and not (ROOT / ".git").exists():
        pytest.skip("Archive verification requires a Git checkout")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if "DIGEST_ZIP" in os.environ:
        path = Path(os.environ["DIGEST_ZIP"])
    else:
        path = tmp_path / "checkout.zip"
        subprocess.run(["git", "archive", "--format=zip", "--prefix=DiscoverAI/",
                        "-o", path, commit], cwd=ROOT, check=True)

    print(path.name, commit, "SHA-256", hashlib.sha256(path.read_bytes()).hexdigest())
    with ZipFile(path) as archive:
        assert archive.comment == commit.encode()
        prefix, = {name.split("/")[0] for name in archive.namelist()}
        for name in ("README.md", "config.toml", "run.bat", "run.command", "run.sh",
                     "exports/.gitkeep", "data/sample_export.csv", "stuck_candidates/__main__.py"):
            assert f"{prefix}/{name}" in archive.namelist()
        folder = tmp_path / "Monday Hiring Follow Ups"
        archive.extractall(folder)
        root = folder / prefix
        for name in ("run.command", "run.sh"):
            mode = archive.getinfo(f"{prefix}/{name}").external_attr >> 16
            assert mode & 0o100, f"{name} lacks execute permission in the ZIP"
            # Python's ZIP extractor omits Unix permissions.
            if os.name != "nt":
                (root / name).chmod(mode & 0o777)
    return root


@pytest.mark.parametrize("domain", ["example.com", "company.test"])
def test_monday_from_download(download, tmp_path, domain):
    if domain != "example.com":
        settings = download / "config.toml"
        original = settings.read_text(encoding="utf-8")
        settings.write_text(original.replace("@example.com", f"@{domain}"), encoding="utf-8")

    # Capture the requested URL without starting a desktop browser on a runner.
    capture = tmp_path / "browser-url.txt"
    (tmp_path / "webbrowser.py").write_text(
        "from pathlib import Path\n"
        "def open(url):\n"
        "    return Path(__file__).with_name('browser-url.txt').write_text(url)\n"
    )
    if os.name == "nt":
        launcher = download / "run.bat"
        command = f'cmd.exe /d /c call "{launcher}"'
    else:
        command = [download / "run.command"]

    def launch():
        # Keep redirected Python output readable across Windows code pages.
        env = {**os.environ, "PYTHONPATH": str(tmp_path), "PYTHONIOENCODING": "utf-8"}
        result = subprocess.run(command, cwd=tmp_path, input="\n", timeout=60, env=env,
                                capture_output=True, encoding="utf-8", errors="replace")
        print(result.stdout, result.stderr)
        return result

    missing = launch()
    assert missing.returncode == 1
    assert "No CSV export found" in missing.stderr
    assert not capture.exists() and not (download / "output").exists()

    older = download / "exports" / "Z previous.csv"
    older.write_text("wrong headings")
    os.utime(older, (1, 1))
    newest = download / "exports" / "Monday applicants.CSV"
    shutil.copyfile(download / "data/sample_export.csv", newest)
    result = launch()
    assert result.returncode == 0, result.stderr
    assert f"Using export: {newest}" in result.stdout
    assert "47 rows read" in result.stdout
    run = download / "output" / date.today().isoformat() / "run-001"
    summary = run / "summary.html"
    assert capture.read_text() == summary.as_uri()
    html = summary.read_text(encoding="utf-8")
    assert ("Replace example.com" in html) == (domain == "example.com")
    expected = {
        "Manager-001-Dana-Wu.eml": ("Dana Wu", f"dana.wu@{domain}"),
        "Manager-002-Mike-Torres.eml": ("Mike Torres", f"mike.torres@{domain}"),
        "Unassigned.eml": ("Unassigned", f"office.manager@{domain}"),
    }
    assert {path.name for path in run.glob("*.eml")} == set(expected)
    for filename, (manager, recipient) in expected.items():
        message = message_from_bytes((run / filename).read_bytes(), policy=policy.default)
        assert message["X-Unsent"] == "1"
        assert message["To"] == recipient
        assert message["Subject"] == f"Stuck candidates for {manager} — week of {run.parent.name}"

        # The fallback must offer the same list directly below this manager's link.
        body = message.get_body(("html",)).get_content()
        table = body[body.index("<table>"):].strip()
        assert "<td>" in table
        link = f'<a href="{filename}">Open draft for {manager}</a></p>'
        assert link in html
        assert html.split(link, 1)[1].lstrip().startswith(table)
