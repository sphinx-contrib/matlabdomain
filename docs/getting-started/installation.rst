Installation
============

The package is on PyPI as ``sphinxcontrib-matlabdomain``. A project that
:doc:`scmd quickstart <../user-guide/quickstart>` sets up gets it in its docs
dependencies, so most projects install it once to run that command, as the
:doc:`sphinx-primer` shows. To add it by hand, with `uv`_:

.. code-block:: console

   $ uv add --group docs "sphinxcontrib-matlabdomain>=1.0"

or with ``pip``, in the environment that runs Sphinx:

.. code-block:: console

   $ pip install "sphinxcontrib-matlabdomain>=1.0"

The ``>=1.0`` keeps out the 0.x releases, whose settings 1.0 does not take.
This installs :term:`Sphinx`, `tree-sitter <https://tree-sitter.github.io/>`_
and the MATLAB grammar for tree-sitter, which the :term:`extension` uses to
read MATLAB code. MATLAB itself is not needed.

For :doc:`sidecar docs <../user-guide/sidecars>` in Markdown, add the
``markdown`` extra, which installs `myst-parser
<https://myst-parser.readthedocs.io/>`_ 5.2 or a later 5.x release:
``uv add --group docs "sphinxcontrib-matlabdomain[markdown]>=1.0"``, or the
same requirement with ``pip install``.

Requirements
------------

* Python 3.11 or newer, the standard builds. The free-threaded builds are not
  supported: ``tree-sitter`` has no free-threaded wheel yet
  (`py-tree-sitter#458
  <https://github.com/tree-sitter/py-tree-sitter/issues/458>`_).
* :term:`Sphinx` 8.0 or newer.
* ``tree-sitter`` 0.27.0 and ``tree-sitter-matlab`` 1.3.6. They are pinned
  exactly, since both change what they read in minor releases; each new
  release is checked before the pins move.

The tests run each supported Python with the newest Sphinx on Linux and
Windows, and also Sphinx 8.0 and the newest 8.x. On macOS, the checks of a
pull request run Python 3.15, and a monthly run every supported Python. A
Python or Sphinx release newer than the tests may work already. A Python past
its end of life is not supported.

Path references and the patterns of the settings match with case on every
system. Where the output folder ignores case, as on Windows and macOS by
default, two names that differ only in case share one chooser page at their
:doc:`stable address <../user-guide/stable-addresses>`.

What gets installed
-------------------

* The :term:`extension` ``sphinxcontrib.matlab``, which ``conf.py`` names in
  ``extensions`` (:doc:`../user-guide/building`). It also loads
  ``sphinx.ext.autodoc``, whose settings the auto
  :term:`directives <directive>` read.
* The :term:`builder` ``matlab-api-check``, the API check, which audits how
  completely the help text documents the code (:doc:`../user-guide/api-check`).
* The command ``scmd``, also installed as ``sphinxcontrib-matlabdomain``:
  ``scmd quickstart`` sets up the docs (:doc:`../user-guide/quickstart`),
  ``scmd apidoc`` writes the :term:`API pages <API page>`
  (:doc:`../user-guide/apidoc`), ``scmd unlisted-folders`` lists the folders
  with MATLAB code that no setting names (:doc:`../user-guide/unlisted-folders`),
  and ``scmd skills`` installs the agent skills (:doc:`../user-guide/skills`).

To work on the extension itself, see ``DEVELOPMENT.rst`` in the repository.

.. _uv: https://docs.astral.sh/uv/
