Checking the help text: ``matlab-api-check``
============================================

The builder ``matlab-api-check`` checks the help text of a MATLAB project:
that every public function, class, method and script has a first help line,
that the help names the inputs, outputs and name-value arguments, and that it
has an example. It also checks that each sidecar doc is on a page and that its
links and images exist. It writes two reports, logs each finding, and exits
with status 1 when the check fails, so it can guard the help text in CI.

.. code-block:: console

   $ sphinx-build -M matlab-api-check docs docs/_build
   ...
   /home/me/project/src/lerp.m:1: WARNING: [sphinxcontrib-matlabdomain] /lerp.m (lerp): has no example section in its help (such as "Example:") [example] [mat.api_check]
   /home/me/project/src/lerp.m:1: ERROR: [sphinxcontrib-matlabdomain] /lerp.m (lerp): has no inputs section in its help (such as "Inputs:"), and these inputs have no arguments-block comment: a, b, t [inputs] [mat.api_check]
   /home/me/project/src/lerp.m:1: ERROR: [sphinxcontrib-matlabdomain] /lerp.m (lerp): has no outputs section in its help (such as "Outputs:"), and these outputs have no arguments-block comment: y [outputs] [mat.api_check]
   build finished with problems, 3 warnings.

It writes no pages. ``-M`` puts the reports in ``docs/_build/matlab-api-check``
and the doctrees in ``docs/_build/doctrees``, where the HTML build of
``sphinx-build -M html docs docs/_build`` keeps them too.

How it runs
-----------

The check reads the pages as any build does, then checks every file of the
project, whether a page documents it or not. A page that has not changed is
not read again: run the check and the HTML build on one doctree folder, in
either order, and neither reads the other's pages a second time. After the
check, the next HTML build writes every page once.

A page that is not read again does not log its warnings again either. When
an HTML build with ``-W`` guards the pages in CI, :ref:`what-is-read-again`
says how to run the two so that no warning is missed.

A value of the check that is wrong, such as a rule that does not exist, stops
the check before it reads anything, with exit status 2, as for any wrong
setting (:doc:`building`). Another build warns once with ``mat.config`` and
goes on.

What it checks
--------------

The rules, their severities and what each wants are listed under
:confval:`matlab_api_check_rules`. A rule set to ``"error"`` fails the check;
one set to ``"warning"`` is logged and reported, and the check still passes.

Some files are counted but not checked:

* files that :confval:`matlab_api_check_ignore_patterns` matches, and the
  members it matches, such as ``/+pkg/Cls.m.helper``;
* hidden files: those ``:members:`` alone does not list, which are the files
  MATLAB reads by name, such as ``Contents.m``, and the
  :ref:`files MATLAB cannot call <files-matlab-cannot-call>`, and classes with
  the ``Hidden`` attribute;
* files that cannot be parsed, such as an app that is no zip container, and
  files that cannot be read;
* folders that cannot be read.

The last two fail the check: what the check could not see may be missing its
help. The text report names each of them, and the log has an error for each,
such as ``/apps/Broken.mlapp: is not parsed, so it is not checked
[not_parsed]``. The ignore patterns are asked first,
so a pattern for such a file, such as ``"/apps/Broken.mlapp"``, lets the check
pass; a folder that cannot be read fails it whatever the patterns.

A folder of :confval:`matlab_src_search_path` or
:confval:`matlab_src_off_path_folders` that does not exist fails the check too, and
the reports name it.

A method file of a class folder, such as ``/@Shape/area.m``, is checked as the
method it is, with the attributes that the class gives it.

The exit status
---------------

The last lines are Sphinx's own. Sphinx counts an error of the check among its
warnings.

.. list-table::
   :header-rows: 1
   :widths: 30 12 58

   * - The check
     - Status
     - The last lines
   * - passes, with no finding
     - 0
     - ``build succeeded.``, then ``The MATLAB API check passed; see
       <output folder>/api-check.txt.``
   * - passes, with warnings
     - 0
     - ``build succeeded, <n> warnings.``, then the same line
   * - fails
     - 1
     - ``build finished with problems, <n> warnings.``
   * - passes with warnings, and ``-W`` is given
     - 1
     - ``build finished with problems, <n> warnings (with warnings treated as
       errors).``
   * - a wrong value, or another error
     - 2
     - Sphinx's report of the error; no report is written

When the check runs, ``-W`` changes only the status: the reports are the
same. The check writes the reports before it logs anything. Sphinx 8.0 with
``-W`` and without ``--keep-going`` stops at the first warning, with status 2.
When that warning is a finding, the reports are written by then. When it comes
before the check, from the files of the project, such as a file that cannot be
parsed, or from a page, such as an unknown directive, the check has not run
and writes no report.

``suppress_warnings = ["mat.api_check"]`` hides the findings from the log; the
reports stay as they are, and a check that fails still exits with status 1.
``-W`` counts only the warnings that are logged, so a check with only warnings
then exits with status 0, though its reports list the warnings.

The reports
-----------

The output folder holds two files, in UTF-8 with LF line ends:

* ``api-check.txt``: one line for each file or folder that fails the check
  without a finding (``<path>: error: <reference>: is not parsed, so it is not
  checked [not_parsed]``), one line for each finding, in the form of a
  compiler warning (``<path>:<line>: <severity>: <reference> (<MATLAB name>):
  <message> [<rule>]``), then the counts: what was selected, checked and not
  checked, and the findings of each rule.
* ``api-check.json``: the same as data, with a ``summary`` and a list of
  ``findings``, for a tool or a CI report. It counts what is not checked, and
  names no file that was not.

Each finding of ``api-check.json`` has these keys:

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Key
     - Value
   * - ``reference``
     - The path reference of the file, the member or the sidecar doc.
   * - ``name``
     - Its MATLAB name, or ``null``.
   * - ``object_type``
     - What it is: ``function``, ``class``, ``script``, ``application``,
       ``method``, ``staticmethod``, ``attribute`` (a property), ``event`` or
       ``sidecar``.
   * - ``rule``, ``severity``
     - The rule, and ``error`` or ``warning``.
   * - ``line``
     - The line, or ``null`` for the whole file.
   * - ``message``
     - What is wrong.

``summary.checked`` counts by the same names, but a static method is counted
under ``method``, and ``attribute`` counts properties. The keys and values do
not change after 1.0.0.

.. code-block:: text

   /home/me/project/src/lerp.m:1: warning: /lerp.m (lerp): has no example section in its help (such as "Example:") [example]
   /home/me/project/src/lerp.m:1: error: /lerp.m (lerp): has no inputs section in its help (such as "Inputs:"), and these inputs have no arguments-block comment: a, b, t [inputs]
   /home/me/project/src/lerp.m:1: error: /lerp.m (lerp): has no outputs section in its help (such as "Outputs:"), and these outputs have no arguments-block comment: y [outputs]

   Checked: 2 functions, 0 classes, 0 methods, 0 properties, 0 events, 0 scripts, 0 apps, 0 sidecars
   Not checked: 0 ignored, 0 hidden, 0 unreadable, 0 not parsed
   Findings: 2 errors, 1 warnings
     description (error): 0 errors, 0 warnings
     ...

Checking some files
-------------------

To check only some files, such as those a change touched, list them in
``conf.py`` or in a file, as paths or glob patterns below
:confval:`matlab_src_code_project_root`, with or without a leading ``/``. A
folder ends with ``/`` and takes every file below it:

.. code-block:: python

   matlab_api_check_files = ["/utils/", "/+demo/area.m", "/x,y.m"]

In a list, a name with a comma needs nothing more. So does a line of the file
that :confval:`matlab_api_check_files_from` names, with one entry on each
line. The file is read from the working folder, so a pipeline can write the
list of changed files and give its name on the command line:

.. code-block:: console

   $ git -c core.quotePath=false diff --name-only --relative=src main > changed.txt
   $ sphinx-build -M matlab-api-check docs docs/_build -D matlab_api_check_files_from=changed.txt

``core.quotePath=false`` keeps git from writing a name with a character
outside ASCII in quotes and escapes, which the check cannot read. The file must
be UTF-8: in Windows PowerShell 5.1, ``>`` writes UTF-16, so pipe the list to
``Out-File -Encoding utf8 changed.txt`` instead.

An entry that selects no file fails the check, with the reason: the file does
not exist, is a folder without its ``/``, or is not a file the project
indexes; a pattern or a folder matches no file the project indexes; or
:confval:`matlab_src_code_project_root` is not set. A list of changed files may name files that were removed or that
are no MATLAB code; with
``-D matlab_api_check_ignore_unmatched=1`` such an entry is only reported.
Files and sidecar docs that are not selected are counted as not selected.

.. _api-check-command-line:

On the command line
~~~~~~~~~~~~~~~~~~~

``-D matlab_api_check_files=a.m,utils/`` gives the entries separated by
commas. In a name with a comma, write ``?`` for it, which stands for any one
character. In double quotes the option reaches Sphinx as it is written in every
shell: a POSIX shell, PowerShell and ``cmd.exe``.

.. code-block:: console
   :caption: Any shell

   $ sphinx-build -M matlab-api-check docs docs/_build -D "matlab_api_check_files=x?y.m,utils/"

The ``make.bat`` that ``sphinx-quickstart`` writes passes on only its first
argument and the variables ``SPHINXOPTS`` and ``O``: a ``-D`` after the
target is lost. Give the option in ``SPHINXOPTS``:

.. code-block:: doscon
   :caption: make.bat, from cmd.exe

   > set SPHINXOPTS=-D "matlab_api_check_files=x?y.m,utils/"
   > .\make.bat matlab-api-check

Another wrapper passes arguments in its own way. A list in ``conf.py``, or the
file of :confval:`matlab_api_check_files_from`, works the same everywhere.
