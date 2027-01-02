Links in help text
==================

With ``matlab_auto_link = "all"``, as this site has, names in help text
become links: functions, classes, scripts, namespaces. Before 1.0.0 only
classes and functions were linked (FT1-R11); here the script ``setup_path`` is
linked. An object's own name is
not linked in its own help, and no name inside inline markup. ``demo_plot``
is only off the search path, so its name warns ``mat.off_path``, on purpose,
at the line of ``auto_linked.m``. The build gives it once, though two pages
show the help.

.. look-example:: /help_styles/auto_linked.m

   .. mat:autofunction:: auto_linked

The member lists of a class's help link only the members the class has.
"See also" links ``shapes.Circle`` and ``shapes.Color``.

.. look-example:: /+shapes/Shape.m

   .. mat:autoclass:: shapes.Shape
      :no-index:
