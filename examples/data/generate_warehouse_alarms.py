"""Generate the dataset returned by ``pycfast.datasets.load_warehouse_alarms``.

Run it from the ``examples/data`` folder, with CFAST installed. It takes a few minutes.
"""

import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import qmc

from pycfast.parsers import parse_cfast_file

N_SIMULATIONS = 1024
RANGES = {
    "fire_x": (1, 29),  # m
    "fire_y": (1, 19),  # m
    "growth_time": (100, 400),  # s to reach 1 MW
    "radiative_fraction": (0.2, 0.5),
}
MAX_HRR = 5000  # kW
OUTPUT = Path("../../src/pycfast/datasets/data/warehouse_alarms.csv.gz")

model = parse_cfast_file("warehouse.in")
fire_curve = model.fires[0].to_dataframe()


def alarm_times(parameters):
    """Run CFAST and return the activation time (s) of each detector."""
    fire_x, fire_y, growth_time, radiative_fraction = parameters

    hrr = np.minimum(1000 * (fire_curve["TIME"] / growth_time) ** 2, MAX_HRR)
    sample_model = model.update_fire_params(
        fire="Storage",
        location=(fire_x, fire_y),
        data_table=fire_curve.assign(HRR=hrr),
        radiative_fraction=radiative_fraction,
    )
    with tempfile.TemporaryDirectory() as run_dir:
        results = sample_model.run(file_name=str(Path(run_dir) / "sample.in"))
    devices = results["devices"]
    return [
        devices.loc[devices[f"SENSACT_{i}"] > 0, "Time"].min()
        for i in range(1, len(model.devices) + 1)
    ]


if __name__ == "__main__":
    lower, upper = zip(*RANGES.values(), strict=True)
    samples = qmc.scale(qmc.Sobol(d=4, seed=0).random(N_SIMULATIONS), lower, upper)
    # Round first, so that the file holds the exact inputs of the simulations
    samples = np.round(samples, 3)

    with ThreadPoolExecutor(max_workers=4) as pool:
        alarms = list(pool.map(alarm_times, samples))

    dataset = pd.DataFrame(samples, columns=list(RANGES))
    dataset[[f"alarm_{i}" for i in range(1, 5)]] = alarms
    assert not dataset.isna().any(axis=None), "some detectors were not activated"

    dataset.to_csv(OUTPUT, index=False, compression={"method": "gzip", "mtime": 0})
    print(f"{len(dataset)} simulations written to {OUTPUT}")
