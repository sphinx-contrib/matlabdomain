Scripts: ``mat:autoscript`` and ``mat:autodata``
================================================

A script has no signature: its help text is its first comment block.

A script
--------

.. look-example:: /tools/setup_path.m

   .. mat:autoscript:: setup_path

A script in another folder, by its path
---------------------------------------

.. look-example:: /scripts/shapes_demo.m

   .. mat:autoscript:: /scripts/shapes_demo.m

``mat:autodata``
----------------

``mat:autodata`` documents a script as ``mat:data``. This one is in
``/examples/``, which is off the search path, so it is named by its path.

.. look-example:: /examples/demo_plot.m

   .. mat:autodata:: /examples/demo_plot.m

A file MATLAB reads by name
---------------------------

``startup.m`` in a plain folder has no MATLAB name: it is found by its path
only, and gives no warning about its name.

.. look-example:: /tools/startup.m

   .. mat:autoscript:: /tools/startup.m

``Contents.m`` of a folder is one too.

.. look-example:: /tools/Contents.m

   .. mat:autoscript:: /tools/Contents.m

Local functions first, then code
--------------------------------

MATLAB takes this file as a script, not a function: code comes after the
local function. Its help is the comment block at its top.

.. look-example:: /scripts/local_first.m

   .. mat:autoscript:: local_first

A block comment at the top
--------------------------

MATLAB's ``help`` shows only ``{`` for this script, and so does the page.

.. look-example:: /scripts/block_help.m

   .. mat:autoscript:: block_help

A comment after code
--------------------

A comment block after code is no help of a script: the description has
none.

.. look-example:: /scripts/code_first.m

   .. mat:autoscript:: code_first
