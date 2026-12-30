# Forecast Uncertainty Auditor

Audit issued forecast intervals or replay rolling absolute-error intervals by series and lead with label publication delays. Use for coverage, width, sample sufficiency and time alignment. Excludes model fitting and unconditional coverage guarantees.

**Example.** At 80%, the first four forecasts have no rolling interval. Both later observations are covered. The first finite radius is 3 MW. [Inputs and equations](references/method.md) · [中文](README.zh-CN.md)

## Standalone quick start

Use Python 3.12 from this directory after extracting the ZIP or copying this single folder into a project's `.agents/skills/`. The CLI and tests use only the Python standard library. To use it with an agent, start a new session and ask `$forecast-uncertainty-auditor Were late meter readings available when each forecast was issued?` Supply the file path and confirm units. The CLI also works independently.

Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe scripts/audit.py examples/synthetic.json --out reports/demo
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Linux shell

```sh
python3.12 -m venv .venv
.venv/bin/python scripts/audit.py examples/synthetic.json --out reports/demo
.venv/bin/python -B -m unittest discover -s tests -v
```

## Inspect a finding

Compare [the clean fixture](examples/synthetic.json) with [the review fixture](examples/review.json). From an activated environment run the following command. Exit 1 is expected.

```sh
python scripts/audit.py examples/review.json
```

Requesting 95% with a 12-point window leaves no finite adjusted rank. The output shows a minimum of 19 calibration errors and no rolling coverage estimate.

Request coverage, window, unit and forecasts in one JSON object. Map each text series ID, issue time, target time, actual availability, point forecast, actual and optional bounds. Require explicit offsets. Never assume that actuals are released at their target time.

Read the UTF-8 Markdown summary and full JSON report. Without `--out` the CLI prints JSON only. It refuses an existing output directory. Exit 0 means no findings within scope, 1 requests review, and 2 indicates an input or execution failure. Keys are strict. Malformed JSON, duplicate object keys and non-finite numbers are rejected. The command processes a local file in memory and includes a SHA-256 digest. Keep sensitive inputs and reports private.

Report the exclusions, sample counts, coverage, width and abstentions by lead. Distinguish supplied bounds from replay. Explain delayed labels and the finite-rank threshold. Do not pool different horizons or promise validity under drift.

[Agent instructions](SKILL.md) · [Sources](SOURCES.md) · [MIT](LICENSE). Tested locally on Windows 11. Linux commands are provided for portability.
