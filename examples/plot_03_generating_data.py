"""
===============================
03 Generating Data with PyCFAST
===============================

Run the same model with various fire parameters and compare the results. This kind of parametric
study shows how much the results depend on inputs that are not well known.

Requires: pycfast, matplotlib
"""

import os
from itertools import product

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from pycfast.parsers import parse_cfast_file

# %%
# Load the Model
# --------------
# We will use :ref:`PRS_D1.in <input-prs-d1>`, one of the CFAST validation cases [1]_. It describes two rooms connected by a door,
# with a fire of about 500 kW in the first one.

model = parse_cfast_file("data/PRS_D1.in")

model.summary()

# %%
# Choose the Fire Parameters
# --------------------------
# We vary the peak heat release rate, which sets the size of the fire, and the radiative
# fraction, which is the share of the heat emitted as radiation. We run every
# combination of the two, so that the effect of each one can be seen separately.

peak_hrr_values = np.linspace(100, 500, 5)
radiative_fraction_values = [0.2, 0.5]

parameter_combinations = list(product(peak_hrr_values, radiative_fraction_values))

pd.DataFrame(parameter_combinations, columns=["Peak HRR (kW)", "Radiative fraction"])

# %%
# Run the Simulations
# -------------------
# We keep the shape of the original heat release rate curve and scale it to reach each
# peak. CFAST names its output files after the input file, so each simulation needs its
# own ``file_name``.

fire = model.fires[0]
fire_table = fire.to_dataframe()

results = {}
for i, (peak_hrr, radiative_fraction) in enumerate(parameter_combinations):
    scaled_hrr = fire_table["HRR"] * peak_hrr / fire_table["HRR"].max()
    new_model = model.update_fire_params(
        fire=fire.id,
        data_table=fire_table.assign(HRR=scaled_hrr),
        radiative_fraction=radiative_fraction,
    )
    results[peak_hrr, radiative_fraction] = new_model.run(
        file_name=f"data_gen_sim_{i:03d}.in"
    )

print(f"{len(results)} simulations")

# %%
# Plot the Results
# ----------------
# Each band is one peak heat release rate. Its two edges are the two radiative
# fractions, so the height of the band shows the effect of the radiation.

fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
colors = plt.get_cmap("inferno")(np.linspace(0.2, 0.7, len(peak_hrr_values)))

for peak_hrr, color in zip(peak_hrr_values, colors, strict=True):
    low_radiation = results[peak_hrr, 0.2]["compartments"]
    high_radiation = results[peak_hrr, 0.5]["compartments"]
    time = low_radiation["Time"] / 60
    hottest = low_radiation["ULT_1"].idxmax()

    ax.fill_between(
        time, high_radiation["ULT_1"], low_radiation["ULT_1"], color=color, alpha=0.3
    )
    ax.plot(time, low_radiation["ULT_1"], color=color)
    ax.plot(time, high_radiation["ULT_1"], color=color, linestyle="--")
    ax.text(
        time[hottest],
        (low_radiation["ULT_1"][hottest] + high_radiation["ULT_1"][hottest]) / 2,
        f"{peak_hrr:.0f} kW",
        ha="center",
        va="center",
    )

ax.plot([], [], color="black", label="Radiative fraction 0.2")
ax.plot([], [], color="black", linestyle="--", label="Radiative fraction 0.5")
ax.set(
    xlabel="Time (min)",
    ylabel="Upper layer temperature (°C)",
    title="Smoke temperature in the room of the fire",
    xlim=(0, 30),
)
ax.grid(alpha=0.3)
ax.legend()

plt.show()

# %%
# The size of the fire matters most. From 100 kW to 500 kW, the highest temperature goes
# from about 80 °C to more than 200 °C. The radiative fraction has a smaller effect,
# about 20 °C for the largest fire. A higher value gives cooler smoke, because less of
# the heat goes into it.

# %%
# Clean Up
# --------
# We remove the files written by the simulations.

files_removed = 0
for fname in os.listdir("."):
    if fname.startswith("data_gen_sim_"):
        try:
            os.remove(fname)
            files_removed += 1
        except Exception as e:
            print(f"Could not remove {fname}: {e}")

print(f"Cleanup complete. Removed {files_removed} simulation files.")

# %%
# References
# ----------
# .. [1] R. D. Peacock, G. P. Forney, P. A. Reneke, "CFAST - Consolidated Fire and Smoke
#    Transport (Version 7), Volume 3: Verification and Validation Guide," NIST Technical
#    Note 1889v3, https://doi.org/10.6028/NIST.TN.1889v3
