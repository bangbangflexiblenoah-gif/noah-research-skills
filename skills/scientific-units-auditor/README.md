# Scientific Units Auditor

Check conversions, products, ratios and independent standard uncertainties in supported physical units. Use to audit unit mismatches, power versus energy and temperature offsets. Excludes symbolic algebra, correlated errors and arbitrary formula evaluation.

**Example.** 2 MW for 30 min gives 1,000 kWh. A density of 600 kg/m^3 becomes 0.6 g/cm^3. [Inputs and equations](references/method.md) · [中文](README.zh-CN.md)

## Standalone quick start

Use Python 3.12 from this directory after extracting the ZIP or copying this single folder into a project's `.agents/skills/`. The CLI and tests use only the Python standard library. To use it with an agent, start a new session and ask `$scientific-units-auditor Does this paper use kg/m^3 or g/cm^3 for density? I have both numbers.` Supply the file path and confirm units. The CLI also works independently.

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

Treating that density as 600 g/cm^3 is flagged even though the dimensions agree.

Collect a JSON checks array with distinct IDs, values, unit expressions and target units. Confirm optional multipliers, divisors, reported values and whether u is a standard uncertainty. Ask the user to resolve ambiguous absolute versus difference temperatures.

Read the UTF-8 Markdown summary and full JSON report. Without `--out` the CLI prints JSON only. It refuses an existing output directory. Exit 0 means no findings within scope, 1 requests review, and 2 indicates an input or execution failure. Keys are strict. Malformed JSON, duplicate object keys and non-finite numbers are rejected. The command processes a local file in memory and includes a SHA-256 digest. Keep sensitive inputs and reports private.

Quote the converted value, unit and discrepancy for each affected ID. Distinguish arithmetic tolerance from standard uncertainty. Report independence and linearization assumptions. Never substitute a coefficient convention missing from the source.

[Agent instructions](SKILL.md) · [Sources](SOURCES.md) · [MIT](LICENSE). Tested locally on Windows 11. Linux commands are provided for portability.
