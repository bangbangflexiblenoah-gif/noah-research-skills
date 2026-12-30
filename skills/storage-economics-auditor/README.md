# Storage Economics Auditor

Audit annual battery project economics from AC throughput, prices and cash flows. Check retained capacity, cycle counts, efficiency, NPV and ambiguous IRRs. Excludes hourly dispatch optimization and investment recommendations.

**Example.** Two years produce cash flows of −100, 60, 60 in GBP, an NPV near 4.13 at 10% and one annual IRR near 13.07%. [Inputs and equations](references/method.md) · [中文](README.zh-CN.md)

## Standalone quick start

Use Python 3.12 from this directory after extracting the ZIP or copying this single folder into a project's `.agents/skills/`. The CLI and tests use only the Python standard library. To use it with an agent, start a new session and ask `$storage-economics-auditor Check every year of my battery project for inconsistent round-trip efficiency.` Supply the file path and confirm units. The CLI also works independently.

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

Changing only year two discharge to 3 MWh violates both the AC efficiency and the cycle identity. Valuation is withheld.

Use one JSON object with currency, capex, discount_rate, usable_mwh, ac_power_mw, round_trip and years. Confirm deliverable AC capacity, equivalent cycles and energy-weighted prices per MWh. Ask about initial and terminal energy if they differ.

Read the UTF-8 Markdown summary and full JSON report. Without `--out` the CLI prints JSON only. It refuses an existing output directory. Exit 0 means no findings within scope, 1 requests review, and 2 indicates an input or execution failure. Keys are strict. Malformed JSON, duplicate object keys and non-finite numbers are rejected. The command processes a local file in memory and includes a SHA-256 digest. Keep sensitive inputs and reports private.

Show the first failing year and observed MWh. If valuation is withheld, resolve physical errors before discussing NPV. Explain all IRR candidates, sign changes, timing and search bounds. Never choose one of several roots for the user.

[Agent instructions](SKILL.md) · [Sources](SOURCES.md) · [MIT](LICENSE). Tested locally on Windows 11. Linux commands are provided for portability.
