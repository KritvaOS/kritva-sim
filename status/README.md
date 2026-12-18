# Status: kritva-sim

This folder is how kritva-sim reports to the program (kritva-program). It reports facts only; acceptance, baseline weight and credit live in KritvaOS/kritva-program.

- `status.json` (schema 2.0, `status.schema.json`, SHA-256 in `status.schema.json.sha256`) is the task-level report for the baselined SIM tasks KOS-SIM-001 to 004. It is added in a separate change after the evidence commit exists.
- `program_snapshot.json` and `STATUS.md` are a derived snapshot of this repository's slice of the program status, published by kritva-program (`tools/publish_repo_progress.py`, D-120). Regenerate the report with `python3 scripts/progress_report.py --write`; the `progress-check` workflow fails if `STATUS.md` differs from the snapshot or the snapshot is more than 60 days old (kritva-program D-165). The snapshot can lag the program and changes only through a pull request here.

The program does not expire a report on age (D-165): a task keeps its credit until this repository changes inside that task's scope, or in shared material, after `source.commit` (scopes are in `v2/planning/task_scopes.json` in KritvaOS/kritva-program). A report older than 60 days only raises a warning.

All SIM work is software and simulation only (DEP-004).
