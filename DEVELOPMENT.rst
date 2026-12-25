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

``uv.lock`` holds the versions that ``uv sync`` installs, and is committed
with ``pyproject.toml``. After a change of the dependencies, run ``uv lock``
and commit both files; the ``uv-lock`` hook of pre-commit fails when they
are out of step. tox does not read the lock: it resolves each environment
from ``pyproject.toml``.


The import contract of ``pyproject.toml`` (``[tool.importlinter]``) keeps
the layers of ``docs/developer-guide/architecture.md``; pre-commit runs it,
and so does:

.. code-block:: bash

    uv run lint-imports


Documentation
-------------

Build the documentation in ``docs``:

.. code-block:: bash

    # build the pages into docs/_build/html
    uv run --directory docs make html

    # build them, serve them at http://127.0.0.1:8000 and build again after
    # each change; stop it with Ctrl+C
    uv run --directory docs make livehtml

On Windows without ``make``, write ``cmd /c make.bat`` for ``make``. Both put
the doctrees into ``docs/_build/doctrees``, outside the HTML folder.
Each pull request also has a preview on Read the Docs, linked in its checks.


Testing
-------

Test can be run directly with pytest, which also reports the line and
branch coverage:

.. code-block:: bash

    uv run pytest

    # one file, or one folder
    uv run pytest tests/test_naming.py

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

Writing tests
"""""""""""""

``tests/conftest.py`` gives every test plain output (``NO_COLOR``) and a
temporary folder of its own (``tempfile.tempdir``), and Sphinx's test
fixtures such as ``make_app``. A deprecation warning raised by the package's
own code fails the suite (``filterwarnings`` in ``pyproject.toml``).

PR Structure
------------

A new pull request must have a clear scope, conveyed through its name, a
reference to the issue it targets (through the exact mention "Closes #XXXX"),
and a synthetic summary of its goals and main steps.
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
