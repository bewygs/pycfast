"""Find the line of user code that a warning must point at."""

from __future__ import annotations

import os
import sys

# The pycfast directory, one level above utils
_PACKAGE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + os.sep


def user_stacklevel() -> int:
    """Return the ``stacklevel`` that points at the first caller outside PyCFAST."""
    # Start at the function that calls warnings.warn (the caller of this helper)
    frame = sys._getframe(1)
    level = 1
    while frame.f_back is not None and frame.f_code.co_filename.startswith(
        _PACKAGE_DIR
    ):
        frame = frame.f_back
        level += 1
    return level
