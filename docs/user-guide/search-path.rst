The search path
===============

Which file a name finds in MATLAB depends on MATLAB's *search path*, the
ordered list of folders in which MATLAB looks. The extension runs no MATLAB, so
``conf.py`` holds the list:

.. code-block:: python

   matlab_src_code_project_root = "../src"
   matlab_src_search_path = [
       "/",
       "/tools/",
       "/lib/",
   ]
   matlab_src_off_path_folders = ["/examples/"]

:confval:`matlab_src_search_path` has the project's folders on MATLAB's search
path, in MATLAB's order: of two files of one name, the first is found. Folders
of MATLAB itself and folders outside the project root are not in it.
:confval:`matlab_src_off_path_folders` has the other folders to document, whose
files are not on the path, such as examples and tests. The two lists say which
files the project has.

What a folder brings
--------------------

A listed folder brings the files in it and those in its ``+``, ``@`` and
``private`` folders, at any depth. It does not bring its other subfolders:
``"/tools/"`` brings ``/tools/scale.m``, ``/tools/+geom/area.m`` and
``/tools/private/fit.m``, but not ``/tools/old/scale.m``. So a new folder must be
added to one of the lists; :doc:`unlisted-folders` prints the folders of code
that are in neither, and can check that in CI.

A file that no listed folder brings is not in the project: it gets no page and
no warning of its own. A directive that names it says which folder to add. The
same holds for sidecar docs (:doc:`sidecars`).

An entry is the path of a folder from the project root, with a leading ``/``;
``"/"`` is the root itself. A missing ``/`` at the end does no harm. These
entries stop the build with an error that names them:

* a ``+``, ``@``, ``private`` or ``resources`` folder, which MATLAB refuses on its
  path. List the folder above it. A plain folder below one, such as
  ``/private/more/``, may be listed.
* an entry without a leading ``/``;
* a folder outside the project root, also when a link leads there;
* a folder in another letter case than on disk;
* a folder that is twice in a list, or in both lists.

A folder that does not exist gives a ``mat.config`` warning, and fails the
:doc:`API check <api-check>`: after a rename its files would otherwise be
missing without a word. :confval:`matlab_src_exclude_patterns` comes first: a
file or folder that it matches is left out, also below a listed folder.

.. _export-the-search-path:

Print the list from MATLAB
--------------------------

:doc:`quickstart` writes a first list. It reads ``matlab.toml`` or a ``.prj``
project, and without either it guesses the order of ``genpath``. Start-up code
may change the path, so MATLAB itself knows best. Open the project in MATLAB,
run its start-up code, and then run this, with the root filled in:

.. code-block:: matlab

   root = "<the project root>";
   here = cd(root); root = string(pwd); cd(here);
   folders = split(string(path), pathsep);
   inside = startsWith(folders + filesep, root + filesep, IgnoreCase=ispc);
   below = extractAfter(folders(inside), strlength(root));
   for folder = below(~contains(below, filesep + "."))' + filesep
       names = string({dir(root + folder).name});
       if any(endsWith(names, [".m" ".mlapp"]) | startsWith(names, ["+" "@"]) ...
               | names == "private")
           fprintf('    "%s",\n', strrep(folder, filesep, "/"))
       end
   end

It prints the lines of the list, in the order of the path. Folders outside the
root, folders without MATLAB code, and everything below a folder whose name
starts with ``.`` are left out. Links in the root are resolved, as they are in
MATLAB's path. The folders to document that are not on the path, such as
examples, are not in the list: :doc:`unlisted-folders` prints them, in the
same form, for :confval:`matlab_src_off_path_folders`.

The code was run on Linux. On macOS nothing was tried. On Windows the code
itself was not run, but what it rests on was: ``genpath`` has the same order
there as on Linux, and the path holds each folder in the letter case of the
disk.

Two files of one name
---------------------

Keep both. The order of the list decides which one the name links, as it decides
in MATLAB which one runs; the other is documented too, and is linked by its path.
:ref:`which-file-a-name-finds` has the whole order. Set
:confval:`matlab_warn_shadowed` to see every place where such a name is used.

Code that changes the path
--------------------------

An example or a test often calls ``addpath`` or ``cd`` before it uses other
files. The build does not run code, so name what changes in
:confval:`matlab_src_search_path_changes`:

.. code-block:: python

   matlab_src_off_path_folders = ["/examples/", "/examples/helpers/"]
   matlab_src_search_path_changes = {
       "/examples/": {"top": ["/examples/helpers/"]},
   }

Each folder of an entry must be in one of the two lists.

An entry holds where the text stands in a file that ``/examples/`` brings: its help
text, its ``classdef`` line and the content of its description. The other text of a
page has the listed path. Without the entry, a name that only
``/examples/helpers/`` has finds nothing and stays text, and its ``mat.off_path``
warning gives the entry to add. An entry is for a single folder or file:
``"/examples/"`` says nothing about ``/examples/more/``.

.. _search-path-long-list:

A long list
-----------

A list of hundreds of folders is easier to keep in a file of its own. Paste what
MATLAB prints into ``search_path.txt`` beside ``conf.py``, and read it there. The
file is UTF-8; ``utf-8-sig`` reads it also when it starts with the byte order
mark that some Windows tools write:

.. code-block:: python

   from pathlib import Path

   _file = Path(__file__).with_name("search_path.txt")
   _lines = _file.read_text(encoding="utf-8-sig")
   matlab_src_search_path = [
       line.strip(' ",') for line in _lines.splitlines() if line.strip()
   ]
