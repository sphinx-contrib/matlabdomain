Classes: ``mat:autoclass``
==========================

``mat:autoclass`` documents a class: its attributes ``abstract`` and
``sealed``, its help text and, with ``:members:``, its members in sections. ``shapes.Canvas`` has a member of
each object type and each access.

Every member
------------

This description is the one with the anchors of the members of
``shapes.Canvas``: the pages of the member directives show them with
``:no-index:``.

.. look-example:: /+shapes/Canvas.m

   .. mat:autoclass:: shapes.Canvas
      :members:
      :undoc-members:
      :private-members:
      :protected-members:
      :hidden-members:
      :access-list-members:
      :show-inheritance:

No option
---------

Without ``:members:`` only the class itself is described.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :no-index:

``:members:``
-------------

The public members with help text: ``count`` and ``NoHelp`` have none, and
the hidden, private, protected and access-list members are left out.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members:
      :no-index:

``:members:`` with names, and ``:exclude-members:``
---------------------------------------------------

``:members: a, b`` names the members, whatever their access.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members: add, resetCache, Width
      :no-index:

``:exclude-members:`` leaves every property out here; the section "Property
Summary" goes with them.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members:
      :exclude-members: Width, Height, Palette, MaxShapes, Area, Shapes
      :no-index:

Access options with names
-------------------------

``:private-members: resetCache`` adds that private member only, and
``:protected-members: Dirty`` that protected one.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members:
      :private-members: resetCache
      :protected-members: Dirty
      :no-index:

``:member-order:``
------------------

``bysource`` follows the file; ``groupwise`` puts the static methods first.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members:
      :member-order: bysource
      :no-index:

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members:
      :member-order: groupwise
      :no-index:

An abstract class
-----------------

``shapes.Shape`` is ``Abstract``, with an abstract property and two abstract
methods, one of them a converter whose name has a dot; ``describe`` is sealed.
``handle`` in the ``Bases:`` line is outside the project.

.. look-example:: /+shapes/Shape.m

   .. mat:autoclass:: shapes.Shape
      :members:
      :show-inheritance:

A class and its constructor
---------------------------

``shapes.Circle`` has a constructor, a static method, a hidden property and
a private method. The signature shows no arguments, as
``matlab_class_signature`` is off; the second directive writes them.

.. look-example:: /+shapes/Circle.m

   .. mat:autoclass:: shapes.Circle
      :members:
      :show-inheritance:

.. look-example::

   .. mat:autoclass:: shapes.Circle(radius)
      :no-index:

A class folder
--------------

``@Polygon`` has the method ``perimeter`` in a file of its own.

.. look-example:: /+shapes/@Polygon/Polygon.m, /+shapes/@Polygon/perimeter.m

   .. mat:autoclass:: shapes.Polygon
      :members:
      :member-order: bysource

Enumerations
------------

.. look-example:: /+shapes/Color.m

   .. mat:autoclass:: shapes.Color
      :members:
      :undoc-members:

An enumeration with values, whose member ``West`` has no help text.

.. look-example:: /+shapes/Direction.m

   .. mat:autoclass:: shapes.Direction
      :members:
      :undoc-members:
      :show-inheritance:

A value on an option that takes none
------------------------------------

``:noindex:`` takes no value: ``false`` is an error, on purpose, and the
directive documents nothing.

.. look-example::

   .. mat:autoclass:: shapes.Color
      :no-index:
      :noindex: false

A class in a private folder
---------------------------

MATLAB allows no class directly in a ``private`` folder: it warns
``mat.not_callable``, on purpose, and is documented by its path.

.. look-example:: /tools/private/Secret.m

   .. mat:autoclass:: /tools/private/Secret.m
