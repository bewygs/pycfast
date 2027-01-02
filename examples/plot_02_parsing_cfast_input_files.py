"""
=====================================
02 Parsing Existing CFAST Input Files
=====================================

Load an existing CFAST input file (``.in``), change it and run it again. This is the way to
start from a model made with CEdit or written by hand, without writing it again in Python.
Here, a fire starts in the kitchen of an apartment, and we add a sprinkler.

Requires: pycfast, matplotlib
"""

# sphinx_gallery_thumbnail_path = '_static/images/smokeview-apartment.png'
import glob
import os

import matplotlib.pyplot as plt

from pycfast import Device
from pycfast.parsers import parse_cfast_file

# %%
# Parse the Input File
# --------------------
# The file we will parse is :ref:`apartment.in <input-apartment>`. It describes a kitchen, a
# hallway and a bedroom, with a fire that reaches 250 kW in the kitchen.
#
# :func:`~pycfast.parsers.parse_cfast_file` reads this text file and turns it into a
# :class:`~pycfast.CFASTModel`, a Python object that you can inspect, modify and run. The new
# model has its own file name, ``apartment_parsed.in``, so the original file is never
# overwritten.

model = parse_cfast_file("data/apartment.in")

# %%
# Inspect the Model
# -----------------
# Every component of the file is now a Python object, available in lists such as
# ``model.fires`` or ``model.compartments``. The summary shows them all.

model.summary()

# %%
# Run the Model
# -------------
# :meth:`~pycfast.CFASTModel.run` starts CFAST and returns the results as pandas DataFrames.

results = model.run()

# %%
# CFAST also writes a ``.smv`` file, which you can open with Smokeview to see the results. This
# image shows the gas temperature after 7 minutes. The hot smoke goes through the hallway and
# fills the bedroom.
#
# .. image:: /_static/images/smokeview-apartment.png
#    :alt: Three rooms in a row in Smokeview, with the fire in the kitchen and hot smoke in the
#       hallway and in the bedroom
#    :width: 800px

# %%
# Add a Sprinkler
# ---------------
# :meth:`~pycfast.CFASTModel.add` adds a component. The ``update_*`` methods change an existing
# one. They all return a new model and leave the original one unchanged.
#
# The sprinkler is below the ceiling of the kitchen and opens when it heats up to 68 °C. The
# response time index (RTI) sets how fast it heats up. The spray density is the flow of water per
# unit of floor area.

sprinkler = Device.create_sprinkler(
    id="Sprinkler",
    comp_id="Kitchen",
    location=(2.7, 1.2, 2.375),  # m
    setpoint=68,  # °C
    rti=55,  # (m·s)^0.5
    spray_density=7e-5,  # m/s (4.2 mm/min)
)

sprinkler_model = model.add(sprinkler)

sprinkler_results = sprinkler_model.run(file_name="apartment_sprinkler.in")

# %%
# Now the model with the sprinkler. The fire is smaller and the whole apartment is cooler.
#
# .. image:: /_static/images/smokeview-apartment-sprinkler.png
#    :alt: The same three rooms with a sprinkler in the kitchen, a smaller fire and cooler smoke
#    :width: 800px

# %%
# Compare the Results
# -------------------
# CFAST splits each room into two layers, hot smoke above clearer air. ``ULT_1`` is the
# temperature of the upper layer in the first room, the kitchen. ``SENSACT_1`` becomes 1 when the
# sprinkler opens.

devices = sprinkler_results["devices"]
opening_time = devices["Time"][devices["SENSACT_1"] == 1].iloc[0] / 60

fig, ax = plt.subplots(figsize=(9, 4), layout="constrained")

for run, label, color in [
    (results, "Without sprinkler", "#C2410C"),
    (sprinkler_results, "With a sprinkler", "#0B3354"),
]:
    time = run["compartments"]["Time"] / 60
    temperature = run["compartments"]["ULT_1"]
    ax.plot(time, temperature, color=color, linewidth=2.5)
    ax.annotate(
        label,
        (time.iloc[-1], temperature.iloc[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        color=color,
        fontsize=12,
        annotation_clip=False,
    )

ax.axvline(opening_time, color="black", linewidth=1, linestyle="--")
ax.text(opening_time + 0.1, 275, "Sprinkler opens")
ax.set(
    xlabel="Time (min)",
    ylabel="Upper layer temperature (°C)",
    title="Smoke temperature in the kitchen",
    xlim=(0, time.iloc[-1]),
    ylim=(0, 300),
)
ax.grid(alpha=0.3)

plt.show()

# %%
# The sprinkler opens after 80 s, when the fire is still small. After 7 minutes, the upper layer
# is at 68 °C instead of 248 °C.

# %%
# View the New Input File
# -----------------------
# :meth:`~pycfast.CFASTModel.view_cfast_input_file` shows the input file of the new model. The
# sprinkler is the ``&DEVC`` line near the end.

sprinkler_model.view_cfast_input_file()

# %%
# Clean Up
# --------
# We remove the files written by this example.

for file_path in glob.glob("apartment_*"):
    os.remove(file_path)
