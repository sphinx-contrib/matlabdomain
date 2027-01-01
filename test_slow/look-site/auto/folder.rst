Folders: ``mat:autofolder``
===========================

``mat:autofolder`` describes a folder, whose path ends in ``/``, and with
``:members:`` lists its files. The files listed here have their anchors on
other pages, so the listings have ``:no-index:``.

A folder, described
-------------------

This description is the folder's anchor and its entry in the folder index.

.. look-example::

   .. mat:autofolder:: /tools/
      :synopsis: Small functions and scripts.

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

``:exclude-members:``, ``:platform:`` and ``:deprecated:``
----------------------------------------------------------

.. look-example::

   .. mat:autofolder:: /tools/
      :members:
      :exclude-members: scale, stats
      :platform: Linux, Windows
      :deprecated:
      :no-index:
