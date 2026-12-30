"""Base class for every CFAST components (Fire, Device, Material, ...)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, ClassVar

import numpy as np
import pandas as pd


class CFASTComponent(ABC):
    """Base class for all CFAST components."""

    _initialized: bool = False

    #: Fixed-length sequence attributes normalized to tuple on assignment.
    _TUPLE_FIELDS: ClassVar[frozenset[str]] = frozenset()

    def __setattr__(self, key: str, value: Any) -> None:
        """Set an attribute, validating the component if already initialized.

        A refused value raises an error and the attribute keeps its previous value.
        """
        # Without list or tuple in its constructor type, an attribute is a single value
        hint = str(type(self).__init__.__annotations__.get(key, "list"))
        if "list" not in hint and "tuple" not in hint and np.ndim(value) > 0:
            raise TypeError(
                f"{type(self).__name__}: {key} must be a single value, "
                f"got {type(value).__name__}."
            )
        # E.g. an empty cell in a CSV file read with pandas
        if value is not None and pd.isna(np.asarray(value, dtype=object)).any():
            # The data_table of a fire is stored as _data_table
            raise ValueError(
                f"{type(self).__name__}: {key.lstrip('_')} can't contain "
                "missing values (NaN or None)."
            )
        # NumPy booleans fail the bool checks, and unsigned integers cannot be negative
        if isinstance(value, np.bool_ | np.integer):
            value = value.item()
        # data_table checks its own arrays
        if (
            isinstance(value, np.ndarray)
            and value.ndim == 1
            and value.dtype.kind in "iuf"
            and key != "data_table"
        ):
            value = list(value)
        if isinstance(value, list) and key in self._TUPLE_FIELDS:
            value = tuple(value)
        if key.startswith("_") or not self._initialized:
            object.__setattr__(self, key, value)
            return
        previous = vars(self).copy()
        try:
            object.__setattr__(self, key, value)
            self._validate()
        except Exception:
            # Restores data_table too, which is stored as _data_table
            object.__setattr__(self, "__dict__", previous)
            raise

    @abstractmethod
    def _validate(self) -> None:
        """
        Validate component-specific rules.

        Subclasses must implement their own validation rules.
        """
