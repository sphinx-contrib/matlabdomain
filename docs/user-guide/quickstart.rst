Setting up documentation: ``scmd quickstart``
=============================================

``scmd quickstart`` sets up the documentation of a MATLAB project that has
none. Run it in the root of the project:

.. code-block:: console

   $ cd my-toolbox
   $ scmd quickstart

It looks at the project, asks one question for each choice with what it found
as the default, writes a docs folder and the first API pages, adds the docs
dependencies, and prints a report with the next steps.
Press Enter to take a default. ``-n`` shows what a run would do and writes
nothing, but for an answers file that you let it save:

.. code-block:: console

   $ scmd quickstart -n

What it writes
--------------

In the docs folder, ``docs`` unless ``-o`` names another folder of the
project:

* ``conf.py``, ``index.rst`` and ``_static/``;
* ``Makefile`` and ``make.bat``, with the targets ``apidoc``,
  ``apidoc-check``, ``livehtml`` and ``matlab-api-check`` beside those of
  Sphinx;
* ``BUILDING_DOCS.md``, a build guide for contributors, unless you decline it;
* ``API/``, the pages that :doc:`scmd apidoc <apidoc>` writes;
* ``.gitignore`` with ``/_build/``, and ``/API/`` when the API pages are
  generated before each build (with ``-f`` and committed pages, the command
  takes ``/API/`` out again, so that git sees them), and ``.gitattributes`` with
  ``/make.bat text eol=crlf``, so that ``make.bat`` keeps the CRLF line ends
  that ``cmd.exe`` needs. These lines cover the docs folder and no other file
  of the project, also when the project has batch files of its own. A line
  that the file has already is not added again.

Outside the docs folder it changes only ``pyproject.toml``, through ``uv add``
(below), and the answers file when you save one. The ``.gitignore`` and
``.gitattributes`` of the project root are not touched.

In a project that uses uv (it has a ``uv.lock`` or a ``[tool.uv]`` table), has
a ``pyproject.toml`` in its root and is a git work tree, it runs ``uv add
--frozen --group docs`` to put the docs dependencies into that
``pyproject.toml``. It does not lock or install them. Elsewhere it prints what
to run, and also when the ``uv`` found first on ``PATH`` is a ``.bat`` or
``.cmd`` file. The command and the ``make.bat`` it writes need uv as a
program, ``uv.exe`` on Windows, as uv's installers put it on ``PATH``: a
``uv`` that is a batch file is not supported. Install uv that way, then run
the printed commands.

It never touches the project's MATLAB code, ``uv.lock`` or CI files, and never
commits. In a uv project, it stops before writing anything when
``pyproject.toml`` has uncommitted changes, so that ``git status`` shows
exactly its edits: the docs folder, and ``pyproject.toml`` after ``uv add``.
A ``pyproject.toml`` that git does not track yet, as before the first commit,
does not stop it: the command prints the ``uv add`` commands instead of
running them, since ``git restore`` could not undo them. It also stops when the docs
folder already has a ``conf.py``. To undo a run, ``git restore
pyproject.toml``, and delete the docs folder and an answers file that you
saved; after ``-f``, ``git restore`` the files of the docs folder instead. A
docs folder that has files but no ``conf.py`` is not used: the command asks
for another one.

The search path
---------------

``conf.py`` lists the folders of the project on MATLAB's search path
(:doc:`search-path`). The command takes them from the project's ``matlab.toml``,
in its order with the root first; else from a ``.prj`` project, sorted as MATLAB
sorts them; else it writes the folders that ``genpath`` gives, in that order. The
last is a guess: a comment in ``conf.py`` says so and has the MATLAB code that
prints the real list. A folder that MATLAB does not find or that is excluded is
left out, and the report names it.

Where files of one name lie in two folders of the search path, the order of
the list decides which file the name finds, and changing it changes the link.
The report lists each such name with the file it finds and the files that file
shadows, under ``Names whose file depends on the order of the search path``.
Files of one name in one folder are not listed: there the kind of file
decides, whatever the order.

Build and look at the result
----------------------------

The report ends with the next steps, after installing the dependencies.

#. Build in the docs folder, with a warning for each link that does not
   resolve:

   .. code-block:: console

      $ make clean html SPHINXOPTS="-n"

   On Windows, write ``.\make.bat`` in place of ``make``, here and in the
   commands below: PowerShell does not run a file of the current folder by its
   bare name, and ``.\make.bat`` works in ``cmd.exe`` as well. ``make.bat``
   runs only its first target. In ``cmd.exe``: ``set SPHINXOPTS=-n``, then
   ``call .\make.bat clean`` and ``call .\make.bat html``; ``call`` lets a
   batch file go on after ``make.bat``. In PowerShell,
   ``$env:SPHINXOPTS = "-n"`` takes the place of ``set``, and ``call`` is left
   out.
#. Fix or explain each warning; :doc:`../reference/warnings` lists the usual
   fixes. Then the strict build, which makes each warning an error, is the
   build for CI:

   .. code-block:: console

      $ make clean html SPHINXOPTS="-n -W"

   On Windows, in ``cmd.exe``: ``set SPHINXOPTS=-n -W``, then
   ``call .\make.bat clean`` and ``call .\make.bat html``. In PowerShell:
   ``$env:SPHINXOPTS = "-n -W"``. Then clear it, with ``set SPHINXOPTS=`` or
   ``Remove-Item Env:SPHINXOPTS``: left set, ``-W`` makes the help-text audit
   below fail on its warnings.
#. With committed API pages, commit them. In CI, ``make apidoc-check``
   fails when they are out of date.
#. Run ``make matlab-api-check``, the help-text audit; every rule is a warning
   at first.

The report prints each of these commands, and their form for ``cmd.exe`` and
PowerShell. :doc:`publishing` says how to put the site on GitHub Pages or Read
the Docs.

While you write, ``make livehtml`` serves the site at http://127.0.0.1:8000
and builds it again each time a page or a MATLAB file changes; stop it with
``Ctrl+C``. It does not write the API pages: run ``make apidoc`` first when
they must change, after a file, a folder or a namespace is added, removed or
renamed, and, when the API pages are generated before each build, before its
first run too. :ref:`rebuilding-as-you-edit` gives the command that it runs.

The questions
-------------

Each question has a key, by which an answers file gives its answer. The
questions come in this order, but the theme, whose default needs the number of
API pages, is asked after ``api_pages``.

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
     - A release the project names in its CI files, ``matlab.toml`` or
       README.
   * - ``group``
     - API pages per ``namespace`` or per ``folder``.
     - ``namespace``
   * - ``theme``
     - The HTML theme.
     - ``furo``; ``shibuya`` above 50 API pages, which :doc:`large-projects`
       explains.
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
     - ``uv`` in a uv project.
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

Commas separate the patterns. In a name with a comma, type ``?`` for it:
``x?y/, build/``.

Without questions
-----------------

At the end of a run the command offers to save the answers to a file, by
default ``scmd-quickstart.toml`` in the project root, or the file of
``--answers``; a dry run offers it with yes as the default. When that file
exists and holds something else, it asks ``<file> exists; write it over?
[y/N]``, and saves nothing unless you answer yes. ``--answers FILE`` reads
them back and asks only what the file leaves open. The docs folder is no
answer: give ``-o`` again.

The file may also have ``search_path`` and ``off_path_folders``, the lists of
:confval:`matlab_src_search_path` and :confval:`matlab_src_off_path_folders`. The
command asks for neither. ``search_path`` takes the place of the list that the
command finds.

.. code-block:: toml

   # Answers of scmd quickstart: --answers FILE reads them back.
   project = "My toolbox"
   author = "Ada Lovelace"
   matlab_version = "R2025b"
   exclude = [
       "build/",
   ]
   search_path = ["/", "/tools/"]
   off_path_folders = ["/tests/"]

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
     - The Sphinx source directory to write, inside ``ROOT``; by default
       ``ROOT/docs``. A relative path is relative to the working folder.
   * - ``-q``, ``--quiet``
     - Ask nothing.
   * - ``-n``, ``--dry-run``
     - Write nothing but a saved answers file; print what would be written and
       the report.
   * - ``-a FILE``, ``--answers FILE``
     - Take the answers of this TOML file.
   * - ``-f``, ``--force``
     - Write the files above again although ``conf.py`` exists. Changes you
       made to them are lost. API pages that are no longer pages are removed;
       other files of the folder stay.
   * - ``-V``, ``--version``
     - Print ``scmd quickstart`` and the version.

The exit code is 0 when the run completed, with or without warnings; 1 when
``uv add`` failed, a file could not be written or the run was interrupted; and
2 for a bad command line, a bad answer or one of the stops above, with nothing
written.
