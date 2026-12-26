One name for a property and a method
====================================

.. mat:autoclass:: Tank
   :members:

.. mat:autoclass:: Bin
   :members: level

.. mat:autofunction:: Bin.level

.. mat:autoclass:: Cask
   :members: level

.. mat:autoclass:: Vat
   :members:

.. mat:autoclass:: Gauge
   :members:

.. mat:autoclass:: Keg
   :members: level
   :inherited-members:

.. mat:autoclass:: Urn
   :members: level
   :inherited-members:

.. mat:autoclass:: Jug
   :members: level
   :inherited-members:

.. mat:autoclass:: Pot
   :members: level
   :inherited-members:

.. mat:autoclass:: Duet
   :members: level
   :inherited-members:

* The property: :mat:attr:`Tank.level`, :mat:attr:`/@Tank/Tank.m.level`
* The method: :mat:meth:`Tank.level`, :mat:meth:`/@Tank/level.m`
* Any type: :mat:obj:`Tank.level`, :any:`Tank.level`
* Beside a function of the namespace: :mat:attr:`Bin.level`,
  :mat:meth:`Bin.level`, :mat:attr:`/@Bin/Bin.m.level`,
  :mat:meth:`/@Bin/level.m`
* Inherited beside a private property: :mat:meth:`Keg.level`,
  :mat:meth:`/Keg.m.level`
* Inherited from one class: :mat:attr:`Urn.level`, :mat:meth:`Urn.level`,
  :mat:meth:`/Urn.m.level@Tank`
* A property of its own: :mat:attr:`Jug.level`, :mat:meth:`Jug.level`
* A method of its own: :mat:attr:`Pot.level`, :mat:meth:`Pot.level`,
  :mat:attr:`/@Pot/Pot.m.level@Gauge`
* From two classes: :mat:attr:`Duet.level`, :mat:meth:`Duet.level`
