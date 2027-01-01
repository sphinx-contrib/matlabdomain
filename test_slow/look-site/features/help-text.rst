Help text
=========

Help text is read where MATLAB R2026b finds it, and rendered as reST.

Plain MATLAB style
------------------

.. look-example:: /help_styles/scaled.m

   .. mat:autofunction:: scaled

Help text that is also valid reST
---------------------------------

.. look-example:: /help_styles/scaled_list.m

   .. mat:autofunction:: scaled_list

reST fields
-----------

.. look-example:: /times_two.m

   .. mat:autofunction:: times_two

Google style, read by ``sphinx.ext.napoleon``
---------------------------------------------

.. look-example:: /times_two_napoleon.m

   .. mat:autofunction:: times_two_napoleon

An include and an image
-----------------------

The paths are from the folder of the file, ``help_styles/``, not from the
page.

.. look-example:: /help_styles/with_files.m, /help_styles/snippets/units.txt

   .. mat:autofunction:: with_files

A ``%`` line after a comment on the declaration line
----------------------------------------------------

It ends the search for help: the function has none, and the block below is
not used.

.. look-example:: /help_styles/empty_after_decl.m

   .. mat:autofunction:: empty_after_decl

A ``...`` line above the declaration
------------------------------------

It counts as a comment, so the file is a function, not a script.

.. look-example:: /help_styles/continued_first.m

   .. mat:autofunction:: continued_first

A warning in help text
----------------------

It names the file and the line in it, not the page: the warning of docutils
for the emphasis that does not close is at ``src/help_styles/bad_markup.m``,
``docstring of /help_styles/bad_markup.m:4``, the first line of its
paragraph, on purpose.

.. look-example:: /help_styles/bad_markup.m

   .. mat:autofunction:: bad_markup
