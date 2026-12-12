"""CH-NAMES: MATLAB names and path references."""

from characterization.charsnap import build, copy_project, scenario

# The pages of ``projects/names-edge``: each scenario builds one alone.
_EDGE_PAGES = ("index", "objects", "private", "roles", "filelike", "hidden")


def _edge_build(tmp_path, page, files=None, conf=None, nitpicky=True):
    """Return the build of ``names-edge`` with ``page`` as its only page, the
    root page (the other pages are removed from the copy).
    """
    src = copy_project(
        "names-edge",
        tmp_path,
        files=files,
        remove=[f"{name}.rst" for name in _EDGE_PAGES if name != page],
    )
    return build(
        src, tmp_path, conf={"root_doc": page, **(conf or {})}, nitpicky=nitpicky
    )


def _snapshot_files(result, page):
    """Return the page, inventory and warnings of ``result`` for a snapshot."""
    return {
        **result.pages([page]),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }


@scenario(
    "CH-NAMES-01",
    fixture="names-edge",
    intent="a root function, class and script: their signatures, MATLAB "
    "names, path references, inventory entries and links by name and by path",
    defects=("CHF-10",),
)
def test_ch_names_01_root_objects(tmp_path, snapshot):
    """Page ``objects``: auto directives of the three root files and roles to
    them by MATLAB name and by path reference, ``nitpicky`` on.
    """
    result = _edge_build(tmp_path, "objects")
    assert result.exception is None
    snapshot(_snapshot_files(result, "objects"))


def _namespace_build(tmp_path, add_names):
    src = copy_project("names-namespace", tmp_path)
    return build(
        src,
        tmp_path,
        conf={"matlab_add_namespace_names": add_names},
        nitpicky=True,
    )


@scenario(
    "CH-NAMES-02",
    fixture="names-namespace",
    intent="functions and a class in +nmpkg/+sub/ with matlab_add_namespace_names "
    "on (default): dotted MATLAB names in signatures, index entries, inventory "
    "and links",
)
def test_ch_names_02_namespace_names_on(tmp_path, snapshot):
    """Auto directives of ``+nmpkg/+sub/`` and ``+nmpkg/`` files, a folder, a
    namespace, a hand-written dotted function and roles, the option on.
    """
    result = _namespace_build(tmp_path, add_names=True)
    assert result.exception is None
    snapshot(_snapshot_files(result, "index"))


@scenario(
    "CH-NAMES-03",
    fixture="names-namespace",
    intent="the same namespace page with matlab_add_namespace_names = False: "
    "what the signatures, index entries, inventory and links show then",
)
def test_ch_names_03_namespace_names_off(tmp_path, snapshot):
    """The page of CH-NAMES-02 with ``matlab_add_namespace_names = False``."""
    result = _namespace_build(tmp_path, add_names=False)
    assert result.exception is None
    snapshot(_snapshot_files(result, "index"))


_CLASS_FOLDERS = """\
Class folders
=============

.. mat:autoclass:: NmBox
   :members:

.. mat:autoclass:: nmpkg.NmCls
   :members:

Links
-----

:mat:class:`NmBox`, :mat:class:`@NmBox/NmBox.m`, :mat:meth:`NmBox.nm_open`,
:mat:meth:`@NmBox/NmBox.m.nm_open`, :mat:func:`@NmBox/nm_open.m`,
:mat:class:`nmpkg.NmCls`, :mat:meth:`nmpkg.NmCls.nm_helper`,
:mat:meth:`+nmpkg/@NmCls/NmCls.m.nm_helper`,
:mat:func:`+nmpkg/@NmCls/nm_helper.m`, :mat:folder:`@NmBox/`,
:mat:folder:`+nmpkg/@NmCls/`, :mat:meth:`NmBox.nm_legacy`.
"""

_NM_OPEN = """\
function nm_open(obj)
% NM_OPEN A method file that NmBox.m does not declare.
end
"""


@scenario(
    "CH-NAMES-04",
    fixture="roots/test_naming",
    intent="class folders @NmBox (an undeclared method file) and +nmpkg/@NmCls "
    "(a declared one): names of the class and its methods, and links to them "
    "by MATLAB name, by path and by the method file's own path",
)
def test_ch_names_04_class_folders(tmp_path, snapshot):
    """The ``test_naming`` root with ``@NmBox/nm_open.m`` added and its own
    page; ``@NmBox/sub/nm_legacy.m`` stays (``nitpicky`` in its conf).
    """
    src = copy_project(
        "roots/test_naming",
        tmp_path,
        files={"index.rst": _CLASS_FOLDERS, "@NmBox/nm_open.m": _NM_OPEN},
    )
    result = build(src, tmp_path)
    assert result.exception is None
    snapshot(_snapshot_files(result, "index"))


@scenario(
    "CH-NAMES-05",
    fixture="names-edge",
    intent="private/ and @EdgeBox/private/ functions: their names, that the "
    "class-folder private function is not a method, and which links to them "
    "resolve (no folder, root folder, See also in a method file)",
)
def test_ch_names_05_private_files(tmp_path, snapshot):
    """Page ``private``: the class with its method file, both private
    functions and roles to them; ``matlab_auto_link = "basic"`` links the "See
    also" line of ``@EdgeBox/open.m``.
    """
    result = _edge_build(tmp_path, "private", conf={"matlab_auto_link": "basic"})
    assert result.exception is None
    snapshot(_snapshot_files(result, "private"))


@scenario(
    "CH-NAMES-06",
    fixture="roots/test_naming",
    intent="namespaces, class folders, plain, spaced, private and keyword "
    "folders: MATLAB names, path references and roles on one page",
)
def test_ch_names_06_path_references(tmp_path, snapshot):
    """The ``test_naming`` root as it is: ``nitpicky`` is on in its conf."""
    src = copy_project("roots/test_naming", tmp_path)
    result = build(src, tmp_path)
    assert result.exception is None
    snapshot(
        {
            **result.pages(["index"]),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-NAMES-07",
    fixture="names-edge",
    intent="path references in roles (files, folders, members, ~ and explicit "
    "titles, without .m, backslash, ./ and ../, relative to a current folder): "
    "the text and target each renders",
    defects=("CHF-09",),
)
def test_ch_names_07_role_path_references(tmp_path, snapshot):
    """Page ``roles``: two ``f.m`` files, the folder ``lib/`` and the class
    ``EdgeCls``, and roles of every form to them, ``nitpicky`` on.
    """
    result = _edge_build(tmp_path, "roles")
    assert result.exception is None
    snapshot(_snapshot_files(result, "roles"))


_ODD_NAMES = """\
Odd names
=========

.. mat:autofunction:: bad-name.m

.. mat:autofunction:: +for/nm_kw.m

.. mat:autoclass:: @Bad/Other.m

.. mat:autoclass:: @Bad/bad_fn.m

.. mat:autofunction:: @OldStyle/OldStyle.m

.. mat:autofunction:: @OldStyle/display.m

.. mat:autofolder:: données/
   :members:

.. mat:autofolder:: my folder/
   :members:

.. mat:autofunction:: @NmBox/sub/nm_legacy.m

Links
-----

:mat:func:`bad-name`, :mat:func:`bad_name`, :mat:func:`nm_kw`,
:mat:func:`for.nm_kw`, :mat:class:`Other`, :mat:class:`Bad`,
:mat:func:`bad_fn`, :mat:func:`Bad.bad_fn`, :mat:func:`OldStyle`,
:mat:func:`OldStyle.display`, :mat:func:`display`, :mat:func:`donnees_fn`,
:mat:folder:`données/`, :mat:folder:`my folder/`, :mat:func:`nm_legacy`.
"""


@scenario(
    "CH-NAMES-08",
    fixture="roots/test_apidoc_basics",
    intent="odd file and folder names (bad-name.m, +for/, @Bad/Other.m, "
    "données/, my folder/, old-style @OldStyle/, @NmBox/sub/): mat.not_callable "
    "warnings, the names they get and how they are documented and linked; "
    "the function file @Bad/bad_fn.m given to mat:autoclass shows as a class",
    defects=(
        "FT1-R8",
        "CHF-08",
        "CHF-11",
    ),
)
def test_ch_names_08_odd_names(tmp_path, snapshot):
    """The ``test_apidoc_basics`` root with a page of auto directives and
    roles for its odd names (``nitpicky`` in its conf).
    """
    src = copy_project(
        "roots/test_apidoc_basics", tmp_path, files={"index.rst": _ODD_NAMES}
    )
    result = build(src, tmp_path)
    assert result.exception is None
    snapshot(_snapshot_files(result, "index"))


_FILE_LIKE = {
    "x.m/inner_x.m": "function inner_x()\n% In the folder x.m.\nend\n",
    "y.rst/inner_y.m": "function inner_y()\n% In the folder y.rst.\nend\n",
    "notes.MD/inner_md.m": "function inner_md()\n% In the folder notes.MD.\nend\n",
}


@scenario(
    "CH-NAMES-09",
    fixture="names-edge",
    intent="folders named like a supported file (x.m/, y.rst/, notes.MD/): one "
    "mat.folder_name error each, exit code 0, and nothing in them is "
    "documented or linked",
    defects=(
        "CHF-07",
        "CHF-22",
    ),
)
def test_ch_names_09_file_like_folders(tmp_path, snapshot):
    """Page ``filelike``; the test adds the three folders, ``nitpicky`` on."""
    result = _edge_build(tmp_path, "filelike", files=_FILE_LIKE)
    assert result.exception is None
    snapshot(
        {
            **_snapshot_files(result, "filelike"),
            "exit.txt": f"{result.exit}\n",
        }
    )


@scenario(
    "CH-NAMES-12",
    fixture="names-edge",
    intent='the folders of CH-NAMES-09 with suppress_warnings = ["mat.folder_name"]: '
    "whether the mat.folder_name errors still show",
    defects=("CHF-07",),
)
def test_ch_names_12_file_like_folders_suppressed(tmp_path, snapshot):
    """CH-NAMES-09 with ``suppress_warnings = ["mat.folder_name"]``; its page
    is the same, so only warnings and exit code are kept.
    """
    result = _edge_build(
        tmp_path,
        "filelike",
        files=_FILE_LIKE,
        conf={"suppress_warnings": ["mat.folder_name"]},
    )
    assert result.exception is None
    snapshot({"warnings.txt": result.warnings(), "exit.txt": f"{result.exit}\n"})


@scenario(
    "CH-NAMES-10",
    fixture="names-release",
    intent='matlab_version "R2024a" against "R2026a": 63- and 64-character '
    "function and namespace names (namelengthmax 63 vs 2048) and a function in "
    "a class folder's subfolder (callable only before R2026a)",
    defects=("CHF-08",),
    note="two builds: R2024a/ and R2026a/ each hold a page, inventory and warnings",
)
def test_ch_names_10_release_rules(tmp_path, snapshot):
    """The same project built once per release, ``nitpicky`` on."""
    files = {}
    for version in ("R2024a", "R2026a"):
        src = copy_project("names-release", tmp_path, dest=f"src-{version}")
        result = build(
            src,
            tmp_path,
            conf={"matlab_version": version},
            out=f"out-{version}",
            nitpicky=True,
        )
        assert result.exception is None
        files.update(
            {
                f"{version}/{name}": text
                for name, text in _snapshot_files(result, "index").items()
            }
        )
    snapshot(files)


@scenario(
    "CH-NAMES-11",
    fixture="names-edge",
    intent="Contents.m, pathdef.m, slblocks.m, matlabrc.m and "
    "sl_customization.m: left out of folder listings, and which roles to them "
    "resolve (one documented explicitly)",
)
def test_ch_names_11_special_files(tmp_path, snapshot):
    """Page ``hidden``: ``mat:autofolder`` with ``:members:`` of ``lib/`` and
    the root, ``slblocks.m`` documented explicitly, and roles to every special
    file, ``nitpicky`` on.
    """
    result = _edge_build(tmp_path, "hidden")
    assert result.exception is None
    snapshot(_snapshot_files(result, "hidden"))
