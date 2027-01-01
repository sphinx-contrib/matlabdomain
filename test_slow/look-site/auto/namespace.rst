Namespaces: ``mat:autonamespace``
=================================

``mat:autonamespace`` describes a namespace by its MATLAB name, and with
``:members:`` lists the files of all its folders. ``shapes`` has two folders:
``/+shapes/`` and ``/extra/+shapes/``.

A namespace, described
----------------------

.. look-example::

   .. mat:autonamespace:: shapes
      :synopsis: Shapes, their colors and a canvas.
      :platform: any

Its files
---------

The listing has the files of both folders, and the class of the class folder
``@Polygon``. Not the inner namespace ``shapes.util``, nor ``private/``. The
classes show their members. Most of them have their anchors on
:doc:`class`, so this listing has ``:no-index:``.

.. look-example:: /extra/+shapes/triangleArea.m

   .. mat:autonamespace:: shapes
      :members:
      :no-index:

An inner namespace, and its only folder
---------------------------------------

``shapes.util`` has one folder: it shows ``namespace shapes.util``. Its
files have their anchors here. The folder ``/+shapes/+util/`` is described
too, below, and has an index entry of its own (CHF-37). ``while.m`` has the name of a keyword, which
MATLAB allows in a namespace folder.

.. look-example:: /+shapes/+util/Box.m, /+shapes/+util/clamp.m, /+shapes/+util/while.m

   .. mat:autonamespace:: shapes.util
      :members:

.. look-example::

   .. mat:autofolder:: /+shapes/+util/

``:member-order: bysource``
---------------------------

By path reference, one folder after the other.

.. look-example::

   .. mat:autonamespace:: shapes
      :members:
      :member-order: bysource
      :no-index:

``:undoc-members:`` and ``:exclude-members:``
---------------------------------------------

Files without help text too, but those named.

.. look-example::

   .. mat:autonamespace:: shapes
      :members:
      :undoc-members:
      :exclude-members: Canvas, Shape, Polygon, Circle
      :no-index:

``:deprecated:``
----------------

.. look-example::

   .. mat:autonamespace:: shapes.util
      :deprecated:
      :no-index:
