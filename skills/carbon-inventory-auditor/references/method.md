# Carbon ledger reconciliation

## Boundary and input

One UTF-8 JSON file represents one entity and year (1900–2200). Supply entity, year and scope2 ("location", "market" or "both"). Each activity must represent a distinct physical flow within that boundary. Select a consistent factor basis, geography, gas coverage and global warming potential convention **before** exporting. The example factors are fictional.

- factors (1–10,000) have distinct text id, scope (integer), basis, year, source (nonempty citation or locator), per (activity denominator unit), kg_co2e (nonnegative numerical emission factor per one denominator unit). A vintage different from the inventory year is flagged. No URLs are fetched.
- activities (1–100,000) have unique text id, nonnegative quantity, unit and factors (an array of factor IDs). Enter the same purchased energy only once. Scope 1 uses one direct factor. Scope 3 uses one value_chain factor. For Scope 2, give one location or market factor as requested, or exactly one of each for both. No mixed-scope rows.
- Optional functional_unit has positive quantity and descriptive unit. It describes total output over the stated boundary. The result is kg CO2e per output unit. Optional reported_kg_co2e can hold one claimed total per requested basis. Differences over 0.01 kg CO2e trigger review.

## Arithmetic and units

Convert each flow to the denominator unit before multiplying. For example, 2 MWh × 1,000 kWh/MWh × 0.2 kg CO2e/kWh = 400 kg CO2e. Quantity and denominator must be in the same row below.

| Dimension | Supported spellings | Relation |
| --- | --- | --- |
| Energy | Wh, kWh, MWh, GWh, MJ, GJ | 1 kWh = 3.6 MJ |
| Mass | g, kg, t | 1 t = 1,000 kg |
| Volume | L, m^3 | 1 m^3 = 1,000 L |
| Freight | kg*km, t*km | 1 t*km = 1,000 kg*km |
| Other distinct measures | km, passenger*km, item | Each matches itself only |

Report direct + purchased energy on the chosen basis + value_chain. In both mode, compute the two totals separately with the same direct and value-chain contributions. Never add the two alternative totals. The example gives 400 + 300 + 20 = 720 and 400 + 50 + 20 = 470 kg CO2e. The functional output is 100 MWh of delivered heat.

## Limits

A data error withholds aggregation. Lines may still be present to diagnose problems. Warnings do not certify the result. Only submitted rows count. A missing scope is not evidence of zero emissions. Duplicate IDs are detected but different IDs for the same real-world activity require human review. No embedded factors, fuel heating values, gas-state conversions, purchased-power eligibility checks, avoided emissions, removals, offsets, allocation or full life-cycle assessment. This is an arithmetic reconciliation, not verification under any reporting standard. See [sources](../SOURCES.md).
