Signatures
==========

A signature shows the outputs before the name, as the ``function`` line
writes them. It never comes from the help text.

Outputs
-------

.. look-example:: /tools/stats.m, /tools/spread.m

   .. mat:autofunction:: stats
      :no-index:

   .. mat:autofunction:: spread
      :no-index:

A signature written by hand
---------------------------

A comma or a bracket inside a text or inside the brackets of a value does not
split an argument.

.. look-example::

   .. mat:function:: [total, count] = tally(values, delimiter=",", weights={1,2})
      :no-index:

      Written by hand, for a function that no file has.

Python's ``->``
---------------

No longer read: the part after ``->`` is left out, and ``mat.directive`` says
what to write, on purpose.

.. look-example::

   .. mat:function:: tally(x) -> total
      :no-index:

A class
-------

No arguments, as ``matlab_class_signature`` is off; with the arguments in the
directive, they are shown.

.. look-example:: /+shapes/Circle.m

   .. mat:autoclass:: shapes.Circle
      :no-index:

   .. mat:autoclass:: shapes.Circle(radius)
      :no-index:
