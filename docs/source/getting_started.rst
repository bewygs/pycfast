Getting Started
===============

With PyCFAST, you can build CFAST models from scratch in Python or import existing CFAST input files.

Creating a New Model
~~~~~~~~~~~~~~~~~~~~

This example uses two :class:`~pycfast.Compartment` connected by a :class:`~pycfast.WallVent` and a :class:`~pycfast.Fire` in the first room. A second :class:`~pycfast.WallVent` opens to the outside, and a :class:`~pycfast.Material` defines the room surfaces. Components reference each other by ID.

First, import the classes:

.. code-block:: python

    from pycfast import CFASTModel, Compartment, Fire, Material, SimulationEnvironment, WallVent


Define a concrete :class:`~pycfast.Material` for the ceilings, walls and floors:

.. code-block:: python

    concrete = Material(
        id="CONCRETE",
        material="Concrete",
        conductivity=1.75,  # W/(m·K)
        density=2200,       # kg/m³
        specific_heat=1.0,  # kJ/(kg·K)
        thickness=0.15,     # m
    )

Create two :class:`~pycfast.Compartment`, side by side:

.. code-block:: python

    room1 = Compartment(
        id="ROOM1",
        width=5.0,
        depth=4.0,
        height=2.7,
        ceiling_mat_id="CONCRETE",
        wall_mat_id="CONCRETE",
        floor_mat_id="CONCRETE",
    )
    room2 = Compartment(
        id="ROOM2",
        width=4.0,
        depth=4.0,
        height=2.7,
        origin_x=5.0,  # next to ROOM1
        ceiling_mat_id="CONCRETE",
        wall_mat_id="CONCRETE",
        floor_mat_id="CONCRETE",
    )


Door between the two rooms with a :class:`~pycfast.WallVent`:

.. code-block:: python

    wall_vent = WallVent(
        id="wallvent",
        comps_ids=("ROOM1", "ROOM2"),
        bottom=0.0,
        height=2.0,
        width=0.9,
        face="RIGHT",
    )

Door from the second room to the outside, which has the ID ``OUTSIDE``:

.. code-block:: python

    outside_vent = WallVent(
        id="outsidevent",
        comps_ids=("ROOM2", "OUTSIDE"),
        bottom=0.0,
        height=2.0,
        width=0.9,
        face="RIGHT",
    )

A :class:`~pycfast.Fire` requires a data table with shape ``(n, 9)`` where ``n`` is the number
of time steps and the 9 columns are:

.. list-table::
   :header-rows: 1
   :widths: 10 25 15 50

   * - Index
     - Name
     - Unit
     - Description
   * - 0
     - ``TIME``
     - s
     - Time from ignition
   * - 1
     - ``HRR``
     - kW
     - Heat release rate
   * - 2
     - ``HEIGHT``
     - m
     - Height of the base of the fire
   * - 3
     - ``AREA``
     - m²
     - Fire base area
   * - 4
     - ``CO_YIELD``
     - kg/kg
     - Carbon monoxide yield
   * - 5
     - ``SOOT_YIELD``
     - kg/kg
     - Soot yield
   * - 6
     - ``HCN_YIELD``
     - kg/kg
     - Hydrogen cyanide yield
   * - 7
     - ``HCL_YIELD``
     - kg/kg
     - Hydrogen chloride yield
   * - 8
     - ``TRACE_YIELD``
     - kg/kg
     - Trace species yield

The data table can be a dictionary or a :class:`~pandas.DataFrame` with the column names above, or a list of lists or a :class:`~numpy.ndarray` with the columns in the order above. In a dictionary, a single number is used for all times:

.. code-block:: python

    fire_data = {
        "TIME": [0, 60, 300, 600, 1000],  # s
        "HRR": [0, 100, 500, 500, 0],  # kW
        "HEIGHT": 0.5,  # m
        "AREA": [0.1, 0.5, 1.0, 1.0, 1.0],  # m²
        "CO_YIELD": 0.01,
        "SOOT_YIELD": 0.131,
        "HCN_YIELD": 0,
        "HCL_YIELD": 0,
        "TRACE_YIELD": 0,
    }

Fire in the first room (references compartment ID and fire data table):

.. code-block:: python

    fire = Fire(
        id="FIRE1",
        comp_id="ROOM1",
        fire_id="POLYURETHANE",
        location=(2.0, 2.0),
        carbon=25,
        hydrogen=42,
        oxygen=6,
        nitrogen=2,
        heat_of_combustion=26200,  # kJ/kg
        data_table=fire_data
    )

Then create the model with all the components and save it to a file:

.. code-block:: python

    model = CFASTModel(
        simulation_environment=SimulationEnvironment(
            title="My Simulation", time_simulation=1200
        ),
        material_properties=[concrete],
        compartments=[room1, room2],
        wall_vents=[wall_vent, outside_vent],
        fires=[fire],
        file_name="my_simulation.in",
    )
    model.save()

This writes ``my_simulation.in`` in your working directory. You can open it with CEdit, or run it from Python as shown in `Running Simulations`_.

Other components (:class:`~pycfast.CeilingFloorVent`, :class:`~pycfast.Device`, :class:`~pycfast.MechanicalVent`) follow the same pattern and are documented in the :doc:`API reference <api/index>`.

Importing Existing Models
~~~~~~~~~~~~~~~~~~~~~~~~~

Use :func:`~pycfast.parsers.parse_cfast_file` to read an existing CFAST input file. It returns a
:class:`~pycfast.CFASTModel` that you can modify and run from Python:

.. code-block:: python

    from pycfast.parsers import parse_cfast_file

    model = parse_cfast_file("existing_model.in")

Running Simulations
~~~~~~~~~~~~~~~~~~~

Once your model is ready, print an overview of its components and their parameters with :meth:`~pycfast.CFASTModel.summary`:

.. code-block:: python

    model.summary()


Then run the simulation with :meth:`~pycfast.CFASTModel.run`. It writes the input file,
runs CFAST and returns a dictionary with one :class:`~pandas.DataFrame` per output CSV
file:

.. code-block:: python

    results = model.run()

The keys are:

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Key
     - Description
   * - ``'compartments'``
     - Conditions in each compartment over time.
   * - ``'devices'``
     - Measurements from devices/targets over time.
   * - ``'masses'``
     - Mass of each species in the layers of each compartment.
   * - ``'vents'``
     - Flow data for each vent over time.
   * - ``'walls'``
     - Surface temperatures of the ceiling, walls and floor over time.
   * - ``'zone'``
     - Zone-specific data.
   * - ``'diagnostics'``
     - Diagnostic information (``None`` unless the input file contains ``&DIAG``).

The DataFrames do not include units. The table below gives them for the most common columns. The numbers at the end of a column name identify the compartment, fire, target or vent. For example, ``ULT_1`` is the upper layer temperature of the first compartment.

.. list-table::
   :header-rows: 1
   :widths: 30 50 20

   * - Column
     - Description
     - Unit
   * - ``ULT_``, ``LLT_``
     - Upper and lower layer temperature
     - °C
   * - ``HGT_``
     - Height of the layer interface
     - m
   * - ``PRS_``
     - Pressure
     - Pa
   * - ``ULO2_``, ``ULCO_``, etc.
     - Species concentration in the upper layer
     - mol %
   * - ``HRR_``
     - Heat release rate of a fire
     - W (kW in ``'zone'``)
   * - ``TRGSURT_``
     - Target surface temperature
     - °C
   * - ``TRGFLXI_``
     - Incident heat flux on a target
     - kW/m²
   * - ``W_``
     - Mass flow through a wall vent
     - kg/s

The other outputs are described in the "Spreadsheet Output" section of the `CFAST User's Guide <https://github.com/firemodels/cfast/releases/download/CFAST-7.7.7/CFAST_Users_Guide.pdf>`_.

You can then analyze the results as :class:`~pandas.DataFrame` objects:

.. code-block:: python

    df_compartments = results['compartments']
    df_devices = results['devices']

Modifying Models
~~~~~~~~~~~~~~~~

The methods below return a new model and leave the original unchanged.

You can add new components with the :meth:`~pycfast.CFASTModel.add` method:

.. code-block:: python

    new_compartment = Compartment(...)
    model = model.add(new_compartment)

Or you can update existing components (by index or ID) with the
``update_*_params`` methods:

.. code-block:: python

    model = model.update_fire_params(fire="FIRE1", heat_of_combustion=20000)

Call these methods and :meth:`~pycfast.CFASTModel.run` in a loop to run a parametric study.

Next Steps
~~~~~~~~~~

The :doc:`API reference <api/index>` documents all the classes, methods and parameters.

The :doc:`examples` show PyCFAST in different contexts, and you can adapt them to your needs.
