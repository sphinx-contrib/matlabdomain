Setting up documentation: ``scmd quickstart``
=============================================

``scmd quickstart`` sets up the documentation of a MATLAB project that has
none. It looks at the project, asks one question for each choice, writes a
docs folder with its first API pages, and prints a report that ends with the
next steps. The folder builds as it is: you get a website of your MATLAB code
without writing any Sphinx configuration yourself.

Install and run
---------------

``scmd`` comes with sphinxcontrib-matlabdomain. Install it into Python 3.11
or newer; add ``[markdown]`` to write pages in Markdown too:

.. code-block:: console

   $ pip install sphinxcontrib-matlabdomain

Then run the command in the root of your project. ``-n`` (``--dry-run``)
first shows what a run would do, and writes nothing but an answers file that
you let it save:

.. code-block:: console

   $ cd my-toolbox
   $ scmd quickstart -n
   $ scmd quickstart

Each question shows its default in brackets. Press Enter to take it. A
session in a git repository looks like this (the report is shortened):

.. code-block:: console

   $ scmd quickstart
   > Project name [my-toolbox]:
   > Author names [Ada Lovelace]:
   > MATLAB release the code targets [R2024b]:
   > API pages per namespace or per folder [namespace]:
   > Folders and files not to document (patterns relative to ROOT, comma-separated) [none]: tests/
   > Markdown pages with MyST [y/N]:
   > Make files through uv or plain [plain]:
   > A build guide for contributors (BUILDING_DOCS.md) [Y/n]:
   > API pages committed, or generated before each build [commit]:
   > HTML theme [furo]:
   Install the docs dependencies:
     pip install "sphinx>=8.0" "sphinxcontrib-matlabdomain>=1.0.0" furo sphinx-autobuild
   Adding to .gitignore: docs/_build/
   Adding to .gitattributes: *.bat text eol=crlf
   Creating file docs/conf.py.
   ...
   Writing 3 API pages in docs/API.
   Project:
     R2024b is named in README.md (1)
     ...
   Next steps:
     1. Install the docs dependencies (above).
     2. Write an introduction in docs/index.rst.
     ...
   6 files in docs, 3 API pages; 2 files indexed, 0 warnings, 0.02 s.
   > Save the answers to a file [y/N]:

What it asks
------------

Each question has a key, by which an answers file gives its answer
(`Answering without questions`_). The questions come in this order, but the
theme, whose default needs the number of files, is asked after
``api_pages``.

.. list-table::
   :header-rows: 1
   :widths: 30 45 25

   * - Key
     - Question
     - Default
   * - ``project``
     - The project name.
     - The name of the folder.
   * - ``author``
     - The author names.
     - The ``user.name`` of git, else ``The <project> authors``.
   * - ``matlab_version``
     - The MATLAB release the code targets.
     - The release the project names most often (below).
   * - ``group``
     - API pages per ``namespace`` or per ``folder``.
     - ``namespace``
   * - ``theme``
     - The HTML theme.
     - ``furo``; ``shibuya`` above 1,000 files.
   * - ``exclude``
     - Folders and files not to document: patterns relative to the project
       root, separated by commas.
     - None.
   * - ``markdown``
     - Markdown pages with MyST.
     - On when MyST is installed.
   * - ``sidecars``
     - Markdown notes next to the code as API pages. Asked with MyST only.
     - On when there are such files.
   * - ``make``
     - Make files through ``uv`` or ``plain``.
     - ``uv`` when the project has a ``uv.lock`` or a ``[tool.uv]`` table.
   * - ``guide``
     - A build guide for contributors.
     - Yes.
   * - ``api_pages``
     - API pages committed (``commit``) or written before each build
       (``generate``).
     - ``commit``
   * - ``napoleon_custom_sections``
     - Use the headings found in the help texts as sections. Asked only when
       there are such headings.
     - Yes.

A pattern with a comma is typed in double quotes, the ``/`` of a folder
inside them: ``"x,y/", build/``.

What it finds by itself
-----------------------

The defaults come from the project. The report shows what was found, under
``Project:``, ``Inventory:`` and ``Help headings:``.

* **The MATLAB release** is the one named most often in the project's CI
  files, ``matlab.toml`` or README (the newest of a tie). When none is named
  it is R2026a. It is never older than R2024a, the oldest supported release.
* **A uv project** has a ``uv.lock`` or a ``[tool.uv]`` table, and a
  ``pyproject.toml`` in its root.
* **Git submodules** are left out of the docs. ``conf.py`` reads their paths
  from ``.gitmodules`` at each build.
* **The MATLAB project path** comes from ``matlab.toml``, else from the
  ``resources/project`` folder of a ``.prj`` project. Code that is not on it,
  and its startup and shutdown files, are suggested for exclusion:
  ``conf.py`` lists them commented out.
* **Help-text headings** found in 10 or more files, such as ``Inputs:``, are
  offered as ``napoleon_custom_sections``, so they show as sections. The
  report lists those napoleon knows already and those it cannot match.
* **The inventory** counts the files by type and lists what to look at,
  such as duplicate MATLAB names and files that are not UTF-8.

What it writes
--------------

In the docs folder, ``docs`` unless ``-o`` names another folder of the
project:

* ``conf.py``, ``index.rst`` and ``_static/.gitkeep``;
* ``Makefile`` and ``make.bat``, with the targets ``apidoc``,
  ``apidoc-check``, ``livehtml`` and ``matlab-api-check`` beside those of
  Sphinx;
* ``BUILDING_DOCS.md``, a build guide for contributors, unless you decline it;
* ``API/``, the API pages that :doc:`scmd apidoc <apidoc>` writes.

In the project root it adds ``<docs>/_build/`` (and ``<docs>/API/`` when
the API pages are generated before each build) to ``.gitignore``, with a
``\`` before each character of ``<docs>`` that git reads as a pattern, such
as ``[``, and ``*.bat text eol=crlf`` to ``.gitattributes``. It adds only
the lines that are missing. Outside a git work tree it only prints them.

The docs dependencies are Sphinx, sphinxcontrib-matlabdomain, the theme
unless it comes with Sphinx, ``sphinx-autobuild`` and, with Markdown, MyST.
In a uv project that is a git work tree, when ``uv`` is found and it is no
dry run, it runs ``uv add --frozen --group docs`` to put them into its
``pyproject.toml``. It does not lock or install them. Elsewhere it prints
what to run instead: the ``uv`` commands in a uv project or with ``make``
set to ``uv``, else ``pip install`` lines.

What it never does, and when it stops
-------------------------------------

It never touches the project's MATLAB code, ``uv.lock`` or CI files, and
never commits. It writes only below the docs folder, the missing lines of
``.gitignore`` and ``.gitattributes``, ``pyproject.toml`` through ``uv add``,
and an answers file you name.

It stops before writing anything, with exit code 2, when:

* ``ROOT`` is not a folder, or the docs folder is not inside it;
* the docs folder already has a ``conf.py``, unless you give ``-f``;
* ``pyproject.toml``, ``.gitignore`` or ``.gitattributes`` have uncommitted
  changes, so that ``git status`` shows exactly its edits: commit or stash
  them first. A dry run prints ``Would stop:`` and goes on;
* an answer or the command line is not valid.

A docs folder that has files but no ``conf.py`` is in use: the command asks
for another folder. With ``-q`` it stops and says to choose another one with
``-o``.

``-f`` (``--force``) writes its own files again although ``conf.py`` exists.
Changes you made to them are lost; any other file of the folder stays. An
API page that is no longer a page is removed, with or without ``-f``.

To undo a run, ``git restore`` the files that git tracks and it changed, and
delete those it created, such as the docs folder or a new
``.gitattributes``: ``git restore`` leaves a file that git does not track.

Build and look at the result
----------------------------

#. Install the docs dependencies. In a uv project, or with ``make`` set to
   ``uv``, run from the project root, after any commands the run printed:

   .. code-block:: console

      $ uv lock
      $ uv sync --group docs

   With ``make`` set to ``uv``, the make files run everything through
   ``uv run``; nothing needs to be activated. Otherwise run the ``pip install`` line the run printed, in
   a Python environment (3.11 or newer) that you activate before ``make``.

#. Build in the docs folder. On Windows, write ``.\make.bat`` in place of
   ``make``, here and in the commands below: PowerShell does not run a file
   of the current folder by its bare name, and ``.\make.bat`` works in
   ``cmd.exe`` as well.

   .. code-block:: console

      $ cd docs
      $ make html

#. Open ``docs/_build/html/index.html`` in a browser.

To see each change as you write, run ``make livehtml``: it serves the site at
``http://127.0.0.1:8000`` and rebuilds it when a page or a MATLAB file
changes. Stop it with Ctrl+C.

Next steps
----------

The report ends with these steps, after installing the dependencies.

#. Write an introduction in ``docs/index.rst``, in place of the comment
   there.
#. Build again with a warning for each link that does not resolve:

   .. code-block:: console

      $ make clean html SPHINXOPTS="-n"

   On Windows ``make.bat`` runs only its first target. In ``cmd.exe``:
   ``set SPHINXOPTS=-n``, then ``.\make.bat clean`` and
   ``.\make.bat html``. In PowerShell, ``$env:SPHINXOPTS = "-n"`` takes
   the place of ``set``.
#. Fix or explain each warning; :doc:`../reference/warnings` lists the usual
   fixes. Then the strict build, which makes each warning an error, is the
   build for CI:

   .. code-block:: console

      $ make clean html SPHINXOPTS="-n -W"

   On Windows, in ``cmd.exe``: ``set SPHINXOPTS=-n -W``, then
   ``.\make.bat clean`` and ``.\make.bat html``. In PowerShell:
   ``$env:SPHINXOPTS = "-n -W"``.
#. With committed API pages, commit them. In CI, ``make apidoc-check``
   fails when they are out of date.
#. Run ``make matlab-api-check``, the help-text audit
   (:doc:`api-check`). Every rule is a warning at first.

When the MATLAB code changes:

* **With committed API pages**, run ``make apidoc`` after a file is added,
  moved, renamed or deleted, and commit the changes in ``docs/API``. Run it
  too after an edit that turns a function, a class or a script into
  another of them, such as a function file rewritten as a script: its page
  names it with the directive of its old type. Any other edit inside a file
  needs no new API pages. ``make apidoc-check`` tells when they are out of
  date.
* **With generated API pages**, ``make`` writes them before each build, and
  git ignores ``docs/API``.

:doc:`help-text` says how to write help text that reads well on the site.
``BUILDING_DOCS.md`` repeats the build commands for the project's
contributors.

Answering without questions
---------------------------

At the end of a run the command offers to save the answers to a file, by
default ``scmd-quickstart.toml`` in the project root; a dry run offers it with
yes as the default. ``--answers FILE`` reads them back and asks only what the
file leaves open. The docs folder is no answer: give ``-o`` again.

.. code-block:: toml

   # Answers of scmd quickstart: --answers FILE reads them back.
   project = "My toolbox"
   author = "Ada Lovelace"
   matlab_version = "R2025b"
   exclude = [
       "tests/",
   ]

``-q`` asks nothing: each answer comes from the answers file, else it is the
default.

.. code-block:: console

   $ scmd quickstart -q -a scmd-quickstart.toml

The options of the command
--------------------------

.. code-block:: text

   scmd quickstart [-h] [-V] [-o DOCS] [-q] [-n] [-a FILE] [-f] [ROOT]

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Argument
     - Meaning
   * - ``ROOT``
     - The project root; by default the working folder.
   * - ``-o DOCS``, ``--output-dir DOCS``
     - The Sphinx source folder to write, inside ``ROOT``; by default
       ``ROOT/docs``. A relative path is relative to the working folder.
   * - ``-q``, ``--quiet``
     - Ask nothing.
   * - ``-n``, ``--dry-run``
     - Write nothing but a saved answers file; print what would be written and
       the report.
   * - ``-a FILE``, ``--answers FILE``
     - Take the answers of this TOML file; ask only for the others.
   * - ``-f``, ``--force``
     - Write the files above again although ``conf.py`` exists. Changes you
       made to them are lost; other files of the folder stay.
   * - ``-V``, ``--version``
     - Print ``scmd quickstart`` and the version.

The exit code is 0 when the run completed, with or without warnings; 1 when
``uv add`` failed, a file could not be written or the run was interrupted; and
2 for a bad command line, a bad answer or one of the stops above, with nothing
written.
