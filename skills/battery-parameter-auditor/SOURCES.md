# Sources and scope

[MathWorks, battery cell characterization](https://www.mathworks.com/help/simscape-battery/ug/battery-cell-characterization-for-ev.html) for circuit context and [NumPy SVD](https://numpy.org/doc/stable/reference/generated/numpy.linalg.svd.html) for the factorization. This implementation uses independently derived forward sensitivities, holdout simulation and scaled diagnostic gates.

## Design context

The following fixed snapshots motivated checks for rest traces with insufficient information. They are independent projects. Links identify the inspected versions only.

- [nongnuo/sodium-battery-simulation](https://github.com/nongnuo/sodium-battery-simulation/tree/6472cd07a062753ef0bd02c65d35b3830458b9e6) at `6472cd07a062753ef0bd02c65d35b3830458b9e6` (MIT).

Yinuo Huang, 2026. The code, synthetic fixtures, tests and documentation were developed with AI assistance for Noah Research Skills. The JSON runner is bundled separately in each distribution. No external program, dataset, private patch or model weights are bundled. Dependencies retain their own licences. No affiliation or upstream acceptance is claimed.
