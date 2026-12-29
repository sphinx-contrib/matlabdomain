sphinxcontrib-matlabdomain
==========================

**sphinxcontrib-matlabdomain** is a `Sphinx`_ extension that documents MATLAB
code: a ``mat`` domain with directives and roles for MATLAB objects, and auto
directives that read the help text of MATLAB files.

.. note::

   These are the docs of version 1.0, which is being built. The pages of each
   part arrive with the code they describe. So far a build checks the
   settings and reads the project, pages describe MATLAB objects and link
   to them with directives and roles, and the auto directives of functions,
   scripts, plain files, apps, classes, folders and namespaces read their help
   text, and sidecar docs are rendered into pages, ``scmd apidoc`` writes the API
   pages of a project, and ``scmd quickstart`` sets up its docs. The docs of 0.x are in
   the ``README.rst`` of the 0.x releases on `PyPI`_.

.. toctree::
   :maxdepth: 2
   :caption: Getting started

   getting-started/installation
   getting-started/sphinx-primer

.. toctree::
   :maxdepth: 2
   :caption: User guide

   user-guide/quickstart
   user-guide/building
   user-guide/search-path
   user-guide/unlisted-folders
   user-guide/directives-and-roles
   user-guide/auto-directives
   user-guide/help-text
   user-guide/sidecars
   user-guide/stable-addresses
   user-guide/apidoc
   user-guide/api-check
   user-guide/large-projects
   user-guide/projects-and-versions
   user-guide/publishing
   user-guide/skills
   user-guide/differences-from-matlab
   user-guide/faq

.. toctree::
   :maxdepth: 2
   :caption: Reference

   reference/configuration
   reference/glossary
   reference/warnings
   reference/known-issues

.. toctree::
   :maxdepth: 2
   :caption: Developer guide

   developer-guide/architecture
   developer-guide/roadmap

.. toctree::
   :maxdepth: 1
   :caption: Changes

   CHANGES

.. _Sphinx: https://www.sphinx-doc.org/
.. _PyPI: https://pypi.org/project/sphinxcontrib-matlabdomain/
