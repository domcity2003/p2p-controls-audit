# Status (usage limit hit, 2026-11-29): NOT finished

Done and working: download.py (MD5-verified), load_xes.py, dbt project (31 tests pass, run via
`uv run python -c "from dbt.cli.main import cli; import sys; sys.argv=['dbt','build','--project-dir','dbt','--profiles-dir','dbt']; cli()"`
because dbt.exe is blocked by Windows Application Control), p2p/controls.py, stats.py, grir.py, analysis.py, tests/test_stats.py (not yet run).

Open problems:
1. p2p/mining.py: token-based replay mis-scores the process trees (wrong). Switched to alignments, which are
   too slow on all 1,300 variants (>10 min). Fix: align only the top variants (e.g. 99% of items) or
   write a rule-based conformance check; keep PM4Py for discovery.
2. Missing: run_all.py (one command), CONTROLS.md generator (REGISTER in controls.py), memo PDF (reportlab),
   README (numbers must come from outputs/results.json), pytest of grir roll-forward identity.
3. Data limits found: log has ONE item net value (EUR), no invoice amounts or quantities. So invoice-vs-PO is tested
   as value-at-invoice vs value-at-PO-creation; GR/IR accrual uses full item value (upper bound). Benford uses item value.
4. Run python scripts from the repo (not from the Windows Temp dir: a stray `polars` folder there breaks pm4py).
