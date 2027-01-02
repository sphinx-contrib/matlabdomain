Sphinx primer for MATLAB users
==============================

:term:`Sphinx` builds a website from text files and code. This page takes a
MATLAB user who has never used it from an empty terminal to a first site of
their own project, in about fifteen minutes. MATLAB is not needed: the
:term:`extension` reads the MATLAB files itself.

The words in links, such as :term:`builder`, are explained in the
:doc:`glossary <../reference/glossary>`.

The tools and their jobs
------------------------

* :term:`reStructuredText` is the plain-text format of the pages, read by
  :term:`Docutils`. :term:`MyST` lets pages be written in Markdown instead.
* :term:`Sphinx` reads the pages and uses a :term:`builder` to write HTML or
  another output. A :term:`toctree` joins the pages into the navigation.
* An :term:`extension` adds to what Sphinx can do. This one adds the MATLAB
  :term:`domain`: :term:`directives <directive>` that describe MATLAB
  :term:`objects <object>`, many of them from their :term:`help text`, and
  :term:`roles <role>` that link to them.
* ``conf.py``, a Python file, holds the settings of the site. It lies in the
  :term:`Sphinx source directory`, usually ``docs``, beside the pages.
* `uv`_ installs Python and the packages that Sphinx needs, in a
  :term:`virtual environment` of the project.

Open a terminal
---------------

A terminal runs commands in a *shell*. It is not MATLAB's Command Window.
Every command on this page goes into a terminal. A terminal has a current
folder, and a command that names a file starts from there.

* **Windows:** open Windows Terminal, and in it PowerShell or Command Prompt
  (``cmd.exe``). Each command below works in both, unless it says otherwise.
* **macOS:** open Terminal, in Applications > Utilities.
* **Linux:** open the Terminal application of your desktop.

Copy only the command, not a prompt such as ``$``, ``>`` or ``PS C:\...>``
in front of it, which shows that the shell waits for a command. Paste with
``Ctrl+V`` in Windows Terminal, ``Cmd+V`` on macOS and, in most Linux
terminals, ``Ctrl+Shift+V``. Then press Enter. Do not paste a command you do
not understand.

Go to the project folder
------------------------

Go to the folder of your MATLAB project, the one with its code, not a ``docs``
folder. Put your own path in place of the example, and keep the quotes: they
hold a path with spaces together.

In ``cmd.exe``, where ``/d`` changes the drive too:

.. code-block:: bat

   cd /d "C:\Users\YourName\Documents\myproject"

In PowerShell:

.. code-block:: powershell

   cd "C:\Users\YourName\Documents\myproject"

On macOS and Linux:

.. code-block:: bash

   cd "$HOME/Documents/myproject"

``dir`` on Windows, or ``ls`` on macOS and Linux, lists the folder, so you
can check that it is the right one. A command that does not find a file may
have run in another folder.

Install uv
----------

Install uv as `its installation page
<https://docs.astral.sh/uv/getting-started/installation/>`_ says. Open a new
terminal afterwards, go to the project folder again, and check that this
prints a version:

.. code-block:: console

   uv --version

If the shell does not find ``uv``, its folder is not on :term:`PATH` yet;
the installation page says how to add it. uv installs a Python of its own
when it needs one.

Add the extension
-----------------

If the project folder has no ``pyproject.toml`` yet, make one. It lists the
Python packages of the project, and makes no other file:

.. code-block:: console

   uv init --bare --vcs none

uv names the Python project after the folder. When it says that the folder
``is not a valid package name``, as for a name with a letter such as ``ü``,
a parenthesis or an ``&``, give it a name of ASCII letters, digits and
hyphens that starts with a letter:

.. code-block:: console

   uv init --bare --vcs none --name myproject

Then add the extension to a group of the dependencies named ``docs``:

.. code-block:: console

   uv add --group docs "sphinxcontrib-matlabdomain>=1.0"

uv writes it into ``pyproject.toml``, installs it with Sphinx, and records
the versions in ``uv.lock``.

If the project uses git
~~~~~~~~~~~~~~~~~~~~~~~

Git keeps the history of the project's files. ``scmd quickstart``, the next
step, adds the other docs dependencies to ``pyproject.toml`` by itself only
when git has that file committed, so that ``git status`` then shows exactly
its own changes. See whether the project is a git repository:

.. code-block:: console

   git status --short

If the shell does not find ``git``, or it says that this is not a git
repository, skip to the next section: git is not needed to build the docs.
Otherwise commit the two files. ``git add`` picks the files for a commit, and
takes no other file:

.. code-block:: console

   git add -- pyproject.toml uv.lock
   git commit -m "Add the tools for the documentation"

When git asks who you are, tell it, with your own name and address, and
commit again:

.. code-block:: console

   git config user.name "Your Name"
   git config user.email "you@example.org"

Set up the docs
---------------

In the project folder, run ``scmd quickstart``:

.. code-block:: console

   uv run --group docs scmd quickstart

``uv run --group docs`` runs the command in the project's :term:`virtual
environment`, where uv installed it. uv keeps ``scmd`` and ``sphinx-build``
there and not on :term:`PATH`, so the shell does not find them alone. Write
``uv run --group docs`` in front of each ``scmd`` or ``sphinx-build``
command of these docs; the make files that quickstart writes do it for you.

It asks a few questions, each with a default that it found in the project;
press Enter to take one. When the project has a ``docs`` folder already,
with other files in it, the question of the Sphinx source directory has no
default: type another name, such as ``sphinx-docs``, and write it in place
of ``docs`` in the commands below. Then it writes the ``docs`` folder, with
``conf.py``, ``index.rst``, the make files and the first :term:`API pages
<API page>`, and prints a report that ends with the next steps.
:doc:`../user-guide/quickstart` says what each question means and what
each file holds.

Do the first step of the report: it installs the docs dependencies. When
quickstart did not add them itself, because git does not have
``pyproject.toml`` committed or the project has no git, the report starts
with a ``uv add`` line; run it first, as printed. Then:

.. code-block:: console

   uv lock
   uv sync --group docs

Build the site
--------------

Go into the docs folder, and build the HTML pages:

.. code-block:: console

   cd docs
   make html

On Windows, in ``cmd.exe`` and in PowerShell, write ``.\make.bat`` in place
of ``make``:

.. code-block:: console

   cd docs
   .\make.bat html

On macOS, the first ``make`` may ask to install the command line developer
tools, which have ``make``; let it, and run ``make html`` again. On Linux,
install ``make`` from your distribution's packages if the shell does not
find it.

The build ends with ``build succeeded`` and writes the site into
``_build/html``. Open its start page in your browser, with ``start
_build\html\index.html`` on Windows, ``open _build/html/index.html`` on
macOS or ``xdg-open _build/html/index.html`` on Linux.

A first build may print many warnings, some of them marked ``ERROR``. Such a
line does not stop the build, and the site is written all the same. The end
of the line says where it comes from:

* ``[docutils]``: the extension reads help text as
  :term:`reStructuredText`, and Docutils warns where a help text is not.
  Most often an indented block, such as a list of options, needs a blank
  comment line (``%``) before and after it. :doc:`../user-guide/help-text`
  says how help text is read, and Sphinx's `reStructuredText primer
  <https://www.sphinx-doc.org/en/master/usage/restructuredtext/basics.html>`_
  what the markup asks for.
* ``[mat.…]``: a warning of the extension, which
  :doc:`../reference/warnings` explains, with what to change.

Edit ``index.rst`` or the help text of a MATLAB file, then run the build
again to see the change. The report's next steps go on with the strict build
for CI, which makes every warning an error; :doc:`../user-guide/quickstart`
explains them. :doc:`../user-guide/publishing` says how to put the site on
the web.

Read a page source
------------------

An ``.rst`` page holds text and :term:`markup`:

.. code-block:: rst

   My function
   ===========

   .. mat:autofunction:: times_two

   See :mat:func:`times_two` for the function.

The line under ``My function`` makes it a heading. The :term:`directive`
``mat:autofunction`` reads the :term:`help text` of ``times_two.m`` and shows
it with the function's :term:`signature`. The :term:`role` ``:mat:func:``
links to that description. Both belong to the ``mat`` :term:`domain` of this
extension. The file must lie in a folder that ``conf.py`` lists, on the
:term:`search path` in :confval:`matlab_src_search_path` or off it in
:confval:`matlab_src_off_path_folders` (:doc:`../user-guide/search-path`).

In the site that quickstart set up, the API pages describe ``times_two``
already, so these lines on another page warn ``mat.duplicate``. There, the
role alone links to the API page; or give the directive the option
``:no-index:`` in the line below it, and the role still links to the API page.

:doc:`../user-guide/auto-directives` shows the auto directive of each object
type, :doc:`../user-guide/directives-and-roles` the directives and roles
written by hand, and :doc:`../user-guide/help-text` how help text is read.

.. _uv: https://docs.astral.sh/uv/
