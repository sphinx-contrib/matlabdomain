Bug fixes
=========

Fixes that change what a page shows, grouped by area. Each example names its
issue: ``Issue <n>`` is a GitHub issue of the 1.0.0 "Fixed" list of
``docs/CHANGES.rst``, and ``CHF-<n>`` a file of
``.scratch/characterization/issues/``, found on ``big-update``. Its line says
what was shown before: what 0.x did where ``docs/CHANGES.rst`` says so, else
what ``big-update`` did, as the issue records it. No 0.x build was run, so a
line taken from a CHF issue is not checked against 0.x.

Where another page has the object's anchor, its example has ``:no-index:``.
``ratio``, ``help_above``, ``block_in_arguments``, ``under`` and ``tools``
have their anchors here, since no other page has them. The two examples
of CHF-18 have no ``:no-index:``, on purpose: the first gives ``old_scale``
its anchor here, and the second warns ``mat.duplicate``.

Three fixes have no example, as they need a file that would change other
pages: CHF-20 (in the help of a private file, its own name linked the public
file of that name), CHF-26 (a NUL byte in help text took the next character
with it; git would take such a file for a binary one) and FT1-R10 (a listing
kept one of several files of one name, such as ``thing.m`` and
``thing.mlapp``).

Signatures
----------

**CHF-10: outputs.** 0.x showed the inputs only: ``stats(values, opts)``.

.. look-example:: /tools/stats.m

   .. mat:autofunction:: stats
      :no-index:

**The signature from the help text.** 0.x took a first help line such as
``ratio(a, b) -> r`` as the signature and left it out of the help. Now the
``function`` line gives the signature, and the help is shown whole. From
``CHANGES.rst``; no issue.

.. look-example:: /tools/ratio.m

   .. mat:autofunction:: ratio

**CHF-08: a file MATLAB cannot call.** Its signature showed ``bad-name.``
and ``m``, split at the dot. It shows its path now, and warns
``mat.not_callable`` on purpose.

.. look-example:: /tools/bad-name.m

   .. mat:autofunction:: /tools/bad-name.m
      :no-index:

Classes
-------

**Issue 53 and Issue 54: events and enumeration members.** 0.x documented
neither; now the sections "Event Summary", here with two events of
``shapes.Canvas``, and "Enumeration Values".

.. look-example:: /+shapes/Canvas.m

   .. mat:autoclass:: shapes.Canvas
      :members: ShapeAdded, Cleared
      :no-index:

.. look-example:: /+shapes/Direction.m

   .. mat:autoclass:: shapes.Direction
      :members:
      :undoc-members:
      :no-index:

**Issue 222 and CHF-70: abstract methods.** A method declared without a body
in a ``methods (Abstract)`` block is documented and shows ``abstract``. The
parser refused one whose name has a dot, ``b = shapes.util.Box(obj)``, which
is a converter and no member, so it is not listed.

.. look-example:: /+shapes/Shape.m

   .. mat:autoclass:: shapes.Shape
      :members:
      :no-index:

**Issue 44 and Issue 299: method files.** A method in its own file has the
attributes that the ``classdef`` file declares for it: ``centroid`` is
sealed, and the private ``validate`` is left out unless
``:private-members:`` is given.

.. look-example:: /+shapes/@Polygon/Polygon.m, /+shapes/@Polygon/centroid.m, /+shapes/@Polygon/validate.m

   .. mat:autoclass:: shapes.Polygon
      :members:
      :no-index:

   .. mat:autoclass:: shapes.Polygon
      :members:
      :private-members:
      :no-index:

**Issue 274: a static method of a class in a namespace.** ``:members:`` left
it out; ``square`` is listed, under "Method Summary".

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members:
      :no-index:

**Issue 180: inherited members.** 0.x listed none of the members that a class
inherits from a class of the project. Now ``:members:`` lists them under
"Inherited Members", and ``:inherited-members:`` describes them. The examples
are on :doc:`features/inherited-members`.

**Issue 275 and Issue 276: a nested function, a block comment before a
method, and a local function after the class.** 0.x left out the method with
the nested function, and hung on the block comment. ``fill`` is documented;
the local function ``check`` is no member.

.. look-example:: /plant/@Tank/Tank.m, /plant/@Tank/level.m

   .. mat:autoclass:: Tank
      :members:
      :no-index:

**Issue 280, Issue 281 and Issue 335: class and member attributes.** An
attribute the extension does not show (``ConstructOnLoad``) gave a warning; an
attribute with a text value (``Access = 'protected'``) or a validator in a
namespace (``{shapes.util.mustBeSize}``) did not parse.

.. look-example:: /+shapes/+util/Box.m

   .. mat:autoclass:: shapes.util.Box
      :members:
      :no-index:

.. look-example::

   .. mat:automethod:: shapes.Canvas.redraw
      :no-index:

**Issue 273: every line of a class's help, fields included.** 0.x dropped the
fields ``:Units:`` and ``:Example:``; the example above shows them.

**Issue 247: a class folder after** ``mat:currentfolder``. The build failed.

.. look-example::

   .. mat:currentfolder:: /+shapes/

   .. mat:autoclass:: shapes.Polygon
      :no-index:

   .. mat:currentfolder:: None

**CHF-40: a default over several lines with** ``...``. It kept every line,
joined by runs of spaces; now its first and last lines.

.. look-example:: /+shapes/Canvas.m

   .. mat:autoattribute:: shapes.Canvas.Palette
      :no-index:

**CHF-39: a section whose members are all left out.** ``:exclude-members:``
left the heading "Property Summary" over nothing; now the section goes.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :members:
      :exclude-members: Width, Height, Palette, NoHelp, MaxShapes, Area, Shapes
      :no-index:

Help text
---------

**Issue 269: a comment block above the** ``function`` **line.** 0.x gave no
help; it is the help now.

.. look-example:: /help_styles/help_above.m

   .. mat:autofunction:: help_above

**Issue 336: a block comment after an entry of an** ``arguments`` **block.**
The file did not parse, and the function was not documented.

.. look-example:: /help_styles/block_in_arguments.m

   .. mat:autofunction:: block_in_arguments

**CHF-23: a block comment at the top of a script.** The whole block was the
help; now it is ``{``, as in MATLAB.

.. look-example:: /scripts/block_help.m

   .. mat:autoscript:: block_help
      :no-index:

**CHF-67: a comment after code.** It was a script's help; now the script has
none.

.. look-example:: /scripts/code_first.m

   .. mat:autoscript:: code_first
      :no-index:

**CHF-28: a block between two members.** It was the help of both; now of the
one below only. ``East`` has its own comment, and ``South`` the block.

.. look-example:: /+shapes/Direction.m

   .. mat:autoenum:: shapes.Direction.East
      :no-index:

   .. mat:autoenum:: shapes.Direction.South
      :no-index:

**CHF-68: a comment on the last line of a member over several lines.** It was
the member's help; the block above is. See ``Palette`` under CHF-40.

**CHF-69: a** ``%`` **line after a comment on the declaration line.** The next
block was taken as help; now there is none.

.. look-example:: /help_styles/empty_after_decl.m

   .. mat:autofunction:: empty_after_decl
      :no-index:

**CHF-30 and E2E-F4: relative paths in help text.** 0.x took an include or an
image from the page's folder; now from the folder of the file.

.. look-example:: /help_styles/with_files.m

   .. mat:autofunction:: with_files
      :no-index:

Files and folders
-----------------

**Issue 271: files that are left out.** ``/tools/draft_idea.m`` matches
``matlab_src_exclude_patterns``: it is not listed. Under ``--nitpicky``, a role with
its path warns ``mat.not_found`` and names the setting; one with its name gets
Sphinx's own warning. Both on purpose.

.. look-example:: /tools/draft_idea.m

   :mat:func:`draft_idea` and :mat:func:`/tools/draft_idea.m`.

**Issue 337: a folder whose name starts with** ``_``. Its files were not
indexed.

.. look-example:: /_internal/under.m

   .. mat:autofunction:: under

Links
-----

**Issue 243: a function with the name of a folder.** ``tools`` is the
function ``/tools.m`` and the name of the folder ``/tools/``; the role links
the function.

.. look-example:: /tools.m

   .. mat:autofunction:: tools

   :mat:func:`tools` and :mat:folder:`/tools/`.

**Issue 184: a member's name alone in the help of its class.** ``add`` in the
member list of ``shapes.Canvas`` links the method.

.. look-example::

   .. mat:autoclass:: shapes.Canvas
      :no-index:

**Issue 246: a role and a section of the same name.** The role linked the
section; now the object.

scale
~~~~~

.. look-example::

   This section is titled ``scale``, and :mat:func:`scale` links the function.

**CHF-09: a path that starts with** ``../``. It was shown as a path from the
project root, ``/plant/Pump.m``, and its warning named ``./plant/Pump.m``.
Now it starts at the current folder. A path that finds nothing keeps the text
written, in the result and in Sphinx's warning ``ref.func``, on purpose.

.. look-example::

   .. mat:currentfolder:: /tools/

   :mat:class:`../plant/Pump.m` and :mat:func:`../plant/nothing.m`.

   .. mat:currentfolder:: None

**CHF-17: the text of** ``:mat:sidecar:``. With a text of its own, the link
was in code font, and without one in plain text; now both are plain text.

.. look-example::

   :mat:sidecar:`/tools/guide.md` and :mat:sidecar:`the guide </tools/guide.md>`.

**FT1-R11: scripts and apps in help text.** "See also" and the auto-links
took classes and functions only. The example is on :doc:`features/auto-link`:
the script ``setup_path`` is linked.

**CHF-15: an object's own name in its help.** It was linked to itself; now
it is text.

.. look-example:: /help_styles/auto_linked.m

   .. mat:autofunction:: auto_linked
      :no-index:

**CHF-12: a role of another object type.** It linked an object of any type
silently, with the role's ``()``; the ``()`` now follow the object.

.. look-example::

   :mat:func:`shapes.Circle` and :mat:class:`scale`.

**CHF-71: a leading dot.** ``:mat:meth:`.area``` found every name that ends
in ``.area``; now it warns ``mat.not_found``, on purpose.

.. look-example::

   :mat:meth:`.area`

Anchors and index entries
-------------------------

**CHF-18: an object described twice on one page.** The second description
took no anchor, without a warning; now it warns ``mat.duplicate``, on
purpose.

.. look-example:: /tools/old_scale.m

   .. mat:autofunction:: old_scale

   .. mat:autofunction:: old_scale

**CHF-36: a namespace name with several folders, to** ``mat:folder``.
``shapes`` has ``/+shapes/`` and ``/extra/+shapes/``. It warned
``mat.ambiguous`` and still described a folder ``shapes/``, with an anchor and
an index entry. Now it warns ``mat.not_found`` with the two paths to write, on
purpose, and gives neither. The name is still shown, as
``.scratch/look-site/issues/03-refused-directive-shows-signature.md`` records.

.. look-example::

   .. mat:folder:: shapes

**CHF-37: a namespace and its only folder.** Both had the index entry
``util (namespace)``. Now the namespace is ``shapes.util (namespace)`` and the
folder, described on :doc:`auto/namespace`, ``/+shapes/+util/ (folder)``. See
the :ref:`genindex`, under S and under the symbols.

**CHF-38, no fix: the order of a listing.** Upper case comes first, as
before; the issue is ``wontfix``. ``bysource`` is by path reference. See
:doc:`auto/namespace`.
