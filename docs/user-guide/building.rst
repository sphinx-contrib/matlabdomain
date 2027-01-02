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

A relative path is relative to the :term:`Sphinx source directory`, the
folder of the pages, also when ``sphinx-build --conf-dir`` reads ``conf.py``
from another folder. ``matlab_src_search_path`` has the folders of the code, as on
MATLAB's search path; ``"/"`` is the project root itself, and each subfolder with
code needs an entry too (:doc:`search-path`). :doc:`../reference/configuration` lists every setting. Loading
the extension also loads ``sphinx.ext.autodoc``.

Build as usual. In the docs folder, ``-M html`` writes the HTML into
``_build/html``, the :term:`output directory`, and the doctrees into
``_build/doctrees``, the :term:`doctree directory`, beside it and outside what
is published:

.. code-block:: console

   $ sphinx-build -M html . _build

In a uv project, such as the one that :doc:`quickstart` sets up, put ``uv run
--group docs`` in front of each command of this page.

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

.. _what-is-read-again:

What is read again
------------------

A second build into the same folders reads only the pages that an edit
changes. What the pages show of the MATLAB code is still what a full build
gives, links to it included: no edit needs ``-E``, the option of
``sphinx-build`` that reads every page again.

A build reads a page again when:

* the page itself changed;
* an auto directive on it shows a file that changed: the file it names, a
  method file of a class folder, or a superclass, direct or not, of a class whose
  members it shows;
* it describes a member by hand and the file of the class or of a superclass
  changed, since the class may have gained or lost the member. A description of a
  whole file
  written by hand shows nothing of the file, so an edit of the file alone does
  not read the page again;
* it renders a sidecar doc that changed;
* it links to a member of a class, such as ``Boiler.drain``, or has a link in the
  content of a class, and the file of the class or of a superclass changed, since
  only the code says which members a class inherits;
* it looked a name up (a hand-written signature, a folder argument, the path of
  a sidecar doc, a link to a member), and a file, a folder or a sidecar doc was
  added, removed or became another kind of object, since the name might now find
  something else;
* it shows a file or a sidecar doc that could not be read.

A page that links to other MATLAB objects is not read again for them, but written
again: when a description moves to another page, or is added or removed, and
when a name finds another file or a link shows another title.

The titles of pages and sections are Sphinx's own, in every Sphinx project.
When one changes, or a page is removed, other pages can keep the old title or
link in their navigation and in ``:doc:`` and ``:ref:`` links until they are
written again. ``sphinx-build -a`` writes every page and reads none again for
it. The old HTML file of a page that is removed stays in the output folder,
and so does that of the folder index once no folder is described. Only the
HTML of an API page is removed (:confval:`matlab_apidoc_output_dir`).

.. rubric:: Seeing every warning again

The warnings of the MATLAB files, such as ``mat.parse_error``, and
``mat.duplicate`` are given in every build. The warnings of a directive or a
role, such as ``mat.not_found`` and ``mat.undescribed``, are given when their
page is read or written, as Sphinx gives its own. So a second build that reads
and writes no page gives none of them, and passes with ``-W``.

To see them all again, build with ``-E``. That is what it is for:

* **CI that keeps the doctrees** between runs: give the build with ``-W`` also
  ``-E``, or start without the old doctrees.
* **The API check and the HTML build on one doctree folder**
  (:doc:`api-check`): the second of the two reads no page that the first one
  read, and does not repeat its warnings. When the check runs first, without
  ``-W``, a warning of a page stops neither. Give the check ``-W`` too, build
  the HTML into another build folder, so that it has its own doctrees, or give
  the HTML build ``-E``.

.. _rebuilding-as-you-edit:

Rebuilding as you edit
----------------------

`sphinx-autobuild <https://github.com/sphinx-doc/sphinx-autobuild>`_ builds
the site, serves it at http://127.0.0.1:8000, and builds again, as a second
build (:ref:`what-is-read-again`), each time a file changes. It is what
``make livehtml`` of :doc:`quickstart` runs. For a project whose
:term:`Sphinx source directory` is ``docs``, run it from the project root:

.. code-block:: console

   $ sphinx-autobuild -M html docs docs/_build --watch . --ignore "*/.venv/*" --ignore "*/.git/*"

It writes the HTML into the output directory ``docs/_build/html``, which it
serves, and the doctrees into the doctree directory ``docs/_build/doctrees``.
It watches the Sphinx source directory; ``--watch .`` adds the project root,
so that an edit of a ``.m`` file builds again too. Without ``--watch``, an
edited ``.m`` file outside ``docs`` rebuilds nothing. The two ``--ignore``
leave out the :term:`virtual environment` and the folder of git.

.. warning::

   ``-M`` must be the first argument that goes to Sphinx. The options of
   ``sphinx-autobuild`` itself, such as ``--port`` and ``--watch``, may come
   before it; those of Sphinx and the folders may not. After them, Sphinx
   refuses ``-M`` (``unrecognized arguments: -M``), yet the server starts and
   shows an empty page or a 404 at http://127.0.0.1:8000.

With ``--builder html`` in place of ``-M``, name the output directory and the
doctree directory:

.. code-block:: console

   $ sphinx-autobuild --builder html --doctree-dir docs/_build/doctrees docs docs/_build/html --watch . --ignore "*/.venv/*" --ignore "*/.git/*"

Without ``--doctree-dir``, the doctrees go into ``.doctrees`` in the output
directory, and a tool that publishes that folder publishes them too
(:doc:`publishing`).

``sphinx-autobuild`` builds the pages; it does not write the :term:`API pages
<API page>`. When a file, a folder or a namespace is added, removed or
renamed, run ``scmd apidoc docs`` (``make apidoc`` in the docs folder): a
running ``sphinx-autobuild`` then builds again with the new pages.

.. _a-wrong-setting:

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
