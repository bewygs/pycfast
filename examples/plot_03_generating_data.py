"""
===============================
03 Generating Data with PyCFAST
===============================

This example demonstrates how to use PyCFAST with NumPy to generate simulation data by
running multiple CFAST fire simulations with varying parameters.

We'll create a simple parametric study by varying fire characteristics and analyze the
trends in the results.
"""

# %%
# Step 1: Import Required Libraries
# ---------------------------------
# We'll import:
#
# - **NumPy**: For generating parameter ranges and arrays
# - **Matplotlib**: For visualizing the generated data
# - **PyCFAST**: For parsing and running CFAST models (see :func:`~pycfast.parsers.parse_cfast_file` and :meth:`~pycfast.CFASTModel.run`)

import os
from itertools import product

import matplotlib.pyplot as plt
import numpy as np

from pycfast.parsers import parse_cfast_file

# %%
# Step 2: Load Base Model
# -----------------------
# We start with an existing CFAST model as our template. We'll use
# `PRS_D1.in <https://github.com/firemodels/cfast/blob/master/Validation/PRISME/PRS_D1.in>`_ input file. This model serves
# as the foundation that we'll modify systematically to generate our dataset.

model = parse_cfast_file("data/PRS_D1.in")

# %%
# The parsed model is displayed below.

model.summary()

# %%
# Step 3: Generate Parameter Combinations
# ---------------------------------------
# We use NumPy to create systematic parameter variations. For this study,
# we'll vary two fire parameters:
#
# - **Peak heat release rate (HRR)**: Maximum power of the fire (affects fire intensity)
# - **Radiative fraction**: Portion of fire energy released as radiation (affects heat transfer)
#
# We run every combination of the two parameters, so that their effects can be separated.

peak_hrr_values = np.linspace(100, 500, 5)
radiative_fraction_values = [0.2, 0.5]

parameter_combinations = list(product(peak_hrr_values, radiative_fraction_values))

# %%
# Step 4: Run simulations with varying parameters
# -----------------------------------------------
# Now we'll systematically modify the model parameters and run simulations
# to generate our dataset. We'll update the fire parameters for each simulation using
# :meth:`~pycfast.CFASTModel.update_fire_params` and run the model with
# :meth:`~pycfast.CFASTModel.run`.

all_runs = []

fire = model.fires[0]
fire_table = fire.to_dataframe()

for i, (peak_hrr, rf) in enumerate(parameter_combinations):
    print(
        f"Simulation {i + 1}/{len(parameter_combinations)}: "
        f"peak HRR={peak_hrr:.0f} kW, rf={rf}"
    )

    scaled_hrr = fire_table["HRR"] * peak_hrr / fire_table["HRR"].max()
    temp_model = model.update_fire_params(
        fire=fire.id,
        data_table=fire_table.assign(HRR=scaled_hrr),
        radiative_fraction=rf,
    )

    outputs = temp_model.run(file_name=f"data_gen_sim_{i:03d}.in")
    all_runs.append(
        {
            "simulation_id": i,
            "peak_hrr": peak_hrr,
            "rf": rf,
            "outputs": outputs,
        }
    )

# %%
# Step 5: Analyze Generated Data
# ------------------------------
# Now we visualize our generated dataset to understand how the parameter
# variations affect fire behavior.

plt.figure(figsize=(12, 7))
colors = plt.get_cmap("viridis")(np.linspace(0, 0.9, len(peak_hrr_values)))

for run in all_runs:
    upper_layer = run["outputs"]["compartments"]["ULT_1"]
    time = run["outputs"]["compartments"]["Time"]
    plt.plot(
        time,
        upper_layer,
        label=f"{run['peak_hrr']:.0f} kW, $f_{{rad}}$={run['rf']}",
        linewidth=2,
        alpha=0.85,
        color=colors[list(peak_hrr_values).index(run["peak_hrr"])],
        linestyle="-" if run["rf"] == radiative_fraction_values[0] else "--",
    )

plt.xlabel("Time (s)", fontsize=16, fontweight="bold")
plt.ylabel("Upper Layer Temperature (°C)", fontsize=16, fontweight="bold")
plt.title(
    "Upper Layer Temperature for Different Fire Parameters",
    fontsize=18,
    fontweight="bold",
)
plt.legend(
    loc="upper right",
    fontsize=12,
    frameon=False,
    ncol=2,
    title="Simulations",
    title_fontsize=14,
)
plt.grid(True, which="both", linestyle="--", linewidth=0.7, alpha=0.5)
plt.minorticks_on()
plt.tick_params(axis="both", which="major", labelsize=14, length=7, width=2)
plt.tick_params(axis="both", which="minor", labelsize=12, length=4, width=1)
plt.tight_layout()
plt.show()

# %%
# Cleanup
# -------
# CFAST generates multiple output files during each simulation run.

files_removed = 0
for fname in os.listdir("."):
    if fname.startswith("data_gen_sim_"):
        try:
            os.remove(fname)
            files_removed += 1
        except Exception as e:
            print(f"Could not remove {fname}: {e}")

print(f"Cleanup complete. Removed {files_removed} simulation files.")
