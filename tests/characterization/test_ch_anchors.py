"""CH-ANCHORS: anchors, stable addresses and chooser pages.

``projects/anchors`` documents an object of each kind, renders a sidecar doc
and names each with a role; its page ``names`` holds names that addresses
encode. ``projects/anchors-shadow`` has one global ``helper.m`` in two folders and a
file whose help says "See also helper"; ``projects/anchors-private`` has
private files that share a name. The rules are in the user guide, under
``matlab_stable_urls`` and the chooser pages.
"""

from collections.abc import Mapping
from pathlib import Path

from characterization.charsnap import Build, build, copy_project, scenario


def _build(
    name: str, tmp_path: Path, conf: Mapping[str, object] | None = None
) -> Build:
    """Build a copy of the fixture ``name`` with ``-n``."""
    return build(copy_project(name, tmp_path), tmp_path, conf=conf, nitpicky=True)


def _html(result: Build, *paths: str) -> dict[str, str]:
    """Return ``{"html/<path>.txt": main part}`` of the output files ``paths``."""
    return {f"html/{path}.txt": result.html(path) for path in paths}


@scenario(
    "CH-ANCHORS-01",
    fixture="anchors",
    intent="mat- anchor ids of a namespace, class, method, property, event, "
    "enumeration value, folder, function, script, app and sidecar doc, the "
    "roles that point to them, and their objects.inv entries",
)
def test_ch_anchors_01_anchor_ids(tmp_path, snapshot):
    """One page documents an object of every kind and names each with a role."""
    result = _build("anchors", tmp_path)
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-ANCHORS-02",
    fixture="anchors",
    intent="matlab_stable_urls on (default): the redirect files of mat/ref/ "
    "and mat/name/, mat/refs.js and the 404 page an HTML build writes, a few "
    'redirect files, and the "¶" links that point to them',
    note="kept on purpose: a non-ASCII folder name takes the form of each "
    "context: ~XX in file names, %XX in URLs, the raw name in ids",
)
def test_ch_anchors_02_stable_urls_on(tmp_path, snapshot):
    """The ``anchors`` fixture as it is: stable addresses are on by default."""
    result = build(copy_project("anchors", tmp_path), tmp_path)
    snapshot(
        {
            "output.txt": result.output_files(),
            **_html(
                result,
                "mat/ref/tools/scale.m.html",
                "mat/name/scale.html",
                "mat/ref/+shapes.html",
                "mat/ref/tools/index.html",
                "mat/ref/+shapes/Circle.m.area.html",
                "mat/refs.js",
                "404.html",
                "names.html",
            ),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-ANCHORS-03",
    fixture="anchors",
    intent="matlab_stable_urls = False: no mat/ files and no 404 page, "
    'objects.inv points to the page anchors and "¶" stays on the page',
    note="kept on purpose: a non-ASCII folder name takes the form of each "
    "context: ~XX in file names, %XX in URLs, the raw name in ids",
)
def test_ch_anchors_03_stable_urls_off(tmp_path, snapshot):
    """The ``anchors`` fixture with ``matlab_stable_urls = False``."""
    conf = {"matlab_stable_urls": False}
    result = build(copy_project("anchors", tmp_path), tmp_path, conf=conf)
    snapshot(
        {
            "output.txt": result.output_files(),
            "objects.inv.txt": result.inventory(),
            **_html(result, "names.html"),
            "warnings.txt": result.warnings(),
        }
    )


def _chooser_files(result: Build) -> dict[str, str]:
    """Return the page, the chooser page of ``helper``, the inventory, the warnings."""
    return {
        **result.pages(),
        "html/mat/name/helper.html.txt": result.html("mat/name/helper.html"),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }


@scenario(
    "CH-ANCHORS-04",
    fixture="anchors-shadow",
    intent="matlab_link_shadowed_files_to_chooser_pages = True, one global "
    'helper.m in two folders: a role, :any: and "See also" by MATLAB name '
    "link to the chooser page mat/name/helper.html, without a warning; the "
    "chooser page and its objects.inv entry",
)
def test_ch_anchors_04_chooser_pages_on(tmp_path, snapshot):
    """Two files named ``helper``, and roles and help text that name it.

    ``a/helper.m`` and ``b/helper.m``, a role and ``:any:`` by the name
    ``helper``, and ``c/user.m`` whose help says "See also helper".
    """
    conf = {"matlab_link_shadowed_files_to_chooser_pages": True}
    snapshot(_chooser_files(_build("anchors-shadow", tmp_path, conf)))


@scenario(
    "CH-ANCHORS-05",
    fixture="anchors-shadow",
    intent="matlab_link_shadowed_files_to_chooser_pages off (default), one "
    'global helper.m in two folders: role, :any: and "See also" stay text '
    "with mat.ambiguous; the chooser page and its inventory entry are still "
    "written",
)
def test_ch_anchors_05_chooser_pages_off(tmp_path, snapshot):
    """The ``anchors-shadow`` fixture as it is: the option is off."""
    snapshot(_chooser_files(_build("anchors-shadow", tmp_path)))


@scenario(
    "CH-ANCHORS-06",
    fixture="anchors-private",
    intent="chooser pages on, two private h.m in two folders and a public "
    "plus a private g.m in one folder: no chooser page for either name; "
    'h from outside is not found, "See also h" in a/ links to '
    "a/private/h.m, while g in c/ stays text with mat.ambiguous",
    note="the warning for a name without a chooser page shows with g (a public "
    "and a private file in one folder), not with the two private h",
)
def test_ch_anchors_06_private_files_with_one_name(tmp_path, snapshot):
    """Private files that share a name with another file.

    ``a/private/h.m`` and ``b/private/h.m``; ``c/g.m`` and ``c/private/g.m``;
    roles from the page and "See also" in the help of a file next to each.
    The conf turns chooser pages on.
    """
    result = _build("anchors-private", tmp_path)
    snapshot(
        {
            **result.pages(),
            "output.txt": result.output_files("mat/**/*"),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-ANCHORS-08",
    fixture="anchors-duplicate",
    intent="one function described on two pages (mat.duplicate at the second, "
    "naming the first), twice on one page and once more by hand (no warning, "
    "no anchor), and a method Odd.m.m whose reference is that of the file "
    "Odd.m.m",
    note="an open question: the method m of Odd.m and the file Odd.m.m share "
    "the reference Odd.m.m, so the file is never documented",
)
def test_ch_anchors_08_duplicates(tmp_path, snapshot):
    """One function described more than once, and a method named like a file.

    ``tools/scale.m`` twice on ``index``, once by hand there and once on
    ``other``; the class ``Odd.m`` with the method ``m`` next to the file
    ``Odd.m.m``. The text ``Odd.m.m`` finds the method (an open question),
    so ``mat:autofunction`` of it warns "cannot document".
    """
    source = copy_project("anchors-duplicate", tmp_path)
    result = build(source, tmp_path, pages=("index", "other"))
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-ANCHORS-07",
    fixture="anchors",
    intent="anchors, roles, objects.inv URIs and redirect files of names in "
    "'my folder/', 'données/', +shapes/ and @Box/: ~20 for a space, the "
    "non-ASCII name kept in the id but %-encoded or ~XX in addresses",
    note="kept on purpose: a non-ASCII folder name takes the form of each "
    "context: ~XX in file names, %XX in URLs, the raw name in ids",
)
def test_ch_anchors_07_encoded_names(tmp_path, snapshot):
    """The page ``names`` documents files in folders whose names are encoded.

    A function in ``my folder/``, one in ``données/`` and the class folder
    ``@Box/``, named by MATLAB name and by path reference; ``+shapes/`` is on
    ``index``.
    """
    src = copy_project("anchors", tmp_path)
    result = build(src, tmp_path, pages=("names",))
    snapshot(
        {
            **result.pages(),
            **_html(
                result,
                "names.html",
                "mat/ref/my~20folder/spaced.m.html",
                "mat/ref/donn~C3~A9es/fonction.m.html",
                "mat/name/fonction.html",
                "mat/ref/@Box/Box.m.open.html",
                "mat/ref/+shapes/Circle.m.html",
            ),
            "output.txt": result.output_files("mat/ref/**/*"),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )
