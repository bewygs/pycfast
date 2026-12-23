"""Pytest header showing the CFAST version under test."""

import re
import shutil
import subprocess

import pytest
from cfast_input_versions import active_input_versions

from pycfast.model import _resolve_cfast_exe


def pytest_report_header(config: pytest.Config) -> list[str]:
    """Show the CFAST executable and the versions of the input files under test."""
    try:
        exe = shutil.which(_resolve_cfast_exe())
        banner = subprocess.run(
            [exe], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10
        )
        revision = re.search(r"Revision\s*:\s*(\S+)", banner.stdout + banner.stderr)
        cfast = f"{exe} ({revision[1] if revision else 'unknown revision'})"
    except (OSError, subprocess.TimeoutExpired) as e:
        cfast = f"not available ({e})"
    return [
        f"CFAST executable: {cfast}",
        f"CFAST input versions: {', '.join(active_input_versions())}",
    ]
