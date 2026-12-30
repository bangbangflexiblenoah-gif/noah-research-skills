"""Optional end-to-end fixture. Never installs or downloads inputs."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pypsa


def run():
    net = pypsa.Network()
    index = pd.date_range("2025-01-01", periods=3, freq="h")
    net.set_snapshots(index)
    net.add("Carrier", "AC")
    net.add("Bus", "site", carrier="AC")
    net.add("Load", "demand", bus="site", p_set=[2, 3, 3])
    net.add("Generator", "plant", bus="site", p_nom=6, marginal_cost=[10, 100, 30], carrier="AC")
    net.add(
        "StorageUnit",
        "cell",
        bus="site",
        p_nom=2,
        max_hours=1,
        state_of_charge_initial=0,
        efficiency_store=0.9,
        efficiency_dispatch=0.8,
        carrier="AC",
    )
    status, reason = net.optimize(solver_name="highs")
    if (status, reason) != ("ok", "optimal"):
        raise RuntimeError((status, reason))
    store = net.storage_units_t
    data = pd.DataFrame(
        dict(
            timestamp=index.tz_localize("UTC"),
            generation_mw=net.generators_t.p.plant,
            load_mw=net.loads_t.p.demand,
            charge_mw=store.p_store.cell,
            discharge_mw=store.p_dispatch.cell,
            soc_mwh=store.state_of_charge.cell,
        )
    )
    if data.charge_mw.max() < 1.99 or abs(data.discharge_mw.sum() - 1.44) > 1e-6:
        raise RuntimeError("Expected a non-trivial 2 MWh to 1.44 MWh round trip")
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "dispatch.csv"
        data.to_csv(path, index=False)
        script = (
            Path(__file__).resolve().parents[1] / "skills/energy-model-auditor/scripts/audit.py"
        )
        p = subprocess.run(
            [
                sys.executable,
                str(script),
                str(path),
                "--minutes",
                "60",
                "--initial",
                "0",
                "--capacity",
                "2",
                "--eta-charge",
                "0.9",
                "--eta-discharge",
                "0.8",
            ],
            capture_output=True,
            text=True,
        )
        if p.returncode:
            raise RuntimeError(p.stderr or p.stdout)
        print(data.to_string(index=False))
        print(pypsa.__version__, json.loads(p.stdout)["max_abs_residual"])


if __name__ == "__main__":
    run()
