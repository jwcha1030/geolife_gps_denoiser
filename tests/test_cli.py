import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "main.py"
FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_route.csv"


def _run(args):
    return subprocess.run(
        [sys.executable, str(MAIN), *args],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


def test_cli_writes_outputs(tmp_path):
    out_csv = tmp_path / "filtered.csv"
    metrics = tmp_path / "metrics.json"
    proc = _run(
        [
            "--input",
            str(FIXTURE),
            "--output",
            str(out_csv),
            "--metrics-json",
            str(metrics),
            "--measurement-variance",
            "30",
        ]
    )
    assert proc.returncode == 0, proc.stderr
    assert out_csv.exists() and metrics.exists()

    frame = pd.read_csv(out_csv)
    assert len(frame) == 120
    assert {
        "timestamp",
        "raw_lat",
        "raw_lon",
        "filtered_lat",
        "filtered_lon",
        "correction_m",
    } <= set(frame.columns)

    data = json.loads(metrics.read_text())
    assert "meta" in data and "metrics" in data
    assert data["meta"]["measurement_variance"] == 30.0
    # logging output goes to stderr, not stdout
    assert "Ran Kalman" in proc.stderr


def test_cli_requires_input():
    proc = _run([])
    assert proc.returncode != 0


def test_cli_smoother_runs(tmp_path):
    out_csv = tmp_path / "f.csv"
    proc = _run(["--input", str(FIXTURE), "--use-smoother", "--output", str(out_csv)])
    assert proc.returncode == 0, proc.stderr
    assert out_csv.exists()
