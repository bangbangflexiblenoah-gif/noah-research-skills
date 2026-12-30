# Verification record for 0.1.0

The core suite runs each CLI in a subprocess from a temporary working directory. Tests include input preservation, output collision refusal and all three exit codes. The synthetic fixtures are small enough to inspect by hand. No network connection is needed after dependency installation.

| Local check | Observed result on Windows 11, CPython 3.12.16 |
| --- | --- |
| Single bus and storage | 20 passed, including full 8,760 and 8,784 hour years, order changes, efficiency direction and missing parameters |
| Half-hour meter coverage | 17 passed, including 46/48/50-slot dates, explicit folds, missing whole days and distinct text identifiers |
| Evidence snapshots | 15 passed, including malformed IPv6 in a batch, DOI normalization and a negated excerpt |

Run `python tools/test.py` from the repository root. No skips are required. The suite exercises command behaviour, not automatic model routing. Linux is untested. No production, user adoption or accuracy claim follows from these fixtures.

## Optional solver cross-check

Use a separate Python 3.12 environment in the repository root.

```sh
python -m pip install pypsa==1.4.0 highspy==1.16.1 pandas==3.1.2
python tools/pypsa_check.py
```

The script solves a synthetic three-hour dispatch, maps the separate storage flows and end states to a temporary CSV, then launches the same audit CLI. A 2 MWh AC charge adds 1.8 MWh to storage and yields 1.44 MWh AC at discharge. Observed maximum absolute residuals were 0 MW and about 2.22 × 10⁻¹⁶ MWh. Floating-point roundoff may vary. This checks one export mapping only. The CLI does not read native PyPSA models.

## Negative controls

In a copy of the dispatch example change generation from 5 to 6 MW. Expect a 1 MW discrepancy. Remove a spring meter reading and duplicate a different one. The row count stays 46 but one slot is unusable. In the evidence fixture compare the words around the matching excerpt with the claim. A human should notice the negation even when the command returns zero.
