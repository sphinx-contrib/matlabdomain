sphinxcontrib-matlabdomain
==========================

**sphinxcontrib-matlabdomain** is a `Sphinx`_ extension that documents MATLAB
code: a ``mat`` domain with directives and roles for MATLAB objects, and auto
directives that read the help text of MATLAB files.

To set up the docs of a project, start with :doc:`user-guide/quickstart`. To
move a project from 0.x, read the breaking changes in :doc:`CHANGES` and give a
coding agent the skill ``migrating-from-0x`` (:doc:`user-guide/skills`). The
docs of 0.x are in the ``README.rst`` of the 0.x releases on `PyPI`_.

.. toctree::
   :maxdepth: 2
   :caption: User guide

   user-guide/quickstart
   user-guide/building
   user-guide/directives-and-roles
   user-guide/auto-directives
   user-guide/help-text
   user-guide/sidecars
   user-guide/stable-addresses
   user-guide/apidoc
   user-guide/api-check
   user-guide/skills

.. toctree::
   :maxdepth: 2
   :caption: Reference

   reference/configuration
   reference/warnings
   reference/known-issues

.. toctree::
   :maxdepth: 2
   :caption: Developer guide

   developer-guide/architecture
   developer-guide/before-you-push

.. toctree::
   :maxdepth: 1
   :caption: Changes

   CHANGES

.. _Sphinx: https://www.sphinx-doc.org/
.. _PyPI: https://pypi.org/project/sphinxcontrib-matlabdomain/
