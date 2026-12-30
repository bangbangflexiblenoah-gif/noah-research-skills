# One-RC model and identifiability

## Input

Use one UTF-8 JSON document per trace. The synthetic voltage sequence is generated from a known circuit. No measured material data or switching hardware is needed.

- capacity_ah is a positive known capacity, initial_soc a fraction within the supplied curve, voltage_tolerance_v a positive RMSE threshold in volts.
- ocv_curve is an independently supplied list of two or more [SOC fraction, equilibrium volts] pairs in strictly increasing SOC order. Use the same cell or pack convention for every voltage. Linear interpolation only. The program rejects extrapolation.
- samples contains up to 20,000 observations with increasing time_s in seconds, current_a in amperes (positive discharge) and synchronously measured voltage_v in volts. The current at a row is held until the next sample. The final current affects terminal voltage but adds no unobserved duration.
- holdout is the number of terminal samples reserved from fitting, leaving at least ten for training. Zero triggers a warning. Evaluation uses held-out **currents** without feeding back held-out voltages. The driver is known. This is a forward simulation check, not an operational voltage forecast.

## Calculation

Let z be SOC, v be polarization voltage, τ = R₁C₁ and a = exp(−Δt/τ). At row k compute terminal voltage OCV(zₖ) − R₀ Iₖ − vₖ. Update

- zₖ₊₁ = zₖ − Iₖ Δt / (3600 capacity_ah)
- vₖ₊₁ = a vₖ + R₁ Iₖ (1 − a)

The model assumes a single temperature, unit Coulombic efficiency, no hysteresis, known OCV and fixed parameters. Fit least squares in log R₀, log R₁, log τ and v₀ / 0.1 V. Three initial time constants scale with the median training step. Positive resistance bounds are 10⁻⁷ to 100 Ω, time constant 0.001 to 10⁷ s and initial polarization −2 to 2 V. These are numerical guardrails. Choose the lowest training cost among converged runs when possible.

The analytic Jacobian differentiates the state recursion. For log τ, the derivative of a is a Δt/τ. The tests compare all four columns to centered finite differences. Rank uses singular values above max(n,4) × machine epsilon × largest singular value. The condition number uses the same scaled coordinates. Rank below four, condition over 10⁶, no current variation, active bounds or nonconvergence withhold parameter estimates. The warning threshold is heuristic and scale dependent. The residual list is model minus measured voltage in row order. Check training and holdout RMSE separately even if estimates are available.

## Interpretation

At rest with initial polarization zero, resistance and time-constant changes can have no observable voltage effect. Zero error then gives little information. Full rank at one estimate cannot establish global uniqueness or out-of-sample accuracy. This is a numerical diagnostic only. Do not infer chemistry, physical fault, degradation, safe operating limits or control settings. See [sources](../SOURCES.md).
