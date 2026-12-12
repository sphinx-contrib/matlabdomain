"""CH-NSPACE: namespace and folder pages.

The fixtures ``nspace-*`` are small projects with their code below ``src/``
(the project root) and one page per scenario; a build keeps only that page
(the others are removed from the copy, ``root_doc`` is the page), so its
warnings are the scenario's. ``nspace-single`` has the namespace ``geo`` in
one folder, with a ``Contents.m``, a class folder, ``private/`` and the
inner namespace ``geo.io``, and a plain folder ``lib/`` with a
``Contents.m``; ``nspace-multi`` the namespace ``p`` in ``a/+p/`` and
``b/+p/``, which both have ``shared.m``; ``nspace-folders`` the plain folder
``tools/`` with every kind of subfolder, the namespace ``multi`` in two
folders and ``solo`` in one; ``nspace-nested`` the namespaces ``a``,
``a.b`` and ``a.b.c`` with class folders. Every build is ``nitpicky``.
"""

from characterization.charsnap import build, copy_project, scenario

#: The pages of each fixture.
_PAGES = {
    "nspace-single": ("members", "contents"),
    "nspace-folders": ("listing", "folder", "missing"),
    "nspace-nested": ("namespaces", "folders"),
}


def _page_build(tmp_path, fixture, page, files=None):
    """Return the build of ``fixture`` with ``page`` as its only page, the
    root page (the fixture's other pages are removed from the copy).
    """
    src = copy_project(
        fixture,
        tmp_path,
        files=files,
        remove=[f"{name}.rst" for name in _PAGES[fixture] if name != page],
    )
    return build(src, tmp_path, conf={"root_doc": page}, nitpicky=True)


def _snapshot_files(result, page, prefix=""):
    """Return the page, inventory and warnings of ``result`` for a snapshot,
    below the case folder ``prefix`` if given.
    """
    files = {
        **result.pages([page]),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }
    return {f"{prefix}{name}": text for name, text in files.items()}


_UNDOC_MEMBERS = """\
Members of a namespace
======================

.. mat:autonamespace:: geo
   :members:
   :undoc-members:

Links: :mat:namespace:`geo`, :mat:func:`geo.area`, :mat:class:`geo.Poly`.
"""


@scenario(
    "CH-NSPACE-01",
    fixture="nspace-single",
    intent="mat:autonamespace geo (one folder) with :members: and with "
    ":undoc-members: too: which functions, classes, class folders and scripts "
    "are listed, in what order, their signatures (geo.area(w, h)), what is "
    "left out (private/, +io/, Contents.m) and the namespace's inventory entry",
    defects=("CHF-38",),
)
def test_ch_nspace_01_one_folder_members(tmp_path, snapshot):
    """Page ``members``, built once as it is (``members/``) and once with
    ``:undoc-members:`` added (``undoc-members/``).
    """
    files = {}
    for case, page in (("members", None), ("undoc-members", _UNDOC_MEMBERS)):
        result = _page_build(
            tmp_path / case,
            "nspace-single",
            "members",
            files=None if page is None else {"members.rst": page},
        )
        assert result.exception is None
        files.update(_snapshot_files(result, "members", f"{case}/"))
    snapshot(files)


@scenario(
    "CH-NSPACE-02",
    fixture="nspace-multi",
    intent="mat:autonamespace p of a/+p/ and b/+p/ with :members:: one "
    "namespace object listing the members of both folders, shared.m of both "
    "documented with a mat.ambiguous warning; roles to p, its members and "
    "p.shared",
)
def test_ch_nspace_02_two_folders(tmp_path, snapshot):
    """The namespace ``p`` in two folders, both with ``shared.m``."""
    src = copy_project("nspace-multi", tmp_path)
    result = build(src, tmp_path, nitpicky=True)
    assert result.exception is None
    snapshot(_snapshot_files(result, "index"))


_LISTING_UNDOC = """\
Folder listings
===============

.. mat:autofolder:: tools/
   :members:
   :undoc-members:
"""


@scenario(
    "CH-NSPACE-03",
    fixture="nspace-folders",
    intent="mat:autofolder tools/ with :members: and with :undoc-members: "
    "too: which files are listed and which subfolders (private/, sub/, "
    "@ToolCls/, +tns/) are not; tools/private/ with :members: and tools/sub/ "
    "on their own",
)
def test_ch_nspace_03_folder_listing(tmp_path, snapshot):
    """Page ``listing`` as it is (``members/``: ``tools/`` and
    ``tools/private/`` with ``:members:``, ``tools/sub/`` without) and with
    only ``tools/`` and ``:undoc-members:`` (``undoc-members/``).
    """
    files = {}
    for case, page in (("members", None), ("undoc-members", _LISTING_UNDOC)):
        result = _page_build(
            tmp_path / case,
            "nspace-folders",
            "listing",
            files=None if page is None else {"listing.rst": page},
        )
        assert result.exception is None
        files.update(_snapshot_files(result, "listing", f"{case}/"))
    snapshot(files)


@scenario(
    "CH-NSPACE-04",
    fixture="nspace-folders",
    intent="mat:folder of one folder of the namespace multi (x/+multi/, then "
    "again by mat:autofolder on the same page), of the only folder of solo, "
    "and of the name multi; an @ class folder given to mat:folder and "
    "mat:autofolder, and arguments given to mat:autofolder and "
    "mat:autonamespace: their warnings, what still shows and what roles link",
    defects=(
        "CHF-18",
        "CHF-36",
    ),
)
def test_ch_nspace_04_folder_directive(tmp_path, snapshot):
    """Page ``folder``: ``mat:folder`` and ``mat:autofolder`` of namespace
    folders and a class folder, auto directives with a signature, and roles
    to the folders.
    """
    result = _page_build(tmp_path, "nspace-folders", "folder")
    assert result.exception is None
    snapshot(_snapshot_files(result, "folder"))


@scenario(
    "CH-NSPACE-05",
    fixture="nspace-folders",
    intent="names in :members: that are not members (nosuch, a file in sub/, "
    "a private/ file) of mat:autofolder tools/ and of mat:autonamespace solo: "
    'the warning text, which for a folder says "in :members: or __all__"',
    defects=("E2E-F3",),
)
def test_ch_nspace_05_members_not_found(tmp_path, snapshot):
    """Page ``missing``: named ``:members:`` of a folder and of a namespace."""
    result = _page_build(tmp_path, "nspace-folders", "missing")
    assert result.exception is None
    snapshot(_snapshot_files(result, "missing"))


@scenario(
    "CH-NSPACE-06",
    fixture="nspace-single",
    intent="Contents.m in the plain folder lib/ and in +geo/: whether "
    "mat:autofolder lib/, mat:autonamespace geo and mat:autofolder +geo/ "
    "show it as the folder's or namespace's help",
    defects=("CHF-37",),
)
def test_ch_nspace_06_contents_help(tmp_path, snapshot):
    """Page ``contents``: the three directives without ``:members:``."""
    result = _page_build(tmp_path, "nspace-single", "contents")
    assert result.exception is None
    snapshot(_snapshot_files(result, "contents"))


@scenario(
    "CH-NSPACE-07",
    fixture="nspace-nested",
    intent="nested namespaces +a/+b/+c/ with class folders (@Top in a, @Cls "
    "with a method file in a.b), documented with mat:autonamespace and with "
    "mat:autofolder, :members: on each level: no listing recurses, only "
    "mat:autonamespace lists the class folders; names, inventory and roles "
    "to each level",
)
def test_ch_nspace_07_nested(tmp_path, snapshot):
    """Page ``namespaces`` (``mat:autonamespace`` of a, a.b and a.b.c) and
    page ``folders`` (``mat:autofolder`` of their folders), each in its own
    build.
    """
    files = {}
    for page in ("namespaces", "folders"):
        result = _page_build(tmp_path / page, "nspace-nested", page)
        assert result.exception is None
        files.update(_snapshot_files(result, page, f"{page}/"))
    snapshot(files)


_MANUAL = """\
Manual namespaces
=================

.. mat:namespace:: package
   :synopsis: The package namespace.

In package: :mat:func:`func`, :mat:namespace:`package`.

.. mat:autofunction:: func

.. mat:namespace:: package.subpkg

In package.subpkg: :mat:func:`func`, :mat:func:`package.func`.

.. mat:autofunction:: func

.. mat:currentfolder:: +package/

After currentfolder +package/: :mat:func:`func`, :mat:func:`func.m`.

.. mat:currentfolder:: package.subpkg

After currentfolder package.subpkg: :mat:func:`func`, :mat:func:`func.m`.

.. mat:currentfolder:: nosuch/

After currentfolder nosuch/: :mat:func:`func`, :mat:func:`func.m`.

.. mat:currentfolder:: None

After currentfolder None: :mat:func:`func`, :mat:func:`func.m`,
:mat:namespace:`package.subpkg`,
:mat:folder:`+package/`.

.. mat:namespace:: nosuch

.. mat:namespace:: package.func

.. mat:namespace:: +package/
"""


@scenario(
    "CH-NSPACE-08",
    fixture="roots/test_namespace_names",
    intent="hand-written mat:namespace (package, package.subpkg) and "
    "mat:currentfolder (+package/, package.subpkg, nosuch/, None): what each "
    "registers, how later short roles (func, func.m) resolve; mat:namespace "
    "of a name that is no namespace (nosuch, package.func, +package/) is "
    "mat.not_found",
)
def test_ch_nspace_08_manual_directives(tmp_path, snapshot):
    """The ``test_namespace_names`` root (``nitpicky`` in its conf) with its
    page replaced by manual directives and roles between them.
    """
    src = copy_project(
        "roots/test_namespace_names", tmp_path, files={"index.rst": _MANUAL}
    )
    result = build(src, tmp_path)
    assert result.exception is None
    snapshot(_snapshot_files(result, "index"))
