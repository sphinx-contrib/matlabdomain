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

The pages are written for four readers, as ``AGENTS.md`` says under "Writing
the docs". Three parts of ``docs`` serve them:

- ``docs/_ext/glossary_tips``: an extension of these docs only. A ``:term:``
  link to a term of ``docs/reference/glossary.rst`` shows the term's
  definition when it is hovered or focused, in the ``html`` and ``dirhtml``
  builds. A new term of the glossary page gets its tip with nothing more.
- ``docs/src``: the sample project, MATLAB code that ``docs/conf.py``
  indexes. No API pages are generated from it; only the pages that include a
  snippet describe its objects.
- ``docs/snippets``: the reST of the live examples. ``docs/conf.py`` keeps the
  folder off the pages, so a snippet is read only where a page includes it.

A live example shows the MATLAB code it documents and its directives, then
what they render. To add one, write its directives in a new file of
``docs/snippets``, add to ``docs/src`` the MATLAB files they document that are
not there yet, and put on the page a ``literalinclude`` of each of those
files, one of the snippet and an ``include`` of it, with the paths from the
page's folder:

.. code-block:: rst

    .. literalinclude:: ../src/+shapes/Circle.m
       :language: matlab
       :caption: docs/src/+shapes/Circle.m

    .. literalinclude:: ../snippets/autoclass.rst
       :language: rst

    .. include:: ../snippets/autoclass.rst

A class, a function or a member is described once in the whole site. So a
live example stands on one page: another page that needs it links to that
page's section, since a second ``include`` of the snippet describes its
objects again. A snippet that describes an object that another snippet
describes too gives ``:no-index:`` to one of them. A test builds the docs with ``nitpicky`` and fails on any
warning, so a link the example writes needs an object that a page describes.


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

A test job that gets no runner is cancelled after 15 minutes, and the combined
coverage and ``PR checks`` then fail with nothing to fix. A maintainer runs the
failed jobs again, on the run's page or with ``gh run rerun <run id> --failed``;
from a fork, ask for it on the pull request.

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


Making a release
----------------

Versions follow semantic versioning, written the PEP 440 way: ``1.0.0``, and
``1.0.0rc1`` for a release candidate. A tag is the bare version, with no
``v``. The version of a build comes from the tag, through setuptools-scm; no
file holds it.

Who owns what:

- **GitHub:** a repository admin adds and removes the bypass of the ruleset
  ``release-tags``, and approves the deployment ``pypi``, whose required
  reviewer they are.
- **PyPI:** the owners of the project ``sphinxcontrib-matlabdomain``. PyPI
  trusts the workflow ``push-master.yml`` with the environment ``pypi``
  (trusted publishing); there is no token. Before a tag, its list of trusted
  publishers has that one only: remove any other, such as the old
  ``python-package.yml``.
- **Read the Docs:** the maintainers of the project there. It builds
  ``latest`` from ``master`` and ``stable`` from the newest tag that is no
  pre-release. A tag has no version of its own there unless a maintainer
  switches one on.
- **Zenodo:** the account that holds the record of the repository. Zenodo's
  GitHub integration makes a new version of the record for each GitHub
  release. Before a tag, check in Zenodo's GitHub settings that the repository
  is switched on.

The steps:

#. In a pull request to ``master``: in ``docs/CHANGES.rst``, the date of the
   release in the heading of the version; in ``CITATION.bib``, ``title``,
   ``version``, ``month`` and ``year`` of the release. ``doi`` is the concept
   DOI of the Zenodo record, which names every version, and stays as it is.
#. Merge it. ``PR checks`` was green on the pull request; wait until the run
   of ``Push master`` on the merge commit is green as well. Then run the
   workflow ``Tests`` by hand on ``master`` (Actions, Tests, Run workflow), and
   wait until it is green on Linux, Windows and macOS.
#. The release candidate first: the steps below with the tag ``1.0.0rc1``.
   Then, when it is right, again with ``1.0.0`` on the same commit. When it is
   not, fix it in a pull request to ``master``, with the date if the release
   moves, and tag the next candidate, ``1.0.0rc2``, on the new merge commit.
#. In the settings of the repository on GitHub: Rules, Rulesets,
   ``release-tags``, Bypass list: add Repository admin. The ruleset blocks
   every tag for everyone else, and has no bypass between releases.
#. Tag the merge commit and push the tag to the upstream repository:

   .. code-block:: bash

       git tag -a 1.0.0rc1 <sha> -m "1.0.0rc1"
       git push <upstream remote> 1.0.0rc1

#. Remove the bypass again.
#. In Actions, open the run of ``Push master`` for the tag. It checks that the
   tag is on ``master``, builds the sdist and the wheel and smoke-tests the
   installed wheel. Then the job ``Publish to PyPI`` waits: Review
   deployments, ``pypi``, approve. The job ``Release to GitHub`` follows and
   makes the GitHub release, as a pre-release for a version with ``a``, ``b``,
   ``rc`` or ``.dev``.
#. Check the release. pip installs a pre-release only when it is asked for by
   its version or with ``--pre``:

   .. code-block:: bash

       uv venv /tmp/rc
       uv pip install --python /tmp/rc "sphinxcontrib-matlabdomain==1.0.0rc1"
       uv run --no-project --python /tmp/rc python -I -c "import sphinxcontrib.matlab"

   The third line runs the environment's Python on every system, where Windows
   has ``Scripts`` in place of ``bin``. ``-I`` keeps the working folder off
   ``sys.path``: without it, in the repository root, the line imports the
   checkout and not the release.

   GitHub shows the release, as a pre-release for a candidate. In Zenodo, check
   that the release arrived as a new version of the record. After the release,
   not the candidate, Read the Docs builds ``stable`` from the new tag.
