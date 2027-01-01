Several projects and versions
=============================

One build documents one project: the MATLAB code below one
:confval:`matlab_src_code_project_root`. Several projects, or several
versions of one project, are several builds. This page shows how to set them
up, link them and search them together, and what two common
:term:`extensions <extension>` for it do and do not do.

What was tried, on 2026-12-29, with ``scmd apidoc`` pages and ``-n -W``
builds, on Linux with Python 3.13, Sphinx 8.2.3 and Sphinx 9.2.0:

.. list-table::
   :header-rows: 1
   :widths: 40 15 45

   * - Setup
     - Result
     - Notes
   * - One build per project, linked with intersphinx
     - works
     - The way to document several projects.
   * - `sphinx-multiproject`_ 1.0.0, the settings in its ``config`` option
     - works
     - The same output as one build per project.
   * - sphinx-multiproject 1.0.0, the settings in ``<project>/conf.py``
     - Sphinx 8 only
     - Its default. On Sphinx 9 it stops in sphinx-multiproject.
       Fixed in its repository on 2026-12-15 (`sphinx-multiproject#12`_),
       in no release yet.
   * - One search over several projects
     - with a tool
     - Neither Sphinx nor these extensions do it; `Pagefind`_ 1.6.0 does
       (below).
   * - `sphinx-multiversion`_ 0.2.4 on Sphinx 8.2
     - works
     - When the commit of each version has its API pages (below).
   * - sphinx-multiversion 0.2.4 on Sphinx 9
     - fails
     - It stops in sphinx-multiversion (``Config.read()``);
       `sphinx-multiversion#201`_ was open on 2026-12-29.

Windows and macOS were not tried.

Several projects
----------------

Give each project a :term:`Sphinx source directory` of its own, with its own
``conf.py``. The settings they share can be in a module that each ``conf.py``
imports:

.. code-block:: text

   docs/
     shared_conf.py        # extensions, theme, ...
     alpha/conf.py         # from shared_conf import *; project = "Alpha"
     alpha/index.rst
     beta/conf.py
     beta/index.rst
   alpha/src/              # Alpha's MATLAB code
   beta/src/

.. code-block:: python

   # docs/shared_conf.py
   extensions = ["sphinxcontrib.matlab", "sphinx.ext.intersphinx"]
   matlab_src_search_path = ["/"]
   matlab_apidoc_output_dir = "api"

.. code-block:: python

   # docs/alpha/conf.py
   import sys
   from pathlib import Path

   sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
   from shared_conf import *

   project = "Alpha"
   matlab_src_code_project_root = "../../alpha/src"

A relative path of a project's settings, such as
:confval:`matlab_src_code_project_root`, starts at that project's Sphinx
source folder, ``docs/alpha``. Each project lists its own
:confval:`matlab_src_search_path` where its code needs more folders than
``"/"``.

Write the API pages and build each project into a build folder of its own:

.. code-block:: console

   $ scmd apidoc --conf-dir docs/alpha
   $ sphinx-build -M html docs/alpha docs/_build/alpha
   $ scmd apidoc --conf-dir docs/beta
   $ sphinx-build -M html docs/beta docs/_build/beta

The projects may have the same path references, MATLAB names, page names
and sidecar images: each build has its own index of the code, its own
:term:`environment`, :term:`inventory` and images. A build of one project
does not touch the other. Do not build two projects into one build folder.

Links between projects
~~~~~~~~~~~~~~~~~~~~~~

Use ``sphinx.ext.intersphinx``. When the sites are published side by side,
as ``site/alpha/`` and ``site/beta/``, Beta's ``conf.py`` can read the
:term:`inventory` of Alpha's last build, and link to Alpha's pages by a
relative address:

.. code-block:: python

   intersphinx_mapping = {
       "alpha": ("../alpha/", "../_build/alpha/html/objects.inv"),
   }

The path of the inventory starts at Beta's Sphinx source folder, and the
address at the root of Beta's site; a link from a page in a subfolder gets
the ``../`` it needs. A :term:`role` finds an object of its own project
first, so a path reference that both projects have links within Beta. Name
the other project to link there:

.. code-block:: rst

   :mat:func:`/+shared/compute.m` is Beta's.
   :external+alpha:mat:func:`/+shared/compute.m` is Alpha's.

Build the project that the other links to first. :ref:`links-into-other-projects`
says how a role looks a name up in another project.

sphinx-multiproject
~~~~~~~~~~~~~~~~~~~

`sphinx-multiproject`_ is made for Read the Docs, where a repository has one
configuration: one ``conf.py`` serves several projects, and the environment
variable ``PROJECT`` picks the one to build. It does not merge the projects:
each build still has one Sphinx source folder, which it moves to
``docs/<project>`` while ``conf.py`` stays in ``docs``, and one search
index. Outside Read the Docs, its own documentation says that you probably
do not need it, and shares settings without it, as the layout above does.

Its default reads the settings of a project from ``<project>/conf.py``. With
release 1.0.0 that fails on Sphinx 9 (``'str' object has no attribute
'parent'``). On Sphinx 8, and with the fix of its repository, that file must
not set ``extensions`` or the other values that Sphinx reads before it loads
the extensions, so it cannot build on its own as well. Give the settings in
its ``config`` option instead, taken from the project's own ``conf.py``, which
``scmd apidoc --conf-dir docs/<project>`` reads:

.. code-block:: python

   # docs/conf.py
   import runpy
   from pathlib import Path

   _here = Path(__file__).resolve().parent


   def _values(name):
       conf = runpy.run_path(str(_here / name / "conf.py"))
       return {
           key: value
           for key, value in conf.items()
           if key in ("project", "intersphinx_mapping") or key.startswith("matlab_")
       }


   extensions = ["sphinxcontrib.matlab", "sphinx.ext.intersphinx", "multiproject"]
   multiproject_projects = {
       name: {"use_config_file": False, "config": _values(name)}
       for name in ("alpha", "beta")
   }

.. code-block:: console

   $ PROJECT=alpha sphinx-build -M html docs docs/_build/alpha

On Windows, set ``PROJECT`` first: ``set PROJECT=alpha`` in ``cmd.exe``, or
``$env:PROJECT = "alpha"`` in PowerShell. The relative paths of a project's
settings start at ``docs/alpha``, as in the layout above; the
``templates_path`` and ``html_static_path`` of ``docs/conf.py`` start at
``docs``.

Searching several projects
~~~~~~~~~~~~~~~~~~~~~~~~~~

The search of a Sphinx site covers that site. Intersphinx links projects but
does not join their searches, and neither extension on this page does. One
search over several projects needs a tool that indexes the published HTML,
such as `Pagefind`_, which is no dependency of this extension:

#. Build every project from an empty build folder: an incremental build
   keeps the HTML of a page that is gone (:ref:`what-is-read-again`), and
   the search would still find it.
#. Copy the HTML folders side by side, ``site/alpha/`` and ``site/beta/``,
   but leave out the ``mat`` folder and the ``404.html`` of each. They are
   the files of the :doc:`stable addresses <stable-addresses>`, which only
   lead on to the pages; indexed, each would be a result of its own, a
   ``mat`` file with the object's name as its whole text and ``404.html``
   as "Page not found".
#. Index them, with the package ``pagefind[bin]``:

   .. code-block:: console

      $ uv run --no-project --with "pagefind[bin]" python -m pagefind --site site

#. Copy each ``mat`` folder and ``404.html`` into its project's folder now:
   ``site/alpha/mat/``, ``site/alpha/404.html``, and the same for Beta.

#. Add a search page that loads ``pagefind/pagefind-ui.js`` from the
   ``site`` folder, as `Pagefind's documentation
   <https://pagefind.app/docs/>`_ shows.

Several versions
----------------

`sphinx-multiversion`_ builds the docs of each git branch and tag into a
folder of its own and gives the pages a list of the versions. It needs
Sphinx 8: release 0.2.4 stops on Sphinx 9 (``Config.read()``). How it works,
and what follows for this extension:

* It copies each version from git (``git archive``) into a temporary folder
  and builds it there. Only committed files are in the copy.
* It builds each version with the ``conf.py`` of the checkout that you run it
  in; only ``version``, ``release`` and ``rst_prolog`` come from the version.
  The ``matlab_*`` settings are the checkout's.
* A relative :confval:`matlab_src_code_project_root` starts at the Sphinx
  source folder, which is in the version's copy, so each version documents
  its own code. An absolute path, or one made from ``__file__`` in
  ``conf.py``, has every version document the checkout's code.

API pages for each version
~~~~~~~~~~~~~~~~~~~~~~~~~~

The API pages must be in the commit of each version. ``scmd apidoc`` run
once before ``sphinx-multiversion`` does not help: pages that are not
committed are not copied, so no version gets them. Two ways work:

* Commit the API pages, and keep them up to date with ``scmd apidoc
  --check`` in CI, as :doc:`quickstart` sets up by default. Every tag then has
  its pages.
* Keep them out of git, and add them in a clone that you throw away
  afterwards, before the build. These are commands of ``sh``, as bash and zsh
  run them, for a docs folder ``docs`` whose
  :confval:`matlab_apidoc_output_dir` is ``API``, as quickstart writes it:

  .. code-block:: console

     $ git clone . ../docs-build && cd ../docs-build
     $ cp docs/conf.py builds-conf.py     # the conf.py of the builds
     $ git checkout --detach v1.0
     $ cp builds-conf.py docs/conf.py     # write the pages with it
     $ scmd apidoc --conf-dir docs --quiet
     $ git checkout -- docs/conf.py       # keep the version's own
     $ git add -f docs/API && git commit -m "API pages"
     $ git tag -f v1.0
     ... the same for each version, and git branch -f for a branch ...
     $ git checkout main
     $ sphinx-multiversion docs ../site

  ``builds-conf.py`` is in no commit, so it stays while you check out the
  versions. The tags and branches of the clone then point at commits with the
  pages. Do not push them.

Each version then has its own pages, objects, :term:`inventory`, sidecar docs
and images: an object that one version has is in no other. The list of
versions links to the same page of another version, or to its start page when
that version does not have the page.

Notes:

* Each version's output folder has its :term:`doctrees <doctree>`, in
  ``.doctrees``. Leave them out when you publish (:doc:`publishing`).
* Give each option of ``sphinx-build`` its value in the same argument, such
  as ``-bdirhtml``: ``sphinx-multiversion docs ../site -b dirhtml`` stops
  with ``argument --builder/-b: expected one argument``.
* Every run builds every version from scratch.
* Its default ``smv_released_pattern``, ``^tags/.*$``, matches no tag, since
  the names it matches start with ``refs/``. Set
  ``smv_released_pattern = r"^refs/tags/.*$"``.

.. _sphinx-multiproject: https://github.com/readthedocs/sphinx-multiproject
.. _sphinx-multiproject#12: https://github.com/readthedocs/sphinx-multiproject/issues/12
.. _sphinx-multiversion: https://github.com/sphinx-contrib/multiversion
.. _sphinx-multiversion#201: https://github.com/sphinx-contrib/multiversion/issues/201
.. _Pagefind: https://pagefind.app/
