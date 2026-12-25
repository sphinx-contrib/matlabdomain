Known issues
============

A known issue is a limitation of this release that you can hit with valid
MATLAB code, or with a file name that a page's markup changes before the
extension reads it. Each entry below says what you see and what to do instead, and
links to the report upstream when the cause is in a project the extension
uses. An entry is removed in the release that fixes its issue.

.. _known-issue-tree-sitter-matlab-02:

A tab after the name of a command is a syntax error
---------------------------------------------------

MATLAB takes a tab between the name of a command and its argument, as it
takes a space: ``format``, a tab and ``long`` do what ``format long`` does.
tree-sitter-matlab 1.3.5, the parser the extension reads MATLAB code with,
reads only the space (`report upstream <https://github.com/acristoffers/tree-sitter-matlab/issues/184>`__). When a page
documents a file with such a line, the file gets a ``mat.invalid_matlab``
warning, though it is valid MATLAB::

   /tidy_up.m has a syntax error at line 6; it is documented as far as it
   could be read.

Write a space in place of the tab. A space followed by a tab is read right
too.

.. _known-issue-page-markup-01:

A comma in a file name splits ``:members:``
-------------------------------------------

Sphinx splits the lists of ``:members:`` and ``:exclude-members:`` at every
comma. For a file ``x,y.m``, ``:members: x,y.m`` names the files ``x`` and
``y.m``, and warns ``mat.not_found`` for each.

Document the file with a directive of its own:
``.. mat:autofunction:: /tools/x,y.m``.

.. _known-issue-page-markup-02:

A space and ``#`` in a file name end an option on a Markdown page
-----------------------------------------------------------------

MyST reads the options of a directive as YAML, where a space and ``#`` start a
comment. ``:reference: /tools/a #b.m`` gives ``/tools/a``, with the warnings
``myst.directive_comments`` and ``mat.directive``.

Write the whole value in quotes: ``:reference: "/tools/a #b.m"``. In reST, and
in the argument of a directive, nothing is needed.

.. _known-issue-page-markup-03:

``%`` and ``*`` in a file name are changed in a Markdown link
-------------------------------------------------------------

MyST decodes ``%`` and two hex digits in the target of a Markdown link:
``[x](#/tools/a%20b.m)`` links to ``/tools/a b.m`` when there is such a file,
and never to ``/tools/a%20b.m``. In a link into another project,
``[x](inv:lib#/tools/st*r.m)``, a ``*`` stands for any text.

Write a role: ``{mat:func}`/tools/a%20b.m```.

.. _known-issue-page-markup-04:

A Markdown link that starts with ``/`` can become a download
------------------------------------------------------------

``[x](/tools/f.m)`` on a Markdown page links to the function. When the Sphinx
source folder has a file ``tools/f.m`` too, MyST makes the link a download of
that file, without a warning.

Write ``[x](#/tools/f.m)``, or a role.

.. _known-issue-page-markup-05:

``:any:`` makes several spaces in a file name one
-------------------------------------------------

Sphinx's role ``:any:`` makes each run of white space in its text one space, so
it does not find ``/tools/two  spaces.m``.

Write ``:mat:obj:`/tools/two  spaces.m```. The roles of the extension keep the
text as it is.

.. _known-issue-sidecars-01:

A dead link to a heading of a Markdown sidecar doc gives no warning
-------------------------------------------------------------------

In a Markdown :doc:`sidecar doc <../user-guide/sidecars>`, a link that is a
fragment alone, such as ``[usage](#usage)``, points at a heading of that sidecar
doc. So does ``[f](#/tools/f.m)``, which on a Markdown page links to the
function. When the sidecar doc has no such heading the link leads nowhere, and
nothing warns.

Link to an object with a role, ``{mat:func}`/tools/f.m```, or with a relative
link to its file, ``[f](f.m)``.
