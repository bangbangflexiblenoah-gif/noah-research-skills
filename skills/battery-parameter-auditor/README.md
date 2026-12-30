# Battery Parameter Auditor

Fit a one-RC battery equivalent circuit against local time, current and voltage records with a known OCV curve. Audit sensitivity rank, bounds and held-out voltage error. Excludes control, diagnosis and safe operating limits.

**Example.** The pulse trace recovers about 0.035 Ω, 0.050 Ω and 15 s with four local sensitivity directions. Five samples are held out. [Inputs and equations](references/method.md) · [中文](README.zh-CN.md)

## Standalone quick start

Use Python 3.12 from this directory after extracting the ZIP or copying this single folder into a project's `.agents/skills/`. The commands install the tested NumPy and SciPy versions. Internet or a local wheel cache is needed for installation only. To use it with an agent, start a new session and ask `$battery-parameter-auditor Can my pulse trace distinguish resistance from relaxation time?` Supply the file path and confirm units. The CLI also works independently.

Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/audit.py examples/synthetic.json --out reports/demo
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Linux shell

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/audit.py examples/synthetic.json --out reports/demo
.venv/bin/python -B -m unittest discover -s tests -v
```

## Inspect a finding

Compare [the clean fixture](examples/synthetic.json) with [the review fixture](examples/review.json). From an activated environment run the following command. Exit 1 is expected.

```sh
python scripts/audit.py examples/review.json
```

The rest trace has zero fitting error but only one local sensitivity direction. Estimates are withheld.

Use JSON with capacity_ah, initial_soc, ocv_curve, samples, holdout and voltage_tolerance_v. Confirm positive discharge, synchronized seconds, amperes, volts and the independently measured OCV curve. Do not guess capacity or interpolate outside its domain.

Read the UTF-8 Markdown summary and full JSON report. Without `--out` the CLI prints JSON only. It refuses an existing output directory. Exit 0 means no findings within scope, 1 requests review, and 2 indicates an input or execution failure. Keys are strict. Malformed JSON, duplicate object keys and non-finite numbers are rejected. The command processes a local file in memory and includes a SHA-256 digest. Keep sensitive inputs and reports private.

Separate training fit, holdout prediction and scaled Jacobian rank. If parameters are withheld, explain the specific evidence gap. Do not turn a low residual or a full-rank fit into a safety or chemistry claim.

[Agent instructions](SKILL.md) · [Sources](SOURCES.md) · [MIT](LICENSE). Tested locally on Windows 11. Linux commands are provided for portability.
