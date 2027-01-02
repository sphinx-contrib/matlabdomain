Directives written by hand
==========================

The directives that describe an object from what the page says, with no
code read. These are described with ``:no-index:`` where the code has the
object, so that they do not take its anchor.

A function and a class, with their attributes
---------------------------------------------

.. look-example::

   .. mat:function:: [r, ok] = solve(a, b)
      :no-index:

      Solve the system. Written by hand.

   .. mat:class:: shapes.Shape
      :abstract:
      :no-index:

      .. mat:method:: describe()
         :sealed:
         :no-index:

         One line about the shape.

      .. mat:attribute:: Corners
         :abstract:
         :no-index:

      .. mat:attribute:: MaxSize
         :constant:
         :read-only:
         :annotation: 100
         :no-index:

An object that no file has
--------------------------

Described as written, with an anchor.

.. look-example::

   .. mat:function:: Manual

      The manual, an object with no file.

``:reference:``
---------------

Describes a field of a structure that a function returns, as an object
without a file.

.. look-example::

   .. mat:function:: totals.byShape(shape)
      :reference: totals.byShape

      A field of the result.

A folder and a namespace
------------------------

.. look-example::

   .. mat:folder:: /scripts/
      :synopsis: The scripts of the project.
      :platform: any

   .. mat:namespace:: shapes.util
      :no-index:

A path that names no file
-------------------------

Describes nothing and warns ``mat.not_found``, on purpose. That the page
still shows the path, as the name of a function without an anchor, is the
finding of the next example.

.. look-example::

   .. mat:function:: /tools/nothing.m

The wrong object type
---------------------

A hand-written directive describes nothing for an object of another type,
and warns ``mat.directive``, on purpose. That the page still shows the name
is a finding: ``.scratch/look-site/issues/03-refused-directive-shows-signature.md``.

.. look-example::

   .. mat:class:: scale
