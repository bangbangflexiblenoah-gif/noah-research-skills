"""Fit an isothermal one-RC equivalent circuit and check local information."""

from audit_io import Invalid, cli, finding, mapping, number, records, table

NAME = "battery-parameter-auditor"


def curve(doc):
    grid = records(doc, "ocv_curve", 5000)
    if len(grid) < 2:
        raise Invalid("ocv_curve", "at least two SOC and voltage pairs", len(grid))
    for i, pair in enumerate(grid):
        p = f"ocv_curve[{i}]"
        if not isinstance(pair, list) or len(pair) != 2:
            raise Invalid(p, "[SOC fraction, OCV in V]", pair)
        number({"soc": pair[0]}, "soc", p + ".", lo=0, hi=1)
        number({"v": pair[1]}, "v", p + ".", lo=0, hi=1000)
        if i and grid[i - 1][0] >= pair[0]:
            raise Invalid(p, "strictly increasing SOC", pair[0])
    return grid


def response(theta, t, current, open_circuit, np):
    """Exact ZOH update and analytic derivatives in dimensionless coordinates."""
    r0, r1, tau = np.exp(theta[:3])
    polarization = theta[3] * 0.1
    dt = np.diff(t)
    decay = np.exp(-dt / tau)
    gain = -np.expm1(-dt / tau)
    volts = open_circuit - r0 * current
    jac = np.empty((len(t), 4))
    jac[:, 0] = -r0 * current
    d_r, d_tau, d_init = 0.0, 0.0, 0.1
    for k, amps in enumerate(current):
        volts[k] -= polarization
        jac[k, 1:] = (-d_r, -d_tau, -d_init)
        if k == len(dt):
            break
        a = decay[k]
        source = r1 * amps
        d_tau = a * (d_tau + (polarization - source) * dt[k] / tau)
        d_r = a * d_r + source * gain[k]
        d_init *= a
        polarization = a * polarization + source * gain[k]
    return volts, jac


def fit(t, i, v, ocv, n, np, least_squares):
    scale = max(float(np.median(np.diff(t[:n]))), 0.01)
    lower = np.r_[np.log([1e-7, 1e-7, 0.001]), -20]
    upper = np.r_[np.log([100, 100, 1e7]), 20]

    def model(params):
        return response(params, t[:n], i[:n], ocv[:n], np)

    fits = []
    for factor in (1.0, 10.0, 100.0):
        start = np.r_[np.log([0.025, 0.04, min(scale * factor, 1e6)]), 0.0]
        fits.append(
            least_squares(
                lambda p: model(p)[0] - v[:n],
                start,
                jac=lambda p: model(p)[1],
                bounds=(lower, upper),
                max_nfev=250,
                gtol=1e-11,
                xtol=1e-11,
                ftol=1e-11,
            )
        )
    best = min(fits, key=lambda f: (not f.success, f.cost))
    fitted, jac = response(best.x, t, i, ocv, np)
    return best, fitted, jac[:n]


def audit(doc):
    mapping(doc, "root", "samples capacity_ah initial_soc ocv_curve holdout voltage_tolerance_v")
    capacity = number(doc, "capacity_ah", lo=1e-6, hi=1e8)
    initial = number(doc, "initial_soc", lo=0, hi=1)
    tol = number(doc, "voltage_tolerance_v", lo=1e-10, hi=1000)
    grid = curve(doc)
    rows = records(doc, "samples", 20000)
    holdout = number(doc, "holdout", lo=0, hi=len(rows), integer=True)
    n = len(rows) - holdout
    if n < 10:
        raise Invalid("samples", "at least 10 training points after holding out the tail", n)
    issues = []
    result = dict(
        issues=issues,
        parameters=None,
        train_count=n,
        holdout_count=holdout,
        train_rmse_v=None,
        holdout_rmse_v=None,
        rank=None,
    )
    samples = []
    for k, row in enumerate(rows):
        p = f"samples[{k}]."
        try:
            mapping(row, p, "time_s current_a voltage_v")
            t = number(row, "time_s", p, lo=0, hi=1e10)
            i = number(row, "current_a", p, lo=-1e6, hi=1e6)
            v = number(row, "voltage_v", p, lo=-1000, hi=1000)
            if samples and t <= samples[-1][0]:
                finding(
                    issues,
                    p + "time_s",
                    "time_order",
                    f"> {samples[-1][0]}",
                    t,
                    "Resolve duplicate or reversed samples. Do not silently sort.",
                )
            samples.append((t, i, v))
        except Invalid as exc:
            finding(issues, *exc.details)
    if issues:
        return result, ["Fit withheld until the time series is valid."]
    try:
        import numpy as np
        from scipy.optimize import least_squares
    except ImportError as exc:
        raise ValueError("Install this skill's requirements.txt in the active environment") from exc
    times, amps, volts = np.asarray(samples, dtype=float).T
    soc = initial - np.r_[0, np.cumsum(amps[:-1] * np.diff(times))] / (3600 * capacity)
    z, u = np.array(grid).T
    bad = np.flatnonzero((soc < z[0] - 1e-12) | (soc > z[-1] + 1e-12))
    if len(bad):
        idx = int(bad[0])
        finding(
            issues,
            f"samples[{idx}]",
            "soc_out_of_range",
            [float(z[0]), float(z[-1])],
            float(soc[idx]),
            "Check Ah, initial SOC, current sign and OCV coverage. No extrapolation.",
        )
        return result, ["Fit withheld. SOC is outside the supplied OCV curve."]
    try:
        best, model, jac = fit(times, amps, volts, np.interp(soc, z, u), n, np, least_squares)
        sv = np.linalg.svd(jac, compute_uv=False)
    except np.linalg.LinAlgError as exc:
        raise ValueError("Numerical factorization failed. Check data scale.") from exc
    rank = int(np.sum(sv > sv[0] * max(n, 4) * np.finfo(float).eps))
    condition = float(sv[0] / sv[-1]) if rank == 4 else None
    errors = model - volts
    train = float(np.sqrt(np.mean(errors[:n] ** 2)))
    test = float(np.sqrt(np.mean(errors[n:] ** 2))) if holdout else None
    result.update(
        rank=rank,
        singular_values=sv.tolist(),
        condition=condition,
        converged=bool(best.success),
        train_rmse_v=train,
        holdout_rmse_v=test,
        soc_range=[float(soc.min()), float(soc.max())],
        residual_v=errors.tolist(),
        bound_active=best.active_mask.tolist(),
    )
    if not best.success:
        finding(
            issues,
            "training",
            "not_converged",
            "optimizer convergence",
            best.message,
            "Inspect the waveform.",
        )
    if np.ptp(amps[:n]) == 0:
        finding(
            issues,
            "training",
            "no_excitation",
            "varying training current",
            float(amps[0]),
            "Obtain an independent informative trace before interpreting parameters.",
        )
    if rank < 4:
        finding(
            issues,
            "training",
            "rank_deficient",
            4,
            rank,
            "The trace cannot locally distinguish all four parameters.",
        )
    elif condition > 1e6:
        finding(
            issues,
            "training",
            "ill_conditioned",
            "scaled condition <= 1e6",
            condition,
            "Check excitation and parameter scaling before interpreting the fit.",
        )
    if np.any(best.active_mask):
        finding(
            issues,
            "training",
            "at_bound",
            "interior optimum",
            best.active_mask.tolist(),
            "Check model and bounds.",
        )
    if not issues:
        a, b, c = np.exp(best.x[:3]).tolist()
        result["parameters"] = dict(
            r0_ohm=a, r1_ohm=b, tau_s=c, initial_polarization_v=float(0.1 * best.x[3])
        )
    if not holdout:
        finding(
            issues,
            "holdout",
            "no_holdout",
            "unseen tail samples",
            0,
            "Training error alone cannot establish predictive accuracy.",
            "warning",
        )
    for tag, err in (("train", train), ("holdout", test)):
        if err is not None and err > tol:
            finding(
                issues,
                tag,
                tag + "_error",
                tol,
                err,
                "Review voltage residuals in V and model assumptions.",
            )
    return result, [
        f"Training RMSE {train:.6g} V. Holdout RMSE (V) {test}.",
        f"Scaled local sensitivity rank {rank}/4. Parameters "
        + ("withheld." if result["parameters"] is None else "estimated."),
        "",
        "Local numerical diagnostics only. No chemistry or safety validation.",
        "",
        *table(
            ["Quantity", "Estimate"],
            list((result["parameters"] or {"Parameters": "withheld"}).items()),
        ),
    ]


if __name__ == "__main__":
    raise SystemExit(cli(NAME, audit))
