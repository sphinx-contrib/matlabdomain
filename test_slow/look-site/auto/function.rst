Functions: ``mat:autofunction``
===============================

``mat:autofunction`` documents a function file from its code: the
signature of its ``function`` line and its help text.

A function, by its MATLAB name
------------------------------

.. look-example:: /tools/scale.m

   .. mat:autofunction:: scale

Outputs before the name, and an ``arguments`` block
---------------------------------------------------

The signature shows both outputs. What the ``arguments`` block declares is
not shown.

.. look-example:: /tools/stats.m

   .. mat:autofunction:: stats

A signature written in the directive
------------------------------------

The code says ``varargout = spread(varargin)``; the directive shows a better
one.

.. look-example:: /tools/spread.m

   .. mat:autofunction:: [a, b] = spread(x, y)

A function in a namespace, by its path, with content
----------------------------------------------------

The content of the directive comes after the help text.

.. look-example:: /+shapes/totalArea.m

   .. mat:autofunction:: /+shapes/totalArea.m

      An example:

      .. code-block:: matlab

         total = shapes.totalArea({shapes.Circle(1)}, Scale=2);

A private function
------------------

``checkPositive`` is in ``/+shapes/private/``: only the code of the
namespace can call it, so it has no MATLAB name outside it. A page names it
by its path.

.. look-example:: /+shapes/private/checkPositive.m

   .. mat:autofunction:: /+shapes/private/checkPositive.m

A file MATLAB cannot call
-------------------------

``bad-name.m`` has a hyphen in its name. It warns ``mat.not_callable``, on
purpose, and its signature shows its whole path.

.. look-example:: /tools/bad-name.m

   .. mat:autofunction:: /tools/bad-name.m

Without ``:no-index:`` and with it
----------------------------------

The second directive writes the description again, without an anchor and an
index entry.

.. look-example::

   .. mat:autofunction:: scale
      :no-index:

The wrong object type
---------------------

A script given to ``mat:autofunction`` warns ``mat.directive`` and documents
nothing, on purpose.

.. look-example:: /tools/setup_path.m

   .. mat:autofunction:: setup_path
