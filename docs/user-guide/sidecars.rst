Sidecar docs
============

Tutorials, design notes and READMEs often sit next to the MATLAB code they
describe. Such a reST or Markdown file is a sidecar doc. With
:confval:`matlab_src_sidecar_suffixes` the build finds them with the code,
and ``mat:autosidecar`` renders one into a page, where its paths and links
work as they do next to the code.

Turning it on
-------------

List the suffixes in ``conf.py``. Markdown needs `myst-parser
<https://myst-parser.readthedocs.io/>`_, the ``markdown`` extra
(``pip install sphinxcontrib-matlabdomain[markdown]``), in ``extensions``;
without it, ``".md"`` stops the build with an error. A project whose sidecar
docs are all ``.rst`` needs no MyST.

.. code-block:: python

   extensions = ["sphinxcontrib.matlab", "myst_parser"]
   matlab_src_code_project_root = "../src"
   matlab_src_search_path = ["/"]
   matlab_src_sidecar_suffixes = [".md", ".rst"]

Which files are sidecar docs
----------------------------

* The files with one of the suffixes that the listed folders bring
  (:doc:`search-path`) and :confval:`matlab_src_exclude_patterns` does not leave
  out, as for code. A folder that holds only sidecar docs is not on MATLAB's
  search path: list it in :confval:`matlab_src_off_path_folders`. The default
  exclude patterns leave out ``README.*``, ``CHANGES.*`` and the like at the
  project root: to render the README there, set the exclude patterns
  without ``"README.*"``.
* A folder below the project root with a ``conf.py`` of its own is the
  Sphinx source folder of another project: its files are that project's
  pages, not sidecar docs. Code there is still read.
* A sidecar doc is read as UTF-8, whatever :confval:`matlab_src_fallback_encoding`
  says; a byte-order mark decides first. Bytes that cannot be decoded are
  replaced, with a ``mat.encoding`` warning.
* A sidecar doc has a path reference, such as ``/+demo/guide.md``, and no
  MATLAB name, so ``guide.md`` beside ``guide.m`` is fine: a name finds the
  code.

The Sphinx source folder and the project root may lie three ways:

* **Apart** (``docs/`` and ``src/``): nothing to consider.
* **The source folder inside the root** (root ``repo/``, docs in
  ``repo/docs/``): the files of the source folder are pages, never sidecar
  docs.
* **The root inside the source folder** (``docs/src/``): Sphinx would read
  the sidecar docs as pages too. The extension adds each one, and each
  folder of another Sphinx project, to ``exclude_patterns`` when the
  configuration is read, so it does not. Adding or removing a sidecar doc
  then changes ``exclude_patterns``, and Sphinx reads every page again once.

The root cannot be the source folder itself, which is a configuration error.
A root on another drive than the source folder, on Windows, gets a
``mat.sidecar`` warning: relative paths in sidecar docs cannot be resolved
there.

Rendering a sidecar doc
-----------------------

``mat:autosidecar`` takes the path of a sidecar doc and renders it where the
directive stands:

.. code-block:: rst

   .. mat:autosidecar:: /+demo/getting-started.md

The path starts with ``/`` for the project root, or with ``./`` or ``../`` for
the :ref:`current folder <where-a-text-stands>`. It is read to its end, white
space included. An argument that names no sidecar doc writes nothing and warns ``mat.sidecar``; when it lies in a folder with a ``conf.py``, the
warning names that folder, when no listed folder brings it, the folder to
list, and when a pattern leaves it out, the setting and
the pattern.

The sidecar doc's headings become sections below the section the directive
stands in, in reST and in Markdown alike, and its first heading is its
title. One without a heading, or whose first heading is empty, gets its
file name as title, with a ``mat.sidecar`` warning. ``:no-title:`` leaves the first heading out, so
the rest goes on in the current section, for a page that writes its own
heading above the directive.

A reST page renders sidecar docs of both kinds. In a MyST page a Markdown
sidecar doc works directly; a reST one needs an ``eval-rst`` block, or MyST
reads the directive's text as Markdown:

.. code-block:: markdown

   ```{eval-rst}
   .. mat:autosidecar:: /+demo/notes.rst
   ```

Paths and links
---------------

A relative path in a sidecar doc is a path from its folder, as on GitHub,
and so is one in a file it includes. :doc:`help-text` says how such paths
resolve: images and downloads are copied into the output, ``include`` and
``literalinclude`` read files beside the sidecar doc, and a warning names
the file and the line it is written in, also in an included file. Before
myst-parser 5.2, a warning in a file that MyST's own ``{include}`` reads names a
line that is one too high.

That holds for images, included files and links, not for the text of a role: the
``./`` or ``../`` of a role starts at the current folder of the page that renders
the sidecar doc. Write a role's path from the root, with ``/``.

A relative link, written in Markdown (``[notes](notes.rst)``) or as a reST
hyperlink (```notes <notes.rst>`_``, or ``notes_`` with a target
``.. _notes: notes.rst`` in the same file), goes to:

* another sidecar doc: the page that renders it, with its title when the
  link has no text (``[](notes.rst)``). A fragment
  (``[usage](guide.md#usage)``) goes to the section with that id, or with
  that slug of a Markdown heading when ``myst_heading_anchors`` is set. In
  Markdown, a fragment alone (``[usage](#usage)``) is one of the sidecar doc
  it is written in, as when the file is read on its own;
* a code file (``[](scale.m)``): its description, with its MATLAB name when
  the link has no text;
* a folder of the project (``[tools](../tools/)``): its description, or that of
  the class for a class folder. A link to a file or a folder that no page
  describes warns ``ref.obj`` and becomes text;
* any other file that exists: a download;
* anything else: the link stays as the page's parser leaves it. A missing
  Markdown target warns ``myst.xref_missing``; a missing reST target stays
  silent.

The domain's roles work in sidecar docs: ``:mat:func:`demo.scale``` in reST,
``{mat:func}`demo.scale``` in Markdown. ``:mat:sidecar:`` links to a sidecar
doc by its path, with its title as text:
``:mat:sidecar:`/+demo/getting-started.md```. It finds a sidecar doc only
where a page renders it; under ``-n`` a role to one that no page renders
warns ``ref.sidecar``. A sidecar doc has no item in ``objects.inv``.

A sidecar doc may be rendered on several pages, and is linked at its
first rendering. Twice on one page warns ``mat.duplicate``: remove one
of them. One that
renders itself, through a directive that comes round to it, is shown once
and warns ``mat.directive``.

What is read again
------------------

A page that renders a sidecar doc is read again when the sidecar doc
changes, and when a file or a folder of the project is added or removed,
since the argument might now name another file. A sidecar doc that cannot
be read warns ``mat.parse_error``, and its page is read again in the next
build.
