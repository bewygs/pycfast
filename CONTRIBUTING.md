# Contributing guidelines

## Introduction

Thank you for your interest in contributing to PyCFAST! This comprehensive guide will
help you get started with development, testing, and understanding our workflow.

## Starting

Follow these steps to set up your development environment:

1. **Fork & Clone**
   - Fork [PyCFAST on GitHub](https://github.com/bewygs/pycfast)
   - Clone your fork:
     ```bash
     git clone https://github.com/YOUR_USERNAME/pycfast.git
     cd pycfast
     ```

2. **Set Up Development Environment**
   - **uv (Recommended):**

     Install [uv](https://docs.astral.sh/uv/) and run:

     ```bash
     make install-dev
     ```
   - **Or with pip:**
     ```bash
     python -m venv .venv
     source .venv/bin/activate
     pip install -e ".[dev]"
     ```

3. **Generate Local Reference Data**

   Before running tests, generate local reference data (required for verification and validation tests):

   ```bash
   cd tests/
   python generate_reference_data.py --suite verification  # for verification tests only
   python generate_reference_data.py --suite validation    # for validation tests only (slow, 1h+)
   python generate_reference_data.py                       # for both (default)
   ```

   CFAST cases run one at a time by default. Add `--jobs auto` to run one CFAST process per CPU, or `--jobs N` to run N in parallel.

   > **Note:** Because CFAST uses a Fortran compiler, which can produce small numerical differences between systems and compilers, always generate reference data locally for your tests.
   You also need to have CFAST installed and accessible in your PATH, or set the `CFAST` environment variable to the path of its executable. The reference data and the tests need to use the same installed cfast. You can download it from the [NIST CFAST page](https://pages.nist.gov/cfast/index.html).
   Validation data generation can take over an hour depending on your system.

   **Testing with CFAST 8 (temporary).** Until CFAST 8 is released, its verification input files are not stored in the repository but downloaded in the CI from CFAST master and may change at any time, so some tests may fail. If you still want to test with CFAST 8 installed, run from the root of the repository:

   ```bash
   tests/sync_cfast_inputs.sh
   TEST_CFAST_VERSION=latest python tests/generate_reference_data.py --suite verification
   TEST_CFAST_VERSION=latest make test-verif
   ```

4. **Run Tests & Checks**

   Ensure everything is set up correctly by running:
   ```bash
   make allci
   ```

## Development Workflow

If you want to solve an issue or add a feature, follow these steps:

1. **Create a branch**
   ```bash
   git checkout -b feature/your-feature
   ```

2. **Write code and tests**
   - Add features or solve issues in `src/pycfast/`
   - Add/modify tests in `tests/units/`

3. **Check CI locally (check, format, type, test, coverage)**
   ```bash
   make allci
   ```

For commit messages, we follow this format:

```bash
DEV: development tool or utility
FIX: Bug fix
DOC: Documentation changes
BLD: Dependencies/build system (Makefile, pyproject.toml, ...)
STY: Code formatting
TST: addition or modification of tests
MAINT: maintenance commit (refactoring, typos, etc.)
FEAT: new feature or enhancement
CI: CI/CD workflows
REL: release commit (version bump, changelog update, etc.)
chore: Other maintenance
```

Use the imperative mood ("add", not "added"), no period at the end, and ideally fewer than 50 characters. Reference related issues when relevant. For a breaking change, add `!` after the type (`FEAT!: ...`) and a `BREAKING CHANGE:` footer that describes it.

4. **Commit and push**
   ```bash
   git add .
   git commit -m "FEAT: short description"
   git push origin feature/your-feature
   ```

5. **Open a Pull Request** on [PyCFAST GitHub](https://github.com/bewygs/pycfast/pulls) page.

## Testing

We use [pytest](https://docs.pytest.org/en/stable/) for testing. Tests are located in the `tests/` directory and are categorized into:

- **Unit tests:**

  Fast checks for core modules run: 
  ```bash
  pytest tests/units/
  ```

  Or from make file:
   ```bash
   make test-units
   ```

- **Documentation tests:**

  Ensure example in docstrings are correct and work:
  ```bash
  pytest --doctest-modules src/pycfast/
  ```

  Or from make file:
   ```bash
   make test-doctest
   ```

- **Verification tests:**

  Compare PyCFAST with CFAST [Verification](https://github.com/firemodels/cfast/tree/master/Verification) cases. Ensure you have run `generate_reference_data.py --suite verification` before running these tests.
  ```bash
  pytest tests/verification_tests/
  ```
  Or from make file:
  ```bash
  make test-verif
  ```

- **Validation tests:**

  Parse CFAST [Validation](https://github.com/firemodels/cfast/tree/master/Validation) input files with `parse_cfast_file` function and compare the results to the reference data. Ensure you have run `generate_reference_data.py --suite validation` before running these tests. These tests are slow (1h+) and are not run in the standard test suite.
  ```bash
  pytest tests/validation_tests/
  ```
   Or from make file:
   ```bash
   make test-valid
   ```

- **Complete test suite:**

  Run all tests (units + doctest + verification, excluding validation) with:

  ```bash
  pytest src/pycfast tests/ --ignore=tests/validation_tests
  ```

  Or from make file:
  ```bash
  make test
  ```

`make test`, `make test-verif`, `make test-valid` and `make cov` run the tests one at a time. Set `JOBS` to run them in parallel with [pytest-xdist](https://pytest-xdist.readthedocs.io/): `JOBS=N` for N workers, or `JOBS=auto` for one worker per CPU:

```bash
make test-valid JOBS=4
```

With `pytest` directly, add `-n auto` or `-n N` to any of the commands above.

## Code Style

We use Python 3.11+ with type hints. Code formatting and linting is handled by
[ruff](https://docs.astral.sh/ruff/), and type checking uses [mypy](http://mypy-lang.org/).
You can run the following commands to check and format your code:

```bash
make format # or ruff format .
make check # or ruff check .
make type # or mypy src/
```

## Documentation

We use [Sphinx](https://www.sphinx-doc.org/) with [MyST](https://myst-parser.readthedocs.io/en/latest/)
for documentation. Use [Numpy-style docstrings](https://numpydoc.readthedocs.io/en/latest/format.html) and add or modify docs in `docs/source` or as docstrings. The documentation
for PyCFAST API reference is auto-generated from docstrings.

Component docstrings are adapted from the CFAST User's Guide, vendored as LaTeX in `docs/cfast-reference`
(CFAST `master` at the commit recorded in `.cfast_version`, refreshed by `docs/update_cfast_ref.sh`).
The `cfast-docstrings` skill in `.claude/skills/` describes the writing rules and compares a component
with the guide:

```bash
uv run python .claude/skills/cfast-docstrings/scripts/review_packet.py Compartment
```

To build documentation locally:

- **With uv:**
```bash
make install-docs
make doc
```

`make doc` runs the gallery examples one at a time. Set `JOBS` to run them in parallel with `make doc JOBS=auto`.

- **Or with pip:**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[docs]"
cd docs && sphinx-build -b html source build/html
```
