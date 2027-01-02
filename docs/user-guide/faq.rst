Frequently asked questions
==========================

Why does Sphinx say that it cannot find ``docs/docs``?
------------------------------------------------------

``sphinx-build`` and ``scmd apidoc`` read the folders that a command names
from the folder that the terminal is in. A command that names ``docs`` runs
in the project folder, the one above ``docs``. Run from inside ``docs``, it
looks for a ``docs`` folder in there, and Sphinx stops with:

.. code-block:: text

   sphinx.errors.ApplicationError: Cannot find source directory (.../docs/docs)

Sphinx 8.2 and later print the message at the end of a long report, which
is no crash either (see the next question). ``scmd apidoc docs`` says
``the Sphinx source directory 'docs' is not a folder.`` in that case.

Run the command from the project folder:

.. code-block:: console

   $ sphinx-build -M html docs docs/_build

or, from the ``docs`` folder, name the folders from there:

.. code-block:: console

   $ sphinx-build -M html . _build

The make files of :doc:`quickstart` run in the ``docs`` folder, so ``make
html`` and ``.\make.bat html`` work there, and only there.

In a uv project, such as the one that the
:doc:`../getting-started/sphinx-primer` sets up, the shell finds
``sphinx-build`` and ``scmd`` only through ``uv run``: write ``uv run
--group docs`` in front of each command, as in ``uv run --group docs
sphinx-build -M html . _build``.

Why does a wrong setting look like a crash?
-------------------------------------------

It is not one. A wrong ``matlab_*`` name or value stops the build with a
``ConfigError`` that says what to change, and Sphinx 8.2 and later print it
inside the report that they print for every error that stops a build.
:ref:`a-wrong-setting` shows where the message is in that report.

Why does a second build show no warnings?
-----------------------------------------

A second build into the same folders reads and writes only the pages that an
edit changes, and the warnings of a directive or a role come when its page is
read or written. :ref:`what-is-read-again` says which warnings come back in
every build, and when to build with ``-E``.
