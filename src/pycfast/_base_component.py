"""Base class for every CFAST components (Fire, Device, Material, ...)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, ClassVar

import numpy as np


class CFASTComponent(ABC):
    """Base class for all CFAST components."""

    _initialized: bool = False

    #: Fixed-length sequence attributes normalized to tuple on assignment.
    _TUPLE_FIELDS: ClassVar[frozenset[str]] = frozenset()

    def __setattr__(self, key: str, value: Any) -> None:
        """Set an attribute, validating the component if already initialized."""
        # Without list or tuple in its constructor type, an attribute is a single value
        hint = str(type(self).__init__.__annotations__.get(key, "list"))
        if "list" not in hint and "tuple" not in hint and np.ndim(value) > 0:
            raise TypeError(
                f"{type(self).__name__}: {key} must be a single value, "
                f"got {type(value).__name__}."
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
        object.__setattr__(self, key, value)
        if key.startswith("_") or not self._initialized:
            return
        self._validate()

    @abstractmethod
    def _validate(self) -> None:
        """
        Validate component-specific rules.

        Subclasses must implement their own validation rules.
        """
