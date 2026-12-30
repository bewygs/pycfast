"""
=================================================
05 Worst-Case Search with Optimization Algorithms
=================================================

Find the window dimensions (width and height) that heat a steel beam the most during a room
fire. A small window starves the fire of oxygen and a large one lets the heat out, so the worst
case lies in between. We will use an optimization algorithm to find it, with
:func:`scipy.optimize.minimize`.

Requires: pycfast, SciPy, matplotlib
"""

import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from pycfast.parsers import parse_cfast_file

# %%
# Load the Model
# --------------
# The model is a room of 4 m x 6 m x 3 m with a single window. A wood fire grows up to 3 MW, and an
# unprotected steel plate below the ceiling stands for the beam. This Smokeview image shows
# the gas temperature after 10 minutes, with hot gas leaving through the top of the window.
#
# .. image:: /_static/images/smokeview-window-room.png
#    :alt: The room in Smokeview, with the fire, the window and the beam
#    :width: 800px

model = parse_cfast_file("data/window_room.in")
model.summary()

# %%
# Check the Extreme Windows
# -------------------------
# During a fire, nobody knows how much of the glazing will break. We assume that the
# opening can be 0.3 m to 3.5 m wide and 0.4 m to 2.0 m high. A natural first check is
# to run the smallest and the largest one, and to compare the steel with 550 °C, a usual
# critical temperature for structural steel. Eurocode 3 gives about this value for a
# member that uses 60% of its strength [1]_.


def run_window(width, height):
    """Run CFAST with the given window size (m) and return the results."""
    window_model = model.update_wall_vent_params(
        vent="Window", width=width, height=height
    )
    with tempfile.TemporaryDirectory() as run_dir:
        return window_model.run(file_name=str(Path(run_dir) / "window.in"))


def peak_steel_temperature(width, height):
    """Return the highest temperature of the beam (°C)."""
    return run_window(width, height)["devices"]["TRGSURT_1"].max()


WIDTHS = (0.3, 3.5)  # m
HEIGHTS = (0.4, 2.0)  # m
CRITICAL_TEMPERATURE = 550  # °C

print(f"Smallest window: {peak_steel_temperature(WIDTHS[0], HEIGHTS[0]):.0f} °C")
print(f"Largest window: {peak_steel_temperature(WIDTHS[1], HEIGHTS[1]):.0f} °C")

# %%
# Both temperatures are far below 550 °C. If the steel temperature simply rose or fell
# with the size of the window, every other window would give a result between these two,
# and the beam would be safe. The rest of this example shows that this
# intuition is wrong.

# %%
# Search for the Worst Window
# ---------------------------
# The Nelder-Mead algorithm [2]_ only compares the results of the simulations. It does not
# need their derivatives, which CFAST does not give. SciPy looks for a minimum, so the
# objective is the opposite of the temperature. The search can stop on a local maximum,
# so we start it from three different window dimensions and check that the results agree.

STARTS = {"A": (0.5, 0.6), "B": (1.5, 0.6), "C": (3.3, 1.9)}  # width, height (m)


def search_worst_window(start):
    """Return every window tried by the optimizer, with its steel temperature."""
    history = []

    def objective(window_size):
        temperature = peak_steel_temperature(*window_size)
        history.append((*window_size, temperature))
        return -temperature

    minimize(
        objective,
        start,
        method="Nelder-Mead",
        bounds=[WIDTHS, HEIGHTS],
        options={"xatol": 0.05, "fatol": 2},  # stop below 5 cm and 2 °C
    )
    return pd.DataFrame(history, columns=["width", "height", "temperature"])


with ThreadPoolExecutor(max_workers=4) as pool:
    histories = list(pool.map(search_worst_window, STARTS.values()))

searches = dict(zip(STARTS, histories, strict=True))

# %%

worst_windows = pd.DataFrame(
    [history.loc[history["temperature"].idxmax()] for history in histories],
    index=list(STARTS),
)
worst_windows["simulations"] = [len(history) for history in histories]
worst_windows.round(2)

# %%
# The three searches agree on the highest temperature, about 720 °C, but they reach it
# with windows of very different dimensions. Search A ends on a narrow and tall window
# (0.75 m x 2.0 m), search B on a medium one (1.8 m x 1.1 m), and search C on a wide and
# low one (3.2 m x 0.76 m). Together, they took about 100 simulations.

# %%
# Map the Whole Domain
# --------------------
# To understand why three different windows give the same temperature, we run a full
# grid of 625 windows. The sizes are evenly spaced on a log scale, which means that each
# width is about 11% larger than the previous one, and each height about 7%. This puts more
# points on the small windows, where the temperature changes faster.
#
# A grid is only affordable here because there are two parameters. With 25 values for each,
# three parameters would already need 15,625 simulations, and five almost 10 million. Real
# studies often vary many more than two, and this is where an optimization algorithm is
# most useful. This example keeps two so that we can draw the whole surface.

W, H = np.meshgrid(np.geomspace(*WIDTHS, 25), np.geomspace(*HEIGHTS, 25))

with ThreadPoolExecutor(max_workers=4) as pool:
    grid_temperatures = list(pool.map(peak_steel_temperature, W.ravel(), H.ravel()))

T = np.reshape(grid_temperatures, W.shape)

outline = [pe.withStroke(linewidth=4, foreground="black")]

fig = plt.figure(figsize=(9, 7.5), layout="constrained")
ax = fig.add_subplot(projection="3d", computed_zorder=False)
ax.plot_surface(
    W,
    H,
    T,
    rstride=1,
    cstride=1,
    cmap="inferno",
    vmin=0,
    vmax=750,
    edgecolor=(1, 1, 1, 0.25),
    linewidth=0.4,
)
for name, history in searches.items():
    best_so_far = history[history["temperature"] == history["temperature"].cummax()]
    path = best_so_far[["width", "height", "temperature"]].to_numpy().T
    ax.plot(*path, color="white", marker="o", markersize=4, path_effects=outline)
    ax.text(
        *path[:, 0] + [0, 0, 45],
        name,
        color="white",
        weight="bold",
        ha="center",
        path_effects=outline,
    )
ax.plot(
    worst_windows["width"],
    worst_windows["height"],
    worst_windows["temperature"],
    linestyle="none",
    marker="*",
    markersize=20,
    color="white",
    markeredgecolor="black",
    label="Worst window of each search",
)
ax.set(
    zlim=(0, 750),
    xlabel="Window width (m)",
    ylabel="Window height (m)",
    title="Optimization paths on the peak steel temperature",
)
ax.set_zlabel("Peak steel temperature (°C)", labelpad=8)
ax.set_box_aspect((1.2, 1.2, 0.8), zoom=0.92)
ax.view_init(elev=32, azim=-60)
ax.legend(loc="upper left")

plt.show()

# %%
# The two horizontal axes are the dimensions of the window, and the vertical one is the
# highest temperature of the steel. Each node of the mesh is one simulation, and the
# white lines follow each search from its starting point to its answer.
#
# The surface does not have a single summit. It has a ridge, where many windows of
# different dimensions heat the steel almost as much. Each search climbs to a different
# point of this ridge, which explains the three different answers.

# %%
# Compare with a Hand Calculation
# -------------------------------
# All the windows of the ridge let in just enough air for the whole fire to burn inside the
# room. A hand calculation shows it, for an opening of width :math:`W` and height
# :math:`H` in meters. It assumes that hot gas fills the whole room and that the fire uses
# all the oxygen of the incoming air. CFAST splits the room into two layers, and the fire
# weakens when the oxygen gets low [3]_.
#
# **Air entering the room:** below the neutral level, the pressure is higher outside and
# cold air comes in. At a distance :math:`z` below this level, Bernoulli's equation gives
#
# .. math::
#
#    v(z) = \sqrt{2 g z \, \frac{\rho_0 - \rho_g}{\rho_0}}
#
# where :math:`\rho_0` and :math:`\rho_g` are the densities of the cold air and of the hot
# gas. Integrating over the inflow height :math:`h_{in}`, with a discharge coefficient
# :math:`C_d \approx 0.7`, gives
#
# .. math::
#
#    \dot{m}_{air} = C_d \, \rho_0 W \int_0^{h_{in}} v(z) \, dz
#    = \frac{2}{3} \, C_d \, \rho_0 W
#    \sqrt{2 g \, \frac{\rho_0 - \rho_g}{\rho_0}} \; h_{in}^{3/2}
#
# Neglecting the mass of the burnt fuel, the outflow equals the inflow, which gives
# :math:`h_{in} \approx 0.4 H`. With :math:`\rho_0 = 1.2` kg/m³ and
# :math:`\rho_g \approx 0.4` kg/m³ (gas at about 600 °C):
#
# .. math::
#
#    \dot{m}_{air} \approx 0.5 \, W H^{3/2} \quad \text{(kg/s)}
#
# Above about 300 °C, the factor 0.5 hardly depends on the gas temperature, a result known
# since Kawagoe [4]_ [5]_.
#
# **Largest fire inside the room:** most fuels release about 13.1 MJ per kilogram of oxygen
# [6]_, that is :math:`13.1 \times 0.23 \approx 3` MJ per kilogram of air. In kW:
#
# .. math::
#
#    \dot{Q}_{max} \approx 0.5 \times 3000 \, W H^{3/2} = 1500 \, W H^{3/2}
#
# The whole chain can be found in [7]_. Our 3 MW fire therefore needs a ventilation factor
# :math:`W H^{3/2}` of 3000 / 1500 = 2 m\ :sup:`5/2`. The dashed line below shows all the
# windows with this value. The arrows go from the start of each search to its answer.

fire_curve = model.fires[0].to_dataframe()
critical_factor = fire_curve["HRR"].max() / 1500

fig, ax = plt.subplots(figsize=(9, 6.5), layout="constrained")

filled = ax.contourf(W, H, T, levels=range(0, 751, 50), cmap="inferno")
fig.colorbar(filled, ax=ax, label="Peak steel temperature (°C)")

limit = ax.contour(
    W, H, T, levels=[CRITICAL_TEMPERATURE], colors="white", linewidths=1.5
)
ax.clabel(limit, fmt="%d °C")

theory_heights = np.linspace(*HEIGHTS, 100)
ax.plot(
    critical_factor / theory_heights**1.5,
    theory_heights,
    color="black",
    linestyle="--",
    linewidth=2,
    label="Hand calculation",
)
for name, history in searches.items():
    ax.plot(
        history["width"][0],
        history["height"][0],
        marker="o",
        markersize=18,
        color="white",
        markeredgecolor="black",
    )
    ax.text(history["width"][0], history["height"][0], name, ha="center", va="center")
    ax.annotate(
        "",
        worst_windows.loc[name, ["width", "height"]],
        xytext=history.loc[0, ["width", "height"]],
        arrowprops={"arrowstyle": "->", "color": "white", "shrinkA": 10, "shrinkB": 8},
    )
ax.plot(
    worst_windows["width"],
    worst_windows["height"],
    linestyle="none",
    marker="*",
    markersize=20,
    color="white",
    markeredgecolor="black",
    clip_on=False,
    zorder=3,
    label="Worst window of each search",
)
ax.set(
    xlim=WIDTHS,
    ylim=HEIGHTS,
    xlabel="Window width (m)",
    ylabel="Window height (m)",
    title="Peak steel temperature for each window size",
)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=2)

plt.show()

# %%
# The steel exceeds 550 °C for all the windows between the two white lines, and the ridge
# follows the hand calculation. The three searches found windows of different
# dimensions, but with almost the same ventilation factor, slightly above the value of 2
# given by the formula.

worst_factors = worst_windows["width"] * worst_windows["height"] ** 1.5

print(f"Ventilation factor from the formula: {critical_factor:.2f} m^5/2")
for name, factor in worst_factors.items():
    print(f"Ventilation factor from search {name}: {factor:.2f} m^5/2")

# %%
# Understand the Worst Case
# -------------------------
# We compare a small window, the worst one and the largest one.

cases = {
    "Small window": (1.0, 0.6),
    "Largest window": (WIDTHS[1], HEIGHTS[1]),
    "Worst window": tuple(worst_windows.loc["B", ["width", "height"]]),
}

fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")

for (name, (width, height)), color in zip(
    cases.items(), ["#4C82B0", "#2F6695", "#0B3354"], strict=True
):
    results = run_window(width, height)
    time = results["devices"]["Time"] / 60
    temperature = results["devices"]["TRGSURT_1"]
    reached_power = results["compartments"]["HRR_1"].max() / 1e6

    ax.plot(time, temperature, color=color, linewidth=2.5)
    ax.annotate(
        f"{name}, {width:.1f} m x {height:.1f} m\nfire reaches {reached_power:.1f} MW",
        (time.iloc[-1], temperature.iloc[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        annotation_clip=False,
    )

ax.axhline(CRITICAL_TEMPERATURE, color="black", linewidth=1, linestyle="--")
ax.text(
    0.2, CRITICAL_TEMPERATURE + 10, f"Critical temperature, {CRITICAL_TEMPERATURE} °C"
)
ax.set(
    xlabel="Time (min)",
    ylabel="Steel temperature (°C)",
    title="The same 3 MW fire with three windows",
    xlim=(0, time.iloc[-1]),
    ylim=(0, 750),
)
ax.grid(alpha=0.3)

plt.show()

# %%
# With the small window, the fire runs out of oxygen and stays below 1 MW. With the
# largest one, it reaches 3 MW, but much of the heat leaves through the opening. The
# worst window has the smallest ventilation factor that still lets the whole fire burn
# inside the room. It brings just enough oxygen to feed the fire, and lets out as little
# heat as possible.
#
# The two extreme windows of the first check missed this case by more than 300 °C. The
# same method can search for other worst cases, such as the position of a fire. Only the
# function that updates the model has to change.

# %%
# References
# ----------
# .. [1] EN 1993-1-2, "Eurocode 3: Design of Steel Structures - Part 1-2: General Rules -
#    Structural Fire Design," CEN (2005), clause 4.2.4. BSI edition:
#    https://knowledge.bsigroup.com/products/eurocode-3-design-of-steel-structures-general-rules-structural-fire-design
#
# .. [2] J. A. Nelder, R. Mead, "A Simplex Method for Function Minimization," The Computer
#    Journal 7 (1965) 308-313, https://doi.org/10.1093/comjnl/7.4.308
#
# .. [3] R. D. Peacock, K. B. McGrattan, G. P. Forney, P. A. Reneke, "CFAST - Consolidated Fire
#    and Smoke Transport (Version 7), Volume 1: Technical Reference Guide," NIST Technical Note
#    1889v1 (2015), https://doi.org/10.6028/NIST.TN.1889v1
#
# .. [4] K. Kawagoe, "Fire Behaviour in Rooms," Report No. 27, Building Research Institute,
#    Tokyo (1958). Reviewed by P. Thomas,
#    https://journals.sagepub.com/doi/10.1177/1042391504039408
#
# .. [5] J. A. Rockett, "Fire Induced Gas Flow in an Enclosure," Combustion Science and
#    Technology 12 (1976) 165-175, https://doi.org/10.1080/00102207608946717
#
# .. [6] C. Huggett, "Estimation of Rate of Heat Release by Means of Oxygen Consumption
#    Measurements," Fire and Materials 4 (1980) 61-65,
#    https://doi.org/10.1002/fam.810040202
#
# .. [7] J. G. Quintiere, "A Simple Correlation for Predicting Temperature in a Room Fire,"
#    NBSIR 83-2712, National Bureau of Standards (1983), pages 19 and 23,
#    https://doi.org/10.6028/NBS.IR.83-2712
