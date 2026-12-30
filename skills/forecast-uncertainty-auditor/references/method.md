# Interval evaluation with delayed outcomes

## Record format

Supply the following fields in a UTF-8 JSON object. See the [small example](../examples/synthetic.json).

- coverage is a probability in [0.000001, 0.999999]. Use 0.95 for a nominal 95% interval.
- window is the maximum number of **released** past absolute errors per series and lead, integer 1–10,000. unit is the common unit for all points and interval bounds.
- forecasts contains 1–100,000 rows. Each row has a text series ID, issued, target, available, point, actual, and optionally both lower and upper. Use one model per run. Preserve zeros in IDs. All values must share the same observation definition and scale. Negative observations are allowed.
- Times use YYYY-MM-DDTHH:MM with optional seconds and a mandatory Z or ±HH:MM offset. The target labels the predicted instant or end of an interval. The actual becomes usable at available, with issued < target ≤ available. Resolve ambiguous local times before export.

The unique key is (series, issued UTC, target UTC). Duplicate keys are excluded, including the first occurrence. Invalid rows produce findings and are excluded. An out-of-order group is flagged and replayed in UTC issue order. Each result index identifies the original zero-based row. The tool cannot verify release timestamps, past revisions, feature availability or how the original model was trained.

## Replay

Within each series and exact elapsed lead in seconds, keep the most recent window errors by release time, breaking ties by target time. Releases at the issue instant are eligible. For a stricter publication cutoff use the true first usable timestamp in available. Never put the current row's actual into its own calibration set.

For n eligible scores |actual − point|, let k = ceil((n+1) × coverage). Rank arithmetic uses a rational representation of the supplied probability after JSON parsing. If k > n, withhold the rolling interval. Otherwise radius is score k in ascending order. Both bounds are inclusive. At 95%, the minimum n is 19. A 9-point maximum covers only 9/10 possible test ranks with distinct exchangeable scores. Never silently clip k to n.

## Reading the output

- provided scores the intervals that actually arrived. rolling scores the retrospective symmetric intervals around the same point forecasts. Each reports n, coverage (hits divided by n) and mean full width. A null value means there was no denominator. The two populations can differ. Re-evaluate on common rows before comparing methods.
- scored, abstained, calibration_count, rank and row-level hits expose warm-up. MAE uses all valid point forecasts in the group. Target misses and groups with no calibration are review flags. A smaller achieved proportion is a descriptive signal, not a significance test.
- At 80% with four released scores [1,2,1,3], k = 4 and the radius is 3 MW. The first four rows in the example are withheld. Both later points fall inside their replayed intervals.

Exact rank arguments require exchangeability. Trends, overlapping horizons, model selection and time dependence can invalidate a finite-sample guarantee. Use forward splits, inspect widths and misses by regime, and compare with a seasonal naive baseline on the same origins. See [method sources](../SOURCES.md).
