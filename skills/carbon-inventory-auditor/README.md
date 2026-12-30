# Carbon Inventory Auditor

Audit a local organizational emissions ledger with supplied factors. Reconcile dimensions, IDs, factor vintage, alternative Scope 2 totals and intensity. Excludes factor sourcing, assurance, offset claims and complete life-cycle assessment.

**Example.** The synthetic campus totals are 720 kg CO2e on a location basis and 470 on a market basis. Location intensity is 7.2 kg CO2e per MWh of delivered heat. [Inputs and equations](references/method.md) · [中文](README.zh-CN.md)

## Standalone quick start

Use Python 3.12 from this directory after extracting the ZIP or copying this single folder into a project's `.agents/skills/`. The CLI and tests use only the Python standard library. To use it with an agent, start a new session and ask `$carbon-inventory-auditor Did I count both electricity factors in the same carbon total?` Supply the file path and confirm units. The CLI also works independently.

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

The claimed location total of 770 incorrectly includes the market contribution too. The checker flags a 50 kg CO2e discrepancy.

Ask for one entity, year, scope2 mode, factor table and activity ledger as JSON. Record the supplied kg CO2e per denominator, provenance and unit. Confirm the physical boundary, reporting year and functional output. Never invent missing factors.

Read the UTF-8 Markdown summary and full JSON report. Without `--out` the CLI prints JSON only. It refuses an existing output directory. Exit 0 means no findings within scope, 1 requests review, and 2 indicates an input or execution failure. Keys are strict. Malformed JSON, duplicate object keys and non-finite numbers are rejected. The command processes a local file in memory and includes a SHA-256 digest. Keep sensitive inputs and reports private.

Present location-based and market-based totals separately. Explain missing factors, double counting and unit issues before discussing an intensity. State which submitted activities were covered. No certification or market-instrument eligibility verdict.

[Agent instructions](SKILL.md) · [Sources](SOURCES.md) · [MIT](LICENSE). Tested locally on Windows 11. Linux commands are provided for portability.
