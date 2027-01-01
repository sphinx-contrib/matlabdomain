Stable addresses
================

An HTML build gives each documented object a stable address below ``mat/``,
a small file that leads to the page the object is on now. The "¶" link of
each description leads there.

Try these, from the root of the built site:

* ``mat/name/shapes.Circle.html``, the MATLAB name of a class
* ``mat/ref/+shapes/Circle.m.html``, its path reference
* ``mat/ref/tools/index.html``, a folder
* ``mat/ref/my~20folder/spaced.m.html``, a name with a space
* ``mat/name/no_such_thing.html``, no object: the site's ``404.html``

.. raw:: html

   <ul>
   <li><a href="../mat/name/shapes.Circle.html">mat/name/shapes.Circle.html</a></li>
   <li><a href="../mat/ref/+shapes/Circle.m.html">mat/ref/+shapes/Circle.m.html</a></li>
   <li><a href="../mat/ref/tools/index.html">mat/ref/tools/index.html</a></li>
   <li><a href="../mat/ref/my~20folder/spaced.m.html">mat/ref/my~20folder/spaced.m.html</a></li>
   <li><a href="../mat/name/no_such_thing.html">mat/name/no_such_thing.html</a></li>
   </ul>

The links above are plain HTML: a page of the site cannot know the address as
a role. A role to the object links the page where it is described:
:mat:class:`shapes.Circle`.
