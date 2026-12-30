"""
==============
01 Basic usage
==============

Build a CFAST model from scratch, run it and plot the results. A fire starts on the ground
floor of a small two-story building. If you are familiar with CEdit, the graphical interface of
CFAST, each class below matches one of its tabs.

Requires: pycfast, matplotlib
"""

from pycfast import (
    CeilingFloorVent,
    CFASTModel,
    Compartment,
    Device,
    Fire,
    Material,
    MechanicalVent,
    SimulationEnvironment,
    WallVent,
)

# %%
# Simulation Settings
# -------------------
# :class:`~pycfast.SimulationEnvironment` holds the settings of the whole simulation.
#
# .. image:: /_static/images/cedit-simulation-tab.png
#    :alt: CEdit Simulation Tab
#    :width: 800px

simulation_env = SimulationEnvironment(
    title="Simple example",
    time_simulation=900,
    print=60,
    smokeview=10,
    spreadsheet=10,
    interior_temperature=20,
    exterior_temperature=20,
)

# %%
# Materials
# ---------
# :class:`~pycfast.Material` defines the thermal properties of a surface, here gypsum board.
#
# .. image:: /_static/images/cedit-material-properties-tab.png
#    :alt: CEdit Material Properties Tab
#    :width: 800px

gypsum_board = Material(
    id="Gypboard",
    material="Gypsum Board",
    conductivity=0.16,
    density=790,
    specific_heat=0.9,
    thickness=0.016,
    emissivity=0.9,
)

# %%
# Compartments
# ------------
# :class:`~pycfast.Compartment` defines a room. The building has one room per floor.
#
# .. image:: /_static/images/cedit-compartments-tab.png
#    :alt: CEdit Compartment Tab
#    :width: 800px

ground_floor = Compartment(
    id="Ground floor",
    width=5,
    depth=4,
    height=2.5,
    ceiling_mat_id="Gypboard",
    ceiling_thickness=0.016,
    wall_mat_id="Gypboard",
    wall_thickness=0.016,
    floor_mat_id="Gypboard",
    floor_thickness=0.016,
)

upper_floor = Compartment(
    id="Upper floor",
    width=5,
    depth=4,
    height=2.5,
    ceiling_mat_id="Gypboard",
    ceiling_thickness=0.016,
    wall_mat_id="Gypboard",
    wall_thickness=0.016,
    floor_mat_id="Gypboard",
    floor_thickness=0.016,
    origin_z=2.5,
)

# %%
# Vents
# -----
# CFAST has three types of vents. Here, the front door is open, a stairwell connects the two
# floors, and a fan extracts air from the upper floor.
#
# .. list-table::
#    :widths: 33 33 34
#    :header-rows: 1
#
#    * - :class:`~pycfast.WallVent`
#      - :class:`~pycfast.CeilingFloorVent`
#      - :class:`~pycfast.MechanicalVent`
#    * - Doors, windows and leaks
#      - Openings between two floors
#      - Fans
#    * - .. figure:: /_static/images/cedit-wall-vents-tab.png
#           :alt: CEdit Wall Vents Tab
#           :width: 200px
#      - .. figure:: /_static/images/cedit-ceiling-floor-vents-tab.png
#           :alt: CEdit Ceiling/Floor Vents Tab
#           :width: 200px
#      - .. figure:: /_static/images/cedit-mechanical-ventilation-tab.png
#           :alt: CEdit Mechanical Ventilation Tab
#           :width: 200px

front_door = WallVent(
    id="Front door",
    comps_ids=("Ground floor", "OUTSIDE"),
    bottom=0,
    height=2,
    width=0.9,
    face="FRONT",
    offset=2,
)
stairwell = CeilingFloorVent(
    id="Stairwell",
    comps_ids=("Upper floor", "Ground floor"),
    area=2,
    shape="SQUARE",
    offsets=(4, 3),
)

exhaust_fan = MechanicalVent(
    id="Exhaust fan",
    comps_ids=("Upper floor", "OUTSIDE"),
    area=(0.04, 0.04),
    heights=(2.2, 2.2),
    flow=0.05,
)

# %%
# Fire
# ----
# :class:`~pycfast.Fire` defines the fuel and the heat release rate over time. This propane
# fire grows to 500 kW in 4 minutes and stops after 11 minutes. The columns of ``data_table`` are described
# in :class:`~pycfast.FireDefinition`.
#
# .. image:: /_static/images/cedit-fires-tab.png
#    :alt: CEdit Fire Tab
#    :width: 800px

propane_fire = Fire(
    id="Propane",
    comp_id="Ground floor",
    fire_id="Propane_Fire",
    location=(1.5, 2),
    carbon=3,
    hydrogen=8,
    heat_of_combustion=46300,
    radiative_fraction=0.3,
    data_table={
        "TIME": [0, 60, 120, 180, 240, 600, 660],  # s
        "HRR": [0, 30, 125, 280, 500, 500, 0],  # kW
        "HEIGHT": 0.3,  # m
        "AREA": 0.3,  # m²
        "CO_YIELD": 0.008,
        "SOOT_YIELD": 0.02,
        "HCN_YIELD": 0,
        "HCL_YIELD": 0,
        "TRACE_YIELD": 0,
    },
)

# %%
# Target
# ------
# :class:`~pycfast.Device` measures the conditions at a point. It also has helpers for
# :meth:`heat detectors <pycfast.Device.create_heat_detector>`,
# :meth:`smoke detectors <pycfast.Device.create_smoke_detector>` and
# :meth:`sprinklers <pycfast.Device.create_sprinkler>`.
#
# .. image:: /_static/images/cedit-targets-tab.png
#    :alt: CEdit Target Tab
#    :width: 800px

target = Device.create_target(
    id="Target_1",
    comp_id="Ground floor",
    location=(3.5, 2, 2.4),
    type="PLATE",
    material_id="Gypboard",
    surface_orientation="FLOOR",
)

# %%
# Create the Model
# ----------------
# Assemble the components with :class:`~pycfast.CFASTModel`.

model = CFASTModel(
    simulation_environment=simulation_env,
    material_properties=[gypsum_board],
    compartments=[ground_floor, upper_floor],
    wall_vents=[front_door],
    ceiling_floor_vents=[stairwell],
    mechanical_vents=[exhaust_fan],
    fires=[propane_fire],
    devices=[target],
    file_name="example_simulation.in",
)

model.summary()

# %%
# :meth:`~pycfast.CFASTModel.save` writes the input file. This step is optional, since
# :meth:`~pycfast.CFASTModel.run` also does it.

model.save()

model.view_cfast_input_file()

# %%
# Run the Simulation
# ------------------
# :meth:`~pycfast.CFASTModel.run` returns a dictionary with one :class:`~pandas.DataFrame` per
# CFAST output file.

results = model.run()

# %%
# CFAST also writes a ``.smv`` file next to the input file. You can open it with Smokeview to
# see the simulation in 3D. The video shows the gas temperature over the 15 minutes.
#
# .. raw:: html
#
#    <video controls loop muted playsinline width="100%"
#     aria-label="Smokeview video of the two floors filling with hot smoke"
#     poster="../_static/images/smokeview-basic-usage.png">
#      <source src="../_static/images/smokeview-basic-usage.mp4" type="video/mp4">
#    </video>

# %%
# Plot Some Results
# -----------------
# CFAST splits each room into two layers, hot smoke above clearer air. One plot is enough to
# follow them: the white line is the bottom of the smoke, and the color is the temperature.

import matplotlib.pyplot as plt
import numpy as np

df = results["compartments"]

heights = np.linspace(0, ground_floor.height, 200)
in_smoke = heights[:, np.newaxis] > df["HGT_1"].to_numpy()
temperature = np.where(in_smoke, df["ULT_1"], df["LLT_1"])

fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
image = ax.pcolormesh(df["Time"], heights, temperature, cmap="inferno")
fig.colorbar(image, ax=ax, label="Gas temperature (°C)")
ax.plot(df["Time"], df["HGT_1"], color="white", linewidth=2)

for event_time, event in [(240, "Fire at 500 kW"), (660, "Fire out")]:
    ax.axvline(event_time, color="white", linestyle="--", linewidth=1)
    ax.text(event_time + 8, 0.1, event, color="white")
ax.text(430, 1.8, "Smoke", ha="center", fontsize=13)
ax.text(430, 0.6, "Clearer air", ha="center", fontsize=13, color="white")
ax.set(xlabel="Time (s)", ylabel="Height (m)", title="Smoke on the ground floor")

plt.show()

# %%
# The smoke goes down to about 1.2 m in two minutes, then leaves through the door and the
# stairwell. It exceeds 250 °C before the fire stops.

# %%
# Change the Model
# ----------------
# The ``update_*`` methods return a new model and leave the original one unchanged.

model.fires

# %%

new_model = model.update_fire_params(fire="Propane", radiative_fraction=0.4)
new_model.fires

# %%
# :meth:`~pycfast.CFASTModel.add` adds a component in the same way.

for device in model.devices:
    print(device)

# %%

new_device = Device.create_target(
    id="Target_2",
    comp_id="Upper floor",
    location=(2.5, 2, 2.4),
    type="PLATE",
    material_id="Gypboard",
    surface_orientation="FLOOR",
)

updated_model = model.add(new_device)

for device in updated_model.devices:
    print(device)

# %%
# Clean Up
# --------

import glob
import os

files_to_remove = glob.glob("example_simulation*")

for file in files_to_remove:
    if os.path.exists(file):
        os.remove(file)
        print(f"Removed {file}")

if files_to_remove:
    print("Cleanup completed!")
else:
    print("No files to clean up.")
