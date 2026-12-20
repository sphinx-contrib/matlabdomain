Auto directives
===============

.. note::

   This is a pre-release. The auto directives of functions, scripts and
   plain files work; those of classes, methods, properties, folders and
   namespaces, and the sidecar docs, arrive in later parts of 1.0.

An auto directive documents a file from its code: it reads the file's
signature and its :doc:`help-text`, and writes the description that
:doc:`directives-and-roles` describes, as if you had written it by hand.

.. code-block:: rst

   .. mat:autofunction:: geom.area

   .. mat:autoscript:: examples/setup_path.m

=============================  ==============================================
Directive                      Documents
=============================  ==============================================
``mat:autofunction``           a function file, as ``mat:function``
``mat:autoscript``             a script, as ``mat:script``
``mat:autodata``               a script, as ``mat:data``
``mat:auto<type>``             a file of another file type, as
                               ``mat:<type>``
=============================  ==============================================

``<type>`` is the name of an object type that a file-type extension brings,
not a file's extension. The extension brings the object types of ``.m``
files only, so a plain file has an auto directive only when an installed
file-type extension brings one; ``mat:automd5`` is no directive.

What to write
-------------

The argument names one file, as a role's text does: a MATLAB name, such as
``geom.area``, a path from the current folder, or a path reference, such as
``+geom/area.m``. A path with white space at the start or the end of a name,
or with two spaces in a row, is written in double quotes:
``.. mat:autofunction:: " lead/f.m"``. A signature may follow the name:
``.. mat:autofunction:: area(r)`` shows ``r`` in place of what the code
declares, and ``-> a`` after it shows a result. A name that finds nothing
and cannot be a path, such as ``a//b`` or ``area(r`` with its ``(``
unclosed, warns ``mat.directive``, as for a directive written by hand.

The content of the directive is written after the help text, as more text
of the description:

.. code-block:: rst

   .. mat:autofunction:: geom.area

      An example:

      .. code-block:: matlab

         a = geom.area(2);

Each directive documents objects of its own type only. A name that finds a
file of another type warns ``mat.directive`` and documents nothing:

.. code-block:: text

   index.rst:4: WARNING: [sphinxcontrib-matlabdomain] mat:autofunction cannot document setup_path.m, whose object type is script, not function [mat.directive]

A file that cannot be read is documented without help text, as the
directive's own type. A name that finds nothing, or several files, warns
``mat.not_found`` or ``mat.ambiguous`` and documents nothing. See
:doc:`../reference/warnings`.

The signature
-------------

The signature of a function shows the names of its inputs, as the
``function`` line declares them: ``area(r, n)``. A function without inputs
shows ``()``. Outputs and what an ``arguments`` block declares are not
shown.

When the first line of the help text is the function's name with its
arguments, that line is the signature and is not shown as help:

.. code-block:: matlab

   function out = area(varargin)
   % area(r, n) -> a
   %
   % AREA The area of a regular polygon.

shows ``area(r, n) -> a``. The name may follow names that end in a dot,
such as its namespace: ``geom.area(r, n)``. As in Sphinx's autodoc, only
the last name must be the function's; the names before it are not checked.
A first line that is the name alone is left out too,
and the signature is then the code's. A line with more text after the
parentheses, or with ``->`` but no parentheses, stays help text. A signature
written in the directive, arguments or ``-> a`` alone, wins over the help
line. Set Sphinx's ``autodoc_docstring_signature = False`` to keep the
first line as help.

Options
-------

``:no-index:`` (or its old name ``:noindex:``) writes the description
without an anchor and an index entry, as for a directive written by hand.
It takes no value: ``:no-index: false`` is an error, as are a value on
``:undoc-members:`` and ``:show-inheritance:``.
``autodoc_default_options`` in ``conf.py`` gives every auto directive the
options of its names; ``:no-<option>:`` turns one off for one directive. An
option a directive does not have is an error:

.. code-block:: text

   index.rst:5: ERROR: [sphinxcontrib-matlabdomain] An option to mat:autofunction is either unknown or has an invalid value: unknown option 'members' [mat.directive]

Other extensions
----------------

An auto directive emits Sphinx autodoc's events, so extensions that use them
work on MATLAB help text: ``sphinx.ext.napoleon`` reads Google and NumPy
style sections, and a warning in a section it rewrote names the line of its
own entry in the file.

* ``autodoc-process-signature`` gets the written type (``function``), the
  path reference, the parsed object, the options, the arguments as
  ``(a, b)`` or ``None``, and the result or ``None``. Returning a pair
  replaces both.
* ``autodoc-process-docstring`` gets the same first four and the list of
  help lines, which a callback changes in place.

Where help text comes from, and where a problem in it is reported, is on
:doc:`help-text`.
