Agent skills: ``scmd skills``
=============================

The package ships agent skills: steps for a coding agent, such as GitHub
Copilot, Claude or Codex, to follow on a MATLAB project. A skill is a folder
with a ``SKILL.md`` and the scripts it uses. ``scmd skills`` lists them and
copies them into a project, where the agent finds them:

.. code-block:: console

   $ scmd skills list
   setting-up-a-project
       Set up Sphinx documentation for a MATLAB project with
       sphinxcontrib-matlabdomain 1.0 from scratch - the decisions to ask for, the
       ...
   $ scmd skills install
   Installed setting-up-a-project in .github/skills/setting-up-a-project.

Then ask the agent to set up the docs of the project; it reads the skill when
the task matches its description.

The skills
----------

``setting-up-a-project``
   The steps to set up Sphinx documentation for a MATLAB project that has
   none: the decisions to ask the maintainer for, the environment,
   :doc:`scmd quickstart <quickstart>` (a dry run, its report, the answers
   file and writing the files), help text, the home page and the API pages,
   the build and its warnings, :doc:`the API check <api-check>`, preview,
   the build guide and CI, and a checklist. Its script
   ``scripts/group_warnings.py`` groups the warnings of a build by type, with
   counts and examples.

A script of a skill is run by the agent or by you, from the installed copy,
with ``python <script>``. It needs only the standard library and imports
nothing of the package.

Where to install them
---------------------

Each agent reads a project's skills from a folder of its own. ``-d`` names
it; the default is ``.github/skills``:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Agent
     - Folder
   * - GitHub Copilot
     - ``.github/skills`` (the default)
   * - Claude
     - ``.claude/skills``
   * - Codex
     - ``.agents/skills``

.. code-block:: console

   $ scmd skills install setting-up-a-project -d .claude/skills

Each skill goes to ``DIR/NAME``, with the folders above it made as needed.
When anything already has that name, a folder, a file or a link, nothing at
all is copied:

.. code-block:: console

   $ scmd skills install
   scmd skills install: error: .github/skills/setting-up-a-project exists
   Nothing copied; --force replaces them.

``-f`` replaces it: a folder with all it holds, a file or a link alone,
never what the link points to. Everything else in ``DIR`` stays.

The options of the command
--------------------------

.. code-block:: text

   scmd skills [-h] [-V] COMMAND ...
   scmd skills list [-h]
   scmd skills install [-h] [-d DIR] [-f] [NAME ...]

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Argument
     - Meaning
   * - ``list``
     - Print the name of each skill, and its description below it.
   * - ``install``
     - Copy skills into a project.
   * - ``NAME``
     - The skills to copy; by default, every skill.
   * - ``-d DIR``, ``--dest DIR``
     - The project's skill folder, relative to the working folder; by default
       ``.github/skills``.
   * - ``-f``, ``--force``
     - Replace what exists at ``DIR/NAME``.
   * - ``-V``, ``--version``
     - Print ``scmd skills`` and the version.

The exit code is 0 when the skills were listed or copied; 1 when something
exists at ``DIR/NAME`` without ``-f``, or a copy failed; and 2 for a bad
command line, an unknown skill or a ``DIR`` that is no folder, with nothing
copied. When a copy fails, the skills copied before it stay, and the one that
failed may be incomplete: run again with ``-f``.
