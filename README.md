# PyCFAST

[![CI Status](https://github.com/bewygs/pycfast/actions/workflows/test.yml/badge.svg)](https://github.com/bewygs/pycfast/actions/workflows/test.yml)
[![Docs](https://github.com/bewygs/pycfast/actions/workflows/docs.yml/badge.svg)](https://pycfast.org/index.html)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/bewygs/pycfast/main.svg)](https://results.pre-commit.ci/latest/github/bewygs/pycfast/main)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![MyPy Checked](https://img.shields.io/badge/mypy-checked-blue)](https://github.com/python/mypy)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/pycfast)](https://pypi.org/project/pycfast/)
[![Conda Version](https://img.shields.io/conda/vn/conda-forge/pycfast.svg)](https://anaconda.org/conda-forge/pycfast)
[![codecov](https://codecov.io/gh/bewygs/pycfast/graph/badge.svg?token=B39Q5PHMU3)](https://codecov.io/gh/bewygs/pycfast)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](https://github.com/bewygs/pycfast/blob/main/LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.18703351.svg)](https://doi.org/10.5281/zenodo.18703351)


**PyCFAST** is a Python interface for the [**Consolidated Fire and Smoke Transport (CFAST)**](https://pages.nist.gov/cfast/) fire simulation software. Its primary goal is to **automate CFAST calculations**, run parametric studies, sensitivity analyses, data generation, or optimization loops that would be impractical through the graphical interface (CEdit). It also provides a convenient way to create CFAST input files, execute simulations, and analyze results using the versatility and extensive ecosystem of Python.

## From CEdit GUI to Python

PyCFAST can be seen as an alternative to the CFAST graphical interface, CEdit. It exposes Python objects that integrate naturally into your Python workflow. Instead of relying on modifying input files through the GUI, you define and manipulate CFAST models programmatically.

<table>
<tr>
<td align="center"><strong>CEdit (GUI)</strong></td>
<td align="center"><strong>PyCFAST (Python)</strong></td>
</tr>
<tr>
<td><img src="docs/source/_static/images/cedit-compartments-tab.png" alt="CEdit Compartment Tab" width="400"></td>
<td>

```python
from pycfast import Compartment

room = Compartment(
    id="Comp 1",
    width=3.6,
    depth=2.4,
    height=2.4,
)
```

</td>
</tr>
</table>


## Example Usage

This minimal model runs with just a title and one compartment with default values:

```python
from pycfast import CFASTModel, Compartment, SimulationEnvironment

model = CFASTModel(
    simulation_environment=SimulationEnvironment(title="My Simulation"),
    compartments=[Compartment()],
    # you can also add: fires, wall_vents, ceiling_floor_vents, mechanical_vents, ...
    file_name="my_simulation.in",
)
model.summary()
model.save()
```

For a full model with all components:

```python
from pycfast import (
    CeilingFloorVent,
    CFASTModel,
    Compartment,
    Fire,
    Material,
    MechanicalVent,
    SimulationEnvironment,
    WallVent,
)

model = CFASTModel(
    simulation_environment=SimulationEnvironment(...),
    material_properties=[Material(...)],
    compartments=[Compartment(...)],
    wall_vents=[WallVent(...)],
    ceiling_floor_vents=[CeilingFloorVent(...)],
    mechanical_vents=[MechanicalVent(...)],
    fires=[Fire(...)],
    file_name="test_simulation.in",
)
```

Or you can import your existing model from a CFAST input file:

```python
from pycfast.parsers import parse_cfast_file

model = parse_cfast_file("existing_model.in")
```

Then you can run the model and obtain results as pandas DataFrames:

```python
results = model.run()
# results is a dict of pandas DataFrames
# Available keys: compartments, devices, masses, vents, walls, zone

results["compartments"].head()
#   Time    ULT_1   LLT_1   HGT_1  VOL_1  PRS_1  ...
# 0  0.0    20.00   20.00    5.00   0.01    0.0   ...
# 1  1.0    20.83   20.00    5.00   0.10    0.0   ...

results["devices"].head()
#   Time  TRGGAST_1  TRGSURT_1  TRGINT_1  TRGFLXI_1  ...
# 0  0.0      20.0       20.0      20.0       0.0    ...
# 1  1.0      20.0       20.0      20.0       0.38   ...
```


> [!IMPORTANT]
> When importing an existing model, ensure that all component names (such as TITLE, MATERIAL, ID, etc.) use **only alphanumeric characters**. Avoid **special characters** like quotes and slashes, as these may cause parsing issues and will be automatically sanitized where possible.

You can also inspect the model using text-based methods:

```python
model.summary()  # prints a text summary
model.save()  # writes the CFAST input file to disk
model.view_cfast_input_file()  # view the generated input file
```

Check out the [examples](https://pycfast.org/examples.html) for more usage scenarios.

## Installation

PyCFAST requires **Python 3.11 or later** *and* a working installation of **[CFAST](https://pages.nist.gov/cfast/) itself**. It is tested against the [verification](https://github.com/bewygs/pycfast/tree/main/tests/verification_tests) and [validation](https://github.com/bewygs/pycfast/tree/main/tests/validation_tests) input files of CFAST **7.7.4** to **7.7.7**. Running them through PyCFAST gives the same results as running them directly in CFAST. These tests check PyCFAST itself, not CFAST's fire physics. Versions below **7.7.4** might work but are not guaranteed to be fully compatible.

### Pip or Conda

On most Linux, macOS and Windows computers, the `cfast` extra installs PyCFAST together with CFAST:

```bash
pip install "pycfast[cfast]"
```

> [!NOTE]
> The executables come from [cfast-bin](https://github.com/bewygs/cfast-bin), an unofficial package maintained by the author of PyCFAST, not by NIST.

PyCFAST can also be installed alone from [PyPI](https://pypi.org/project/pycfast) or [conda-forge](https://anaconda.org/conda-forge/pycfast):

```bash
pip install pycfast
```

```bash
conda install -c conda-forge pycfast
```

### Source

To install PyCFAST from source, clone the repository and install the required dependencies:

```bash
git clone https://github.com/bewygs/pycfast.git
cd pycfast
python -m pip install .
```

### CFAST Installation

Skip this step if you installed the `cfast` extra.

CFAST is developed and distributed by NIST, independently of PyCFAST. Follow the steps for your platform below, then make sure `cfast` is available in your PATH.

- **Windows**: download and run the official installer from the [NIST CFAST downloads page](https://pages.nist.gov/cfast/downloads.html) — older versions are available as `.exe` assets on the [CFAST releases page](https://github.com/firemodels/cfast/releases).

- **Linux / macOS**: NIST does not publish pre-built binaries for these platforms, so CFAST must be compiled from source with a Fortran compiler (`gfortran`). See the [Compiling CFAST wiki page](https://github.com/firemodels/cfast/wiki/Compiling-CFAST) for full details:

    ```bash
    # 1. Install a Fortran compiler
    sudo apt-get install gfortran        # Debian/Ubuntu
    # sudo dnf install gcc-gfortran      # Fedora/RHEL
    # brew install gcc                   # macOS

    # 2. Clone the CFAST source, pinned to the release tag you want (e.g. CFAST-7.7.7)
    git clone --depth 1 --branch <CFAST_TAG> https://github.com/firemodels/cfast.git
    cd cfast/Build/CFAST/gnu_linux       # macOS: cd cfast/Build/CFAST/gnu_osx

    # 3. Build the executable
    chmod +x make_cfast.sh
    ./make_cfast.sh

    # 4. Install it on your PATH
    sudo cp cfast7_linux /usr/local/bin/cfast   # macOS: cfast7_osx instead of cfast7_linux
    sudo chmod +x /usr/local/bin/cfast
    ```

    Notes:
    - CFAST 7.7.5 or later is required on Linux, 7.7.6 or later on macOS.
    - If the build fails, the compiler and flags for each platform target are defined in `Build/CFAST/makefile`. Adjust them there to match your machine.

### Configuring the CFAST Executable

If CFAST is installed in a non-standard location, you can manually specify the path with these methods:

- From an environment variable ``CFAST``:

    ```bash
    export CFAST="/path/to/your/cfast/executable"  # Linux/MacOS
    set "CFAST=C:\path\to\your\cfast\executable"  # Windows (cmd)
    $env:CFAST="C:\path\to\your\cfast\executable"  # Windows (PowerShell)
    ```

- From Python code when defining the ``CFASTModel``:

    ```python
    from pycfast import CFASTModel

    # set custom CFAST executable path via environment variable
    import os

    os.environ["CFAST"] = "/path/to/your/cfast/executable"

    # Or directly when defining CFASTModel
    model = CFASTModel(..., cfast_exe="/path/to/your/cfast/executable")
    ```

## Documentation

Full documentation, including the API reference and examples, is available online: [PyCFAST Documentation](https://pycfast.org/index.html)

## Other CFAST automation tools

[CData](https://www.nist.gov/publications/cfast-consolidated-fire-and-smoke-transport-version-7-volume-5-cfast-fire-data) is the Monte Carlo tool distributed with CFAST. It samples inputs and runs the simulations, but it is not built natively for Python workflows. [RAVEN](https://github.com/idaholab/raven) is a general-purpose uncertainty quantification framework with no CFAST support, so the studies that use it need to write their own CFAST input generator. PyCFAST lets you build, edit and run CFAST models directly from Python, for example inside a sensitivity analysis or an optimization loop. This [literature review](https://github.com/bewygs/pycfast/blob/main/paper/literature_review.md) lists recent studies that automate CFAST and the tool each one used.

PyCFAST does not keep CData blocks (`&MHDR`, `&MRND`, `&MFLD`) when it rewrites an input file.

## Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for more information.

## References

If you use PyCFAST in your projects, please consider citing the following:

```bib
@software{wygas_2026_pycfast,
  author    = {Wygas, Benoît},
  title     = {PyCFAST},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.18703351},
  url       = {https://doi.org/10.5281/zenodo.18703351}
}
```

## Acknowledgments

This Python package was developed with the support of [**Orano**](https://www.orano.group/).

<a href="https://www.orano.group/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/source/_static/orano-logo-dark.svg">
    <img src="docs/source/_static/orano-logo.svg" alt="Orano logo" width="150" >
  </picture>
</a>

PyCFAST is built on top of the work of the CFAST development team at the [National Institute of Standards and Technology (NIST)](https://www.nist.gov/). We acknowledge their ongoing efforts in maintaining and improving the CFAST fire modeling software.
