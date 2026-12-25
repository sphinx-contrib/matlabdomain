Path references in roles
========================

.. mat:autofunction:: /alpha/f.m

.. mat:autofunction:: /beta/f.m

.. mat:autofolder:: /lib/
   :members:

.. mat:autoclass:: EdgeCls
   :members:

Functions
---------

:mat:func:`/alpha/f.m`, :mat:func:`~/alpha/f.m`,
:mat:func:`the beta one </beta/f.m>`, :mat:func:`f`.

Folders
-------

:mat:folder:`/lib/`, :mat:folder:`~/lib/`, :mat:folder:`lib`,
:mat:folder:`the library </lib/>`, :mat:folder:`/`.

Members
-------

:mat:meth:`/EdgeCls.m.grow`, :mat:meth:`~/EdgeCls.m.grow`,
:mat:attr:`/EdgeCls.m.Width`, :mat:attr:`~EdgeCls.Width`,
:mat:meth:`growing </EdgeCls.m.grow>`, :mat:meth:`/EdgeCls.m.EdgeCls`.

Other roles and forms
---------------------

:mat:obj:`/lib/lib_fn.m`, :mat:class:`/alpha/f.m`, :mat:func:`/alpha/f`,
:mat:func:`/alpha/g.m`, :mat:func:`alpha\\f.m`, :mat:func:`./alpha/f.m`.

Relative to a folder
--------------------

.. mat:currentfolder:: /alpha/

:mat:func:`./f.m`, :mat:func:`f`, :mat:func:`~./f.m`, :mat:func:`../beta/f.m`.
