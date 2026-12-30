"""
=======================
04 Sensitivity Analysis
=======================

An electrical cabinet burns in a small ventilated room, and a backup cable runs below the
ceiling. Several inputs of this scenario are uncertain, such as the power of the fire or the
flow of the fans. We want to understand which ones decide whether the cable survives. We rank
them with Sobol indices, computed with `SALib <https://salib.readthedocs.io>`_.

Requires: pycfast, SALib, matplotlib
"""

import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from SALib.analyze import sobol as sobol_analyze
from SALib.sample import sobol as sobol_sample

from pycfast.parsers import parse_cfast_file

# %%
# Load the Model
# --------------
# The input file describes a closed room of 5 m x 4 m x 3 m. One fan blows fresh air in
# near the floor, and another one extracts the same flow near the ceiling. The fire
# burns at the top of the cabinet, 2 m above the floor. This Smokeview image shows the
# gas temperature after 20 minutes. The black line is the cable, 40 cm below the
# ceiling.
#
# .. image:: /_static/images/smokeview-cabinet-room.png
#    :alt: The electrical room in Smokeview, with the fire, the cable and the two fans
#    :width: 800px

model = parse_cfast_file("data/cabinet_room.in")
model.summary()

# %%
# Choose the Uncertain Inputs
# ---------------------------
# The ranges below are plausible values. In a real study, they come from the cabinets
# and the ventilation of the building. The distance is measured horizontally between the
# fire and the cable.
#
# The flow of a fan is often given in air changes per hour. The volume of the room is
# :math:`5 \times 4 \times 3 = 60` m³, so a flow of 0.1 m³/s renews the air
# :math:`0.1 \times 3600 / 60 = 6` times per hour. In the same way, 0.6 m³/s gives 36 air changes per hour.

problem = {
    "names": [
        "Peak fire power (kW)",
        "Time to peak (s)",
        "Radiative fraction",
        "Ventilation flow (m³/s)",
        "Cable distance (m)",
    ],
    "bounds": [
        [100, 700],
        [480, 960],
        [0.3, 0.55],
        [0.1, 0.6],
        [0.5, 3.0],
    ],
    "num_vars": 5,
}

# %%
# Describe the Fire
# -----------------
# The fire follows the profile that NUREG/CR-6850 recommends for electrical cabinets
# [1]_, an average of 22 fire tests. It grows for 12 minutes, then stays 8 minutes at its
# peak power :math:`\dot{Q}_{peak}`. During the growth, the power follows the square of
# time, where :math:`\tau` is the time to reach the peak:
#
# .. math::
#
#    \dot{Q}(t) = \dot{Q}_{peak} \left(\frac{t}{\tau}\right)^2
#
# The fire then goes out in 19 minutes, the value used with this profile in NUREG-2230
# [2]_, a more recent report.
#
# NUREG/CR-6850 also gives the duration of the growth and of the steady burning in each
# test. The gray curves are not measurements. We rebuild them from these durations, with
# the same :math:`t^2` growth.

# Growth and steady burning of each test, in minutes (NUREG/CR-6850, table G-2)
growth_times = [7, 6, 10, 14, 8, 8, 18, 10, 10, 10, 18]
growth_times += [11, 12, 13, 16, 16, 17, 11, 4, 9, 10, 12]
steady_times = [8, 11, 8, 3, 9, 17, 7, 20, 10, 20, 2]
steady_times += [10, 2, 14, 0, 0, 0, 0, 14, 2, 0, 0]

growth = np.linspace(0, 1, 50)

fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
for growth_time, steady_time in zip(growth_times, steady_times, strict=True):
    (test_line,) = ax.plot(
        [*(growth * growth_time), growth_time + steady_time],
        [*(growth**2 * 100), 100],
        color="0.7",
        linewidth=1,
    )
test_line.set_label("NUREG/CR-6850 tests, until the decay starts")
ax.plot(
    [*(growth * 12), 20, 39],
    [*(growth**2 * 100), 100, 0],
    color="#0B3354",
    linewidth=3,
    label="NUREG recommended profile",
)
for x, stage in [(6, "Growth"), (16, "Steady burning"), (29.5, "Decay")]:
    ax.text(x, 106, stage, ha="center", fontsize=12)
ax.vlines([12, 20], 0, 115, color="black", linewidth=1, linestyle=":")
ax.set(
    xlabel="Time (min)",
    ylabel="Share of the peak power (%)",
    title="Heat release rate of an electrical cabinet fire",
    xlim=(0, 40),
    ylim=(0, 115),
)
ax.grid(alpha=0.3)
ax.legend(loc="lower left", bbox_to_anchor=(0.31, 0.02))

plt.show()

# %%
# The growth lasts 4 to 18 minutes in the tests. We keep the shape of the recommended
# profile, but let the growth vary between 8 and 16 minutes.

# %%
# Run the Simulations
# -------------------
# Each simulation has its own fire curve, ventilation flow and cable position.

base_curve = model.fires[0].to_dataframe()
cabinet_x, cabinet_y = model.fires[0].location
cable_height = model.devices[0].location[2]


def cabinet_fire(peak_power, time_to_peak):
    """Return the fire table for the given peak power (kW) and growth time (s)."""
    growth = np.linspace(0, 1, 9)
    time = [*(growth * time_to_peak), time_to_peak + 8 * 60, time_to_peak + 27 * 60]
    power = [*(growth**2 * peak_power), peak_power, 0]
    constant_columns = base_curve.iloc[0].to_dict()
    return {**constant_columns, "TIME": time, "HRR": power}


def run_cabinet_fire(parameters):
    """Run CFAST with the given inputs and return the results."""
    peak_power, time_to_peak, radiative_fraction, flow, distance = parameters

    sample_model = (
        model.update_fire_params(
            fire="Cabinet",
            data_table=cabinet_fire(peak_power, time_to_peak),
            radiative_fraction=radiative_fraction,
        )
        .update_mechanical_vent_params(vent="Supply", flow=flow)
        .update_mechanical_vent_params(vent="Exhaust", flow=flow)
        .update_device_params(
            device="Cable", location=(cabinet_x + distance, cabinet_y, cable_height)
        )
    )
    with tempfile.TemporaryDirectory() as run_dir:
        return sample_model.run(file_name=str(Path(run_dir) / "sample.in"))


def peak_cable_temperature(parameters):
    """Return the highest temperature inside the cable (°C)."""
    return run_cabinet_fire(parameters)["devices"]["TRGINT_1"].max()


# %%
# SALib [3]_ [4]_ draws the samples with a Sobol sequence, which covers the ranges more
# evenly than random values. The number of simulations is :math:`N (D + 2)`, where
# :math:`D = 5` is the number of inputs and :math:`N = 64` the base size that we choose.
# This gives 448 simulations. Each one has its own temporary directory, so four of them
# can run at the same time.

samples = sobol_sample.sample(problem, 64, calc_second_order=False, seed=0)

with ThreadPoolExecutor(max_workers=4) as pool:
    temperatures = np.array(list(pool.map(peak_cable_temperature, samples)))

# %%
# The insulation of a cable is either thermoplastic, like PVC, which melts when it is
# heated, or thermoset, like cross-linked polyethylene, which does not melt and resists
# better. NUREG/CR-6850 [1]_ gives damage temperatures of 205 °C for the first type and
# 330 °C for the second one. We assume a thermoplastic cable, and compare 205 °C with the
# highest temperature 1.5 mm below its surface.

DAMAGE_TEMPERATURE = 205  # °C

print(f"{len(samples)} simulations")
print(f"Temperatures from {temperatures.min():.0f} to {temperatures.max():.0f} °C")
print(f"Cable damaged in {np.mean(temperatures > DAMAGE_TEMPERATURE):.0%} of the cases")

# %%
# With these ranges, the cable is damaged in about one case out of six. The question is
# now which inputs make the difference.

# %%
# Rank the Inputs
# ---------------
# The cable temperature varies from one simulation to another. The total Sobol index of
# an input is the share of this variance that involves the input, alone or combined with
# others [5]_. An index close to zero means that the input has no effect. The sum of the
# indices can be larger than 1, because an effect shared by two inputs is counted for
# both.

indices = sobol_analyze.analyze(problem, temperatures, calc_second_order=False, seed=0)

ranking = np.argsort(indices["ST"])
rows = np.arange(len(ranking))

fig, ax = plt.subplots(figsize=(9, 3.6), layout="constrained")
ax.errorbar(
    indices["ST"][ranking],
    rows,
    xerr=indices["ST_conf"][ranking],
    fmt="o",
    markersize=9,
    color="#0072B2",
    elinewidth=2,
)
ax.set_yticks(rows, [problem["names"][i] for i in ranking])
ax.set(
    xlim=(-0.03, 1),
    ylim=(-0.6, len(rows) - 0.4),
    xlabel="Total Sobol index (the lines are 95% confidence intervals)",
    title="Three inputs drive the temperature of the cable",
)
ax.grid(axis="x", alpha=0.3)

plt.show()

# %%
# The power of the fire, the ventilation and the position of the cable all matter. Their
# intervals overlap, so ranking these three would take more simulations. The growth time
# and the radiative fraction are negligible in this room. A usual value is enough for
# them, and the effort should go into the other three.

# %%
# Look at the Ventilation
# -----------------------
# The index does not say in which direction the ventilation acts. We run the same 600 kW
# fire with three flows, and the cable 1 m away from the cabinet.

PEAK_POWER = 600  # kW

fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")

for flow, color in [(0.1, "#4C82B0"), (0.3, "#2F6695"), (0.6, "#0B3354")]:
    results = run_cabinet_fire([PEAK_POWER, 720, 0.45, flow, 1.0])
    time = results["devices"]["Time"] / 60
    temperature = results["devices"]["TRGINT_1"]
    reached_power = results["compartments"]["HRR_1"].max() / 1000

    ax.plot(time, temperature, color=color, linewidth=2.5)
    hottest = temperature.idxmax()
    ax.annotate(
        f"{flow} m³/s, fire reaches {reached_power:.0f} kW",
        (time[hottest], temperature[hottest]),
        xytext=(0, 7),
        textcoords="offset points",
        ha="center",
    )

ax.axhline(DAMAGE_TEMPERATURE, color="black", linewidth=1, linestyle="--")
ax.text(0.5, DAMAGE_TEMPERATURE + 4, f"Cable damaged at {DAMAGE_TEMPERATURE} °C")
ax.set(
    xlabel="Time (min)",
    ylabel="Temperature inside the cable (°C)",
    title=f"The same {PEAK_POWER} kW fire with three ventilation flows",
    xlim=(0, time.iloc[-1]),
    ylim=(0, 280),
)
ax.grid(alpha=0.3)

plt.show()

# %%
# More ventilation does not protect the cable, it heats it. The room is closed, so the
# fire only gets the air brought by the fans. It never reaches 600 kW, and the lowest
# flow limits it to about 100 kW. Stopping the fans is not always safe either, since a
# fire that lacks air fills the room with unburned gases.

# %%
# References
# ----------
# .. [1] U.S. NRC and EPRI, "EPRI/NRC-RES Fire PRA Methodology for Nuclear Power Facilities,
#    Volume 2: Detailed Methodology," NUREG/CR-6850, EPRI 1011989 (2005), tables 8-2 and G-2,
#    https://www.nrc.gov/reading-rm/doc-collections/nuregs/contract/cr6850/v2
#
# .. [2] U.S. NRC and EPRI, "Methodology for Modeling Fire Growth and Suppression Response for
#    Electrical Cabinet Fires in Nuclear Power Plants," NUREG-2230, EPRI 3002016051 (2020),
#    section 4.2.4, https://www.nrc.gov/reading-rm/doc-collections/nuregs/staff/sr2230/index
#
# .. [3] J. Herman, W. Usher, "SALib: An Open-Source Python Library for Sensitivity Analysis,"
#    Journal of Open Source Software 2 (2017) 97, https://doi.org/10.21105/joss.00097
#
# .. [4] T. Iwanaga, W. Usher, J. Herman, "Toward SALib 2.0: Advancing the Accessibility and
#    Interpretability of Global Sensitivity Analyses," Socio-Environmental Systems Modelling
#    4 (2022) 18155, https://doi.org/10.18174/sesmo.18155
#
# .. [5] A. Saltelli, P. Annoni, I. Azzini, F. Campolongo, M. Ratto, S. Tarantola, "Variance
#    Based Sensitivity Analysis of Model Output. Design and Estimator for the Total
#    Sensitivity Index," Computer Physics Communications 181 (2010) 259-270,
#    https://doi.org/10.1016/j.cpc.2009.09.018
