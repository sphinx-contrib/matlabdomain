Roadmap
=======

What may come after 1.0. None of it is planned for a release, and none of it
is available yet.

The list of record is the GitHub milestone `Parked, Wishlist`_. Where this
page and the milestone differ, the milestone is right. Three items stand out.

Simulink
--------

Documenting Simulink models and libraries (``.slx``, ``.mdl``): `#409`_. It
comes as a new file type beside those of ``.m`` and ``.mlapp`` files (:doc:`architecture`,
"File types").

MATLAB markup in help text
--------------------------

Reading help text as MATLAB's publishing markup, the one that ``publish``
renders, in place of reStructuredText: `#140`_. ``help`` and ``doc`` show that
markup as it was typed, and it reads well as plain text. A project could then
write one help text that reads well in ``help`` and ``doc`` and that Sphinx
renders. It needs someone who will use it to build it.

The help text of ``arguments`` blocks
-------------------------------------

An ``scmd`` command that writes what the ``arguments`` blocks of a function
declare, with their comments, into the inputs, outputs and name-value sections
of its help text, so that MATLAB's ``help`` shows them and the two stay in
step: `#265`_. It is a command and not a builder, since a build writes only
to its output and doctree folders.

.. _Parked, Wishlist: https://github.com/sphinx-contrib/matlabdomain/milestone/4
.. _#409: https://github.com/sphinx-contrib/matlabdomain/issues/409
.. _#140: https://github.com/sphinx-contrib/matlabdomain/issues/140
.. _#265: https://github.com/sphinx-contrib/matlabdomain/issues/265
