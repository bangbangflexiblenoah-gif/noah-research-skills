# Regression table checks

## Input

Submit one UTF-8 JSON object. Set confidence to the central interval probability (0.01 to 0.9999). estimates holds at most 10,000 rows. Give each a unique id including the model and term, a coefficient, positive se and numerical residual df (1 to 10⁹, fractional values allowed). Supply the correct df for that row.

Use decimal **strings** with a leading digit for coefficient, se and optional p. Keep trailing zeros. Maximum 15 digits before and 14 after the decimal point. A printed p of "0.000" denotes a rounded probability. Inequalities such as "<0.001" cannot be read as exact numbers. Optional stars must be one of "", "*", "**", "***". Omission means the legend is unchecked. precision defaults to "printed". Use "exact" only if the coefficient and standard error are known unrounded. A supplied p is always interpreted at its displayed precision.

## Point calculation

The null is zero. Compute t = b / SE and two-sided p = 2 × Student-t survival(|t|, df). The central interval is b ± t quantile((1 + confidence)/2, df) × SE. For b = 0.40, SE = 0.20 and df = 2, |t| = 2 and the 95% half-width is about 0.861. These are point calculations using the values shown.

## Conservative checks

Assume rounding to nearest, with an inclusive half-unit in the last displayed decimal place. Write δb and δs for the two half-units. They are zero in exact mode. For positive printed SE, bound |t| between max(0,|b|−δb)/(SE+δs) and (|b|+δb)/(SE−δs). Reverse the endpoints through the survival function to obtain a p envelope. Floating-point calculations can be sensitive at exact thresholds. Compare the envelope with the displayed p range if present. If compatible, intersect the two before testing the star label. If incompatible, p_mismatch is reported and the star check uses the coefficient and SE alone.

| Two-sided p | Label |
| --- | --- |
| p < 0.01 | *** |
| 0.01 ≤ p < 0.05 | ** |
| 0.05 ≤ p < 0.10 | * |
| 0.10 ≤ p ≤ 1 | empty |

A valid label near an unresolved boundary triggers rounding_border. A displayed zero SE requests more digits and suppresses inference. A known nonpositive standard error is invalid. There is no raw-data verification, adjustment for multiple testing, reconstruction of clustering or check of one-sided tests, causal identification or misconduct. See [sources](../SOURCES.md).
