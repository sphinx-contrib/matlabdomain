Private files with one name
===========================

Two private ``h.m`` in two folders:

.. mat:autofunction:: /a/private/h.m

.. mat:autofunction:: /b/private/h.m

.. mat:autofunction:: /a/user_a.m

* role: :mat:func:`h`
* path references: :mat:func:`/a/private/h.m`, :mat:func:`/b/private/h.m`

A public and a private ``g.m`` in one folder:

.. mat:autofunction:: /c/g.m

.. mat:autofunction:: /c/private/g.m

.. mat:autofunction:: /c/user_c.m

.. mat:currentfolder:: /c/

* role in ``c/``: :mat:func:`g`
* any in ``c/``: :any:`g`
