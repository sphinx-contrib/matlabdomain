Paths and MATLAB names
======================

A text that starts with ``/``, ``./`` or ``../`` is a path; any other text is a
MATLAB name. ``/`` is the project root, ``src/`` here. A path has the file's
extension, a folder ends in ``/``, and a member follows its file:
``/+shapes/Circle.m.area``.

.. look-example::

   * A file: :mat:func:`/tools/scale.m`
   * A file in a namespace: :mat:func:`/+shapes/totalArea.m`
   * A member: :mat:meth:`/+shapes/Circle.m.area`
   * A folder: :mat:folder:`/tools/`
   * The same objects by their MATLAB names: :mat:func:`scale`,
     :mat:func:`shapes.totalArea`, :mat:meth:`shapes.Circle.area`

The current folder
------------------

``./`` starts at the current folder, which ``mat:currentfolder`` sets.

.. look-example::

   .. mat:currentfolder:: /tools/

   :mat:func:`./stats.m` and :mat:scpt:`./setup_path.m`.

   .. mat:currentfolder:: None

A folder whose name has a space
-------------------------------

The name is written as it is, without quotes. In the anchor, the space is
``~20``: ``mat-/my~20folder/spaced.m``.

.. look-example:: /my folder/spaced.m

   .. mat:autofunction:: /my folder/spaced.m

   A link to it: :mat:func:`/my folder/spaced.m`.

A current folder set in the content of a description
----------------------------------------------------

It ends with that content. Inside, ``./stats.m`` finds ``/tools/stats.m``;
after it, the current folder is the one before, none here, and the same role
warns, on purpose.

.. look-example::

   .. mat:function:: Notes
      :no-index:

      .. mat:currentfolder:: /tools/

      Inside: :mat:func:`./stats.m`.

   After: :mat:func:`./stats.m`.
