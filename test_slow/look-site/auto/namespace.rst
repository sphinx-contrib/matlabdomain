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

An inner namespace
------------------

``shapes.util`` has one folder: it shows ``namespace shapes.util``. Its
files have their anchors here. ``while.m`` has the name of a keyword, which
MATLAB allows in a namespace folder.

.. look-example:: /+shapes/+util/Box.m, /+shapes/+util/clamp.m, /+shapes/+util/while.m

   .. mat:autonamespace:: shapes.util
      :members:

``:member-order: bysource``
---------------------------

By path reference, one folder after the other.

.. look-example::

   .. mat:autonamespace:: shapes
      :members:
      :member-order: bysource
      :no-index:
