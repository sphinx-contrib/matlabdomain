A class and a namespace of one name
===================================

``/plant/Pump.m`` is the class ``Pump``, and ``/plant/+Pump/`` the namespace
``Pump``. Both are documented. ``Pump`` and ``Pump.start`` find the class,
``Pump.curve`` the function of the namespace, as in MATLAB.

.. look-example:: /plant/Pump.m

   .. mat:autoclass:: Pump
      :members:

.. look-example:: /plant/+Pump/curve.m

   .. mat:autonamespace:: Pump
      :members:

Links:

.. look-example::

   :mat:class:`Pump`, :mat:meth:`Pump.start`, :mat:func:`Pump.curve`,
   :mat:namespace:`Pump`.
