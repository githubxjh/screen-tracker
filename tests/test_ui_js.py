import subprocess
from pathlib import Path


def test_ui_js_suite():
    repo_root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        ["node", "tests/ui/run-tests.js"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}".strip()
