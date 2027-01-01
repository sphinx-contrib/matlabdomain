Bug fixes
=========

Fixes that change what a page shows, grouped by area. Each example names its
issue: ``CHF-<n>`` is a file of ``.scratch/characterization/issues/``, found
on ``big-update``, and a line from ``docs/CHANGES.rst`` says what 0.x did.
There is no 0.x build to compare with. The objects have their anchors on
other pages, so every example has ``:no-index:``.

Signatures
----------

**CHF-10: outputs.** 0.x showed the inputs only: ``stats(values, opts)``.

.. look-example::

   .. mat:autofunction:: stats
      :no-index:

**The signature from the help text.** 0.x took a first help line such as
``y = scale(x, k)`` as the signature and left it out of the help. Now the help
is shown whole.

.. look-example::

   .. mat:autofunction:: scale
      :no-index:

**CHF-08: a file MATLAB cannot call.** Its signature showed ``bad-name.``
and ``m``, split at the dot. It shows its path now, and warns
``mat.not_callable`` on purpose.

.. look-example::

   .. mat:autofunction:: /tools/bad-name.m
      :no-index:

**CHF-70: an abstract converter whose name has a dot.** The parser refused
``b = shapes.util.Box(obj)`` in a ``methods (Abstract)`` block, and the class
had a syntax error. It reads now; a converter whose name has a dot is no member,
so it is not listed.

.. look-example::

   .. mat:autoclass:: shapes.Shape
      :members:
      :no-index:

Help text
---------

**CHF-23: a block comment at the top of a script.** The whole block was the
help; now it is ``{``, as in MATLAB.

.. look-example::

   .. mat:autoscript:: block_help
      :no-index:

**CHF-67: a comment after code.** It was a script's help; now the script has
none.

.. look-example::

   .. mat:autoscript:: code_first
      :no-index:

**CHF-28: a block between two members.** It was the help of both; now of the
one below only. ``East`` has its own comment, and ``South`` the block.

.. look-example::

   .. mat:autoenum:: shapes.Direction.East
      :no-index:

   .. mat:autoenum:: shapes.Direction.South
      :no-index:

**CHF-68: a comment on the last line of a member over several lines.** It was
the member's help; the block above is.

.. look-example::

   .. mat:autoattribute:: shapes.Canvas.Palette
      :no-index:

**CHF-69: a** ``%`` **line after a comment on the declaration line.** The next
block was taken as help; now there is none.

.. look-example::

   .. mat:autofunction:: empty_after_decl
      :no-index:

**CHF-30 and E2E-F4: relative paths in help text.** 0.x took an include or an
image from the page's folder; now from the folder of the file.

.. look-example::

   .. mat:autofunction:: with_files
      :no-index:

Classes
-------

**CHF-40: a default over several lines with** ``...``. It kept every line,
joined by runs of spaces; now its first and last lines.

.. look-example::

   .. mat:autoattribute:: shapes.Canvas.Palette
      :no-index:

**CHF-39: a section whose members are all left out.** ``:exclude-members:``
left the heading "Property Summary" over nothing; now the section goes.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members:
      :exclude-members: Width, Height, Palette, MaxShapes, Area, Shapes
      :no-index:

**An empty access list.** ``Access = {}`` is private, as in MATLAB, and is
left out without ``:private-members:``. No issue; from ``CHANGES.rst``.

Links
-----

**CHF-15: an object's own name in its help.** It was linked to itself; now
it is text.

.. look-example::

   .. mat:autofunction:: auto_linked
      :no-index:

**CHF-12: a role of another object type.** It linked an object of any type
silently, with the role's ``()``; the ``()`` now follow the object.

.. look-example::

   :mat:func:`shapes.Circle` and :mat:class:`scale`.

**CHF-71: a leading dot.** ``:mat:meth:`.area``` found every name that ends
in ``.area``; now it warns ``mat.not_found``, on purpose.

.. look-example::

   :mat:meth:`.area`

Anchors and index entries
-------------------------

**CHF-18: an object described twice on one page.** The second description
took no anchor, without a warning; now it warns ``mat.duplicate``, on
purpose.

.. look-example::

   .. mat:autofunction:: spread

**CHF-37: a namespace and its only folder.** Both had the index entry
``util (namespace)``; now the folder is ``/+shapes/+util/ (folder)``. See the
:ref:`genindex`, under U and the symbols.

**CHF-38: the order of a listing.** Upper case comes first, as before;
``bysource`` is by path reference. See :doc:`auto/namespace`.
