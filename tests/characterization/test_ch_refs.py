"""CH-REFS: reference resolution and ambiguous names.

The fixtures ``refs-*`` are small projects: ``refs-basic`` documents one
object of each type on ``api.rst`` and names them from other pages (each
scenario builds only the pages it is about, through ``exclude_patterns``);
``refs-shadow`` and ``refs-nsmulti`` hold a name of several objects;
``refs-intersphinx`` holds libraries and the projects that link to them
through the library's ``objects.inv``, read from a file, so no network;
``refs-autolink`` has help text with "See also" lines; ``refs-crash`` is
the crash of FT1-R9.
"""

from characterization.charsnap import (
    REPO,
    build,
    copy_project,
    scenario,
    sphinx_build,
)
from sphinxcontrib.matlab import DEFAULT_EXTERNAL_NAMES

APP = REPO / "tests" / "test_data" / "Application.mlapp"
#: The pages of ``refs-basic`` besides ``index`` and ``api``.
BASIC_PAGES = ("roles", "context", "missing")
#: The address the libraries of ``refs-intersphinx`` are published at.
SITE = "https://docs.example.invalid/{}/"


def _basic(tmp_path, page, conf=None, nitpicky=False):
    """Build ``refs-basic`` (with an app copied in) with ``index``, ``api``
    and ``page`` only.
    """
    src = copy_project(
        "refs-basic", tmp_path, files={"src/apps/Application.mlapp": APP.read_bytes()}
    )
    others = [f"{name}.rst" for name in BASIC_PAGES if name != page]
    return build(
        src,
        tmp_path,
        conf={"exclude_patterns": others, **(conf or {})},
        nitpicky=nitpicky,
        pages=[page],
    )


def _intersphinx(tmp_path, library, consumer, library_conf=None, nitpicky=True):
    """Copy ``refs-intersphinx``, build the project ``library`` and then
    ``consumer`` with ``intersphinx_mapping`` naming the library's
    ``objects.inv`` by its file path (as ``lib``); return both builds.
    """
    root = copy_project("refs-intersphinx", tmp_path)
    lib = build(root / library, tmp_path, out=library, conf=library_conf, pages=())
    assert lib.exception is None
    inventory = str(lib.outdir / "objects.inv")
    mapping = {"lib": (SITE.format(library), inventory)}
    used = build(
        root / consumer,
        tmp_path,
        out=consumer,
        conf={"intersphinx_mapping": mapping},
        nitpicky=nitpicky,
        pages=["index"],
    )
    assert used.exception is None
    return lib, used


@scenario(
    "CH-REFS-01",
    fixture="refs-basic",
    intent="every mat role (func, class, meth, attr, event, folder, namespace, "
    "scpt, app, data, obj, const, enum, sidecar) by MATLAB name and by path to "
    "autodoc'd objects on another page: refuri and link text, under -n",
    defects=(
        "CHF-12",
        "CHF-13",
        "CHF-17",
    ),
)
def test_ch_refs_01_every_role(tmp_path, snapshot):
    """One object of each type on ``api.rst``, the roles on ``roles.rst``;
    ``geom.io`` is a namespace with no documented folder or namespace.
    """
    result = _basic(tmp_path, "roles", nitpicky=True)
    assert result.exception is None
    snapshot(
        {
            **result.pages(["roles"]),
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
    """``context.rst`` switches the current folder and namespace between
    lists of roles, and names members in the content of an ``autoclass``.
    """
    result = _basic(tmp_path, "context", nitpicky=True)
    assert result.exception is None
    snapshot({**result.pages(["context"]), "warnings.txt": result.warnings()})


@scenario(
    "CH-REFS-03",
    fixture="refs-shadow",
    intent="one global helper.m in two folders: a role by MATLAB name gives "
    "mat.ambiguous with its advice and stays text; by path it links",
)
def test_ch_refs_03_shadowed_helper(tmp_path, snapshot):
    """``toolbox/helper.m`` and ``examples/helper.m``, both documented, named
    by ``:mat:func:``, ``:mat:obj:`` and ``~`` and by path.
    """
    src = copy_project("refs-shadow", tmp_path)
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
    "CH-REFS-04",
    fixture="refs-nsmulti",
    intent="a namespace p in two folders (a/+p/, b/+p/): :mat:namespace:, "
    ":mat:folder: and :mat:obj: by name are mat.ambiguous text while only the "
    "folders are documented, and link once mat:namespace p is; the advice "
    "names :mat:namespace: also to that role",
    defects=(
        "E2E-F7",
        "CHF-16",
    ),
)
def test_ch_refs_04_namespace_of_two_folders(tmp_path, snapshot):
    """Both folders documented with ``autofolder``; the second build also
    documents the namespace (``.. mat:namespace:: p`` added to the page).
    """
    files = {}
    for variant in ("folders", "namespace"):
        src = copy_project("refs-nsmulti", tmp_path / variant)
        if variant == "namespace":
            with (src / "index.rst").open("a", encoding="utf-8") as page:
                page.write("\n.. mat:namespace:: p\n")
        result = build(src, tmp_path / variant)
        assert result.exception is None
        files[f"{variant}/pages/index.txt"] = result.pages(["index"])["pages/index.txt"]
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
    """``missing.rst`` names undocumented objects, MATLAB classes and toolbox
    names. Three builds: plain, ``-n``, and ``-n`` with
    ``matlab_external_names`` extended by ``sin``, ``sltest.*`` and
    ``mylib.*``.
    """
    external = [
        *DEFAULT_EXTERNAL_NAMES,
        r"sin|cos",
        r"(sltest|mylib)\..+",
    ]
    variants = {
        "plain": ({}, False),
        "nitpicky": ({}, True),
        "external-names": ({"matlab_external_names": external}, True),
    }
    files = {}
    for variant, (conf, nitpicky) in variants.items():
        result = _basic(tmp_path / variant, "missing", conf=conf, nitpicky=nitpicky)
        assert result.exception is None
        if variant == "plain":
            files["plain/pages/missing.txt"] = result.pages(["missing"])[
                "pages/missing.txt"
            ]
        files[f"{variant}/warnings.txt"] = result.warnings()
    snapshot(files)


@scenario(
    "CH-REFS-06",
    fixture="refs-intersphinx",
    intent="a project links into a library through its objects.inv read from "
    "a file: functions, classes, members, a namespace, a namespace function, "
    "folders, lib: and :external: forms, a wrong role, a shadowed name, "
    "under -n",
    defects=(
        "CHF-13",
        "CHF-14",
    ),
)
def test_ch_refs_06_intersphinx(tmp_path, snapshot):
    """``lib`` (folder, class, namespace, two ``helper.m``) built first;
    ``consumer`` documents nothing of its own.
    """
    lib, used = _intersphinx(tmp_path, "lib", "consumer")
    snapshot(
        {
            "consumer/pages/index.txt": used.pages(["index"])["pages/index.txt"],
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
    """``nslib`` documents the three folders (and names ``p`` itself);
    ``nsconsumer`` names ``p`` with three roles.
    """
    lib, used = _intersphinx(tmp_path, "nslib", "nsconsumer")
    snapshot(
        {
            "nsconsumer/pages/index.txt": used.pages(["index"])["pages/index.txt"],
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
    """``lib`` built with ``matlab_stable_urls = False`` (no chooser entry in
    its inventory) and as is; ``chooser`` links to it each time.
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
        files[f"{variant}/pages/index.txt"] = used.pages(["index"])["pages/index.txt"]
        files[f"{variant}/warnings.txt"] = used.warnings()
    snapshot(files)


@scenario(
    "CH-REFS-09",
    fixture="refs-autolink",
    intent='matlab_auto_link "basic" and "all": "See also" entries and names '
    "in help text; a script, an app and an undocumented name stay code, a "
    "namespace function links",
    defects=(
        "FT1-R11",
        "CHF-15",
    ),
)
def test_ch_refs_09_auto_link(tmp_path, snapshot):
    """``tool.m`` names a class, functions, a namespace function, a script, an
    app, ``sin`` and an unknown name; ``Shape.m`` has the property and method
    lists of class help. Built with ``"basic"``, then ``"all"``.
    """
    files = {}
    for mode in ("basic", "all"):
        src = copy_project(
            "refs-autolink",
            tmp_path / mode,
            files={"src/Application.mlapp": APP.read_bytes()},
        )
        result = build(
            src, tmp_path / mode, conf={"matlab_auto_link": mode}, pages=["help"]
        )
        assert result.exception is None
        files[f"{mode}/pages/help.txt"] = result.pages(["help"])["pages/help.txt"]
        files[f"{mode}/warnings.txt"] = result.warnings()
    snapshot(files)


@scenario(
    "CH-REFS-10",
    fixture="refs-crash",
    intent='mat:autoclass of a function whose help says "See also sin", with '
    'matlab_auto_link "basic": the build stops with an AttributeError and '
    "Sphinx's crash report",
    defects=("FT1-R9",),
    note="the crash report's versions, extensions and traceback lines are omitted",
)
def test_ch_refs_10_autoclass_of_function_crash(tmp_path, snapshot):
    """``.. mat:autoclass:: f`` where ``f.m`` is a function; built in process
    (the exception) and with ``sphinx-build`` (what a user sees).
    """
    src = copy_project("refs-crash", tmp_path)
    result = build(src, tmp_path)
    run = sphinx_build(
        ["-b", "html", str(src), str(tmp_path / "cli" / "html")],
        tmp_path,
        result.places,
    )
    snapshot(
        {
            **run.files(),
            "exception.txt": f"{result.exception}\n",
            "warnings.txt": result.warnings(),
        }
    )
