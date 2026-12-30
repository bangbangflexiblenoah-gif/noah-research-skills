# Research Evidence Checker

Check local JSON evidence records for missing metadata, URL structure, repeated identifiers and quote matches. Use for offline excerpt audits. Excludes literature search, DOI resolution, proof of authenticity and automated entailment.

The excerpt matches exactly. The synthetic claim says demand fell, while the source says it did not. The tool leaves semantic support to a human.

## Run locally

Use Python 3.12. Extract this folder into a project's `.agents/skills/` to use it as a skill, or run it directly. From the extracted folder on Windows PowerShell or Linux with an active Python environment, use

```sh
python scripts/audit.py examples/synthetic.json --out reports/demo
python -m unittest discover -v -s tests
```

Standard library only. Tested on Windows 11. Linux commands are provided for portability.

A nonempty UTF-8 JSON array. Each record needs id, claim, title, source_url, quote, source_text and location as strings. Optional fields include doi, authors and year. Never fetch a supplied URL or upload source material.

Remove `--out reports/demo` for JSON on stdout or choose a new folder on every run. Exit 0 means no findings in scope, 1 means review the report, 2 means execution or format failure. Keep local reports private.

List invalid fields, URL syntax, normalized DOI and duplicate references, then distinguish exact, whitespace-only and absent quotes. Keep the supplied location. Compare claim direction, limits and negation manually. Always label semantic support as pending human review, including on exit 0.

See [method](references/method.md), [agent guidance](SKILL.md), [中文](README.zh-CN.md), [sources](SOURCES.md) and [MIT licence](LICENSE).
