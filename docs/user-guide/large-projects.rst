Large projects
==============

The HTML build of a project with thousands of files can take minutes where it
should take seconds, and write a site of hundreds of megabytes. This page says
why, and which settings and which theme keep the build fast. Its numbers come
from ``scmd apidoc`` pages of two projects, fieldtrip, with 5,332 MATLAB files,
and mtex, with 3,414, and of a generated project of 300 namespaces
(:ref:`large-projects-namespaces`).

In short, in this order:

#. Leave :confval:`matlab_apidoc_separate` off. One page for each file is what
   makes a build slow, not the number of files.
#. Where one page for each file is needed, use shibuya with a collapsed tree,
   as ``scmd quickstart`` sets it up above 50 API pages, and not furo.
#. For several thousand pages, lay the site out as the documentation of
   Python's standard library is: no site tree in the sidebar.

How much each step saves depends on where the site is built
(:ref:`large-projects-processes`):

* **On Windows** a build runs in one process, whatever ``-j`` says. There the
  three steps hold as they stand. With one page for each file, the layout of
  the standard library took about a third to three quarters of shibuya's
  time, and furo did not end: not in 30 minutes for fieldtrip, nor in 15 for
  300 namespaces.
* **On Linux and macOS**, ``-j auto`` spreads the build over the cores. With
  one page for each file, shibuya and the layout of the standard library then
  took about the same time on Linux: choose by their look. The layout of the
  standard library still writes a fifth to a half of shibuya's HTML. furo
  ends, but takes three to eight times as long as shibuya and writes up to
  2 GB of HTML.

:confval:`matlab_apidoc_group` ``= "folder"`` is an option when most files are
in the global namespace: they are then on a page for each folder, in place of
the ranged pages of Global, a hundred files each. ``scmd quickstart`` suggests
``"namespace"`` for every project.

Why a build gets slow
---------------------

Most themes show the site tree in the sidebar of every page. Sphinx builds
that tree for each page again, from the toctrees, and keeps nothing from one
page to the next. A theme that shows the whole tree, every branch open, makes
each page cost as many entries as the site has, so the build grows with pages
× entries. Each page also holds the rendered tree, so the HTML folder grows the
same way.

A theme that collapses the tree shows only the branches on the way from the
root to the page. Sphinx still goes through every entry of each toctree on
that way, so a page costs the entries of those toctrees. The toctrees of the
API pages are narrow (:ref:`how-the-api-pages-are-nested`), so with such a
theme the build grows about as the pages do.

A theme's depth options, such as ``maxdepth`` or ``titles_only``, make the
HTML smaller and the build faster, but the build still grows with pages ×
entries: Sphinx builds the whole tree first and cuts it afterwards. Below,
shibuya with depth 2 and no collapse took fifteen times as long as with the
collapsed tree.

.. _large-projects-processes:

One process or several
----------------------

Sphinx builds in several processes only where Python can fork one, on Linux
and macOS. There ``-j auto`` starts one process for each core, and the reading
and the writing of the pages are shared between them. With the make files that
``scmd quickstart`` writes:

.. code-block:: console

   $ make html SPHINXOPTS="-j auto"

On Windows ``-j`` changes nothing: the build runs in one process. The
gauntlet of the package's tests, 16 projects with their default pages,
took as long with ``-j auto`` as without it on a Windows machine, and from 2.0
to 4.6 times as long as the Linux machine of the tables below took in one
process, the smallest projects left out.

More processes divide the time of a build; they do not change how it grows. A
theme that grows with pages × entries stays the slowest, and on Windows a slow
build has only one core.

What was measured
-----------------

Each cell is one full build: its wall time, and the size of the HTML folder.
"Pages" is the number of API pages that ``scmd apidoc`` wrote, by namespace or
by folder, with :confval:`matlab_apidoc_separate` off and on; the stable
addresses add small files of their own. Most of the pages by namespace are
ranged pages of Global. Each build ran once, on a fast Linux machine of 20
cores, so take a time as a rough one, and as shorter than on most machines.
macOS was not measured.

In one process, with ``-j 1``, as on Windows. Four builds ran at a time:

.. list-table:: fieldtrip, 5,332 files
   :header-rows: 1
   :widths: 34 22 22 22

   * - Pages
     - furo
     - shibuya, collapsed
     - Standard library layout
   * - 43, by namespace
     - 22 s, 15 MB
     - 19 s, 14 MB
     - 19 s, 14 MB
   * - 175, by folder
     - 32 s, 23 MB
     - 20 s, 17 MB
     - 20 s, 16 MB
   * - 3,872, by namespace, ``separate``
     - not done after 30 min
     - 68 s, 110 MB
     - 36 s, 29 MB
   * - 4,004, by folder, ``separate``
     - not run
     - 74 s, 105 MB
     - 39 s, 30 MB

.. list-table:: mtex, 3,414 files
   :header-rows: 1
   :widths: 34 22 22 22

   * - Pages
     - furo
     - shibuya, collapsed
     - Standard library layout
   * - 18, by namespace
     - 17 s, 14 MB
     - 16 s, 14 MB
     - 16 s, 14 MB
   * - 1,504, by namespace, ``separate``
     - 369 s, 351 MB
     - 32 s, 50 MB
     - 22 s, 21 MB

In 20 processes, with ``-j auto``, as on Linux and macOS. One build ran at a
time, beside other work on the machine:

.. list-table:: fieldtrip, 5,332 files, ``-j auto``
   :header-rows: 1
   :widths: 34 22 22 22

   * - Pages
     - furo
     - shibuya, collapsed
     - Standard library layout
   * - 43, by namespace
     - 10 s
     - 9 s
     - 9 s
   * - 175, by folder
     - 11 s
     - 9 s
     - 9 s
   * - 3,872, by namespace, ``separate``
     - 242 s, 1,966 MB
     - 31 s
     - 30 s
   * - 4,004, by folder, ``separate``
     - not run
     - 33 s
     - 31 s

.. list-table:: mtex, 3,414 files, ``-j auto``
   :header-rows: 1
   :widths: 34 22 22 22

   * - Pages
     - furo
     - shibuya, collapsed
     - Standard library layout
   * - 18, by namespace
     - 8 s
     - 8 s
     - 8 s
   * - 1,504, by namespace, ``separate``
     - 44 s
     - 14 s
     - 14 s

The HTML folders have the same size as in one process, but for furo's 3,872
pages, which one process did not finish.

"shibuya, collapsed" is what ``scmd quickstart`` writes for shibuya:

.. code-block:: python

   html_theme = "shibuya"
   html_theme_options = {"toctree_collapse": True, "toctree_maxdepth": 8}

With depth 8 the tree opens the chain of pages above the page and marks it,
down to the files of a namespace six levels deep with
:confval:`matlab_apidoc_separate` (below).
Without ``toctree_collapse``, shibuya shows the whole tree: with
``toctree_maxdepth`` 2 the build of fieldtrip's 3,872 pages took 1,012 s and
48 MB, and with shibuya's defaults it was not done after 30 minutes.

With :confval:`matlab_apidoc_separate` off, the theme matters less: the two
projects have 18 to 175 pages, and furo took at most 1.6 times as long as
shibuya in one process, and 1.2 times in 20. With a page for each of 300
namespaces it took about twice as long in one process (below). With
:confval:`matlab_apidoc_separate` on, fieldtrip has about ninety times as many
pages, and the build grows with them by a factor that depends on the theme.

.. _large-projects-namespaces:

Many namespaces
~~~~~~~~~~~~~~~

fieldtrip and mtex have three namespaces between them. A project of 300
namespaces, each with seven functions and three classes, was generated in two
shapes: **flat**, all 300 at the top, so that the root page lists 300 pages,
and **nested**, ten namespaces with 30 below each. Each cell gives the time in
one process and with ``-j auto``. One build ran at a time, and each ran once,
so take the times as rough.

.. list-table:: 300 namespaces, 3,000 files
   :header-rows: 1
   :widths: 28 24 24 24

   * - Pages
     - furo
     - shibuya, collapsed
     - Standard library layout
   * - 301, flat
     - 35 s; 9 s
     - 20 s; 8 s
     - 15 s; 7 s
   * - 311, nested
     - 37 s; 10 s
     - 16 s; 7 s
     - 15 s; 8 s
   * - 3,301, flat, ``separate``
     - not done after 15 min; 180 s, 1,449 MB
     - 92 s; 29 s, 141 MB
     - 27 s; 24 s, 25 MB
   * - 3,311, nested, ``separate``
     - not done after 15 min; 191 s, 1,655 MB
     - 35 s; 26 s, 61 MB
     - 26 s; 25 s, 28 MB

* With a page for each namespace, furo took about twice shibuya's time in one
  process (1.8 and 2.3 times), and 1.2 and 1.4 times with ``-j auto``. The
  three themes ended within 40 s in one process.
* With a page for each file as well, furo did not end in one process, and with
  ``-j auto`` it wrote 1.4 to 1.7 GB of HTML.
* With a page for each file, the flat shape made shibuya's build 2.6 times as
  long as the nested one in one process, and 1.1 times with ``-j auto``; its
  HTML was 2.3 times as large: every page holds the 300 entries of the root
  page (:ref:`large-projects-wide-level`). The layout of the standard library
  took about the same time in both shapes.

furo
----

furo shows the whole site tree on every page, every branch open, and builds
it for every page even where the sidebar does not show it. It has no option
against that. With one page for each file of fieldtrip, its build did not end
in 30 minutes in one process; in 20 it took 242 s and wrote 1,966 MB of HTML,
eight times shibuya's time. With few pages it is fine, also for a large project: with
:confval:`matlab_apidoc_separate` off, fieldtrip's 43 pages took 22 s.
``scmd quickstart`` suggests furo up to 50 API pages, well below the point
where its build explodes. In one process, furo took 1.14 times as long as
shibuya at 43 pages, 1.6 times at 175, about twice at 300
(:ref:`large-projects-namespaces`), 11.4 times at 1,504, and at about 3,300 it
did not end. 50 is a cautious choice, not a measured limit: nothing was
measured between 311 and 1,504 pages.
``toc_object_entries = False`` does not help it on the API pages (below).

The layout of Python's standard library
---------------------------------------

The documentation of Python's standard library has hundreds of module pages
and shows no site tree in the sidebar. A module page shows its own contents,
the previous and next page, and a line of links to the pages above it. The tree
is in the page bodies only: a chapter page lists its modules, and each list is
short. A reader moves through those pages, the indexes and search.

The API pages of ``scmd apidoc`` are laid out that way already: each page lists
the pages below it, in a short toctree. What is left is the sidebar. With
alabaster, the default theme of Sphinx, in ``conf.py``:

.. code-block:: python

   html_theme = "alabaster"
   html_theme_options = {}
   html_sidebars = {
       "**": ["localtoc.html", "relations.html", "sourcelink.html", "searchbox.html"],
   }

``localtoc.html`` is the page's own contents, ``relations.html`` the line of
parent links with the previous and next page, and ``searchbox.html`` the
search field. ``html_theme_options = {}`` takes away the options of shibuya
that ``scmd quickstart`` writes for more than 50 API pages: alabaster warns of
each one, and a build with ``-W`` fails. A build then costs about the same for
each page, however large the site.

In one process it is the fastest layout, and in 20 as fast as shibuya. Its
HTML folder is the smallest in both.

Contents entries of objects
---------------------------

``toc_object_entries``, a setting of Sphinx, is on by default: a page's own
contents list each documented object that has an entry. Off, they list its
sections only, and a class page no longer names its class there.

On the API pages it saved nothing that could be measured. With one page for
each file, furo took 369 s for mtex with the setting on and 375 s with it off;
shibuya took 68 s and 73 s for fieldtrip, the layout of the standard library
36 s and 37 s. Few objects of the API pages have an entry: a class has one, a
function has none (:doc:`auto-directives`). On pages of your own with many hand-written descriptions
it may save more.

Inherited members
-----------------

By default a class's page has the inherited list: one line for each superclass,
with the names of the members the class inherits
(:ref:`inherited-members`). :confval:`matlab_inherited_members` ``= True``
writes a full description of each of them under every class that inherits it,
with the help text of the class that declares it. In a project with deep class
hierarchies that repeats the same help on many pages. Keep the inherited list
for a large project, and give ``:inherited-members:`` to the few classes that
need full descriptions.

On the API pages, give it in a template of your own (:ref:`apidoc-templates`):
an option written on a page that ``scmd apidoc`` writes is taken away at its
next run, and ``scmd apidoc --check`` fails until then. In a copy of the
package's ``namespace.rst.jinja``, in the folder of
:confval:`matlab_apidoc_templatedir`, these lines before the ``endmacro`` of
its ``autodoc`` macro give the option to the classes named in the list:

.. code-block:: jinja

   {%- if entry.ref in ["Boiler", "plant.Pump"] %}
      :inherited-members:
   {%- endif %}

``folder.rst.jinja`` has the same macro. With
:confval:`matlab_apidoc_separate`, the page of each file comes from
``object.rst.jinja``, where the same lines go after the loop over ``options``,
with ``ref`` in place of ``entry.ref``.

With mtex's 18 pages by namespace, the setting took the build from 16 s
to 34 s in shibuya and from 17 s to 35 s in furo, and the HTML folder from
14 MB to 30 MB: every inherited member also gets its stable addresses.

A deep namespace
----------------

A namespace six or seven levels deep is six or seven pages below the root
page. A collapsed tree opens the chain of pages above the page, and the line
of parent links shows the whole path. In shibuya, ``toctree_maxdepth`` 8
reaches the files of a namespace six levels deep, each on a page of its own
with :confval:`matlab_apidoc_separate`. For a namespace seven levels deep,
give 9, and one more for each level below: else the tree stops at the
namespace and marks no entry on the pages of its files. To reach such a page
without walking down, use the MATLAB Folder Index, which lists every folder
and namespace that a page describes, at any depth. The root page of the API
pages links to it.

.. _large-projects-wide-level:

A wide level
------------

No page groups the folders or namespaces of one level: a folder with 70
folders below it has a toctree of 70 entries. In the layout of the standard
library that costs only the page that lists them. In a theme that collapses
the tree, every page below that level pays for the 70 entries, so the build
still grows with the pages, but faster. With 300 namespaces at the top and one
page for each file, shibuya took 92 s in one process and wrote 141 MB of HTML;
the same namespaces, nested ten by 30, took 35 s and 61 MB
(:ref:`large-projects-namespaces`). Where a level is wide:

* Leave out what does not need documenting. A wide folder is often third-party
  code, such as ``external/`` in fieldtrip, with 70 folders below it. The
  pattern ``"external"`` in :confval:`matlab_src_exclude_patterns` takes it out
  of the API pages and the build: with ``"folder"``, fieldtrip's pages go from
  175 to 58.
* With :confval:`matlab_apidoc_group` ``= "folder"``, try ``"namespace"``: the
  files of plain folders are then on the pages of their namespace.
* For several thousand pages, use the layout of the standard library, where
  the width of a level costs nothing on other pages.
