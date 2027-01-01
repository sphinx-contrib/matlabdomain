matlabdomain look site
======================

A small MATLAB project in ``src/`` and the pages that document it, to browse
what ``sphinxcontrib-matlabdomain`` renders. Each example shows its MATLAB
file and its reST first, then the result in a blue frame.

What to look for: what the auto directives render, the new features of
1.0.0, the bug fixes, and whatever looks wrong and no design described.

An object has its anchor and its index entry on one page only. Where a page
shows an object again, its directive has ``:no-index:``, so the build gives
no ``mat.duplicate`` warning.

The folder index of the project is :ref:`mat-folderindex`; the general index
is :ref:`genindex`.

.. toctree::
   :caption: Auto directives
   :maxdepth: 1

   auto/function
   auto/script
   auto/class
   auto/method
   auto/attribute
   auto/event
   auto/application
   auto/folder
   auto/namespace
   auto/sidecar

.. toctree::
   :caption: Roles
   :maxdepth: 1

   roles

.. toctree::
   :caption: New features
   :maxdepth: 1

   features/paths
   features/search-path
   features/signatures
   features/help-text
   features/auto-link
   features/class-and-namespace
   features/property-and-method-file
   features/inherited-members
   features/hand-written
   features/stable-addresses

.. toctree::
   :caption: Bug fixes
   :maxdepth: 1

   fixes
