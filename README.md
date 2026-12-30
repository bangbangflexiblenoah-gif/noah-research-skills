# Noah Research Skills

Nine offline Python tools for energy modelling and research checks. Each folder is a standalone CLI and Agent Skill. Use one at a time, inspect every input and reproduce each result locally. [中文上手](README.zh-CN.md) · [Test record](docs/verification.md) · [Provenance](SOURCES.md)

| Question | Bundled synthetic example | Boundary |
| --- | --- | --- |
| [What does yearly storage reconciliation change?](skills/storage-economics-auditor/README.md) | Two GBP 60 receipts against GBP 100 capital give NPV 4.13 at 10%. A faulty second year blocks valuation. | Fixed annual boundary, no financing or investment advice |
| [Can nine calibration errors support a 95% interval?](skills/forecast-uncertainty-auditor/README.md) | A 12-error window also falls short of the 19 required. The 80% example scores two rows after four abstentions. | Coverage is empirical under time dependence |
| [Does 600 kg/m³ equal 600 g/cm³?](skills/scientific-units-auditor/README.md) | The converted value is 0.6 g/cm³. A thousandfold discrepancy triggers review. | Restricted unit grammar, independent uncertainty inputs |
| [Can a perfect fit hide unidentifiable parameters?](skills/battery-parameter-auditor/README.md) | Zero-current rank 1/4 versus pulse rank 4/4. Only the latter returns estimates. | One RC branch, supplied OCV, no safety conclusions |
| [Is a printed SE of 0.000 really zero?](skills/econometrics-result-checker/README.md) | The checker requests more digits. At four digits the test statistic is 3. | Two-sided t and a specified star convention |
| [Why are there two emissions totals?](skills/carbon-inventory-auditor/README.md) | Alternative electricity bases give 720 and 470 kg CO2e. They must remain separate. | Supplied activities and factors only |
| [Does the battery conserve energy?](skills/energy-model-auditor/README.md) | Two half-hours, 1 → 1.9 → 1.4 MWh. Both nodal balances pass. | One bus, fixed duration, no standing loss or optimality check |
| [Is a 46-reading day incomplete?](skills/uk-meter-audit/README.md) | 30 March 2025 has 46 valid slots out of 46 in London. | GB half-hour interval starts, no inference about intent |
| [Can a matching quote contradict a claim?](skills/research-evidence-checker/README.md) | One exact match. The excerpt negates the claim. Human review remains open. | No web requests, source authentication or semantic verdict |

## Install one skill

The 0.2.0 checkout includes six new tools. Use this revision's source folders or build the ZIPs locally with `python tools/build.py dist`. The [published 0.1.0 release](https://github.com/bangbangflexiblenoah-gif/noah-research-skills/releases/tag/v0.1.0) contains the original three only. Compare each digest with the matching SHA256SUMS.txt. Each ZIP contains a single top-level directory, tests and method notes. Choose a fresh destination.

Windows PowerShell, from a project containing the downloads

```powershell
Get-FileHash .\uk-meter-audit.zip -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
Expand-Archive .\uk-meter-audit.zip -DestinationPath .agents/skills
Set-Location .agents/skills/uk-meter-audit
```

Linux, from the same starting point

```sh
grep '  uk-meter-audit.zip$' SHA256SUMS.txt | sha256sum -c -
unzip -n uk-meter-audit.zip -d .agents/skills
cd .agents/skills/uk-meter-audit
```

Follow that folder's README. Change the filename and directory for another tool. To install from source, copy any one directory from skills into your project's .agents/skills. Start a new agent session there and request the skill by name, for example `$uk-meter-audit check half-hour coverage in readings.csv`. The Python CLI works without an agent.

## Reproduce the full suite from a checkout

Use Python 3.12. The meter needs IANA time zone data. The battery fit and regression tools use NumPy and SciPy. Install only the requirements of the selected skill for individual use. The commands here install all three dependencies.

Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/test.py
```

Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/test.py
```

With the environment activated, the following commands run from the repository root on either platform. Use a new output folder each time.

```sh
python skills/energy-model-auditor/scripts/audit.py skills/energy-model-auditor/examples/synthetic.csv --minutes 30 --initial 1 --capacity 2 --eta-charge 0.9 --eta-discharge 0.8 --out reports/energy-model-auditor
python skills/uk-meter-audit/scripts/audit.py skills/uk-meter-audit/examples/synthetic.csv --out reports/uk-meter-audit
python skills/research-evidence-checker/scripts/audit.py skills/research-evidence-checker/examples/synthetic.json --out reports/research-evidence-checker
```

For the other six use the same command pattern from the repository root. Each review case intentionally returns 1. Replace the folder name to try another audit.

~~~sh
python skills/storage-economics-auditor/scripts/audit.py skills/storage-economics-auditor/examples/synthetic.json --out reports/storage
python skills/storage-economics-auditor/scripts/audit.py skills/storage-economics-auditor/examples/review.json
~~~

## Read the output

Without `--out`, stdout is JSON. With it, open report.md for a summary and report.json for the full list, options and input digest. Status 0 means the requested mechanical checks found nothing, 1 means review the findings (including warnings), and 2 means the command could not complete. An existing output directory is an error. Inputs stay untouched. JSON may include private evidence excerpts, identifiers and measurements. Keep reports local and inspect any data before sharing it.

The tools load files in memory. CSV is UTF-8, comma separated with a header. Evidence accepts a JSON array. The six new tools accept JSON objects with strict field names. See each skill's references/method.md for units, algorithms and interpretation. All examples are synthetic.

## Development

Run `python tools/test.py` locally. Build byte-stable, uncompressed archives and their digests with `python tools/build.py dist` in a clean checkout. Run `python tools/verify_dist.py dist` to compare with a fresh rebuild and run the documented smoke cases. The builder refuses an existing directory and selects a fixed set of files. The optional [solver check](docs/verification.md) uses a separate environment. No automated cloud workflow runs on push.

When reporting a problem, supply a minimal synthetic input, the exact command, Python version, expected result and observed finding. Please omit personal readings and unpublished text.

[MIT](LICENSE) · Yinuo Huang · [Changes](CHANGELOG.md)
