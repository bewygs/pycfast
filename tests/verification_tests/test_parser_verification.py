from __future__ import annotations

import os

import pytest
from cfast_input_versions import INPUT_VERSIONS, input_files
from csv_comparison import compare_model_to_reference_data

from pycfast.parsers import parse_cfast_file

VERIFICATION_DIR = INPUT_VERSIONS["cfast7"]["verification"].inputs


@pytest.mark.slow
@pytest.mark.local
@pytest.mark.parametrize("input_file,reference_dir", input_files("verification"))
def test_parser_verification(input_file, reference_dir, tmp_path):
    """
    Test parser on verification input files.

    This test:
    1. Parses the input file using parse_cfast_file()
    2. Runs the parsed model
    3. Compares results to verification data

    Args:
        input_file: Path to the .in file to test
        reference_dir: Directory of the reference data generated from input_file
        tmp_path: Pytest temporary directory fixture
    """
    file_prefix = input_file.stem

    try:
        model = parse_cfast_file(input_file)
    except Exception as e:
        pytest.fail(f"Failed to parse {input_file}: {e}")

    model.file_name = str(tmp_path / f"{file_prefix}.in")
    model.extra_arguments = ["-f"]

    try:
        results = model.run()
        assert isinstance(results, dict), f"Expected dict results, got {type(results)}"
    except Exception as e:
        pytest.fail(f"Failed to run model for {input_file}: {e}")

    try:
        compare_model_to_reference_data(
            results, reference_dir, prefix=file_prefix, tmp_path=tmp_path
        )
    except Exception as e:
        pytest.fail(f"Verification comparison failed for {input_file}: {e}")


def test_parser_verification_file_discovery():
    """Test that we can discover verification input files."""
    files = list(VERIFICATION_DIR.rglob("*.in"))
    assert len(files) > 0, "No verification input files found"

    # Verify we found files from expected directories
    expected_dirs = {
        "Energy_Balance",
        "Fires",
        "Mass_Balance",
        "NRC_Users_Guide" + os.sep + "A_Cabinet_Fire_in_MCR",
        "NRC_Users_Guide" + os.sep + "B_Cabinet_Fire_in_Switchgear",
        "NRC_Users_Guide" + os.sep + "D_MCC_Fire_in_Switchgear",
        "NRC_Users_Guide" + os.sep + "E_Trash_Fire_in_Cable_Spreading_Room",
        "NRC_Users_Guide" + os.sep + "G_Transient_Fire_in_Corridor",
        "Radiation",
        "Species",
        "Sprinkler",
        "Target",
        "Thermal_Equilibrium",
        "Units",
        "Ventilation",
    }

    found_dirs = {os.path.relpath(f.parent, VERIFICATION_DIR) for f in files}

    missing_dirs = expected_dirs - found_dirs
    if missing_dirs:
        pytest.fail(f"Missing verification directories: {missing_dirs}")


def test_parser_verification_sample():
    """Test parser on a sample verification file to ensure basic functionality."""
    # Use a simple radiation test as a sample
    sample_file = VERIFICATION_DIR / "Radiation" / "radiation_1.in"

    if not sample_file.exists():
        pytest.skip("Sample verification file not found")

    # Test parsing without running the full verification
    try:
        model = parse_cfast_file(str(sample_file))
        assert model is not None, "Parser returned None"
        assert hasattr(model, "simulation_environment"), (
            "Missing simulation_environment"
        )
        assert hasattr(model, "compartments"), "Missing compartments"
    except Exception as e:
        pytest.fail(f"Failed to parse sample file {sample_file}: {e}")
