"""
Datasets module for PyCFAST.

This module provides pre-computed datasets for examples. The datasets are bundled with
the package to avoid re-running many CFAST simulations.

"""

from ._warehouse_alarms import load_warehouse_alarms

__all__ = [
    "load_warehouse_alarms",
]
