"""CFAST input files used by the verification and validation tests."""

from __future__ import annotations

import os
from pathlib import Path
from typing import NamedTuple

import pytest

TESTS_DIR = Path(__file__).parent
_VERIFICATION_TESTS = TESTS_DIR / "verification_tests"
_VALIDATION_TESTS = TESTS_DIR / "validation_tests"


class SuiteDirs(NamedTuple):
    """Directories of one suite in one input version."""

    inputs: Path
    references: Path


INPUT_VERSIONS: dict[str, dict[str, SuiteDirs]] = {
    "cfast7": {
        "verification": SuiteDirs(
            inputs=_VERIFICATION_TESTS / "Verification",
            references=_VERIFICATION_TESTS / "verification_data_local",
        ),
        "validation": SuiteDirs(
            inputs=_VALIDATION_TESTS / "Validation",
            references=_VALIDATION_TESTS / "validation_data_local",
        ),
    },
    "cfast8": {
        "verification": SuiteDirs(
            inputs=_VERIFICATION_TESTS / "Verification_cfast8",
            references=_VERIFICATION_TESTS / "verification_data_cfast8_local",
        ),
    },
}


def active_input_versions() -> list[str]:
    """Return the input versions that the CFAST version under test can run."""
    if os.environ.get("TEST_CFAST_VERSION", "").startswith(("latest", "8")):
        return ["cfast7", "cfast8"]
    return ["cfast7"]


def input_files(suite: str) -> list:
    """List the input files of a suite as ``(input_file, reference_dir)`` parameters."""
    params = []
    for input_version in active_input_versions():
        if suite not in INPUT_VERSIONS[input_version]:
            continue
        input_dir, reference_dir = INPUT_VERSIONS[input_version][suite]
        if not input_dir.exists():
            raise FileNotFoundError(f"{input_dir}: run tests/sync_cfast_inputs.sh")
        for input_file in sorted(input_dir.rglob("*.in")):
            rel_dir = input_file.parent.relative_to(input_dir)
            params.append(
                pytest.param(
                    input_file,
                    reference_dir / rel_dir,
                    id=f"{input_version}/{input_file.parent.name}/{input_file.stem}",
                )
            )
    return params
