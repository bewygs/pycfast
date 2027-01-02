Example Input Files
===================

The examples start from these CFAST input files. Put the file in a folder named ``data``, next to the script.

.. admonition:: Disclaimer

   These files are simple cases that show how to use PyCFAST. Do not use them as they are for a real study.

.. _input-apartment:

:download:`apartment.in <../../examples/data/apartment.in>`
    A fire of 250 kW starts in the kitchen of an apartment, connected to the bedroom by a hallway. The rooms and
    materials come from a `typical apartment <https://doi.org/10.1016/j.engappai.2022.105258>`__, without its living
    room and bathroom. The gas burner comes from a
    `CFAST validation case <https://github.com/firemodels/cfast/blob/master/Validation/UL_NIJ_Houses/Single_Story_Gas_1.in>`__.

    .. dropdown:: Show the file

       .. literalinclude:: ../../examples/data/apartment.in
          :language: text

.. _input-prs-d1:

:download:`PRS_D1.in <../../examples/data/PRS_D1.in>`
    PRISME Door 1 is a fire test in two rooms connected by an open door. A pool of tetrapropylene burns in the
    first room and reaches about 500 kW. This file is one of the
    `CFAST validation cases <https://github.com/firemodels/cfast/blob/master/Validation/PRISME/PRS_D1.in>`__.

    .. dropdown:: Show the file

       .. literalinclude:: ../../examples/data/PRS_D1.in
          :language: text

.. _input-cabinet-room:

:download:`cabinet_room.in <../../examples/data/cabinet_room.in>`
    An electrical cabinet burns in a small closed room, with one fan for the supply and one for the exhaust. A
    cable below the ceiling is heated by the smoke.

    .. dropdown:: Show the file

       .. literalinclude:: ../../examples/data/cabinet_room.in
          :language: text

.. _input-window-room:

:download:`window_room.in <../../examples/data/window_room.in>`
    A wood fire of 3 MW burns in a room with a single window. An unprotected steel plate below the ceiling stands
    for a beam.

    .. dropdown:: Show the file

       .. literalinclude:: ../../examples/data/window_room.in
          :language: text

.. _input-warehouse:

:download:`warehouse.in <../../examples/data/warehouse.in>`
    A storage fire grows in a warehouse of 30 m x 20 m, with four heat detectors below the roof. The script
    :download:`generate_warehouse_alarms.py <../../examples/data/generate_warehouse_alarms.py>` runs this file 1024
    times to create the dataset of :func:`~pycfast.datasets.load_warehouse_alarms`.

    .. dropdown:: Show the file

       .. literalinclude:: ../../examples/data/warehouse.in
          :language: text

.. _input-hawaii-test-03:

:download:`USN_Hawaii_Test_03.in <../../examples/data/USN_Hawaii_Test_03.in>`
    Hawaii Test 3 is a jet fuel fire in a U.S. Navy aircraft hangar nearly 15 m high. The fire reaches about 1 MW
    in the model. This file is one of the
    `CFAST validation cases <https://github.com/firemodels/cfast/blob/master/Validation/High_Bay/USN_Hawaii_Test_03.in>`__.

    .. dropdown:: Show the file

       .. literalinclude:: ../../examples/data/USN_Hawaii_Test_03.in
          :language: text
