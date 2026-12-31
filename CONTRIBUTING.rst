Contributing
============

Report bugs and feature requests at https://github.com/yaph/fscache/issues.
Include a minimal reproduction, the Python version, operating system and
expected behavior when reporting a bug.

Development
-----------

Install uv and use Python 3.14 or newer. Clone the repository and work on
a development branch based on dev::

    git clone https://github.com/yaph/fscache.git
    cd fscache
    git switch dev
    uv sync --locked

Run the checks before submitting changes::

    uv run --locked ruff check .
    uv run --locked ruff format --check .
    uv run --locked mypy
    uv run --locked pytest
    uv build

Format files with uv run ruff format . and run coverage with
uv run coverage run -m pytest followed by uv run coverage report -m.

Keep changes focused, preserve documented API behavior, add deterministic
tests for defects and new features, and update the README and changelog when
behavior changes. Tests use temporary directories and do not require external
services.

Performance measurements
------------------------

Run uv run --locked python benchmarks/benchmark.py. See benchmarks/README.md
for the benchmark methodology.
