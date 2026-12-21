Loading the extension
=====================

Add the extension to ``conf.py`` and name the folder of the MATLAB code:

.. code-block:: python

   extensions = ["sphinxcontrib.matlab"]
   matlab_src_code_project_root = "../src"

A relative path is relative to the Sphinx source folder, which is the folder
of ``conf.py`` unless ``sphinx-build -c`` names another one.
:doc:`../reference/configuration` lists every setting. Loading the extension
also loads ``sphinx.ext.autodoc``.

Build as usual, with the doctrees in a folder of their own, outside the
output:

.. code-block:: console

   $ sphinx-build -b html -d _build/doctrees . _build/html

What a build does
-----------------

#. It checks every ``matlab_*`` name and value (below).
#. It walks the project root and takes the files that
   :confval:`matlab_src_include_patterns` and
   :confval:`matlab_src_exclude_patterns` select.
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
page documents is not read that far, except by :doc:`api-check`, which reads
every file it checks.

A wrong setting
---------------

An unknown or removed ``matlab_*`` name, or a wrong value that this build
uses, stops the build with exit status 2 and a ``ConfigError`` that says what
to change. A wrong value that only another kind of build uses gives a
``mat.config`` warning instead, unless Sphinx itself warns about its type,
as for ``matlab_apidoc_group = 42``: then Sphinx's warning, which has no
subtype, is the only one, and ``suppress_warnings`` cannot name it (see
:doc:`../reference/configuration`). For example::

   matlab_src_dir was removed: use matlab_src_code_project_root (relative to
   the Sphinx source directory) and, to select files,
   matlab_src_include_patterns and matlab_src_exclude_patterns. Remove it
   from conf.py.

Sphinx 8.0 and 8.1 print it in two lines, ``Configuration error:`` and the
message. Sphinx 8.2 and later print it inside the report they print for
every error that stops a build, their own configuration errors included:
``Configuration error!``, the sections Versions, Last Messages, Loaded
Extensions and Traceback, and a request to report the error to Sphinx. The
message is the last line of the Traceback section, after
``sphinx.errors.ConfigError:``. It is not a crash of the extension: correct
the setting and build again.
