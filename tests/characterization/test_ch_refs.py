"""CH-REFS: reference resolution and names of several objects.

``projects/refs-basic`` documents one object of each type on ``api.rst`` and
names them from other pages; each scenario builds only the pages it is about,
through ``exclude_patterns``. ``projects/refs-shadow`` has one global
``helper.m`` in two folders, both described, and roles to them by MATLAB
name and by path; ``projects/refs-nsmulti`` has the namespace ``p`` in two
folders; ``projects/refs-autolink`` names objects of each kind in help text.
The app of ``refs-basic`` and ``refs-autolink`` is a copy of
``projects/test_data/Application.mlapp``, written at run time.
"""

from pathlib import Path

from project_folders import every_folder

from characterization.charsnap import PROJECTS, Build, build, copy_project, scenario
from sphinxcontrib.matlab import config, file_type_list

APP = (PROJECTS / "test_data" / "Application.mlapp").read_bytes()

#: The pages of ``refs-basic`` besides ``index`` and ``api``.
BASIC_PAGES = ("roles", "context", "missing")
#: The address the libraries of ``refs-intersphinx`` are published at.
SITE = "https://docs.example.invalid/{}/"


def _default_external_names() -> list[str]:
    """Return the default of ``matlab_external_names``."""
    rows = config.table(file_type_list.file_types()).rows
    default = next(r.default for r in rows if r.name == "matlab_external_names")
    assert isinstance(default, list | tuple)
    return [str(pattern) for pattern in default]


def _basic(
    tmp_path: Path,
    page: str,
    *,
    conf: dict[str, object] | None = None,
    nitpicky: bool = False,
) -> Build:
    """Build ``refs-basic`` with ``index``, ``api`` and ``page`` only."""
    src = copy_project(
        "refs-basic", tmp_path, files={"src/apps/Application.mlapp": APP}
    )
    others = [f"{name}.rst" for name in BASIC_PAGES if name != page]
    return build(
        src,
        tmp_path,
        conf={
            "exclude_patterns": others,
            "matlab_src_search_path": every_folder(src / "src"),
            **(conf or {}),
        },
        nitpicky=nitpicky,
        pages=(page,),
    )


def _intersphinx(
    tmp_path: Path,
    library: str,
    consumer: str,
    library_conf: dict[str, object] | None = None,
) -> tuple[Build, Build]:
    """Build the project ``library`` of ``refs-intersphinx``, then ``consumer``.

    The consumer is built under ``-n``, with ``intersphinx_mapping`` naming
    the library's ``objects.inv`` by its file path, as ``lib``: no network.
    """
    root = copy_project("refs-intersphinx", tmp_path)
    lib = build(root / library, tmp_path / library, conf=library_conf, pages=())
    inventory = str(lib.outdir / "objects.inv")
    mapping = {"lib": (SITE.format(library), inventory)}
    used = build(
        root / consumer,
        tmp_path / consumer,
        conf={"intersphinx_mapping": mapping},
        nitpicky=True,
    )
    return lib, used


@scenario(
    "CH-REFS-01",
    fixture="refs-basic",
    intent="every mat role (func, class, meth, attr, event, folder, namespace, "
    "scpt, app, data, obj, const, enum, sidecar) by MATLAB name and by path to "
    "autodoc'd objects on another page: refuri and link text, under -n",
    defects=("CHF-12", "CHF-13", "CHF-17"),
)
def test_ch_refs_01_every_role(tmp_path, snapshot):
    """One object of each type on ``api.rst``, the roles on ``roles.rst``.

    ``geom.io`` is a namespace with no documented folder or namespace.
    """
    result = _basic(tmp_path, "roles", nitpicky=True)
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-REFS-02",
    fixture="refs-basic",
    intent="short names from mat:currentfolder (a plain folder with its "
    "private/ files, a namespace folder, None), from mat:namespace, with a "
    "leading dot and inside autoclass content: what links, under -n",
)
def test_ch_refs_02_relative_names(tmp_path, snapshot):
    """``context.rst`` changes the current folder and namespace between roles.

    It also names members in the content of an ``autoclass``.
    """
    result = _basic(tmp_path, "context", nitpicky=True)
    snapshot({**result.pages(), "warnings.txt": result.warnings()})


@scenario(
    "CH-REFS-03",
    fixture="refs-shadow",
    intent="one global helper.m in two folders: a role by MATLAB name gives "
    "mat.ambiguous with its advice and stays text; by path it links",
)
def test_ch_refs_03_shadowed_helper(tmp_path, snapshot):
    """Two files named ``helper``, named by roles.

    ``toolbox/helper.m`` and ``examples/helper.m``, named by ``:mat:func:``,
    ``:mat:obj:`` and ``~`` and by path.
    """
    result = build(copy_project("refs-shadow", tmp_path), tmp_path)
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-REFS-04",
    fixture="refs-nsmulti",
    intent="a namespace p in two folders (a/+p/, b/+p/): :mat:namespace:, "
    ":mat:folder: and :mat:obj: by name are mat.ambiguous text while only the "
    "folders are documented; once mat:namespace p is, all but :mat:folder: "
    "link; the advice leaves out :mat:namespace: to that role and "
    "mat:namespace once the namespace is documented",
    defects=("E2E-F7", "CHF-16"),
)
def test_ch_refs_04_namespace_of_two_folders(tmp_path, snapshot):
    """A namespace of two folders, named by roles.

    Both folders documented with ``autofolder``; the second build also
    documents the namespace (``.. mat:namespace:: p`` added to the page).
    """
    files = {}
    for variant in ("folders", "namespace"):
        folder = tmp_path / variant
        source = copy_project("refs-nsmulti", folder)
        if variant == "namespace":
            with (source / "index.rst").open("a", encoding="utf-8") as page:
                page.write("\n.. mat:namespace:: p\n")
        result = build(source, folder)
        files[f"{variant}/pages/index.txt"] = result.pages()["pages/index.txt"]
        files[f"{variant}/warnings.txt"] = result.warnings()
    snapshot(files)


@scenario(
    "CH-REFS-05",
    fixture="refs-basic",
    intent="targets that are not documented: silent text without -n, ref.* "
    "under -n except the default matlab_external_names (sin still warns), "
    "a custom regex list; an autofunction of a missing name is mat.not_found",
)
def test_ch_refs_05_missing_targets(tmp_path, snapshot):
    """``missing.rst`` names undocumented objects, MATLAB classes and toolbox names.

    Three builds: plain, ``-n``, and ``-n`` with ``matlab_external_names``
    extended by ``sin``, ``sltest.*`` and ``mylib.*``.
    """
    external = [*_default_external_names(), r"sin|cos", r"(sltest|mylib)\..+"]
    variants = {
        "plain": ({}, False),
        "nitpicky": ({}, True),
        "external-names": ({"matlab_external_names": external}, True),
    }
    files = {}
    for variant, (conf, nitpicky) in variants.items():
        result = _basic(tmp_path / variant, "missing", conf=conf, nitpicky=nitpicky)
        if variant == "plain":
            files["plain/pages/missing.txt"] = result.pages()["pages/missing.txt"]
        files[f"{variant}/warnings.txt"] = result.warnings()
    snapshot(files)


@scenario(
    "CH-REFS-06",
    fixture="refs-intersphinx",
    intent="a project links into a library through its objects.inv read from "
    "a file: functions, classes, members, a namespace, a namespace function, "
    "folders, lib: and :external: forms, a wrong role, a shadowed name, "
    "under -n",
    defects=("CHF-13", "CHF-14"),
)
def test_ch_refs_06_intersphinx(tmp_path, snapshot):
    """``lib`` (folder, class, namespace, two ``helper.m``) is built first.

    ``consumer`` documents nothing of its own.
    """
    lib, used = _intersphinx(tmp_path, "lib", "consumer")
    snapshot(
        {
            "consumer/pages/index.txt": used.pages()["pages/index.txt"],
            "consumer/warnings.txt": used.warnings(),
            "lib/objects.inv.txt": lib.inventory(),
            "lib/warnings.txt": lib.warnings(),
        }
    )


@scenario(
    "CH-REFS-07",
    fixture="refs-intersphinx",
    intent="another project's namespace name with x/+p/, y/+p/ and "
    "z/@C/+p/: its mat.ambiguous lists all three, the library's own warning "
    "and list page only the first two; :mat:namespace: is ref.namespace",
    defects=("G4-u",),
)
def test_ch_refs_07_intersphinx_namespace_folders(tmp_path, snapshot):
    """``nslib`` documents the three folders (and names ``p`` itself).

    ``nsconsumer`` names ``p`` with three roles.
    """
    lib, used = _intersphinx(tmp_path, "nslib", "nsconsumer")
    snapshot(
        {
            "nsconsumer/pages/index.txt": used.pages()["pages/index.txt"],
            "nsconsumer/warnings.txt": used.warnings(),
            "nslib/objects.inv.txt": lib.inventory(),
            "nslib/html/mat/name/p.html.txt": lib.html("mat/name/p.html"),
            "nslib/warnings.txt": lib.warnings(),
        }
    )


@scenario(
    "CH-REFS-08",
    fixture="refs-intersphinx",
    intent="with matlab_link_shadowed_files_to_chooser_pages, :external: and "
    "plain roles to a library name of two files: silent text under -n when "
    "the inventory has no chooser entry, a link to mat/name/ when it has one",
    defects=("E2E-F8",),
)
def test_ch_refs_08_external_without_chooser_entry(tmp_path, snapshot):
    """``lib`` is built with ``matlab_stable_urls = False`` and as it is.

    Without stable addresses its inventory has no chooser entry; ``chooser``
    links to it each time.
    """
    files = {}
    for variant, stable in (("no-chooser-entry", False), ("chooser-entry", True)):
        lib, used = _intersphinx(
            tmp_path / variant,
            "lib",
            "chooser",
            library_conf={"matlab_stable_urls": stable},
        )
        if not stable:
            files[f"{variant}/lib/objects.inv.txt"] = lib.inventory()
        files[f"{variant}/pages/index.txt"] = used.pages()["pages/index.txt"]
        files[f"{variant}/warnings.txt"] = used.warnings()
    snapshot(files)


@scenario(
    "CH-REFS-10",
    fixture="refs-crash",
    intent='mat:autoclass of a function whose help says "See also sin", with '
    'matlab_auto_link "basic": mat.directive "cannot document" and the build '
    "goes on",
    defects=("FT1-R9",),
)
def test_ch_refs_10_autoclass_of_a_function(tmp_path, snapshot):
    """``.. mat:autoclass:: f`` where ``f.m`` is a function."""
    result = build(copy_project("refs-crash", tmp_path), tmp_path)
    snapshot({**result.pages(), "warnings.txt": result.warnings()})


@scenario(
    "CH-REFS-09",
    fixture="refs-autolink",
    intent='matlab_auto_link "basic" and "all": "See also" entries and names '
    "in help text; a script, an app and a namespace function link, an "
    "undocumented name stays code, and a function's name in its own summary "
    "does not link to itself",
    defects=("FT1-R11", "CHF-15"),
)
def test_ch_refs_09_auto_link(tmp_path, snapshot):
    """Help text that names objects of each kind, with each auto-link mode.

    ``tool.m`` names a class, functions, a namespace function, a script, an
    app, ``sin`` and an unknown name; ``Shape.m`` has the property and method
    lists of class help. Built with ``"basic"``, then ``"all"``.
    """
    files = {}
    for mode in ("basic", "all"):
        src = copy_project(
            "refs-autolink", tmp_path / mode, files={"src/Application.mlapp": APP}
        )
        result = build(
            src, tmp_path / mode, conf={"matlab_auto_link": mode}, pages=("help",)
        )
        files[f"{mode}/pages/help.txt"] = result.pages()["pages/help.txt"]
        files[f"{mode}/warnings.txt"] = result.warnings()
    snapshot(files)
