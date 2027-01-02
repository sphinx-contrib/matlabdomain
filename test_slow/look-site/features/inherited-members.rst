Inherited members
=================

``Boiler < Tank`` inherits ``Volume``, ``level``, ``drain``, ``fill`` and the
method ``level``. 0.x listed none of them (Issue 180).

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
description with the anchors, but for the method ``level()``: its path under
``Boiler`` is that of the property ``level``, so it has none.

.. look-example:: /plant/@Tank/Tank.m, /plant/@Tank/level.m

   .. mat:autoclass:: Boiler
      :members:
      :inherited-members:
      :show-inheritance:

A name of an inherited member
-----------------------------

.. look-example::

   :mat:meth:`Boiler.drain` and :mat:attr:`Boiler.Volume`.

``:inherited-members: Tank`` and ``:no-inherited-members:``
------------------------------------------------------------

With a class name, the members from that class stay in the inherited list.
``:no-inherited-members:`` keeps the list whatever ``matlab_inherited_members``
says; this site leaves that setting off, so it changes nothing here.

.. look-example::

   .. mat:autoclass:: Boiler
      :members:
      :inherited-members: Tank
      :no-index:

   .. mat:autoclass:: Boiler
      :members:
      :no-inherited-members:
      :no-index:
