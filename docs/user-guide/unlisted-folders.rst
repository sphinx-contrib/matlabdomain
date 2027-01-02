Folders in no list: ``scmd unlisted-folders``
=============================================

A folder of MATLAB code that is in neither :confval:`matlab_src_search_path`
nor :confval:`matlab_src_off_path_folders` is not documented, and nothing warns
about it (:doc:`search-path`). ``scmd unlisted-folders`` finds such folders. It
reads ``conf.py``, looks at every folder below
:confval:`matlab_src_code_project_root`, and prints each folder that holds
MATLAB code and is in no list, as a line to paste into one of the lists:

.. code-block:: console

   $ scmd unlisted-folders docs
       "/examples/basic/",
       "/legacy/",
   scmd unlisted-folders: 2 folders in no list; paste the lines into matlab_src_search_path or matlab_src_off_path_folders in docs/conf.py.

The argument is the :term:`Sphinx source directory`, where the relative
paths of the ``matlab_*`` settings start, as in a build. ``conf.py`` is read from there,
unless ``--conf-dir`` names another :term:`configuration directory`, as for
``sphinx-build``. The command needs no MATLAB and writes nothing, and no
build runs it.

Which folders it prints
-----------------------

A folder is printed when it holds a file that the extension documents, a
``.m`` or ``.mlapp`` file, that no listed folder brings. So:

* the ``+``, ``@`` and ``private`` folders of a listed folder are never
  printed: the listed folder brings them;
* a plain folder below one of them, such as ``/tools/+geom/data/``, is printed
  when it holds code, since no listed folder brings it;
* a folder with no MATLAB code, such as one of text files, is not printed;
* a folder of :doc:`sidecar docs <sidecars>` only, such as ``/guides/`` with
  ``intro.md``, is printed when :confval:`matlab_src_sidecar_suffixes` has
  their suffix: listing it brings them into the build;
* nothing that :confval:`matlab_src_exclude_patterns` matches is printed, by
  default ``node_modules`` too, nor anything below a folder whose name starts
  with ``.``, nor Sphinx's output folders;
* a ``resources`` folder, which MATLAB refuses on its path, is not printed: no
  list can hold it;
* a folder below a class folder, such as ``/tools/@Shape/helpers/``, is
  printed when :confval:`matlab_version` is R2026a or later only when it holds
  a ``+`` or ``@`` folder with code that MATLAB can call, such as
  ``/tools/@Shape/helpers/+ns/``:
  from that release MATLAB calls none of the files directly in it, or in its
  ``private`` folder, but it calls the code of its ``+`` and ``@`` folders, as
  ``ns.x10``. A sidecar doc there does not count. A class file directly in
  such a ``+`` folder counts, though MATLAB cannot call it: the command reads
  no file, so it cannot tell a class from a function. Once the folder is
  listed, the build warns ``mat.not_callable`` for the class and says what to
  change. Before R2026a the folder is printed when it holds code, or sidecar
  docs whose suffix is set.

The folders come in the order of their names, as ``genpath`` gives them. That
order is right for :confval:`matlab_src_off_path_folders`. For
:confval:`matlab_src_search_path` the order decides which of two files of one
name a name finds; put the lines where MATLAB's path has the folders
(:ref:`export-the-search-path`).

Writing the first lists
-----------------------

For a new project, write an empty list into ``conf.py`` first, since the
command needs the setting:

.. code-block:: python

   matlab_src_code_project_root = "../src"
   matlab_src_search_path = []

Then run the command, and paste each line into the list it belongs to: the
folders on MATLAB's path into :confval:`matlab_src_search_path`, the others,
such as examples and tests, into :confval:`matlab_src_off_path_folders`. When
the lists are complete, the command prints nothing and exits with 0.

The lines are those that the MATLAB code of :ref:`export-the-search-path`
prints, so the two can be mixed, and a long list can be kept in a text file
(:ref:`search-path-long-list`): ``scmd unlisted-folders docs > folders.txt``
writes only the lines to the file. In Windows PowerShell 5.1, ``>`` writes
UTF-16, which that recipe cannot read; let ``cmd`` write the file instead, with
``cmd /c "scmd unlisted-folders docs > folders.txt"``. A name that the output's encoding cannot
hold, such as a Chinese name written to a file or a pipe on Windows, is
written with Python's escapes (``\u8cc7``), which read back as the name in a
list of ``conf.py``. For a text file,
set ``PYTHONUTF8=1`` first, so the names are written as they are.

A check in CI
-------------

The exit code is 0 when every folder of MATLAB code is in a list, 1 when the
command prints some or a folder cannot be read, and 2 for an error, such as a
``conf.py`` that cannot be read or a wrong value. So a CI job fails when a new
folder was not added, and when it cannot see a folder: the folders below it
could be in no list. Make such a folder readable, or put it into
:confval:`matlab_src_exclude_patterns`; the command names it:

.. code-block:: text

   scmd unlisted-folders: /closed/ cannot be read, so the folders below it are not known; make it readable, or exclude it in matlab_src_exclude_patterns.

In GitHub Actions:

.. code-block:: yaml

   - name: Every folder of MATLAB code is in a list
     run: scmd unlisted-folders docs

A folder that the docs should leave out goes into
:confval:`matlab_src_exclude_patterns`, which the command reads too.

The command prints its warnings as a build does: a listed folder that does not
exist, a folder that cannot be read. ``suppress_warnings`` in ``conf.py``
hides them. A warning does not change the exit code; the line that names a
folder that cannot be read is no warning, and stays.

Reference
---------

.. code-block:: text

   scmd unlisted-folders [-h] [-V] [-c CONFIGURATION_DIRECTORY]
                         SPHINX_SOURCE_DIRECTORY

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Argument or option
     - Meaning
   * - ``SPHINX_SOURCE_DIRECTORY``
     - The Sphinx source directory, where the pages are; required, as for
       ``sphinx-build``. Run inside ``docs``, it is ``.``.
   * - ``-c CONFIGURATION_DIRECTORY``, ``--conf-dir CONFIGURATION_DIRECTORY``
     - The configuration directory, where ``conf.py`` is. The default is the
       Sphinx source directory.
   * - ``-V``, ``--version``
     - Print ``scmd unlisted-folders`` and the version.

Every setting comes from ``conf.py``:
:confval:`matlab_src_code_project_root` and
:confval:`matlab_src_search_path` are required, and the other ``matlab_src_*``
settings are read as a build reads them. A wrong value of one of them stops
the command with exit code 2, as it stops a build. A wrong value of a setting
that only a build uses is a warning.
