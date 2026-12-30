# Noah Research Skills

Three offline Python audits for electricity modelling and evidence review. Each tool runs from the command line or as a standalone Agent Skill. [中文上手](README.zh-CN.md) · [Test record](docs/verification.md) · [Provenance](SOURCES.md)

| Question | Observed on the bundled synthetic input | Limit |
| --- | --- | --- |
| [Does the battery conserve energy?](skills/energy-model-auditor/README.md) | Two half-hours, 1 → 1.9 → 1.4 MWh. Both nodal balances pass. | One bus, fixed duration, no standing loss or optimality check |
| [Is a 46-reading day incomplete?](skills/uk-meter-audit/README.md) | 30 March 2025 has 46 valid slots out of 46 in London. | GB half-hour interval starts, no inference about intent |
| [Can a matching quote contradict a claim?](skills/research-evidence-checker/README.md) | One exact match. The excerpt negates the claim. Human review remains open. | No web requests, source authentication or semantic verdict |

## Install one skill

Download one ZIP and SHA256SUMS.txt from [v0.1.0](https://github.com/bangbangflexiblenoah-gif/noah-research-skills/releases/tag/v0.1.0). Compare the digest before extraction. Each ZIP contains its own top-level directory with tests and method notes. Use an empty destination or check for an existing installation first.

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

Use Python 3.12. Only the meter needs IANA time zone data. This pins the package used by the Windows tests. Linux normally uses its system database first. The dispatch and evidence CLIs use the standard library alone.

Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r skills/uk-meter-audit/requirements.txt
.\.venv\Scripts\python.exe tools/test.py
```

Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r skills/uk-meter-audit/requirements.txt
.venv/bin/python tools/test.py
```

With the environment activated, the following commands run from the repository root on either platform. Use a new output folder each time.

```sh
python skills/energy-model-auditor/scripts/audit.py skills/energy-model-auditor/examples/synthetic.csv --minutes 30 --initial 1 --capacity 2 --eta-charge 0.9 --eta-discharge 0.8 --out reports/energy-model-auditor
python skills/uk-meter-audit/scripts/audit.py skills/uk-meter-audit/examples/synthetic.csv --out reports/uk-meter-audit
python skills/research-evidence-checker/scripts/audit.py skills/research-evidence-checker/examples/synthetic.json --out reports/research-evidence-checker
```

## Read the output

Without `--out`, stdout is JSON. With it, open report.md for a summary and report.json for the full list, options and input digest. Status 0 means the requested mechanical checks found nothing, 1 means review the findings (including warnings), and 2 means the command could not complete. An existing output directory is an error. Inputs stay untouched. JSON may include private evidence excerpts, identifiers and measurements. Keep reports local and inspect any data before sharing it.

The tools load files in memory. CSV is UTF-8, comma separated with a header. The JSON tool expects an array. See each skill's references/method.md for units, algorithms and interpretation. All examples are synthetic.

## Development

Run `python tools/test.py` locally. Build byte-stable, uncompressed archives and their digests with `python tools/build.py dist` in a clean checkout. The builder refuses an existing directory and selects a fixed set of files. The optional [solver check](docs/verification.md) uses a separate environment. No automated cloud workflow runs on push.

When reporting a problem, supply a minimal synthetic input, the exact command, Python version, expected result and observed finding. Please omit personal readings and unpublished text.

[MIT](LICENSE) · Yinuo Huang · [Changes](CHANGELOG.md)
