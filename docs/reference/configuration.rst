Configuration values
====================

The values the extension adds to ``conf.py``. Every name in ``conf.py`` that
starts with ``matlab_``, and every ``matlab_*`` name given with ``-D``, must
be one of them. Any other one stops the build with a ``ConfigError`` that
names it and, when one is close, the closest name. Give helper variables
another name, such as ``_matlab_root``.

Each value is checked when the build starts. A wrong value stops the build
with a ``ConfigError`` that names the value and what it must be. A value
that only another kind of build uses gives a ``mat.config`` warning instead,
and the build goes on without it. A value of a type that Sphinx itself warns
about gets Sphinx's warning instead. A ``True`` or ``False`` value accepts
nothing else: ``0`` and ``"yes"`` are errors, while ``-D name=0`` and
``-D name=1`` give ``False`` and ``True``. ``-D name=yes`` is refused by
Sphinx itself, which prints the error in its crash report; it is not a crash
of the extension. :doc:`../user-guide/building` shows how Sphinx prints these
errors.

The project
-----------

These values say which files are the project and how they are read.

.. confval:: matlab_src_code_project_root
   :type: ``str`` or ``None``
   :default: ``None``

   The folder of the MATLAB code. Every path is relative to it. A relative
   path is relative to the Sphinx source directory. A folder that does not
   exist is an error. ``None`` indexes no file.

.. confval:: matlab_src_search_path
   :type: ``list`` of ``str``
   :default: ``None``

   The project's folders on MATLAB's search path, in MATLAB's order, such as
   ``["/", "/tools/"]``. Each is a path from
   :confval:`matlab_src_code_project_root` with a leading ``/``. Required when
   the project root is set, and an error without it; the error for a missing
   list has the MATLAB code that prints it. ``[]`` is allowed. See
   :doc:`/user-guide/search-path`.

.. confval:: matlab_src_off_path_folders
   :type: ``list`` of ``str``
   :default: ``[]``

   The folders to document that are not on the search path, such as
   ``["/examples/", "/tests/"]``, written like those of
   :confval:`matlab_src_search_path`. A folder is in one of the two lists
   only. Setting it needs :confval:`matlab_src_code_project_root`.

.. confval:: matlab_src_search_path_changes
   :type: ``dict``
   :default: ``{}``

   What the search path is for the code of one folder or file, where it differs
   from :confval:`matlab_src_search_path`. A key is a folder of one of the two
   lists, or a file that such a folder brings. A value is a ``dict`` with one or
   more of these keys:

   ``"current_folder"``
      The folder that is MATLAB's current folder when the code runs. Without it
      the code of a file off the search path has the folder of that file, and the
      code of a file on it has none.
   ``"top"``
      A list of folders that come before the search path. One that is on the
      path moves there.
   ``"bottom"``
      A list of folders that come after it.

   .. code-block:: python

      matlab_src_search_path_changes = {
          "/v1/Plain.m": {"current_folder": "/v1/"},
          "/examples/": {"top": ["/examples/helpers/"], "bottom": ["/old/"]},
      }

   Each folder must be in one of the two lists. The entry of a file replaces
   that of its folder completely. Setting it needs
   :confval:`matlab_src_code_project_root`.

.. confval:: matlab_src_exclude_patterns
   :type: ``list`` of ``str``
   :default: ``["README.*", "CHANGES.*", "CHANGELOG.*", "LICENSE.*", "CONTRIBUTING.*", "CODE_OF_CONDUCT.*", "SECURITY.*", "**/node_modules"]``

   Glob patterns, relative to :confval:`matlab_src_code_project_root`, of
   files and folders to leave out, also below a listed folder. An excluded
   folder is not walked. A pattern may start with ``/``, which changes nothing.
   Patterns use ``/`` on every system and match by the rules of Sphinx's
   ``exclude_patterns``: ``*`` matches within one name, ``**`` across folders,
   and a pattern that starts with ``**/`` also matches without it. They match
   with case on every system. A pattern that leaves the project root is an
   error.

   The default leaves out the project's own files at the root, and
   ``node_modules`` in any folder; a list of your own replaces it. Setting it to
   another list than the default or ``[]`` needs
   :confval:`matlab_src_code_project_root`.

   Whatever the patterns, the build leaves out folders whose name starts
   with ``.``, the ``_build`` folder of the Sphinx source directory, and
   folders that Sphinx wrote output to.

.. confval:: matlab_src_sidecar_suffixes
   :type: ``list`` of ``str``
   :default: ``[]``

   The suffixes of sidecar docs, documentation files kept next to the code:
   ``".md"``, ``".rst"`` or both. ``[]``: the project has none. They come
   from the listed folders, as code does. Setting it needs
   :confval:`matlab_src_code_project_root`, and the project root must not
   be the Sphinx source directory. ``".md"`` needs ``myst_parser`` in
   ``extensions``. See :doc:`/user-guide/sidecars`.

.. confval:: matlab_src_fallback_encoding
   :type: ``str`` or ``None``
   :default: ``None``

   The text encoding of the MATLAB files that are not valid UTF-8, a codec
   name Python knows. A file with a byte-order mark is read as the mark
   says, and a file that is valid UTF-8 as UTF-8, whatever this setting is.

   ``None`` reads the others as ISO-8859-1, which MATLAB mostly uses, or on
   Windows in the system's ANSI code page, as MATLAB does there. Each such
   file gets a ``mat.encoding`` warning.

   With an encoding set, a file it can decode gets no warning. Bytes that it
   cannot decode are shown as U+FFFD, with a ``mat.encoding`` warning.

   When curly quotes or dashes are missing on the pages, the file was most
   likely saved as windows-1252, which has them where ISO-8859-1 has control
   characters. Set ``matlab_src_fallback_encoding = "windows-1252"``, or save
   the file as UTF-8. Without either, such a file can look right in a build
   on Windows and not on Linux.

.. confval:: matlab_version
   :type: ``str``
   :default: ``"R2026b"``

   The MATLAB release the code is for, written ``R`` and a year and ``a``
   or ``b``. The supported releases are R2024a to R2026b, and any other one is
   an error. For code of a later release, use the newest supported one. The
   setting decides the naming rules that changed between releases: the
   longest name MATLAB accepts (63 characters before R2025a, 2048 from
   R2025a) and whether a function or script directly in a subfolder of a
   class folder, or in its ``private`` folder, is callable (only before
   R2026a).

The pages
---------

These values are checked by every build. They shape what the auto
directives write (:doc:`../user-guide/auto-directives`), and
:confval:`matlab_add_namespace_names` and
:confval:`matlab_warn_shadowed` the directives and roles written by hand
too.

.. confval:: matlab_show_property_default_value
   :type: ``bool``
   :default: ``True``

   Show a property's default value after its name, and an enumeration
   member's arguments. A default over several lines is shortened to its
   first and last lines: ``{1, ... 3}``.

.. confval:: matlab_show_property_specs
   :type: ``bool``
   :default: ``True``

   Show a property's size, class and validators after its name.

.. confval:: matlab_auto_link
   :type: ``None``, ``"basic"`` or ``"all"``
   :default: ``None``

   Turn names in help text into links: ``"basic"`` in lines that start with
   "See also" and in the member lists of a class's help, ``"all"``
   everywhere. ``None``: no links. See :doc:`../user-guide/help-text`.

.. confval:: matlab_class_signature
   :type: ``bool``
   :default: ``False``

   Show the constructor's arguments in the signature of a class: the names
   of its inputs. Off, a class shows no arguments unless the
   directive gives them.

.. confval:: matlab_add_namespace_names
   :type: ``bool``
   :default: ``True``

   Show the namespace before a name in signatures (``shapes.Circle``), also
   in a signature written by hand.

.. confval:: matlab_inherited_members
   :type: ``bool``
   :default: ``False``

   Describe the members that a class inherits from the classes of the project
   with their help text, as ``:inherited-members:`` does, for every
   ``mat:autoclass`` and every class in a listing, those of the API pages too.
   Off, the page of a class lists their names, each a link.
   ``:inherited-members:`` and ``:no-inherited-members:`` choose for one class,
   whatever this value is. It can triple the size of the HTML output, so leave it
   off for a large project. See :ref:`inherited-members`.

.. confval:: matlab_external_names
   :type: ``list`` of ``str``
   :default: the five regular expressions below

   Regular expressions of names that the project does not document, such
   as MATLAB's own classes. Each entry must be a ``str`` that compiles.
   Under ``-n``, a role whose whole text matches one of them, such as
   ``:mat:class:`handle``` or the ``Bases:`` line of a class derived from
   ``handle``, gives no warning when nothing describes it. A name that an
   inventory of intersphinx has still links (see
   :ref:`links-into-other-projects`).

   .. code-block:: python

      [
          r"handle|dynamicprops",
          r"(matlab|Simulink|event|meta)\..+",
          r"double|single|u?int(8|16|32|64)|logical|char|string|cell|struct",
          r"function_handle|table|timetable|datetime|duration|calendarDuration",
          r"categorical|containers\.Map|dictionary|MException|missing|timeseries",
      ]

.. confval:: matlab_warn_shadowed
   :type: ``bool``
   :default: ``False``

   Give a ``mat.shadowed`` warning for each use of a name that several files
   share where it is searched: in a role, a directive, also one of an API page,
   help text or after ``<`` in a ``classdef`` line. It names the file that MATLAB finds and those that it
   shadows. The code of a file with an entry in
   :confval:`matlab_src_search_path_changes` gets none, and a name that nothing
   uses gets none. See :ref:`which-file-a-name-finds`.

The HTML output
---------------

.. confval:: matlab_stable_urls
   :type: ``bool``
   :default: ``True``

   Write a stable address for every documented object: see
   :doc:`/user-guide/stable-addresses`. Only the ``html`` and ``dirhtml``
   builders write them. The addresses follow ``html_file_suffix`` and
   ``html_link_suffix``. ``False``, and a ``singlehtml`` build, remove
   the files that an earlier build wrote for them. Only HTML builds use the
   value: another build gives a ``mat.config`` warning for a wrong value. A
   value of a type that Sphinx itself warns about gets Sphinx's warning
   instead.

The API pages
-------------

These values are for ``scmd apidoc``, the command that writes the API
pages of a project: one page for each namespace or folder, and a root page
that lists them (:doc:`../user-guide/apidoc`). A build checks the values
too. A value of a type that Sphinx itself warns about gets Sphinx's warning,
as for every other value; an ``int`` where a ``bool`` is expected is not one
of them, and gets the ``mat.config`` warning below. Another value that is not
valid gives a build one
``mat.config`` warning that says it is used only by ``scmd apidoc``, and
the build goes on; only :confval:`matlab_apidoc_output_dir` can stop an
HTML build. Changing one reads no page again. The command reads their
paths relative to the Sphinx source directory that it is given, as a build
does.

.. confval:: matlab_apidoc_output_dir
   :type: ``str`` or ``None``
   :default: ``None``

   The folder of the API pages. HTML builds read it too: they remove the
   HTML of an API page whose source is gone. It is relative to the
   :term:`Sphinx source directory`, also when ``sphinx-build --conf-dir``
   names another :term:`configuration directory`. A value that is not a ``str`` or
   ``None`` stops an HTML build at the start, with a ``ConfigError``.

   A build compares with the API pages that the build before it into the same
   output folder has seen, so an API page deleted before the first build with
   the value set keeps its HTML.

.. confval:: matlab_apidoc_separate
   :type: ``bool``
   :default: ``False``

   Give every listed file a page of its own, named by its path; the
   namespace and folder pages then list those pages in toctrees.

.. confval:: matlab_apidoc_maxdepth
   :type: ``int``
   :default: ``2``

   The ``:maxdepth:`` of the toctrees of the API pages, the number of levels
   of pages they show: 1 or more, or ``-1`` for no limit. See
   :ref:`how-the-api-pages-are-nested`.

.. confval:: matlab_apidoc_tocfile
   :type: ``str``
   :default: ``"index"``

   The name of the root page, as a document name: ``"index"`` is the page
   ``index``. It has at most 180 characters: ASCII letters, digits and
   ``_ . + @ -``. It must not end in ``.``, ``.rst`` or ``.md``, and not be the
   name of a Windows device, such as ``aux`` or ``aux.x``. A namespace or
   folder page whose name the root page would take is given another one, so
   ``"global"`` or ``"root-1"`` is a good value.

.. confval:: matlab_apidoc_templatedir
   :type: ``str`` or ``None``
   :default: ``None``

   A folder of templates that replace the default ones, relative to the
   Sphinx source directory, as the other ``matlab_apidoc_*`` folders are,
   and not to the configuration directory as Sphinx's ``templates_path``
   is. A template in it replaces the default of the same
   name and the others stay; the names and the variables are listed in
   :doc:`../user-guide/apidoc`. The folder must exist.

.. confval:: matlab_apidoc_remove_old
   :type: ``bool``
   :default: ``True``

   Remove the API pages that an earlier run wrote and that are no longer
   pages. Only a file that carries the command's marker line is removed.

.. confval:: matlab_apidoc_group
   :type: ``str``
   :default: ``"namespace"``

   How files are grouped into pages: ``"namespace"`` gives one page to each
   namespace, whatever folders it is spread over, and one to the global
   namespace, titled Global; ``"folder"`` gives one page to each folder
   that has a file or a sidecar doc to list. A class folder gets no page:
   its files are on the page of the folder above. A page lists the ones below
   it, and the root page the top ones (:ref:`how-the-api-pages-are-nested`).

.. confval:: matlab_apidoc_page_size
   :type: ``int``
   :default: ``100``

   The most items, files and sidecar docs, on one namespace or folder page,
   1 or more. A group with more gets an overview page, which lists ranged
   pages, each titled with the numbers of its first and last item. Which page an item is on can change
   when files are added or removed.

.. confval:: matlab_apidoc_private
   :type: ``bool``
   :default: ``False``

   List the files below a ``private`` folder, but for those
   :ref:`MATLAB cannot call <files-matlab-cannot-call>`, such as a class.
   Sidecar docs in a ``private`` folder are listed either way, and so are the
   files of a plain folder below it that :confval:`matlab_src_search_path`
   lists.

The API check
-------------

These values are for the builder ``matlab-api-check``, which looks for
objects without help (:doc:`../user-guide/api-check`). A wrong value, a
rule or a section that does not exist included, stops the check with an
error. Another build gets Sphinx's own warning or one ``mat.config``
warning for it, and goes on. Changing one reads no page again.

.. confval:: matlab_api_check_rules
   :type: ``dict``
   :default: ``{}``

   A severity for each rule it names, ``"error"``, ``"warning"`` or
   ``"ignore"``. Every other rule keeps its default:

   .. list-table::
      :header-rows: 1
      :widths: 30 15 55

      * - Rule
        - Default
        - What it wants
      * - ``description``
        - error
        - A function, class, script or app has a first help line.
      * - ``method-description``
        - error
        - A method has a first help line.
      * - ``property-description``
        - warning
        - A property has a comment.
      * - ``event-description``
        - warning
        - An event has a comment.
      * - ``inputs``, ``outputs``, ``name-value``
        - error
        - The help has a section for them, or each has a comment in an
          ``arguments`` block.
      * - ``example``, ``method-example``
        - warning
        - The help has an example section.
      * - ``sidecar-documented``
        - error
        - A page renders the sidecar doc: the root page, one that a toctree
          includes, or an orphan.
      * - ``sidecar-links``
        - error
        - The links and images of a sidecar doc exist.

.. confval:: matlab_api_check_ignore_patterns
   :type: ``list`` of ``str``
   :default: ``[]``

   Glob patterns of path references not to check, such as
   ``/+pkg/Cls.m.helper``, with the rules of
   :confval:`matlab_src_exclude_patterns`.

.. confval:: matlab_api_check_files
   :type: ``None``, ``list`` of ``str`` or ``str``
   :default: ``None``

   The files to check, as paths or glob patterns below the project root, with
   the rules of :confval:`matlab_src_exclude_patterns`: ``/`` separates
   folders, also on Windows. ``None`` for every file. A folder ends with ``/``
   and takes every file below it. A ``str`` is a list
   separated by commas or line breaks, as ``-D matlab_api_check_files=a.m,b.m``
   gives it. There a name with a comma is written with ``?`` in its place:
   :ref:`api-check-command-line`.

.. confval:: matlab_api_check_files_from
   :type: ``str`` or ``None``
   :default: ``None``

   A text file with one more entry of :confval:`matlab_api_check_files` on
   each line, such as a list of changed files. A comma separates nothing
   there. The file is read as UTF-8, from the working folder when the path is
   relative. A file that cannot be read stops the check; another build does
   not read it.

.. confval:: matlab_api_check_ignore_unmatched
   :type: ``bool``
   :default: ``False``

   ``True``: an entry that selects no file does not fail the check.

.. confval:: matlab_api_check_section_labels
   :type: ``dict``
   :default: ``{}``

   For each section it names, the labels that start it, in place of the
   built-in ones. The sections are ``inputs``, ``outputs``, ``name-value``
   and ``example``. A label is text without ``:``, matched in any case. The
   entry ``"<built-in>"`` adds the built-in labels.

Removed values
--------------

These values are gone. Each stops the build with an error that says
what to do instead.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Value
     - Instead
   * - ``matlab_src_dir``
     - Set :confval:`matlab_src_code_project_root`, relative to the Sphinx
       source directory, and list the folders to document in
       :confval:`matlab_src_search_path` and
       :confval:`matlab_src_off_path_folders`.
   * - ``matlab_src_include_patterns``
     - List the folders of MATLAB's search path in
       :confval:`matlab_src_search_path`, and the other folders to document in
       :confval:`matlab_src_off_path_folders`.
   * - ``matlab_keep_package_prefix``
     - Nothing: objects are referenced by path, which keeps ``+``, and
       signatures show MATLAB names, without ``+``.
   * - ``matlab_short_links``
     - Nothing: signatures show MATLAB names by default.
   * - ``matlab_src_encoding``
     - Set :confval:`matlab_src_fallback_encoding`, which is used only for
       files that are not valid UTF-8.
   * - ``matlab_link_shadowed_files_to_chooser_pages``
     - Nothing: a MATLAB name links the file that MATLAB's search path chooses.
       Link a shadowed file by its path reference, and set
       :confval:`matlab_warn_shadowed` to be told of each such name.
