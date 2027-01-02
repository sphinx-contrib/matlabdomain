Folders: ``mat:autofolder``
===========================

``mat:autofolder`` describes a folder, whose path ends in ``/``, and with
``:members:`` lists its files. The files listed here have their anchors on
other pages, so the listings have ``:no-index:``.

A folder, described
-------------------

This description is the folder's anchor and its entry in the folder index.
``:synopsis:``, ``:platform:`` and ``:deprecated:`` are not shown here: the
:ref:`folder index <mat-folderindex>` lists them, and a link to the folder,
such as :mat:folder:`/tools/`, has them in its title.

.. look-example::

   .. mat:autofolder:: /tools/
      :synopsis: Small functions and scripts.
      :platform: Linux, Windows
      :deprecated:

``:members:``
-------------

The files with help text. ``startup.m`` and ``Contents.m``, which MATLAB reads
by name, and ``bad-name.m``, which MATLAB cannot call, are not listed;
``old_scale.m`` has no help text. ``private/`` is a subfolder, and a listing
never goes into one.

.. look-example::

   .. mat:autofolder:: /tools/
      :members:
      :no-index:

``:undoc-members:`` and ``:member-order:``
------------------------------------------

``old_scale`` is listed now, without help text, and ``groupwise`` puts the
scripts first.

.. look-example:: /tools/old_scale.m

   .. mat:autofolder:: /tools/
      :members:
      :undoc-members:
      :member-order: groupwise
      :no-index:

``:members:`` with names
------------------------

A file that MATLAB reads by name is listed when ``:members:`` names it with its
extension. A name that no file has warns ``mat.not_found``, on purpose.

.. look-example::

   .. mat:autofolder:: /tools/
      :members: Contents.m, scale, nosuch
      :no-index:

The project root, and a private folder
--------------------------------------

``/`` is the project root. A private folder is listed when the directive names
it.

.. look-example:: /times_two.m, /times_two_napoleon.m

   .. mat:autofolder:: /
      :members:
      :no-index:

.. look-example:: /tools/private/helper.m

   .. mat:autofolder:: /tools/private/
      :members:

A folder written without its ``/``
----------------------------------

Warns ``mat.not_found`` with the path to write, on purpose.

.. look-example::

   .. mat:autofolder:: tools

``:exclude-members:``
---------------------

.. look-example::

   .. mat:autofolder:: /tools/
      :members:
      :exclude-members: scale, stats
      :no-index:

The options of class members
----------------------------

``:private-members:``, ``:hidden-members:``, ``:show-inheritance:`` and the
other options of class members reach each class that a listing has.
``/tools/`` has no class, so their example is on :doc:`namespace`.
