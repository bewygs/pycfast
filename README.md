# PyCFAST

[![CI Status](https://github.com/bewygs/pycfast/actions/workflows/test.yml/badge.svg)](https://github.com/bewygs/pycfast/actions/workflows/test.yml)
[![Docs](https://github.com/bewygs/pycfast/actions/workflows/docs.yml/badge.svg)](https://pycfast.org/stable/)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/bewygs/pycfast/main.svg)](https://results.pre-commit.ci/latest/github/bewygs/pycfast/main)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![MyPy Checked](https://img.shields.io/badge/mypy-checked-blue)](https://github.com/python/mypy)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/pycfast)](https://pypi.org/project/pycfast/)
[![Conda Version](https://img.shields.io/conda/vn/conda-forge/pycfast.svg)](https://anaconda.org/conda-forge/pycfast)
[![codecov](https://codecov.io/gh/bewygs/pycfast/graph/badge.svg?token=B39Q5PHMU3)](https://codecov.io/gh/bewygs/pycfast)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](https://github.com/bewygs/pycfast/blob/main/LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.18703351.svg)](https://doi.org/10.5281/zenodo.18703351)


**PyCFAST** is a Python interface for [**CFAST**](https://pages.nist.gov/cfast/) (Consolidated Fire and Smoke Transport), the fire model developed by [NIST](https://www.nist.gov/). It builds, edits and runs CFAST models from Python, and reads the results as pandas DataFrames. You can automate work that would take too long by hand in CEdit, the CFAST graphical interface, such as parametric studies, sensitivity analyses, data generation or optimization.

<p align="center">
  <img src="https://raw.githubusercontent.com/bewygs/pycfast/main/docs/source/_static/images/pycfast-smokeview.gif" alt="Python code that runs a kitchen fire in an apartment, then adds a sprinkler, with an animation of the gas temperature in each simulation below. After 7 minutes, the kitchen is at 248 °C without the sprinkler and at 68 °C with it." width="100%">
  <br>
  <em>The same kitchen fire over 7 minutes, without and with a sprinkler. Edited and run with PyCFAST, shown in Smokeview.</em>
</p>

## Example Usage

Install PyCFAST together with CFAST (see [Installation](#installation) for other options):

```bash
pip install "pycfast[cfast]"
```

Here is a small example of a 100 kW methane fire in a concrete room with an open door:

```python
from pycfast import (
    CFASTModel,
    Compartment,
    Fire,
    Material,
    SimulationEnvironment,
    WallVent,
)

concrete = Material(
    id="CONCRETE",
    material="Concrete",
    conductivity=1.75,  # W/(m·K)
    density=2200,  # kg/m³
    specific_heat=1.0,  # kJ/(kg·K)
    thickness=0.15,  # m
)
room = Compartment(
    id="ROOM1",
    width=5.0,
    depth=4.0,
    height=2.7,
    ceiling_mat_id="CONCRETE",
    wall_mat_id="CONCRETE",
    floor_mat_id="CONCRETE",
)
door = WallVent(
    id="DOOR", comps_ids=("ROOM1", "OUTSIDE"), width=0.9, height=2.0, face="FRONT"
)
fire = Fire(
    id="FIRE1",
    comp_id="ROOM1",
    fire_id="METHANE",
    location=(2.5, 2.0),
    data_table={
        "TIME": [0, 60],  # s
        "HRR": [0, 100],  # kW
        "HEIGHT": 0.3,  # m
        "AREA": 0.1,  # m²
        "CO_YIELD": 0,
        "SOOT_YIELD": 0,
        "HCN_YIELD": 0,
        "HCL_YIELD": 0,
        "TRACE_YIELD": 0,
    },
)

model = CFASTModel(
    simulation_environment=SimulationEnvironment(title="My Simulation"),
    material_properties=[concrete],
    compartments=[room],
    wall_vents=[door],
    fires=[fire],
    file_name="my_simulation.in",
)
results = model.run()
```

`results` is a dict of pandas DataFrames. Available keys: `compartments`, `devices`, `masses`, `vents`, `walls`, `zone`, `diagnostics`.

```python
results["compartments"][["Time", "ULT_1", "LLT_1", "HGT_1"]].head()
#    Time    ULT_1    LLT_1    HGT_1
# 0   0.0  20.0000  20.0000  2.69973
# 1  15.0  28.4985  20.0947  2.33038
# 2  30.0  36.3112  20.4054  1.92045
# 3  45.0  45.5748  20.9551  1.61439
# 4  60.0  56.5236  21.6960  1.44293
```

`ULT_1` and `LLT_1` are the upper and lower layer temperatures (°C), and `HGT_1` is the height of the layer interface (m).

You can also start from an existing CFAST input file:

```python
from pycfast.parsers import parse_cfast_file

model = parse_cfast_file("existing_model.in")
```

To inspect the model:

```python
model.summary()  # prints a text summary
model.save()  # writes the CFAST input file to disk
model.view_cfast_input_file()  # view the generated input file
```

See the [examples](https://pycfast.org/stable/examples.html) for more use cases.

## Installation

PyCFAST requires **Python 3.11 or later** and a working installation of **[CFAST](https://pages.nist.gov/cfast/)**. It is tested against the [verification](https://github.com/bewygs/pycfast/tree/main/tests/verification_tests) and [validation](https://github.com/bewygs/pycfast/tree/main/tests/validation_tests) input files of CFAST 7.7.4 to 7.7.7. Running them through PyCFAST gives the same results as running them directly in CFAST. These tests check PyCFAST itself, not CFAST's fire physics. Versions below 7.7.4 might work but are not guaranteed to be fully compatible.

| PyCFAST | CFAST 7.7.0–7.7.3 | CFAST 7.7.4–7.7.7 | CFAST 8 |
|---|:---:|:---:|:---:|
| 0.2.2 | ✅ | ✅ | ❌ |
| 0.3.x | ❌ | ✅ | ⚠️ (beta) |
| 0.4.x (planned) | ❌ | ✅ | ⚠️ (beta) |
| 0.5.0 (planned) | ❌ | ❌ | ✅ |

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

Clone the repository, then install PyCFAST and its dependencies:

```bash
git clone https://github.com/bewygs/pycfast.git
cd pycfast
python -m pip install .
```

### CFAST

The `cfast` extra above installs CFAST. Without it, install CFAST yourself:

- **Windows**: run the official installer from the [NIST CFAST downloads page](https://pages.nist.gov/cfast/downloads.html).
- **Linux / macOS**: NIST does not publish binaries, so compile CFAST with `gfortran`. The [installation guide](https://pycfast.org/stable/installation.html) gives the commands.

PyCFAST then uses the `cfast` command found in your PATH. To use another executable, set the `CFAST` environment variable or pass `cfast_exe` to `CFASTModel`.

## Documentation

The [full documentation](https://pycfast.org/stable/) includes the API reference and examples.

## Other CFAST automation tools

[CData](https://www.nist.gov/publications/cfast-consolidated-fire-and-smoke-transport-version-7-volume-5-cfast-fire-data) is the Monte Carlo tool distributed with CFAST. It samples inputs and runs the simulations, but it is not built for Python workflows. [RAVEN](https://github.com/idaholab/raven) is a general-purpose uncertainty quantification framework with no CFAST support, so the studies that use it need to write their own CFAST input generator. PyCFAST lets you build, edit and run CFAST models directly from Python, for example inside a sensitivity analysis or an optimization loop. This [literature review](https://github.com/bewygs/pycfast/blob/main/paper/literature_review.md) lists recent studies that automate CFAST and the tool each one used.

PyCFAST does not keep CData blocks (`&MHDR`, `&MRND`, `&MFLD`) when it rewrites an input file.

## Contributing

Contributions are welcome. See the [Contributing Guide](CONTRIBUTING.md).

## References

If you use PyCFAST in your projects, please consider citing it:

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
