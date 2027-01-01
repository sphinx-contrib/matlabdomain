Apps: ``mat:autoapplication``
=============================

``mat:autoapplication`` documents an App Designer app, a ``.mlapp`` file.
Its help text is the summary and the description of the app's details. An
app has no members and no signature of its own.

.. look-example:: /apps/ShapesApp.mlapp

   .. mat:autoapplication:: ShapesApp

A signature written in the directive, such as the startup arguments:

.. look-example::

   .. mat:autoapplication:: ShapesApp(radius)
      :no-index:
