Loading the extension
=====================

.. note::

   This is a pre-release. A build checks the settings and reads the
   project, pages can describe objects and link to them with
   :doc:`directives-and-roles`, and :doc:`auto-directives` document
   functions, scripts, plain files, classes with their members, and the
   files of folders and namespaces, from their help text.

Add the extension to ``conf.py`` and name the folder of the MATLAB code:

.. code-block:: python

   extensions = ["sphinxcontrib.matlab"]
   matlab_src_code_project_root = "../src"
   matlab_src_search_path = ["/"]

A relative path is relative to the Sphinx source folder, the folder of
``conf.py``. ``matlab_src_search_path`` has the folders of the code, as on
MATLAB's search path; ``"/"`` is the project root itself, and each subfolder with
code needs an entry too (:doc:`search-path`). :doc:`../reference/configuration` lists every setting. Loading
the extension also loads ``sphinx.ext.autodoc``.

Build as usual, with the doctrees in a folder of their own, outside the
output:

.. code-block:: console

   $ sphinx-build -b html -d _build/doctrees . _build/html

What a build does
-----------------

#. It checks every ``matlab_*`` name and value (below).
#. It takes the files that the folders of :confval:`matlab_src_search_path` and
   :confval:`matlab_src_off_path_folders` bring, without those that
   :confval:`matlab_src_exclude_patterns` leaves out.
#. It reads each ``.m`` file far enough to classify it as a function, a
   class or a script, and gives it its MATLAB name, by the rules of
   :confval:`matlab_version`.
#. It reports what is wrong with the project: each warning once, with the
   file and the line (:doc:`../reference/warnings`).

It does this in every build, so a warning shows again in a build that
reads no page again. Without :confval:`matlab_src_code_project_root` the
build reads no MATLAB file.

The help text and the members of a file are read when an auto directive
documents it. A syntax error is reported then, at its line; a file that no
page documents is not read that far.

A wrong setting
---------------

A wrong ``matlab_*`` name or value stops the build with exit status 2 and a
``ConfigError`` that says what to change, for example::

   matlab_src_dir was removed: use matlab_src_code_project_root (relative to
   the Sphinx source directory) and list the folders to document in
   matlab_src_search_path and matlab_src_off_path_folders. Remove it from
   conf.py.

Sphinx 8.0 and 8.1 print it in two lines, ``Configuration error:`` and the
message. Sphinx 8.2 and later print it inside the report they print for
every error that stops a build, their own configuration errors included:
``Configuration error!``, the sections Versions, Last Messages, Loaded
Extensions and Traceback, and a request to report the error to Sphinx. The
message ends the Traceback section, after ``sphinx.errors.ConfigError:``, and
can have several lines. It is not a crash of the extension: correct
the setting and build again.
