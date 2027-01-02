Sidecar docs: ``mat:autosidecar``
=================================

A sidecar doc is a reST or Markdown file beside the code.
``mat:autosidecar`` renders one where it stands: its headings become
sections below this page's, and its paths and links work as they do next to
the code.

A Markdown sidecar doc
----------------------

.. look-example:: /tools/guide.md

   .. mat:autosidecar:: /tools/guide.md

A reST sidecar doc, without its title
-------------------------------------

.. look-example:: /+shapes/notes.rst

   .. mat:autosidecar:: /+shapes/notes.rst
      :no-title:

A path that names no sidecar doc
--------------------------------

Writes nothing and warns ``mat.sidecar``, on purpose.

.. look-example::

   .. mat:autosidecar:: /tools/missing.md
