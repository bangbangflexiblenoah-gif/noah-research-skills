# Econometrics Result Checker

Check two-sided Student t regression table entries for p-values, significance stars, confidence intervals and printed precision. Use on exported coefficients and standard errors. Excludes causal inference, model selection and allegations of misconduct.

**Example.** 0.0012 divided by 0.0004 gives t = 3. With 1,000 residual degrees of freedom the two-sided p-value is about 0.00277. [Inputs and equations](references/method.md) · [中文](README.zh-CN.md)

## Standalone quick start

Use Python 3.12 from this directory after extracting the ZIP or copying this single folder into a project's `.agents/skills/`. The commands install the tested NumPy and SciPy versions. Internet or a local wheel cache is needed for installation only. To use it with an agent, start a new session and ask `$econometrics-result-checker Check whether my regression stars match this two-sided t table.` Supply the file path and confirm units. The CLI also works independently.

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

At three decimals, the standard error prints as 0.000. The checker requests the unrounded output instead of computing a statistic.

Provide confidence and estimates as JSON. Preserve decimal strings for coefficient, se and optional p, including trailing zeros. Obtain the residual df and verify the two-sided zero-null test and star convention before checking. Never infer missing df.

Read the UTF-8 Markdown summary and full JSON report. Without `--out` the CLI prints JSON only. It refuses an existing output directory. Exit 0 means no findings within scope, 1 requests review, and 2 indicates an input or execution failure. Keys are strict. Malformed JSON, duplicate object keys and non-finite numbers are rejected. The command processes a local file in memory and includes a SHA-256 digest. Keep sensitive inputs and reports private.

Show the calculation and plausible p range for the requested rows. Request more precision for a displayed zero or boundary case. Treat any mismatch as a question for the original model output, without inferring misconduct.

[Agent instructions](SKILL.md) · [Sources](SOURCES.md) · [MIT](LICENSE). Tested locally on Windows 11. Linux commands are provided for portability.
