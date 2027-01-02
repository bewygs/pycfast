.. PyCFAST documentation master file, created by
   sphinx-quickstart on Sat Aug  2 15:23:05 2025.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

.. meta::
   :description: PyCFAST is a Python interface for building, running, and analyzing fire simulations with CFAST, the NIST fire model.


Welcome to the PyCFAST documentation
====================================

PyCFAST is a Python interface for |CFAST Page|_, the fire model developed by
`NIST <https://www.nist.gov/>`_. It builds, edits and runs CFAST models from Python, and
reads the results as pandas DataFrames.

.. |CFAST Page| replace:: **Consolidated Fire and Smoke Transport (CFAST)**
.. _CFAST Page: https://pages.nist.gov/cfast/


Motivation
----------

CFAST is a long-established fire model written in Fortran and traditionally run through
its graphical interface, CEdit. This can make large parametric studies, automation and
reproducibility difficult.

PyCFAST was originally developed at `Orano <https://www.orano.group/>`_ to use CFAST
with Python scientific libraries, notably |scipy.optimize|_. It complements existing tools
like |CData|_, or |RAVEN|_ coupled with CFAST, by making every CFAST component available
in Python. This diagram shows how the components of PyCFAST interact with CFAST:

.. figure:: _static/images/pycfast-workflow.svg
   :align: center
   :width: 100%
   :alt: PyCFAST workflow

You describe a fire scenario with Python objects (:class:`~pycfast.Compartment`,
:class:`~pycfast.Fire`, :class:`~pycfast.WallVent`, :class:`~pycfast.Device`…),
assemble them into a :class:`~pycfast.CFASTModel`, and launch the simulation with
:meth:`~pycfast.CFASTModel.run`. You can also start from an existing ``.in`` file with
:func:`~pycfast.parsers.parse_cfast_file`.

Quickstart
----------

Install PyCFAST together with CFAST (see :doc:`Installation <installation>` for other options):

.. code-block:: bash

    pip install "pycfast[cfast]"

Here is a small example of a 100 kW methane fire in a concrete room with an open door:

.. code-block:: python

    from pycfast import (
        CFASTModel,
        Compartment,
        Fire,
        Material,
        SimulationEnvironment,
        WallVent,
    )

    concrete = Material(
        id="CONCRETE",
        material="Concrete",
        conductivity=1.75,  # W/(m·K)
        density=2200,  # kg/m³
        specific_heat=1.0,  # kJ/(kg·K)
        thickness=0.15,  # m
    )
    room = Compartment(
        id="ROOM1",
        width=5.0,
        depth=4.0,
        height=2.7,
        ceiling_mat_id="CONCRETE",
        wall_mat_id="CONCRETE",
        floor_mat_id="CONCRETE",
    )
    door = WallVent(
        id="DOOR", comps_ids=("ROOM1", "OUTSIDE"), width=0.9, height=2.0, face="FRONT"
    )
    fire = Fire(
        id="FIRE1",
        comp_id="ROOM1",
        fire_id="METHANE",
        location=(2.5, 2.0),
        data_table={
            "TIME": [0, 60],  # s
            "HRR": [0, 100],  # kW
            "HEIGHT": 0.3,  # m
            "AREA": 0.1,  # m²
            "CO_YIELD": 0,
            "SOOT_YIELD": 0,
            "HCN_YIELD": 0,
            "HCL_YIELD": 0,
            "TRACE_YIELD": 0,
        },
    )

    model = CFASTModel(
        simulation_environment=SimulationEnvironment(title="My Simulation"),
        material_properties=[concrete],
        compartments=[room],
        wall_vents=[door],
        fires=[fire],
        file_name="my_simulation.in",
    )
    results = model.run()

:meth:`~pycfast.CFASTModel.run` returns a dictionary of pandas
:class:`~pandas.DataFrame`, one per output CSV file:

.. code-block:: pycon

    >>> list(results)
    ['compartments', 'devices', 'masses', 'vents', 'walls', 'zone', 'diagnostics']

    >>> results["compartments"][["Time", "ULT_1", "LLT_1", "HGT_1"]].head()
       Time    ULT_1    LLT_1    HGT_1
    0   0.0  20.0000  20.0000  2.69973
    1  15.0  28.4985  20.0947  2.33038
    2  30.0  36.3112  20.4054  1.92045
    3  45.0  45.5748  20.9551  1.61439
    4  60.0  56.5236  21.6960  1.44293

``ULT_1`` and ``LLT_1`` are the upper and lower layer temperatures (°C), and ``HGT_1``
is the height of the layer interface (m).

See the :doc:`Getting Started <getting_started>` guide for more details, or the
:doc:`Examples <examples>` for more complex use cases.

.. |scipy.optimize| replace:: ``scipy.optimize``
.. _scipy.optimize: https://docs.scipy.org/doc/scipy/reference/optimize.html


.. |CData| replace:: **CData**
.. _CData: https://www.nist.gov/publications/cfast-consolidated-fire-and-smoke-transport-version-7-volume-5-cfast-fire-data

.. |RAVEN| replace:: **RAVEN**
.. _RAVEN: https://github.com/idaholab/raven

.. toctree::
   :maxdepth: 1
   :caption: User Guide

   Installation <installation>
   Getting Started <getting_started>
   Examples <examples>

.. toctree::
   :maxdepth: 2
   :caption: Reference

   API <api/index>

.. toctree::
   :maxdepth: 1
   :caption: Development

   Contributing Guide <contributing>
   Changelog <changelog>

.. toctree::
   :maxdepth: 1
   :caption: Other

   Acknowledgments <acknowledgments>
   License <license>
   Citation <citation>