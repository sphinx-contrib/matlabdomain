Roles
=====

Each role of the domain, with a MATLAB name and with a path. A role without
a text of its own shows the MATLAB name, with ``()`` for what is called.

.. look-example::

   ==================  =========================================================
   Role                Written
   ==================  =========================================================
   ``mat:func``        :mat:func:`scale`, :mat:func:`/tools/stats.m`,
                       :mat:func:`shapes.totalArea`
   ``mat:class``       :mat:class:`shapes.Circle`, :mat:class:`/plant/@Tank/Tank.m`
   ``mat:meth``        :mat:meth:`shapes.Circle.area`, :mat:meth:`shapes.Canvas.square`
   ``mat:attr``        :mat:attr:`shapes.Canvas.Width`
   ``mat:const``       :mat:const:`shapes.Canvas.MaxShapes`
   ``mat:enum``        :mat:enum:`shapes.Color.Red`
   ``mat:event``       :mat:event:`shapes.Canvas.ShapeAdded`
   ``mat:scpt``        :mat:scpt:`setup_path`
   ``mat:data``        :mat:data:`/examples/demo_plot.m`
   ``mat:app``         :mat:app:`ShapesApp`
   ``mat:folder``      :mat:folder:`/tools/`
   ``mat:namespace``   :mat:namespace:`shapes`, :mat:namespace:`shapes.util`
   ``mat:sidecar``     :mat:sidecar:`/tools/guide.md`
   ``mat:obj``         :mat:obj:`shapes.Canvas`, :mat:obj:`scale`
   ==================  =========================================================

A text of its own
-----------------

.. look-example::

   :mat:func:`the scale function <scale>` and
   :mat:class:`a circle <shapes.Circle>`.

A role that finds an object of another object type
--------------------------------------------------

It still links, and the ``()`` follow the object it links to.

.. look-example::

   :mat:func:`shapes.Circle` and :mat:class:`scale`.

A name that finds nothing
-------------------------

Under ``--nitpicky`` it warns, on purpose, and stays text.

.. look-example::

   :mat:func:`no_such_function` and :mat:meth:`.area`.
