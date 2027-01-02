Publishing the site
===================

A site is published from its HTML folder, and from nothing else. The make
files that ``scmd quickstart`` writes build into ``_build/html`` of the docs
folder and keep the doctrees in ``_build/doctrees``, beside it. This page
gives the commands for GitHub Pages and the configuration for Read the Docs,
for a project whose docs folder is ``docs``.

A build of a MATLAB project needs no MATLAB: the extension reads the files
itself. It needs no checkout of the project's git submodules either: the
``conf.py`` that ``scmd quickstart`` writes reads their paths from
``.gitmodules`` and leaves them out of the docs.

``scmd quickstart`` writes no file for a pipeline and no ``.readthedocs.yaml``.
Where the site is published is your choice.

What is published
-----------------

Publish the HTML folder only, never the doctrees. They are the pickled pages
of the build, which a reader does not need. A build with ``-M``, as the make
files run it, keeps them out of the HTML folder. A build with ``--builder
html`` and no ``--doctree-dir`` puts them into the HTML folder, as
``.doctrees``, and a tool that publishes the folder publishes them too. The
same holds for ``sphinx-autobuild`` (:ref:`rebuilding-as-you-edit`).

Build from an empty output folder before you publish, so that the pages of
files that are gone are gone from the site too. In the docs folder:

.. code-block:: console

   $ make clean html SPHINXOPTS="-n -W"

On Windows, in ``cmd.exe``: ``set SPHINXOPTS=-n -W``, then ``.\make.bat clean``
and ``.\make.bat html``. In PowerShell, ``$env:SPHINXOPTS = "-n -W"`` takes the
place of ``set``. Then clear it, with ``set SPHINXOPTS=`` or ``Remove-Item
Env:SPHINXOPTS``. :doc:`quickstart` says why ``-n -W``.

GitHub Pages
------------

`ghp-import`_ writes the HTML folder to the branch ``gh-pages`` and pushes it.
Install it with ``uv tool install ghp-import``, or run it once as
``uvx ghp-import``. In the project root, after the build above:

.. code-block:: console

   $ ghp-import -n -p -f docs/_build/html

* ``-n`` adds a file ``.nojekyll``. GitHub Pages runs Jekyll on a site that is
  published from a branch, and Jekyll leaves out every file and folder whose
  name starts with ``_`` or ``.``. Without the file, the site has no
  ``_static`` folder, so no styles and no search, and no ``_images``.
  ``sphinx.ext.githubpages`` writes the same file in each HTML build.
* ``-p`` pushes the branch to the remote ``origin``; ``-r`` names another one.
* ``-f`` forces the push, so that the remote branch takes the new site even
  when its history differs from that of the local branch.

It copies the whole folder and leaves nothing out, a ``.doctrees``
folder in it included. Then, once, in the settings of the repository on
GitHub: Pages, "Deploy from a branch", the branch ``gh-pages`` and the folder
``/ (root)``. ``-c`` writes a ``CNAME`` file for a domain of your own.

Read the Docs
-------------

Read the Docs reads ``.readthedocs.yaml`` in the root of the repository. For a
project that installs its docs dependencies with uv, as the ``docs`` group of
its ``pyproject.toml``:

.. code-block:: yaml

   version: 2

   build:
     os: ubuntu-24.04
     tools:
       python: "3.13"
     jobs:
       create_environment:
         - asdf plugin add uv
         - asdf install uv latest
         - asdf global uv latest
         - UV_PROJECT_ENVIRONMENT=$READTHEDOCS_VIRTUALENV_PATH uv sync --no-default-groups --group docs
       install:
         - "true"

   sphinx:
     configuration: docs/conf.py
     fail_on_warning: true

uv installs the ``docs`` group into the environment from which Read the Docs
runs Sphinx; the step ``install`` then has nothing to do. Read the Docs keeps
the doctrees outside the folder it publishes. ``fail_on_warning`` fails the
build on each warning, as ``-W`` does. Read the Docs gives Sphinx no ``-n``: for
a warning on each link that does not resolve there too, set ``nitpicky = True``
in ``conf.py``.

For a project without uv, write the docs dependencies into a file of
requirements, ``docs/requirements.txt``: the packages of the ``pip install``
line that ``scmd quickstart`` printed, one on each line and without the double
quotes, which the line has for the shell. For a project with the theme Furo:

.. code-block:: text

   sphinx>=8.0
   sphinxcontrib-matlabdomain>=1.0
   furo
   sphinx-autobuild>=2024.9.19

Read the Docs installs them in its step ``install``:

.. code-block:: yaml

   version: 2

   build:
     os: ubuntu-24.04
     tools:
       python: "3.13"

   python:
     install:
       - requirements: docs/requirements.txt

   sphinx:
     configuration: docs/conf.py
     fail_on_warning: true

When the API pages are written in each build and not committed, write them
before the build. The step ``install`` comes before ``pre_build``, and the
environment of the build is on the ``PATH`` of the steps that follow, so
``scmd`` is found:

.. code-block:: yaml

   build:
     jobs:
       pre_build:
         - scmd apidoc docs --quiet

These lines go into the ``build`` of the file above: with uv beside
``create_environment`` and ``install``, without uv beside ``os`` and
``tools``. :doc:`apidoc` describes the command.

.. _ghp-import: https://github.com/c-w/ghp-import
