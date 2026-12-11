import subprocess
import sys


def test_module_help_prints_usage():
    result = subprocess.run(
        [sys.executable, "-m", "stuck_candidates", "--help"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert "usage: stuck-candidates" in result.stdout
    assert result.stderr == ""
