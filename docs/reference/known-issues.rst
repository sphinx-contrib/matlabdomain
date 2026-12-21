Known issues
============

A known issue is a limitation of this release that you can hit with valid
MATLAB code. Each entry below says what you see and what to do instead, and
links to the report upstream when the cause is in a project the extension
uses. An entry is removed in the release that fixes its issue.

.. _known-issue-tree-sitter-matlab-01:

A method signature with a dot in its name is a syntax error
-----------------------------------------------------------

A ``methods (Abstract)`` block may declare a method without a body whose name
has a dot, such as a converter to a class in a namespace::

   classdef Base
       % A base class.
       methods (Abstract)
           r = pkg.Conv(o)
       end
   end

tree-sitter-matlab 1.3.4, the parser the extension reads MATLAB code with,
cannot read that signature (`report upstream <https://github.com/acristoffers/tree-sitter-matlab/issues/178>`__). When the
class is documented, its file gets a ``mat.invalid_matlab`` warning, such as::

   +pkg/Base.m has a syntax error at line 4; it is documented as far as it
   could be read.

Nothing is lost from the docs: the rest of the class is documented, and a
method whose name has a dot is not a member of the class. To hide the
warning, add ``"mat.invalid_matlab"`` to ``suppress_warnings`` in ``conf.py``.
That hides the warning for every file that is not valid MATLAB, so leave it
out when you want to hear about other syntax errors.
