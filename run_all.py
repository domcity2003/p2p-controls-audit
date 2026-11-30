"""One command: raw download -> DuckDB -> dbt build + tests -> analysis -> docs -> pytest.
    uv run python run_all.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
DBT = ("from dbt.cli.main import cli; import sys; "
       "sys.argv=['dbt','build','--project-dir','dbt','--profiles-dir','dbt']; cli()")  # dbt.exe may be blocked on Windows

STEPS = [
    ("download raw data", [PY, "scripts/download.py"]),
    ("load XES into DuckDB", [PY, "scripts/load_xes.py"]),
    ("dbt build + dbt tests", [PY, "-c", DBT]),
    ("analysis", [PY, "-m", "p2p.analysis"]),
    ("CONTROLS.md, memo PDF, README", [PY, "-m", "p2p.report"]),
    ("pytest", [PY, "-m", "pytest", "-q", "tests"]),
]

for name, cmd in STEPS:
    print(f"\n=== {name} ===", flush=True)
    if subprocess.run(cmd, cwd=ROOT).returncode != 0:
        sys.exit(f"step failed: {name}")
print("\nall steps passed")
