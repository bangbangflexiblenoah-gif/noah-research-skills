# Energy Model Auditor | Technical notes

## Physical model

UTF-8 CSV, one row per interval. Header units are mandatory. Use ISO 8601 interval starts with Z or ±HH:MM. Power columns are nonnegative interval means in MW on the AC side. Generation is dispatched supply after curtailment. Count imports once as supply and exports once as demand if mapping an external bus. Keep storage separate. The default residual in MW is

    (generation + discharge) - (load + charge)

There is one store. No network loss, inflow, spillage or standing loss. SOC is stored energy at the end of each interval, in MWh. The lower bound is zero. The upper bound is --capacity. With dt = minutes / 60,

    expected_end = previous_end + dt * (charge * eta_charge - discharge / eta_discharge)
    residual_MWh = reported_end - expected_end

The first start comes from --initial. Later starts use the preceding reported end, preventing one error from contaminating the entire trace. A missing initial state omits the first transition. Missing efficiencies omit all transitions. Missing capacity suppresses the upper bound only. Missing options raise a finding. Supply one-way efficiencies in (0,1]. Do not split a round-trip value unless the model specifies how.

## Time and precision

--minutes accepts 15, 30 or 60. In fragment mode the first start defines the grid. --year 2024 requires UTC midnight on 1 January, 8,784 hourly intervals or the equivalent at finer resolution, in original order. For 2025 the hourly count is 8,760. Duplicates are checked in UTC. A broken adjacency or missing SOC prevents comparison across that link. File-wide findings may have no time. first_violation follows CSV order while earliest_utc compares parseable instants.

Accept |x − y| ≤ atol + rtol × max(|x|, |y|), default 1e-6 in the relevant MW or MWh unit plus 1e-7 relative. Balance compares total supply with total demand. Two flows above atol trigger a review even when both equations pass. Results use binary floating point. Inspect unrounded data before changing tolerances.

## Boundaries

--storage-only accepts timestamp, charge_mw, discharge_mw and soc_mwh. It ignores any supply and demand columns. Check checks_performed and unchecked before reporting. The tool cannot infer a wrong unit from mislabelled numbers, test optimality, enforce terminal targets or represent variable snapshot weights. For PyPSA export separate p_store and p_dispatch, unit weights for hourly snapshots, and the matching state_of_charge. A net flow alone hides simultaneous operation.

## Report format

Each JSON report records the input SHA-256, tool version, options, issue count and status. Findings carry where, code, severity, expected, actual and action. CSV record numbers start at one after the header. The Markdown summary includes the first 20 findings. JSON has the complete list. Files must fit in memory.

[PyPSA StorageUnit documentation](https://docs.pypsa.org/latest/user-guide/components/storage-units/) for the model mapping.
