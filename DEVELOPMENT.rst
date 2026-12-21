Developing sphinxcontrib-matlabdomain
=====================================

Code style
----------

The project uses `pre-commit <https://pre-commit.com/>`_ as its one runner
for lint, format, spelling and type checks; ``.pre-commit-config.yaml`` holds
the version of every tool. The ``pre-commit`` job of the pull request
workflow runs the same hooks on every pull request.
Development is best done in a Python virtual environment.
The development tools are in the ``dev`` dependency group of
``pyproject.toml``; with `uv <https://docs.astral.sh/uv/>`_:

.. code-block:: bash

    uv sync
    uv run pre-commit install

    # run every check on the whole repository
    uv run pre-commit run --all-files

or with pip 25.1 or later:

.. code-block:: bash

    python -m venv .venv
    .venv\Scripts\activate
    pip install -e . --group dev
    pre-commit install


The import contract of ``pyproject.toml`` (``[tool.importlinter]``) keeps
the layers of ``docs/developer-guide/architecture.md``; pre-commit runs it,
and so does:

.. code-block:: bash

    uv run lint-imports

Two rules that no tool checks:

- No ``from __future__ import annotations``.
- A new suppression (``noqa``, ``type: ignore``, ``pragma: no cover``) is
  one line, names the rule and gives the reason, as in
  ``# noqa: ARG002 - argparse's signature``. Some older ones give no reason;
  give one when you change the line.


Testing
-------

Test can be run directly with pytest, which also reports the line and
branch coverage:

.. code-block:: bash

    uv run pytest

The gate is 100% line and branch coverage of the package and the tests, over
the test jobs of every system together: the combined coverage report of the
pull request workflow fails under it.

Or via tox, configured in ``pyproject.toml``. tox creates its environments
with uv (``tox-uv``):

.. code-block:: bash

    uv tool install 'tox>=4.60' --with=tox-uv

    # will run tests with all available python and a range of sphinx versions
    tox

    # or choose a specific python and sphinx version
    tox run -e py313-sphinxlatest

    # and pass extra pytest options (here for --last-failed and --exitfirst)
    tox run -e py313-sphinxlatest -- --lf -x

    # the oldest dependencies: uv resolves each direct dependency to the
    # lowest version that pyproject.toml allows
    tox run -e py311-sphinxmin

    # the last Sphinx 8 release
    tox run -e py312-sphinx8

    # the pre-commit checks
    tox run -e lint

What is supported
"""""""""""""""""

The package supports Python 3.11 to 3.15 and Sphinx 8.0 or later, on Linux
and Windows on x86-64 and on macOS on arm64. Case-insensitive file systems are
supported best effort.

The pull request workflow runs the pre-commit hooks and the test jobs of
``.github/workflows/tests.yml``, one tox environment each (CI spells
them ``3.11-sphinxlatest``, which tox reads as ``py311-sphinxlatest``):

- every supported Python on Linux, Windows and macOS, with the newest Sphinx
  (``py311-sphinxlatest`` to ``py315-sphinxlatest``);
- the oldest dependencies on Python 3.11 (``py311-sphinxmin``);
- the last Sphinx 8 release on Python 3.12 (``py312-sphinx8``);
- two experimental jobs on Linux: the next Python, a prerelease
  (``py316-sphinxlatest``), and Sphinx's development branch on Python 3.15
  (``py315-sphinxdev``). They may fail without failing the workflow, and their
  coverage does not count towards the gate.

The tests workflow also runs once a month, to catch new releases of Python,
Sphinx and the dependencies.

Slow runs over large real projects stay outside the pull request workflow.

Writing tests
"""""""""""""

Coverage comes from end-to-end tests first, then from unit tests.

- A good test checks behaviour from outside. It builds a small project with
  ``sphinx-build`` or runs ``scmd``, and compares what a user would see:
  pages, the inventory, warnings, written files, exit codes.
- A unit test calls a module's interface as its spec states it, on data made
  in the test. It covers what no end-to-end test reaches.
- Nothing is faked that a test can make for real. A test patches only what it
  cannot make: a permission error, another system, a missing tool.
- A new ``# pragma: no cover`` only with a reason. Code that no test can reach is
  deleted.
- A fix's test goes into an existing table (a ``parametrize`` list) or
  scenario first. A new test is written only when none fits.
- Printed paths are compared with ``/`` on every system; only the Windows jobs
  catch a test that forgets it.

Two tests guard the design:

- ``tests/toy_file_type.py`` and ``tests/toy_pages.py`` make up a file type
  with a project part and a page part. The tests set it up beside the shipped
  ones, through the same function ``setup()`` uses. It shows that a file type
  is an add, and tests each refusal of a half-added one.
- ``tests/test_architecture.py`` runs the import contract, compares each
  module's imports with the ``- Imports:`` line of its spec, and keeps the
  diagram of the architecture page in step with the contract.

Before you push, go through the checklist
``docs/developer-guide/before-you-push.md``. Each line in it is something a
review once found that the tests had let through.

``tests/conftest.py`` gives every test plain output (``NO_COLOR``) and a
temporary folder of its own (``tempfile.tempdir``), and Sphinx's test
fixtures such as ``make_app``. A deprecation warning raised by the package's
own code fails the suite (``filterwarnings`` in ``pyproject.toml``).

The characterization suite
""""""""""""""""""""""""""

``tests/characterization/`` holds end-to-end snapshots of what a user sees. A
scenario runs ``sphinx-build`` or ``scmd`` on a copy of a fixture project of
``projects/``, and compares what it prints and writes, normalized, with its
snapshot folder ``snapshots/<ID>/``. ``tests/characterization/README.md`` is
the index: one row per scenario, with what it covers and a note on what is
kept on purpose. The harness is ``charsnap.py``.

A change in what a user sees changes a snapshot. This rewrites the snapshots
and the index:

.. code-block:: bash

    SNAPSHOT_UPDATE=1 uv run pytest -p no:randomly tests/characterization

Review the diff of ``snapshots/`` as part of the change. A snapshot is never
rewritten to fit the code without a reason given in the pull request.

PR Structure
------------

A new pull request must have a clear scope, conveyed through its name, a
reference to the issue it targets (through the exact mention "Closes #XXXX"),
and a synthetic summary of its goals and main steps.

A change keeps its records in step:

- A change to a module's interface changes its spec, the
  ``sphinxcontrib/matlab/<module>.md`` beside it, in the same pull request.
- Docs go in the same pull request as the code they describe.
- A breaking change is listed in ``docs/CHANGES.rst``.
- Every new config value starts with ``matlab_``.
- A decision that looks wrong is raised with its reason, never changed
  quietly.

When working on big contributions, we advise contributors to split them into
several PRs when possible.
This has the benefit of making code changes clearer, making PRs easier to review,
and overall smoothening the whole process.

When relevant, PR names should also include tags if they fall in various categories.
When opening a PR, the authors should include the [WIP] tag in its name, or use
github draft mode.
Other tags can describe the PR content :

- [FIX] for a bugfix,
- [DOC] for a change in documentation or examples,
- [ENH] or [FEAT] for a new feature
- [STY] for code style changes
- [REF] for refactoring
- [MAINT] for maintenance changes.
