Stable addresses
================

An object can move to another page of the site: an API page is split, or a
page is renamed. So an HTML build gives every documented object a **stable
address**, a small file that leads to the page the object is on now. A link
to that address keeps working when the object moves.

:confval:`matlab_stable_urls` turns this on, which is the default. Only the
``html`` and ``dirhtml`` builders write stable addresses. ``singlehtml``,
EPUB and every other builder write none.

What the build writes
---------------------

Below the output folder, besides Sphinx's own pages:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - File
     - What it is
   * - ``mat/ref<path reference>.html``
     - The address of one object, by its path reference:
       ``/util/scale.m`` is ``mat/ref/util/scale.m.html``. A folder's is
       ``mat/ref/<folder>/index.html``.
   * - ``mat/name/<MATLAB name>.html``
     - The address of a MATLAB name: ``mat/name/geom.Circle.html``. It leads
       to the object that the name finds on MATLAB's search path, when a page
       describes it. A file that another one shadows, a file off the search
       path, a private file and a file MATLAB cannot call have no such address.
   * - ``mat/refs.js``
     - What the script reads.
   * - ``mat/choosers.json``
     - What the chooser pages (below) were made from, so that the next build can
       leave them alone. Only an ``html`` build writes it: a ``dirhtml``
       build writes its chooser pages without the theme and needs none.
   * - ``_static/mat_urls.js``
     - A script that every page loads.
   * - ``404.html``
     - The page a web server shows for an address that does not exist.

A name in a file name is written with ``~`` and two hex digits for a
character that a file name may not hold, as the API pages are:
``/my folder/`` is ``mat/ref/my~20folder/``.

The other links of the site point to these addresses:

- The "¶" link of an object leads to the address of its MATLAB name when
  that name finds the object, and to its own address otherwise.
- The ``mat`` items of ``objects.inv`` lead to the objects' own addresses,
  or for an object without a file to the address of its MATLAB name, unless the
  name finds a file or a namespace. So another project that links with intersphinx follows an
  object to its new page, also with an old copy of the inventory. An item has
  the object's MATLAB name only when the name finds that object, so the name
  leads another project to the file that MATLAB runs.

The script serves an address that was kept from an earlier build, such as
``api/global.html#mat-/util/scale.m`` after ``scale.m`` moved to another page:
when the page has no such anchor, it opens the object's stable address. On
the ``404.html`` page it does the same for a page that is gone, and it points
the page's start link to the site's root. GitHub Pages shows the ``404.html`` at
the root of a site for an address that has no page (:doc:`publishing`).

Names that differ only in letter case
-------------------------------------

An address keeps the exact name. ``CaseDemo`` is
``mat/name/CaseDemo.html``, and ``casedemo`` is ``mat/name/casedemo.html``.
The same holds for path references: the members ``/Circle.m.area`` and
``/Circle.m.Area`` have an address each. So the address of ``CaseDemo`` stays
the same when ``casedemo`` is documented too.

A file system that ignores case, as on Windows and on macOS by default,
cannot hold both files. There the two names share one **chooser page**, which
lists the objects of both. It has the spelling that comes first in sorted
order, upper case before lower case: ``mat/name/CaseDemo.html``. Every link
to either name leads there. The build asks the output folder itself, so a
drive on Linux that ignores case counts too. Build with ``-v`` to see the
shared pages.

A site built where case is kept apart, such as on Linux, and then copied to
a file system that ignores case keeps only one of the two files: unzipped on
a Mac or synced to a Windows server, ``mat/name/casedemo.html`` replaces
``mat/name/CaseDemo.html``, or the other way round. Deploy the site from
where it was built, or build it where it is served.

The suffixes
------------

The address files take the suffix of the build's pages, which
Sphinx's ``html_file_suffix`` sets, and the links to them that of the page
links, which ``html_link_suffix`` sets. With
``html_file_suffix = ".htm"`` and ``html_link_suffix = ""`` the file
``mat/ref/util/scale.m.htm`` is linked as ``mat/ref/util/scale.m``. A
suffix that cannot name a file, longer than 20 bytes or with another
character than ``A-Z a-z 0-9 _ . + @ - ~``, gives a ``mat.stable_url``
warning, and the build writes no stable address. ``404.html`` keeps its
name.

Files of the project
--------------------

The build writes over and removes only files that it wrote, which carry the
line ``sphinxcontrib-matlabdomain stable address``. A file of the project at
one of the paths above, or a link on the way to one, stops the build with
an error, and nothing is written over. Most are found before a page is
written; a file that ``html_extra_path`` or ``html_static_path`` copies
there is found at the end of the build:

.. code-block:: text

   matlab_stable_urls: '<path>' is in the way of a file of the stable
   addresses, and the build does not overwrite a file it did not write.
   Remove or rename it (html_extra_path or html_static_path may copy it
   there), or set matlab_stable_urls = False.

A ``404.html`` of the project's own is the exception: it stays, and the
build writes none.

A build removes the address files of the objects that are gone, and with
:confval:`matlab_stable_urls` off, or with ``singlehtml``, it removes every
file that an earlier build wrote for the stable addresses. The output
folder then holds what a build from scratch writes. A build of another
kind, such as EPUB or LaTeX, into the same folder touches none of them. A
file that cannot be written gives a ``mat.stable_url`` warning, and its
object's item in ``objects.inv`` keeps the page's address.

What is written again
---------------------

When an object moves to another page, or one is added or removed, the build
writes again every page that links to an object, so that its links lead to
where the objects are now. The address files, the chooser pages and the
inventory are those of a build from scratch.
