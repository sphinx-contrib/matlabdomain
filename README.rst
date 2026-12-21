sphinxcontrib-matlabdomain
==========================

|tests| |docs| |pypi|

.. |tests| image:: https://github.com/sphinx-contrib/matlabdomain/actions/workflows/tests.yml/badge.svg
   :target: https://github.com/sphinx-contrib/matlabdomain/actions/workflows/tests.yml
   :alt: Tests

.. |docs| image:: https://readthedocs.org/projects/sphinxcontrib-matlabdomain/badge/?version=latest
   :target: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/
   :alt: Documentation status

.. |pypi| image:: https://img.shields.io/pypi/v/sphinxcontrib-matlabdomain.svg
   :target: https://pypi.org/project/sphinxcontrib-matlabdomain/
   :alt: PyPI

**sphinxcontrib-matlabdomain** is a `Sphinx`_ extension that documents MATLAB
code.

* It adds a Sphinx domain, ``mat``. Its directives describe MATLAB objects
  (functions, classes and their members, scripts, App Designer apps, folders
  and namespaces) on a page, and its roles link to them.
* Its auto directives, such as ``mat:autofunction`` and ``mat:autoclass``,
  document a file from its code, as Sphinx's autodoc does for Python: they
  read its signature and its help text, the comment block that MATLAB's
  ``help`` shows, as reStructuredText.
* The command ``scmd`` sets up the docs of a project, writes its API pages
  and installs agent skills for coding agents.

It can also render reST and Markdown files kept next to the code, give every
object documented in an HTML build a stable address, and check the help text
in CI. The documentation is on `Read the Docs`_.

Install
-------

.. code-block:: console

   $ pip install sphinxcontrib-matlabdomain

It needs Python 3.11 or later and Sphinx 8.0 or later. It reads MATLAB code
with tree-sitter and pins ``tree-sitter`` 0.27.0 and ``tree-sitter-matlab``
1.3.4 exactly, so install it in an environment that does not need other
versions of them. The install also gives the command ``scmd``, also named
``sphinxcontrib-matlabdomain``.

Markdown sidecar docs (Markdown files next to the code) need the
``markdown`` extra, which installs myst-parser, and ``myst_parser`` in
``extensions``:

.. code-block:: console

   $ pip install "sphinxcontrib-matlabdomain[markdown]"

Start a project
---------------

For a MATLAB project that has no docs, run ``scmd quickstart`` in the
project root:

.. code-block:: console

   $ cd my-toolbox
   $ scmd quickstart -n
   $ scmd quickstart

It asks one question for each choice, with what it found in the project as
the default; press Enter to take it. It writes a docs folder (``docs``, with
``conf.py``, ``index.rst``, ``Makefile`` and ``make.bat``) and the first API
pages, adds the docs dependencies and the lines for git (or prints them, where
it cannot add them), and prints a report with the next steps. ``-n`` shows
what a run would do and writes no docs. It never changes the project's MATLAB
code and never commits.

Then install the docs dependencies as the report says, and build in the docs
folder with ``make html``. See `Setting up documentation`_.

conf.py by hand
---------------

.. code-block:: python

   extensions = ["sphinxcontrib.matlab"]
   matlab_src_code_project_root = "../src"
   matlab_version = "R2025b"

* ``matlab_src_code_project_root`` names the folder of the MATLAB code. A
  relative path is relative to the Sphinx source folder, which is the folder
  of ``conf.py`` unless ``sphinx-build -c`` names another one. Without it the
  build reads no MATLAB file.
* ``matlab_version`` is the MATLAB release the code is for, R2024a or newer;
  the default is ``"R2026a"``.
* Every setting of the extension starts with ``matlab_``. A wrong
  ``matlab_*`` name, or a wrong value of a setting the build uses, stops the
  build with an error that says what to change.
* ``primary_domain = "mat"`` (optional) lets a page write ``autofunction``
  for ``mat:autofunction``. Leave it unset when the same docs also document
  Python code.

Loading the extension also loads ``sphinx.ext.autodoc``. Add
``sphinx.ext.napoleon`` to ``extensions`` to read Google and NumPy style
sections of help text. See `Loading the extension`_ and the
`Configuration values`_.

A page
------

Take the file ``src/+geom/area.m``:

.. code-block:: matlab

   function a = area(r)
   % AREA The area of a circle.
   %
   % :param r: The radius.
   % :returns: The area.
   a = pi * r.^2;
   end

Help text is reStructuredText, so a field list such as ``:param r:`` needs a
blank comment line before it. A page documents the function, and the class in
``src/+geom/Circle.m``, with auto directives, and links to them with roles:

.. code-block:: rst

   Geometry
   ========

   .. mat:autofunction:: geom.area

   .. mat:autoclass:: geom.Circle
      :members:

   :mat:func:`geom.area` gives the area of a :mat:class:`+geom/Circle.m`.

An auto directive or a role names a file by its MATLAB name (``geom.Circle``)
or by its path reference from the project root (``+geom/Circle.m``). There is
a role for each kind of object: ``:mat:func:``, ``:mat:class:``,
``:mat:meth:``, ``:mat:attr:``, ``:mat:scpt:``, ``:mat:folder:``,
``:mat:namespace:`` and more.

You need not write such pages for every file: ``scmd apidoc -c docs`` writes
the API pages, one for each namespace or folder with auto directives for its
files, from the settings in ``conf.py``. It needs
``matlab_src_code_project_root`` and ``matlab_apidoc_output_dir``, which names
the folder of the pages. See `Directives and roles`_, `Auto directives`_ and
`scmd apidoc`_.

Coming from 0.x
---------------

1.0 changes the settings, directives and names of 0.x. The main changes:

* ``matlab_src_dir`` is removed: set ``matlab_src_code_project_root`` and
  select files with ``matlab_src_include_patterns`` and
  ``matlab_src_exclude_patterns``. ``matlab_short_links`` and
  ``matlab_keep_package_prefix`` are removed too. A removed setting stops the
  build with an error that says what to use instead.
* ``mat:module``, ``mat:currentmodule``, ``mat:automodule`` and ``:mat:mod:``
  are replaced by folder and namespace forms: ``mat:folder``,
  ``mat:currentfolder``, ``mat:autofolder`` and ``:mat:folder:`` for a
  folder, and ``mat:namespace``, ``mat:autonamespace`` and
  ``:mat:namespace:`` for a ``+`` folder.
* The dotted names of 0.x are gone. Write a MATLAB name (``geom.Circle``) or
  a path reference (``+geom/Circle.m``), not ``target.subfolder.ClassFoo``
  or ``+geom.Circle``.
* Python 3.11 and Sphinx 8.0 are the oldest versions supported.

Every breaking change is in the 1.0.0 section of the `changelog`_. The agent
skill ``migrating-from-0x`` takes a coding agent, such as GitHub Copilot,
Claude or Codex, through the move; its scripts rewrite the directives, roles
and names of the pages and list what must change by hand. Copy the skills
into the project where the agent reads them: ``.github/skills`` (GitHub
Copilot, the default), ``.claude/skills`` (Claude) or ``.agents/skills``
(Codex):

.. code-block:: console

   $ scmd skills install
   $ scmd skills install migrating-from-0x -d .claude/skills

See `Agent skills`_. The docs of 0.x stay in the ``README.rst`` of the 0.x
releases on PyPI, such as `0.22.1`_.

Documentation
-------------

The documentation of 1.0 is on `Read the Docs`_:

* `Setting up documentation`_ with ``scmd quickstart``
* `Loading the extension`_ and building
* `Directives and roles`_ and `Auto directives`_
* `Help text`_: how help text is read and linked
* `Sidecar docs`_: reST and Markdown files next to the code
* `scmd apidoc`_: the API pages of a project
* `The API check`_: help text checked in CI
* `Agent skills`_
* `Configuration values`_
* The `changelog`_

Report a bug or ask a question in the `issues`_.

Users
-----

* `Cantera <http://cantera.github.io/docs/sphinx/html/compiling/dependencies.html?highlight=matlabdomain>`_
* `CoSMo MVPA <http://cosmomvpa.org/download.html?highlight=matlabdomain#developers>`_
* `The Cobra Toolbox <https://opencobra.github.io/cobratoolbox/stable/index.html#>`_
* `The RepLAB Toolbox <https://replab.github.io/replab>`_

Citation
--------

.. image:: https://zenodo.org/badge/105161090.svg
   :target: https://zenodo.org/badge/latestdoi/105161090
   :alt: DOI

To cite the extension, use `CITATION.bib`_.

.. _Sphinx: https://www.sphinx-doc.org/
.. _Read the Docs: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/
.. _Setting up documentation: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/quickstart.html
.. _Loading the extension: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/building.html
.. _Directives and roles: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/directives-and-roles.html
.. _Auto directives: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/auto-directives.html
.. _Help text: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/help-text.html
.. _Sidecar docs: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/sidecars.html
.. _scmd apidoc: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/apidoc.html
.. _The API check: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/api-check.html
.. _Agent skills: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/user-guide/skills.html
.. _Configuration values: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/reference/configuration.html
.. _changelog: https://sphinxcontrib-matlabdomain.readthedocs.io/en/latest/CHANGES.html
.. _0.22.1: https://pypi.org/project/sphinxcontrib-matlabdomain/0.22.1/
.. _issues: https://github.com/sphinx-contrib/matlabdomain/issues
.. _CITATION.bib: https://github.com/sphinx-contrib/matlabdomain/blob/master/CITATION.bib
