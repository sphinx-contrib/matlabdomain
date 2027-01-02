Which file a name finds
=======================

A MATLAB name finds the file that MATLAB finds, by the search path of
``conf.py``: the ``private/`` folder beside the text, then the current folder,
then the folders in their order.

A shadowed file
---------------

``/tools/scale.m`` and ``/extra/scale.m`` both define ``scale``. ``/tools``
comes first on the search path, so ``scale`` finds that one. The other is
named by its path. That both links show ``scale()`` is a finding:
``.scratch/look-site/issues/02-shadowed-file-role-text.md``.

.. look-example:: /extra/scale.m

   .. mat:autofunction:: /extra/scale.m

   ``scale`` links :mat:func:`scale`; the other is :mat:func:`/extra/scale.m`.

A file off the search path
--------------------------

``/examples/`` is documented but not on the search path: its files are
named by their paths. A role with the MATLAB name warns ``mat.not_found``
under ``--nitpicky``, with the path to write, on purpose. The link by the path
shows ``demo_plot``, the name that finds nothing: a finding,
``.scratch/look-site/issues/02-shadowed-file-role-text.md``.

.. look-example::

   :mat:data:`/examples/demo_plot.m` by its path, and :mat:data:`demo_plot` by
   its name.

A private file
--------------

``helper`` is in ``/tools/private/``. Outside ``tools/`` it is found by its
path only: the role with its name warns ``mat.not_found`` under
``--nitpicky``, with the path to write, on purpose. The link by the path shows
``helper()``, the name that finds nothing here: the same finding as above.

.. look-example::

   :mat:func:`/tools/private/helper.m`, and by its name from outside:
   :mat:func:`helper`.

A name written almost right
---------------------------

Each warns ``mat.not_found`` under ``--nitpicky``, on purpose, and says what to
write.

.. look-example::

   :mat:func:`tools/scale.m` and :mat:folder:`/tools`.

A name whose file no page describes
-----------------------------------

``/tools/norm2.m`` shadows ``/extra/norm2.m``. This page describes the one in
``/extra``, and no page the one in ``/tools``. So the name ``norm2`` stays
text and warns ``mat.undescribed``, on purpose: a link would show code that
MATLAB does not run. The help of ``/extra/norm2.m`` names ``norm2`` too, and
warns the same at its line.

.. look-example:: /tools/norm2.m, /extra/norm2.m

   .. mat:autofunction:: /extra/norm2.m

   :mat:func:`norm2`
