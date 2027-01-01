Inherited members
=================

``Boiler < Tank`` inherits ``Volume``, ``level``, ``drain`` and the method
``level``.

The inherited list
------------------

With ``:members:``, the last section of the class is "Inherited Members":
the names of what it inherits, each a link.

.. look-example:: /plant/Boiler.m

   .. mat:autoclass:: Boiler
      :members:
      :show-inheritance:
      :no-index:

Full descriptions
-----------------

``:inherited-members:`` describes each inherited member under ``Boiler``,
with the help text of ``Tank`` and a line "Inherited from". This is the
description with the anchors.

.. look-example::

   .. mat:autoclass:: Boiler
      :members:
      :inherited-members:
      :show-inheritance:

A name of an inherited member
-----------------------------

.. look-example::

   :mat:meth:`Boiler.drain` and :mat:attr:`Boiler.Volume`.
