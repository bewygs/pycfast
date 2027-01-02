"""Warehouse alarms dataset loader."""

from __future__ import annotations

from importlib import resources

import pandas as pd

_DATA_FILE = "warehouse_alarms.csv.gz"


def load_warehouse_alarms() -> pd.DataFrame:
    """Load the activation times of four heat detectors in a warehouse on fire.

    Each row is one of 1024 CFAST 7.7.7 simulations of the same 30 m x 20 m x 6 m
    warehouse. The inputs follow a Sobol sequence over the ranges below. The input file
    and the script used to run the simulations are in the `examples/data
    <https://github.com/bewygs/pycfast/tree/main/examples/data>`_ folder.

    .. list-table::
       :header-rows: 1
       :widths: 25 10 20 45

       * - Column
         - Unit
         - Range
         - Description
       * - ``fire_x``
         - m
         - 1 to 29
         - Position of the fire along the width of the warehouse
       * - ``fire_y``
         - m
         - 1 to 19
         - Position of the fire along the depth of the warehouse
       * - ``growth_time``
         - s
         - 100 to 400
         - Time for the t² fire to reach 1 MW. The fire is limited to 5 MW
       * - ``radiative_fraction``
         -
         - 0.2 to 0.5
         - Radiative fraction of the fire
       * - ``alarm_1`` to ``alarm_4``
         - s
         -
         - Activation time of each detector, to the nearest second

    Returns
    -------
    :class:`pandas.DataFrame`
        One row per simulation, with the four inputs then the four activation times.

    Examples
    --------
    >>> from pycfast.datasets import load_warehouse_alarms
    >>> alarms = load_warehouse_alarms()
    >>> alarms.shape
    (1024, 8)
    """
    data_file = resources.files("pycfast.datasets") / "data" / _DATA_FILE
    with resources.as_file(data_file) as path:
        return pd.read_csv(path)
