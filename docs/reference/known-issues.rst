Known issues
============

A known issue is a limitation of this release that you can hit with valid
MATLAB code. Each entry below says what you see and what to do instead, and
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

   tidy_up.m has a syntax error at line 6; it is documented as far as it
   could be read.

Write a space in place of the tab. A space followed by a tab is read right
too.
