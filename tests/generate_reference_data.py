"""Generate the reference data of the verification and validation tests with CFAST."""

import argparse
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cfast_input_versions import INPUT_VERSIONS, active_input_versions

from pycfast.model import _resolve_cfast_exe

SUITES = ["verification", "validation"]


def run_case(in_file: Path, input_dir: Path, output_dir: Path) -> bool:
    """Copy an input file to ``output_dir`` and run CFAST on it, return False if it fails."""
    rel_path = in_file.relative_to(input_dir)
    print(f"  Processing {rel_path}")
    ref_subdir = output_dir / rel_path.parent
    ref_subdir.mkdir(parents=True, exist_ok=True)

    ref_in_file = ref_subdir / in_file.name
    shutil.copy(in_file, ref_in_file)

    # the output is captured so that parallel runs do not mix their logs
    try:
        subprocess.run(
            # same executable as the tests: $CFAST, then cfast on the PATH
            [_resolve_cfast_exe(), f"{ref_in_file.stem}.in", "-f"],
            cwd=ref_subdir,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        print(
            f"  Warning: CFAST failed for {rel_path} with exit code {e.returncode}\n"
            f"{e.output}"
        )
        return False
    return True


def generate_outputs(input_version: str, suite_name: str, jobs: int) -> None:
    """Generate the reference data of a suite by running CFAST on all its .in files."""
    input_dir, output_dir = INPUT_VERSIONS[input_version][suite_name]

    print(f"Generating {input_version} {suite_name} data: {input_dir} -> {output_dir}")

    in_files = sorted(input_dir.rglob("*.in"))
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        ran = list(executor.map(lambda f: run_case(f, input_dir, output_dir), in_files))
    failed = [
        str(f.relative_to(input_dir))
        for f, ok in zip(in_files, ran, strict=True)
        if not ok
    ]

    # cleaned once all runs are done: several cases share a folder and a
    # running case still needs its own .out, .smv, .status... files
    allowed_extensions = {".csv", ".log", ".in"}
    for file_path in output_dir.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() not in allowed_extensions:
            file_path.unlink()

    if failed:
        print(f"CFAST failed on {len(failed)} case(s): {', '.join(failed)}")
    print(f"Done ({input_version} {suite_name}).")


def parse_jobs(value: str) -> int:
    """Read the --jobs argument: a positive number, or 'auto' for one per CPU."""
    if value == "auto":
        return os.cpu_count() or 1
    if not value.isdigit() or int(value) < 1:
        raise argparse.ArgumentTypeError(
            f"must be 'auto' or a positive number, got {value}"
        )
    return int(value)


def main():
    """Run the data generation script with command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate reference CSV data for CFAST tests"
    )
    parser.add_argument(
        "--suite",
        choices=[*SUITES, "all"],
        default="all",
        help="Which suite to generate data for (default: all)",
    )
    parser.add_argument(
        "--jobs",
        type=parse_jobs,
        default=1,
        help="Number of CFAST runs in parallel, or 'auto' for one per CPU (default: 1)",
    )

    args = parser.parse_args()

    suites = SUITES if args.suite == "all" else [args.suite]
    for input_version in active_input_versions():
        for suite_name in suites:
            if suite_name in INPUT_VERSIONS[input_version]:
                generate_outputs(input_version, suite_name, args.jobs)


if __name__ == "__main__":
    main()
