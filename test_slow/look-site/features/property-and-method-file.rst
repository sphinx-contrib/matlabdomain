A property and a method file of one name
========================================

``/plant/@Tank/Tank.m`` has the property ``level``, and ``/plant/@Tank/level.m``
is a method of the same name. Both are documented, and the build warns
``mat.property_and_method`` for ``Tank.m``, on purpose: the warning gives the
path of each.

.. look-example:: /plant/@Tank/Tank.m, /plant/@Tank/level.m

   .. mat:autoclass:: Tank
      :members:

``mat:attr`` and ``mat:const`` link the property, every other role the
method.

.. look-example::

   :mat:attr:`Tank.level` is the property, :mat:meth:`Tank.level` the method.
