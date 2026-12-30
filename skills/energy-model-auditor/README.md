# Energy Model Auditor

Audit fixed-step single-bus electricity dispatch CSVs or AC battery schedules for time, balance and end-of-interval energy errors. Use for post-solve checks, including mapped PyPSA exports. Excludes solver setup, network feasibility and trading recommendations.

Two half-hours pass. The battery ends at 1.9 and then 1.4 MWh. Change the first generation value from 5 to 6 in a copy to produce a 1 MW imbalance.

## Run locally

Use Python 3.12. Extract this folder into a project's `.agents/skills/` to use it as a skill, or run it directly. From the extracted folder on Windows PowerShell or Linux with an active Python environment, use

```sh
python scripts/audit.py examples/synthetic.csv --minutes 30 --initial 1 --capacity 2 --eta-charge 0.9 --eta-discharge 0.8 --out reports/demo
python -m unittest discover -v -s tests
```

Standard library only. Tested on Windows 11. Linux commands are provided for portability.

CSV with timestamp, generation_mw, load_mw, charge_mw, discharge_mw and soc_mwh. Require an offset on each interval start and a confirmed step in minutes. Ask for initial MWh, capacity MWh and both one-way efficiencies. Never infer them from the example.

Remove `--out reports/demo` for JSON on stdout or choose a new folder on every run. Exit 0 means no findings in scope, 1 means review the report, 2 means execution or format failure. Keep local reports private.

Report the first flagged record, earliest flagged UTC instant, maximum absolute residuals and number of checks actually performed. A null residual means no comparison. Use --storage-only only for an explicit battery-only question and disclose the excluded balance. Investigate simultaneous flows as a warning. Never infer profitability.

See [method](references/method.md), [agent guidance](SKILL.md), [中文](README.zh-CN.md), [sources](SOURCES.md) and [MIT licence](LICENSE).
