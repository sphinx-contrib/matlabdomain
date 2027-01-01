Methods: ``mat:automethod``
===========================

``mat:automethod`` documents one method: ``Class.method``, or the method's
name alone in the content of its class. The anchors of these methods are on
:doc:`class`, so each example here has ``:no-index:``.

A method
--------

The signature leaves out the first ``obj``.

.. look-example:: /+shapes/Canvas.m

   .. mat:automethod:: shapes.Canvas.add
      :no-index:

A static method
---------------

A static method keeps all its inputs.

.. look-example::

   .. mat:automethod:: shapes.Canvas.square
      :no-index:

A protected, a private and an access-list method
------------------------------------------------

The directive names them, so they are documented whatever their access.

.. look-example::

   .. mat:automethod:: shapes.Canvas.redraw
      :no-index:

   .. mat:automethod:: shapes.Canvas.resetCache
      :no-index:

   .. mat:automethod:: shapes.Canvas.attach
      :no-index:

Abstract and sealed methods
---------------------------

.. look-example:: /+shapes/Shape.m

   .. mat:automethod:: shapes.Shape.area
      :no-index:

   .. mat:automethod:: shapes.Shape.describe
      :no-index:

A method in a file of its own
-----------------------------

.. look-example:: /+shapes/@Polygon/Polygon.m, /+shapes/@Polygon/perimeter.m

   .. mat:automethod:: shapes.Polygon.perimeter
      :no-index:

By its path
-----------

.. look-example:: /+shapes/Circle.m

   .. mat:automethod:: /+shapes/Circle.m.area
      :no-index:

In the content of its class
---------------------------

The member's name alone is enough there.

.. look-example::

   .. mat:class:: shapes.Circle
      :no-index:

      .. mat:automethod:: area
         :no-index:

A name the class does not have
------------------------------

Warns ``mat.not_found``, on purpose, and documents nothing. The advice of
the warning is a finding:
``.scratch/look-site/issues/01-member-not-found-advice.md``.

.. look-example::

   .. mat:automethod:: shapes.Canvas.paint
      :no-index:
