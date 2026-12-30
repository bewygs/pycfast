"""
=====================================
02 Parsing Existing CFAST Input Files
=====================================

Load an existing CFAST input file (``.in``), change it and save it under a new name. This is
the way to start from a model made with CEdit or written by hand, without writing it again in
Python.

Requires: pycfast
"""

# sphinx_gallery_thumbnail_path = '_static/images/smokeview-prisme-door.png'
import os

from pycfast import Compartment, WallVent
from pycfast.parsers import parse_cfast_file

# %%
# Parse the Input File
# --------------------
# The file we will parse is :ref:`PRS_D1.in <input-prs-d1>`, one of the CFAST validation cases
# [1]_. It reproduces a fire test in two rooms connected by a door.
# :func:`~pycfast.parsers.parse_cfast_file` reads this text file and turns it into a
# :class:`~pycfast.CFASTModel`, a Python object that you can inspect, modify and run. With
# ``output_path``, the new model has its own file name, so the original file is never
# overwritten.

model = parse_cfast_file(file_path="data/PRS_D1.in", output_path="parsed_PRS_D1.in")

model.save()

model.view_cfast_input_file()

# %%
# Inspect the Model
# -----------------
# Every component of the file is now a Python object, available in lists such as
# ``model.fires`` or ``model.compartments``. The summary shows them all.

model.summary()

# %%
# This Smokeview image shows the gas temperature about 6 minutes after ignition, when the
# smoke is the hottest. The fire is in the first room, and the smoke reaches the second one
# through the door.
#
# .. image:: /_static/images/smokeview-prisme-door.png
#    :alt: The two rooms in Smokeview, with the fire in the first one and an open door
#    :width: 800px

# %%
# Change the Model
# ----------------
# The ``update_*`` methods change a component, and :meth:`~pycfast.CFASTModel.add` adds
# a new one. Both return a new model and leave the original one unchanged. Here, we change
# the title and add a third room, with the same size and the same walls as the second one. A
# second door connects them.

second_room = model.compartments[1]

third_room = Compartment(
    id="Comp 3",
    width=second_room.width,
    depth=second_room.depth,
    height=second_room.height,
    ceiling_mat_id=second_room.ceiling_mat_id,
    ceiling_thickness=second_room.ceiling_thickness,
    wall_mat_id=second_room.wall_mat_id,
    wall_thickness=second_room.wall_thickness,
    floor_mat_id=second_room.floor_mat_id,
    floor_thickness=second_room.floor_thickness,
    origin_x=second_room.origin_x + second_room.width,
)
second_door = WallVent(
    id="Second door",
    comps_ids=("Comp 2", "Comp 3"),
    bottom=0,
    height=2.15,
    width=0.72,
    face="RIGHT",
    offset=2.64,
)

updated_model = (
    model.update_simulation_params(title="PRISME door with a third room")
    .add(third_room)
    .add(second_door)
)

print(f"Original model: {len(model.compartments)} rooms")
print(f"New model: {len(updated_model.compartments)} rooms")

# %%
# Save the New Model
# ------------------
# The new file is a regular CFAST input file. It can be opened with CEdit, or run with
# CFAST or with :meth:`~pycfast.CFASTModel.run`.

updated_model.save(file_name="modified_PRS_D1.in")

updated_model.view_cfast_input_file()

# %%
# CFAST writes a ``.smv`` file when it runs the model. By opening it with Smokeview, you can
# visualize the results. Here is the new model at the same time as before.
#
# .. image:: /_static/images/smokeview-prisme-third-room.png
#    :alt: The three rooms in Smokeview, with the fire in the first one and two open doors
#    :width: 800px

# %%
# Clean Up
# --------
# We remove the files written by this example.

files_to_remove = ["parsed_PRS_D1.in", "modified_PRS_D1.in"]

for file_path in files_to_remove:
    if os.path.exists(file_path):
        os.remove(file_path)
        print(f"Removed {file_path}")

print("\nCleanup completed!")

# %%
# References
# ----------
# .. [1] R. D. Peacock, G. P. Forney, P. A. Reneke, "CFAST - Consolidated Fire and Smoke
#    Transport (Version 7), Volume 3: Verification and Validation Guide," NIST Technical
#    Note 1889v3, https://doi.org/10.6028/NIST.TN.1889v3
