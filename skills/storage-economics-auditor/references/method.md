# Annual storage reconciliation

## Data contract

Supply one UTF-8 JSON object with one currency for the entire project. All fields below are required except those with a default. Example [two-year case](../examples/synthetic.json).

| Key | Meaning |
| --- | --- |
| currency | Three uppercase letters for display. Exchange rates are outside scope. |
| capex | Initial outlay at time zero, at least 0.01 currency units. |
| discount_rate | Effective annual fraction from −0.9 to 10. Match nominal or real cash flows consistently. |
| usable_mwh | Positive baseline **deliverable AC** energy per equivalent full cycle, after depth-of-discharge limits. |
| ac_power_mw | Positive common AC charge and discharge limit. |
| round_trip | Constant AC-to-AC fraction in [0.000001, 1]. |
| years | 1 to 50 consecutive operating years. Use normalized 8,760-hour years. |

Each year has year (integer, starts at 1), cycles (nonnegative equivalent full discharges, possibly fractional), charge_mwh and discharge_mwh (nonnegative AC energy), buy_per_mwh and sell_per_mwh (signed volume-weighted prices per MWh) and opex (nonnegative annual cost). Optional retention scales capacity in (0,1] and defaults to 1. Optional signed other_cash defaults to zero and can include replacement outlays or residual value. Optional net_cash is a reported comparator. Only include each cost once.

## Independent checks

Assume unchanged stored energy across each year boundary, no separate standing losses and a single constant efficiency.

- Eout = usable_mwh × retention × cycles = Ein × round_trip. Compare each row with absolute tolerance 0.000001 MWh and relative tolerance 0.00000001. Exactly zero throughput on both sides is idle. No division by zero.
- Minimum hours = (Ein + Eout) / ac_power_mw. An excess over 8,760 by more than 0.000001 hours cannot fit under this shared power cap. Passing this bound does not prove chronological feasibility.
- C₀ = −capex. Cₜ = Eout × sell_per_mwh − Ein × buy_per_mwh − opex + other_cash. A difference greater than 0.01 currency units from reported net_cash triggers review. The calculation uses the reconstructed values. Physical or structural row failures withhold valuation entirely.

## NPV and IRR

NPV(r) = Σ Cₜ / (1+r)ᵗ. All operating cash arrives at year end. For IRR, set x = 1/(1+r). Search the polynomial Σ Cₜ xᵗ on [1/11, 10]. The derivative roots split this interval into monotone pieces. Test stationary points and endpoints for zero, then bisect sign changes. This can catch repeated roots that lack a sign change. Decimal precision is 50 digits during the search, with a relative residual threshold of 10⁻³² and at most 135 bisections per segment. Inputs have ordinary JSON floating precision. Extremely close roots, near-flat profiles and severe cancellation require independent numerical review.

The synthetic flow [−100, 60, 60] gives NPV 4.13223 at 10%. To explore multiple roots, set other_cash to 170 and −192 and update net_cash to 230 and −132 respectively. The rates 0.1 and 0.2 both solve the equation. The tool reports candidates within the stated bounds, flags nonconventional sign patterns and never chooses a rate as an investment recommendation. It does not derive financing, taxes, residual value, degradation or replacement costs.

See [sources](../SOURCES.md) for cash-flow conventions.
