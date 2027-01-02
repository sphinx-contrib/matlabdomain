Glossary
========

The words of Sphinx that these docs use, in other words than the `Sphinx
glossary <https://www.sphinx-doc.org/en/master/glossary.html>`_, and the words
of this extension that a MATLAB user meets first. Where this page and the
Sphinx glossary differ on a word of Sphinx, the Sphinx glossary is right.
The words of this extension mean here what they mean to the people who work
on it, whose glossary in the repository is exact where this page is plain:
this page leaves out what a user does not need, and never says otherwise.

Other pages link their words here.

.. glossary::
   :sorted:

   API
      The functions, classes and other parts of a project that its users
      call. API pages say how to call them and what they return.

   API page
      A page that ``scmd apidoc`` writes from the MATLAB code, as opposed to
      one that a person writes (:doc:`../user-guide/apidoc`).

   builder
      The part of Sphinx that writes an output or makes a check. The ``html``
      builder writes web pages; ``matlab-api-check`` checks the
      :term:`help text` of the MATLAB files.

   configuration directory
      The folder of the ``conf.py`` that ``sphinx-build`` reads first: the
      first folder that ``sphinx-build`` takes, unless its ``--conf-dir``
      option names another one. The word is Sphinx's.
      The relative paths of ``html_static_path`` and ``templates_path``
      start there. Those of ``exclude_patterns``, of an inventory in
      ``intersphinx_mapping``, of :confval:`matlab_src_code_project_root`
      and of :confval:`matlab_apidoc_output_dir` start at the
      :term:`Sphinx source directory`. The description of another setting says
      where its paths start.

      The two folders differ in three cases: with ``--conf-dir``; under
      sphinx-multiversion, which builds each version in that version's copy,
      with the configuration directory of the checkout that it runs in; and
      under sphinx-multiproject, which sets a Sphinx source directory for each
      project and keeps the configuration directory, also for a path that the
      ``conf.py`` of a project sets.

   cross-reference
      A link to a documented item or place: a function, a page, a section or
      a word of this glossary. A :term:`role` writes it by name.

   directive
      A command of :term:`reStructuredText` for a block of a page.
      ``.. mat:autofunction:: times_two`` describes a MATLAB function. A
      directive can take options and content in the lines below it.

   Docutils
      The Python package that reads :term:`reStructuredText`. Sphinx builds
      on it and adds its own directives, roles and builders.

   doctree
      The tree in which Sphinx holds a page after reading it. Sphinx keeps
      the doctrees of a build in a folder of their own, the
      :term:`doctree directory`, so that the next build reads only the pages
      that changed. A reader of the site does not need that folder: it is
      kept out of the folder that is published.

   doctree directory
      The folder of the :term:`doctrees <doctree>` of a build.
      ``sphinx-build -M html docs docs/_build`` puts it at
      ``docs/_build/doctrees``, beside the :term:`output directory`. With
      ``--builder html`` and no ``--doctree-dir`` it is ``.doctrees`` inside
      the output directory, where a tool that publishes that folder
      publishes it too. The word is Sphinx's, and ``--doctree-dir`` names
      the folder.

   document name
      The path of a page from the :term:`Sphinx source directory`, with
      ``/`` on every system and without the suffix: ``user-guide/quickstart``
      names a page of this site.

   domain
      A group of directives and roles for one language. The ``mat`` domain
      describes MATLAB objects and links to them; ``py`` does the same for
      Python.

   environment
      What Sphinx keeps of the pages between two builds, so that it can
      resolve links and read only the pages that changed.

   extension
      A Python package or module that adds to what Sphinx does. This one,
      ``sphinxcontrib.matlab``, adds the ``mat`` domain.

   help text
      The comment block that MATLAB's ``help`` shows for a file or a member,
      before or after its declaration. The auto directives read it
      (:doc:`../user-guide/help-text`).

   inventory
      The file ``objects.inv`` of a built site, which lists the objects it
      documents and their addresses. Other Sphinx sites link to them through
      it, with ``sphinx.ext.intersphinx``.

   markup
      The marks in plain text that give it structure, such as the line under
      a heading or the backticks of a link. A parser turns them into the
      parts of a page.

   MATLAB name
      The name by which MATLAB calls an object, such as ``geom.Circle.area``.
      Pages show it. Objects often share one, such as two files ``f.m`` in
      different folders. They share a :term:`path reference` only in a rare
      case: the method ``m`` of the class in ``Odd.m`` and a file ``Odd.m.m``
      beside it.

   MyST
      A Markdown that can write Sphinx's directives and roles, read by the
      Python package ``myst-parser``. It takes the place of
      :term:`reStructuredText` on the pages that use it.

   napoleon
      The Sphinx extension ``sphinx.ext.napoleon``, which reads help text in
      the style of Google and NumPy: headings such as ``Args:`` and
      ``Returns:`` become sections. Named in ``extensions`` in ``conf.py``, it
      reads MATLAB help text too.

   object
      Anything that a page documents: a function, a class, a script, an App
      Designer app, a member of a class, a folder or a namespace. A
      directive describes it, and a role links to it. It is not an instance
      of a class, which MATLAB also calls an object.

   path reference
      The name of an object by its path from the :term:`project root`, which
      starts with ``/``: ``/tools/scale.m``, ``/+geom/@Circle/Circle.m``, or
      ``/tools/`` for a folder. Settings and pages use it to name a file that
      its :term:`MATLAB name` does not find, such as one that another file of
      that name shadows (:doc:`../user-guide/directives-and-roles`).

   output directory
      The folder that a :term:`builder` writes into, and that a site is
      published from. ``sphinx-build -M html docs docs/_build`` puts it at
      ``docs/_build/html``; with ``--builder html`` it is the second folder of
      the command, after the :term:`Sphinx source directory`. The word is
      Sphinx's.

   PATH
      The list of folders in which the system looks for a command, such as
      ``uv``. It has nothing to do with MATLAB's :term:`search path`.

   project root
      The folder of the MATLAB code, set by
      :confval:`matlab_src_code_project_root`. Every :term:`path reference`
      starts there.

   reStructuredText
   reST
      The plain-text format of Sphinx pages, in files that end in ``.rst``,
      with headings, links, directives and roles.

   role
      Markup inside a line of text. ``:mat:func:`times_two``` links to the
      description of the MATLAB function ``times_two``.

   root document
      The first page of a site, usually ``index.rst``. Its :term:`toctree`
      joins the other pages.

   search path
      The project's folders on MATLAB's search path, in MATLAB's order, which
      :confval:`matlab_src_search_path` lists. It decides which file a
      :term:`MATLAB name` finds. A folder on it brings its own files and
      those of its ``+``, ``@`` and ``private`` folders, not those of its
      other subfolders, which the setting lists too when they are on the
      path. Folders off the path, such as those of examples, are listed
      apart, in :confval:`matlab_src_off_path_folders`
      (:doc:`../user-guide/search-path`).

   sidecar doc
      A page in reST or Markdown kept beside the MATLAB code that it
      documents (:doc:`../user-guide/sidecars`).

   signature
      The outputs, name and inputs of a function or a method, as its
      ``function`` line writes them: ``[total, count] = f(x, y)``. Sphinx
      shows it above the description.

   Sphinx
      The Python program that ``sphinxcontrib.matlab`` extends. It reads
      pages in reStructuredText or Markdown and writes HTML or another output
      through a :term:`builder`.

   Sphinx source directory
      The folder of a Sphinx project's pages, usually ``docs``, which Sphinx
      calls the source directory. It is the first folder that ``sphinx-build``
      takes, the same folder in each version's copy under sphinx-multiversion,
      or a folder that sphinx-multiproject sets for a project. The relative
      paths of some settings, such as that of the :term:`project root`, start
      there, and those of others at the :term:`configuration directory`; the
      definition of that word lists both. It need not be the folder of the
      MATLAB code: the word says nothing about where the code is.

   theme
      The look and the navigation of the HTML site, chosen by
      ``html_theme`` in ``conf.py``. This site uses Furo.

   toctree
      A directive that joins pages into a table of contents. It makes the
      order of the pages and, in most themes, the navigation in the sidebar.

   virtual environment
      A Python of its own for one project, with its own installed Python
      packages. uv keeps it in the folder ``.venv`` of the project.
