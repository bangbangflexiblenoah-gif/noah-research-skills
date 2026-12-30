# Unit grammar and measurement model

Supply a JSON object with checks, an array of 1–10,000 entries. Each needs a unique text id, numeric value, input unit and output to. Optional multiply and divide are arrays of 1–8 more objects with value and unit. The numerical model is initial quantity × all multipliers / all divisors. Each unit expression is interpreted on its own. Division by zero is a finding.

## Supported units

| Category | Exact symbols |
| --- | --- |
| Dimensionless fractions | 1, %, ppm |
| Mass | kg, g, mg, ug, t, Mg |
| Length, area, volume | m, mm, cm, km, ha, L, mL |
| Time | s, ms, min, h, d (24 hours) |
| Absolute temperature | K, degC, degF |
| Temperature differences | delta_K, delta_degC, delta_degF |
| Mechanics | N, Pa, kPa, MPa, bar |
| Energy | J, kJ, MJ, GJ, Wh, kWh, MWh, GWh |
| Power | W, kW, MW, GW |
| Electrical | A, mA, V, mV, ohm, mohm, C, Ah, mAh |

Use up to eight case-sensitive atoms per expression joined with * or /, evaluated left-to-right. Integer powers use ^ and a nonzero exponent from −6 to 6. Use ASCII minus, no spaces or parentheses. Write kg/m^3 and kWh/kg. The unit scale must be in [1e−50,1e50]. Absolute temperatures only support direct conversion. Use delta_K for temperature differences in products. C denotes coulombs. The engine never evaluates user expressions as Python.

Each linear atom has a scale and a vector of exponents in the order mass, length, time, temperature difference, current. Multiplication adds vectors and division subtracts them. Output dimensions must equal the calculated vector. An optional reported value is compared in output units using relative tolerance 1e−9 and optional absolute atol (default zero). The tolerances check arithmetic, not experimental agreement.

## Optional uncertainty

Supply a nonnegative standard uncertainty u in each operand's unit, including zero for an exact input, or omit it from every operand. For independent inputs the first-order variance is Σ (∂y/∂xᵢ)² uᵢ². For y = ab, combine b u(a) and a u(b) in quadrature. For a reciprocal the factor is 1/b². Absolute-temperature offsets affect the estimate only. For 2 ± 0.1 kW over 3 ± 0.2 hours, the output standard uncertainty is √(0.3² + 0.4²) = 0.5 kWh. A divisor within three standard uncertainties of zero triggers a warning.

This is a local linear approximation. Correlated inputs, repeated uncertain factors, logarithmic units, nonlinear distributions and coverage probabilities need a separate measurement model. A match of dimensions cannot prove an empirical equation, system boundary or coefficient is appropriate. In particular, converting 600 kg/m^3 to 0.6 g/cm^3 does not determine which convention an equation requires. Check the original reference. [Background](../SOURCES.md).
