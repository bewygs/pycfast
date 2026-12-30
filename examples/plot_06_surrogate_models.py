"""
=========================================
06 Surrogate Models with Machine Learning
=========================================

A fire starts in a warehouse, and the heat detectors ring one after another. How can we
identify the location of the fire? We compare the alarms with 100,000 possible fires. CFAST would need hours for this, but
a machine learning model trained in advance answers in about a second.

Requires: pycfast, scikit-learn, matplotlib
"""

import tempfile
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern
from sklearn.linear_model import LinearRegression
from sklearn.metrics import root_mean_squared_error
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from pycfast.datasets import load_warehouse_alarms
from pycfast.parsers import parse_cfast_file

# %%
# Load the Simulations
# --------------------
# The warehouse is 30 m x 20 m x 6 m, with four heat detectors below the roof.
# We have already run 1024 CFAST simulations of this building from
# :ref:`warehouse.in <input-warehouse>`. The dataset comes with PyCFAST, and
# :func:`~pycfast.datasets.load_warehouse_alarms` returns it as a DataFrame. Each simulation has a different fire position, growth time and radiative fraction,
# and gives the time when each detector rings. The growth time is the time to reach 1
# MW.

simulations = load_warehouse_alarms()
simulations.head()

# %%
# Choose the Surrogate Model
# --------------------------
# The surrogate model learns the link between the fire and the four alarm times. Nobody
# knows in advance which type of model works best, so we compare four of them. A quarter of
# the simulations are kept aside for the final test. The others are used for a
# cross-validation, where each model is trained five times on 80% of them and tested on the
# remaining 20%.

INPUTS = ["fire_x", "fire_y", "growth_time", "radiative_fraction"]
ALARMS = ["alarm_1", "alarm_2", "alarm_3", "alarm_4"]

X_train, X_test, y_train, y_test = train_test_split(
    simulations[INPUTS].to_numpy(), simulations[ALARMS].to_numpy(), random_state=0
)

neural_network = MLPRegressor(
    hidden_layer_sizes=(64, 64),
    solver="lbfgs",
    alpha=0.1,
    max_iter=5000,
    random_state=0,
)
gaussian_process = GaussianProcessRegressor(
    Matern(length_scale=np.ones(len(INPUTS)), nu=2.5), alpha=1e-3, normalize_y=True
)
models = {
    "Cubic polynomial": make_pipeline(
        StandardScaler(), PolynomialFeatures(degree=3), LinearRegression()
    ),
    "Random forest": RandomForestRegressor(random_state=0),
    "Neural network": TransformedTargetRegressor(
        make_pipeline(StandardScaler(), neural_network), transformer=StandardScaler()
    ),
    "Gaussian process": make_pipeline(StandardScaler(), gaussian_process),
}

errors = pd.Series(
    {
        name: -cross_val_score(
            candidate, X_train, y_train, cv=5, scoring="neg_root_mean_squared_error"
        ).mean()
        for name, candidate in models.items()
    },
    name="Typical error (s)",
).sort_values()
errors.round(1).to_frame()

# %%
# The Gaussian process [1]_ has the smallest error. It works well with a few hundred
# simulations when the result changes smoothly with the inputs. We train it on all the
# training simulations and check it on the ones that we kept aside.

surrogate = models[errors.index[0]]
surrogate.fit(X_train, y_train)

error = root_mean_squared_error(y_test, surrogate.predict(X_test))
print(f"Typical error of the {errors.index[0]} on new fires: {error:.1f} s")

# %%
# This error is small compared with the time between two alarms, which is often more
# than 10 s. The model is accurate enough to replace CFAST here.

# %%
# Record the Alarms
# -----------------
# One more CFAST simulation plays the role of the real fire. It starts at x = 12 m and
# y = 8 m, and reaches 1 MW in 150 s. We now try to find this from the alarms alone. This
# Smokeview image shows the gas temperature below the roof when the first detector rings.
#
# .. image:: /_static/images/smokeview-warehouse.png
#    :alt: The warehouse in Smokeview, with the fire and the four heat detectors
#    :width: 800px

model = parse_cfast_file("data/warehouse.in")

start = time.perf_counter()
with tempfile.TemporaryDirectory() as run_dir:
    devices = model.run(file_name=str(Path(run_dir) / "real_fire.in"))["devices"]
cfast_time = time.perf_counter() - start

recorded = np.array(
    [devices.loc[devices[f"SENSACT_{i}"] > 0, "Time"].min() for i in range(1, 5)]
)
for detector in np.argsort(recorded):
    print(f"Detector {detector + 1} rings after {recorded[detector]:.0f} s")

# %%
# Locate the Fire
# ---------------
# We now go the other way, from the alarms to the fire. We draw 100,000 fires at random,
# predict their alarms, and keep the ones that match what we recorded. Finding a fire
# from sensors with a model trained on CFAST has also been studied in larger buildings
# [2]_.

N_FIRES = 100_000

rng = np.random.default_rng(seed=0)
fires = rng.uniform(
    simulations[INPUTS].min(), simulations[INPUTS].max(), size=(N_FIRES, len(INPUTS))
)

start = time.perf_counter()
predicted = surrogate.predict(fires)
print(f"Surrogate model: {time.perf_counter() - start:.1f} s")
print(f"CFAST, one simulation at a time: {N_FIRES * cfast_time / 3600:.0f} hours")

# %%
# Each time a detector rings, we keep the fires that match all the alarms so far, to
# within 10 s. This margin covers the error of the surrogate, but also those of CFAST
# and of the detectors. The silent detectors also help, since they must ring later.
#
# The line at the top gives the time of each alarm. The maps below show what we know after
# each of the first three. The floor is divided into squares of 1 m², and a square is
# colored when at least one possible fire starts in it.

TOLERANCE = 10  # s

detector_positions = np.array([device.location[:2] for device in model.devices])
order = np.argsort(recorded)

fig, axes = plt.subplot_mosaic(
    [["timeline"] * 3, [1, 2, 3]],
    figsize=(9, 4.6),
    height_ratios=[1, 3],
    layout="constrained",
)
number_style = {"color": "white", "weight": "bold", "ha": "center", "va": "center"}

timeline = axes["timeline"]
timeline.plot(recorded[order], np.zeros(4), "-o", color="#0B3354", markersize=17)
for number, alarm_time in enumerate(recorded[order], start=1):
    timeline.text(alarm_time, 0, number, **number_style)
    timeline.text(alarm_time, 0.6, f"{alarm_time:.0f} s", ha="center")
timeline.set(ylim=(-0.6, 1.2), title="Time of each alarm")
timeline.axis("off")

for n_alarms in (1, 2, 3):
    ringing, silent = order[:n_alarms], order[n_alarms:]
    now = recorded[ringing[-1]]
    matches = np.abs(predicted[:, ringing] - recorded[ringing]) < TOLERANCE
    possible = matches.all(axis=1) & (predicted[:, silent] > now).all(axis=1)
    fast, slow = np.percentile(fires[possible, 2], [5, 95])
    print(
        f"After alarm {n_alarms}: {possible.sum()} possible fires,"
        f" 1 MW reached in {fast:.0f} to {slow:.0f} s"
    )

    ax = axes[n_alarms]
    squares = np.unique(np.floor(fires[possible, :2]), axis=0)
    x, y = squares.T
    ax.bar(x, 1, 1, y, align="edge", color="#D55E00", label="Where the fire can be")
    ax.plot(*detector_positions[ringing].T, "o", c="#0B3354", ms=14, label="Ringing")
    ax.plot(
        *detector_positions[silent].T, "o", c="white", mec="k", ms=8, label="Silent"
    )
    ax.plot(*model.fires[0].location, "*", c="white", mec="k", ms=14, label="Real fire")
    for number, position in enumerate(detector_positions[ringing], start=1):
        ax.text(*position, number, **number_style)
    ax.set(xlim=(0, 30), ylim=(0, 20), aspect="equal", xlabel="x (m)")
    ax.set_title(f"After alarm {n_alarms}\n{len(squares)} m² to search")

axes[1].set_ylabel("y (m)")
fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=4)

plt.show()

# %%
# The first alarm only tells which quarter of the warehouse is burning. The second one
# leaves an arc around the first detector, and the third one leaves a few square meters
# around the real fire. This takes less than a minute after the first alarm. The range of
# growth times also narrows around the true value of 150 s. The last detector rings 10 s
# later and adds almost nothing.
#
# This surrogate model is only valid for this warehouse and inside the ranges of the
# training simulations. It is worth the effort when the answer cannot wait, or when the
# same question comes back often. For a single study with a few thousand simulations,
# running CFAST directly is simpler.

# %%
# References
# ----------
# .. [1] C. E. Rasmussen, C. K. I. Williams, "Gaussian Processes for Machine Learning," The MIT
#    Press (2005), https://doi.org/10.7551/mitpress/3206.001.0001
#
# .. [2] L. Kou, X. Wang, X. Guo, J. Zhu, H. Zhang, "Deep Learning Based Inverse Model for
#    Building Fire Source Location and Intensity Estimation," Fire Safety Journal 121 (2021)
#    103310, https://doi.org/10.1016/j.firesaf.2021.103310
