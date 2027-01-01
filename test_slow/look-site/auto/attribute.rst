Properties and enumeration members: ``mat:autoattribute`` and ``mat:autoenum``
==============================================================================

A property shows its attributes (``constant``, ``read-only``), its size,
class and validators, and its default. The anchors are on :doc:`class`, so each example here has ``:no-index:``.

Size, class, validators and default
-----------------------------------

.. look-example:: /+shapes/Canvas.m

   .. mat:autoattribute:: shapes.Canvas.Width
      :no-index:

A default over several lines
----------------------------

Shortened to its first and last lines. The comment on its last line is not
its help; the comment block above it is.

.. look-example::

   .. mat:autoattribute:: shapes.Canvas.Palette
      :no-index:

Constant, dependent and read-only
---------------------------------

.. look-example::

   .. mat:autoattribute:: shapes.Canvas.MaxShapes
      :no-index:

   .. mat:autoattribute:: shapes.Canvas.Area
      :no-index:

   .. mat:autoattribute:: shapes.Canvas.Shapes
      :no-index:

An abstract property
--------------------

.. look-example:: /+shapes/Shape.m

   .. mat:autoattribute:: shapes.Shape.Corners
      :no-index:

``:annotation:``
----------------

``:annotation: text`` replaces what the code says after the name: the size,
the class, the validators and the default. ``:annotation:`` alone writes
nothing there. It works for an enumeration member too.

.. look-example:: /+shapes/Direction.m

   .. mat:autoattribute:: shapes.Canvas.Height
      :annotation: 80, or whatever the constructor was given
      :no-index:

   .. mat:autoattribute:: shapes.Canvas.Palette
      :annotation:
      :no-index:

   .. mat:autoenum:: shapes.Direction.West
      :annotation: (4), the last one
      :no-index:

Enumeration members
-------------------

``mat:autoenum`` is the same directive for an enumeration member. A member
with a value shows it. ``South`` has the comment block between ``East`` and
it as its help; ``East`` keeps only its own comment.

.. look-example:: /+shapes/Color.m

   .. mat:autoenum:: shapes.Color.Red
      :no-index:

   .. mat:autoenum:: shapes.Direction.East
      :no-index:

   .. mat:autoenum:: shapes.Direction.South
      :no-index:
