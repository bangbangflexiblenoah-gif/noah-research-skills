# Verification

## 0.2.0 local candidate

Run `python tools/test.py` from the checkout after installing the pinned requirements into a fresh Python 3.12 environment. Each suite is isolated in its own interpreter. On Windows 11, CPython 3.12.16, 178 tests passed (126 additional and 52 existing). There were no skips. Results refer to synthetic cases and implementation checks.

| Tool | Passed | Key controls |
| --- | ---: | --- |
| Annual storage | 22 | Nonnegative throughput, idle periods, invalid second year, cash reconciliation, multiple and tangent roots |
| Forecast intervals | 21 | Delayed releases, offset duplicates, distinct leads, rank thresholds, expiration and abstention |
| Scientific units | 23 | Scale, compound dimensions, absolute versus difference temperatures, independent standard uncertainty and zero products |
| Battery parameters | 19 | Parameter recovery, static trace, train versus unseen tail, OCV range, analytic Jacobian against finite differences |
| Regression results | 19 | Student t, tail probability, joint rounding envelopes, printed zeros and negative standard errors |
| Carbon ledgers | 22 | Distinct electricity bases, unit consistency, factor vintage, duplicate IDs and totals |

For all six new distributions the unchanged example must exit 0, the review example must exit 1 and a duplicate JSON key or reused output folder must exit 2. To check a package, create a fresh project, extract only that ZIP under .agents/skills, enter its folder and follow its README. The two numerical packages use NumPy 2.6.0 and SciPy 1.18.1. The other four new packages use the standard library alone.

A separate local installation check unpacked each ZIP under an otherwise empty project's .agents/skills directory. Each used its own fresh Python environment with only the declared dependencies installed from a local cache. All 178 tests passed again, including the six review exits. The original three ZIPs were byte-identical to their 0.1.0 artifacts.

Run `python tools/build.py dist` and `python tools/verify_dist.py dist` from the same checkout. The verifier compares the complete manifest and ZIP bytes to a rebuild, extracts a single package at a time and checks the pass/review examples using the active interpreter. The separate fresh-environment test above is a stronger check.

These tests cannot establish the validity of real-world factors, marketing or financial claims, causal effects, battery safety or future interval coverage. No production-user study, Linux test or autonomous skill-routing evaluation is claimed.

## Original 0.1.0 record


The core suite runs each CLI in a subprocess from a temporary working directory. Tests include input preservation, output collision refusal and all three exit codes. The synthetic fixtures are small enough to inspect by hand. No network connection is needed after dependency installation.

| Local check | Observed result on Windows 11, CPython 3.12.16 |
| --- | --- |
| Single bus and storage | 20 passed, including full 8,760 and 8,784 hour years, order changes, efficiency direction and missing parameters |
| Half-hour meter coverage | 17 passed, including 46/48/50-slot dates, explicit folds, missing whole days and distinct text identifiers |
| Evidence snapshots | 15 passed, including malformed IPv6 in a batch, DOI normalization and a negated excerpt |

Run `python tools/test.py` from the repository root. No skips are required. The suite exercises command behaviour, not automatic model routing. Linux is untested. No production, user adoption or accuracy claim follows from these fixtures.

### Optional solver cross-check

Use a separate Python 3.12 environment in the repository root.

```sh
python -m pip install pypsa==1.4.0 highspy==1.16.1 pandas==3.1.2
python tools/pypsa_check.py
```

The script solves a synthetic three-hour dispatch, maps the separate storage flows and end states to a temporary CSV, then launches the same audit CLI. A 2 MWh AC charge adds 1.8 MWh to storage and yields 1.44 MWh AC at discharge. Observed maximum absolute residuals were 0 MW and about 2.22 × 10⁻¹⁶ MWh. Floating-point roundoff may vary. This checks one export mapping only. The CLI does not read native PyPSA models.

### Negative controls

In a copy of the dispatch example change generation from 5 to 6 MW. Expect a 1 MW discrepancy. Remove a spring meter reading and duplicate a different one. The row count stays 46 but one slot is unusable. In the evidence fixture compare the words around the matching excerpt with the claim. A human should notice the negation even when the command returns zero.
