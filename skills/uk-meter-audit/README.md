# UK Meter Audit

Audit interval-start half-hourly meter CSV data by Europe/London day, including missing slots, conflicts, zero runs and DST. Excludes cumulative registers, billing, fraud classification and demand forecasting.

All 46 slots on 30 March 2025 are valid. Remove a row from a copy and the missing fraction becomes 1/46.

## Run locally

Use Python 3.12. Extract this folder into a project's `.agents/skills/` to use it as a skill, or run it directly. From the extracted folder on Windows PowerShell or Linux with an active Python environment, use

```sh
python -m pip install -r requirements.txt
python scripts/audit.py examples/synthetic.csv --out reports/demo
python -m unittest discover -v -s tests
```

The pinned tzdata package supplies the IANA database on Windows. Linux may use its system database first. Tested on Windows 11. Linux commands are provided for portability.

UTF-8 CSV with meter_id as text, timestamp as interval start and kwh as half-hour energy. Prefer timestamps with offsets. For naive values obtain the source zone before passing --naive-zone. Use an environment with tzdata installed.

Remove `--out reports/demo` for JSON on stdout or choose a new folder on every run. Exit 0 means no findings in scope, 1 means review the report, 2 means execution or format failure. Keep local reports private.

Report valid and expected slots, missing ratio and longest complete zero run per meter. Show flagged dates, separating conflicts from identical duplicates. Ask for offset-aware exports for ambiguous or absent wall times. Never impute or infer customer intent.

See [method](references/method.md), [agent guidance](SKILL.md), [中文](README.zh-CN.md), [sources](SOURCES.md) and [MIT licence](LICENSE).
