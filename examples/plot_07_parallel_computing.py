"""
=================================
07 Parallel Computing on Clusters
=================================

Run many simulations at the same time with `Dask <https://docs.dask.org>`_, and measure the
time saved. The example uses a single computer, but Dask can also run on a cluster. For a few
hundred short simulations, the thread pool of :ref:`Example 04
<sphx_glr_auto_examples_plot_04_sensitivity_analysis.py>` is simpler.

Requires: pycfast, distributed
"""

# sphinx_gallery_parallel = False
import os
import shutil
import time
import uuid
from pathlib import Path

import numpy as np
from dask.distributed import Client, LocalCluster, get_worker

from pycfast.parsers import parse_cfast_file

# %%
# Start the Workers
# -----------------
# We start four workers on this computer, so four simulations can run at the same time.
# On a cluster, only this step changes. Each CFAST simulation is already a separate
# process, so the workers themselves can be simple threads. This is what
# ``processes=False`` does.

cluster = LocalCluster(
    n_workers=4,
    threads_per_worker=1,
    processes=False,
)
client = Client(cluster)

# %%
# The Dask dashboard, at http://localhost:8787/status, shows the progress of the simulations.

client

# %%
# Load the Model
# --------------
# We will use :ref:`USN_Hawaii_Test_03.in <input-hawaii-test-03>`, one of the CFAST validation
# cases. It reproduces a fire test in a U.S. Navy hangar nearly 15 m high [1]_, with a fire of
# about 1 MW in the model.

model = parse_cfast_file("data/USN_Hawaii_Test_03.in", "parallel_computing.in")

model.summary()

# %%
# Choose the Fires
# ----------------
# We vary the heat of combustion and the radiative fraction of the fire together, which
# gives 100 simulations. A real study can need thousands of them.

n_samples = 100

heat_of_combustion_values = np.linspace(15000, 25000, n_samples)  # kJ/kg
radiative_fraction_values = np.linspace(0.2, 0.4, n_samples)  # Fraction

parameter_combinations = list(
    zip(heat_of_combustion_values, radiative_fraction_values, strict=False)
)

print(f"Generated {len(parameter_combinations)} parameter combinations")
print(
    f"Heat of combustion range: {heat_of_combustion_values[0]:.0f}"
    f" - {heat_of_combustion_values[-1]:.0f} kJ/kg"
)
print(
    f"Radiative fraction range: {radiative_fraction_values[0]:.2f}"
    f" - {radiative_fraction_values[-1]:.2f}"
)

# %%
# Run One Simulation at a Time
# ----------------------------
# A simple loop gives the reference time.


def run_sequential(heat_of_combustion, radiative_fraction, file_name=None):
    temp_model = model.update_fire_params(
        fire="Hawaii_03_Fire",
        heat_of_combustion=heat_of_combustion,
        radiative_fraction=radiative_fraction,
    )

    results = temp_model.run(file_name=file_name)

    return results


start_time = time.perf_counter()
all_runs_sequential = []

print("Running simulations sequentially")
for i, (hoc, rf) in enumerate(parameter_combinations):
    if i % 5 == 0:
        print(f"Running simulation {i + 1}/{len(parameter_combinations)}")

    outputs = run_sequential(heat_of_combustion=hoc, radiative_fraction=rf)
    all_runs_sequential.append(
        {
            "simulation_id": i,
            "hoc": hoc,
            "rf": rf,
            "outputs": outputs,
        }
    )

sequential_time = time.perf_counter() - start_time
print(f"\nSequential execution completed in {sequential_time:.2f} seconds")
print(
    f"Average time per simulation: "
    f"{sequential_time / len(parameter_combinations):.2f} seconds"
)

# %%
# Run in Parallel
# ---------------
# CFAST names its output files after the input file, so simulations running at the same
# time must not share a ``file_name``. Otherwise, their results would get mixed up. Each
# simulation gets its own directory, which is removed once the results are loaded.


def _run_one(hoc, rf, sim_idx: int):
    w = get_worker()

    rundir = Path(w.local_directory) / f"cfast-{uuid.uuid4().hex}"
    rundir.mkdir(parents=True, exist_ok=True)

    try:
        in_name = rundir / f"parallel_sim_{sim_idx:03d}.in"

        outputs = run_sequential(
            heat_of_combustion=hoc, radiative_fraction=rf, file_name=str(in_name)
        )

        return {
            "simulation_id": sim_idx,
            "hoc": hoc,
            "rf": rf,
            "outputs": outputs,
        }
    finally:
        shutil.rmtree(rundir, ignore_errors=True)


def run_all_parallel(parameter_combinations, client: Client):
    futures = [
        client.submit(_run_one, hoc, rf, i, pure=False)
        for i, (hoc, rf) in enumerate(parameter_combinations)
    ]

    results = client.gather(futures)
    return results


start_time = time.perf_counter()

all_runs_parallel = run_all_parallel(parameter_combinations, client)

parallel_time = time.perf_counter() - start_time
print(f"\nParallel execution completed in {parallel_time:.2f} seconds")
print(
    f"Average time per simulation: "
    f"{parallel_time / len(parameter_combinations):.2f} seconds"
)

# %%
# Compare the Times
# -----------------
# The speedup is the time of the loop divided by the time in parallel. With four
# workers, it cannot be higher than four. The efficiency is the share of this limit that
# we reach. It is usually below 100%, because the simulations share the memory and the
# disk of the computer.

print(f"Sequential execution time: {sequential_time:.2f} seconds")
print(f"Parallel execution time:   {parallel_time:.2f} seconds")

speedup = sequential_time / parallel_time
efficiency = speedup / len(client.scheduler_info()["workers"]) * 100

print(f"Speedup factor: {speedup:.2f}x")
print(f"Parallel efficiency: {efficiency:.1f}%")

time_saved = sequential_time - parallel_time
print(
    f"Time saved: {time_saved:.2f} seconds ({time_saved / sequential_time * 100:.1f}%)"
)

# %%
# Clean Up
# --------
# We remove the files written by the loop and stop the workers.

files_removed = 0
for fname in os.listdir("."):
    if fname.startswith("parallel_computing"):
        try:
            os.remove(fname)
            files_removed += 1
        except Exception as e:
            print(f"Could not remove {fname}: {e}")

print(f"Cleanup complete. Removed {files_removed} sequential simulation files.")

client.close()
cluster.close()
print("Dask cluster closed successfully")

# %%
# References
# ----------
# .. [1] J. E. Gott, D. L. Lowe, K. A. Notarianni, W. D. Davis, "Analysis of High Bay Hangar
#    Facilities for Fire Detector Sensitivity and Placement," NIST Technical Note 1423 (1997),
#    https://doi.org/10.6028/NIST.TN.1423
