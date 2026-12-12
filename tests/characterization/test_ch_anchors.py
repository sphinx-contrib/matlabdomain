"""CH-ANCHORS: anchors, stable addresses and chooser pages."""

from characterization.charsnap import Build, build, copy_project, scenario

#: The pages and redirect files of the stable addresses (``matlab_stable_urls``).
STABLE = "mat/**/*"


def _output(result: Build, pattern="**/*"):
    """Return the output files of ``result`` matching ``pattern``."""
    return result.output_files(pattern)


def _html(result: Build, *paths):
    """Return ``{"html/<path>.txt": main part}`` of the output files ``paths``."""
    return {f"html/{path}.txt": result.html(path) for path in paths}


def _build(name, tmp_path, conf=None, nitpicky=False):
    """Build a copy of the fixture ``name``; fail on an exception."""
    src = copy_project(name, tmp_path)
    result = build(src, tmp_path, conf=conf, nitpicky=nitpicky)
    assert result.exception is None
    return result


@scenario(
    "CH-ANCHORS-01",
    fixture="anchors",
    intent="mat- anchor ids of a namespace, class, method, property, event, "
    "enumeration value, folder, function, script, app and sidecar doc, the "
    "roles that point to them, and their objects.inv entries",
)
def test_ch_anchors_01_anchor_ids(tmp_path, snapshot):
    """One page documents an object of every kind (and renders a sidecar doc)
    and names each with a role; ``-n`` is on.
    """
    result = _build("anchors", tmp_path, nitpicky=True)
    snapshot(
        {
            **result.pages(["index"]),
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
    defects=("CHF-21",),
)
def test_ch_anchors_02_stable_urls_on(tmp_path, snapshot):
    """The ``anchors`` fixture as it is: stable addresses are on by default."""
    result = _build("anchors", tmp_path)
    snapshot(
        {
            "output.txt": _output(result),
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
    defects=("CHF-21",),
)
def test_ch_anchors_03_stable_urls_off(tmp_path, snapshot):
    """The ``anchors`` fixture with ``matlab_stable_urls = False``."""
    result = _build("anchors", tmp_path, conf={"matlab_stable_urls": False})
    snapshot(
        {
            "output.txt": _output(result),
            "objects.inv.txt": result.inventory(),
            **_html(result, "names.html"),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-ANCHORS-04",
    fixture="anchors-shadow",
    intent="matlab_link_shadowed_files_to_chooser_pages = True, one global "
    'helper.m in two folders: a role, :any: and "See also" by MATLAB name '
    "link to the chooser page mat/name/helper.html, without a warning; the "
    "chooser page and its objects.inv entry",
)
def test_ch_anchors_04_chooser_pages_on(tmp_path, snapshot):
    """``a/helper.m`` and ``b/helper.m``, a role and ``:any:`` by the name
    ``helper`` and ``c/user.m`` whose help says "See also helper";
    ``matlab_auto_link = "all"``.
    """
    result = _build(
        "anchors-shadow",
        tmp_path,
        conf={"matlab_link_shadowed_files_to_chooser_pages": True},
    )
    snapshot(
        {
            **result.pages(["index"]),
            **_html(result, "mat/name/helper.html"),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-ANCHORS-05",
    fixture="anchors-shadow",
    intent="matlab_link_shadowed_files_to_chooser_pages off (default), one "
    'global helper.m in two folders: role, :any: and "See also" stay text '
    "with mat.ambiguous; the chooser page and its inventory entry are still "
    "written",
)
def test_ch_anchors_05_chooser_pages_off(tmp_path, snapshot):
    """The ``anchors-shadow`` fixture as it is (the option is off)."""
    result = _build("anchors-shadow", tmp_path)
    snapshot(
        {
            **result.pages(["index"]),
            **_html(result, "mat/name/helper.html"),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-ANCHORS-06",
    fixture="anchors-private",
    intent="chooser pages on, two private h.m in two folders and a public "
    "plus a private g.m in one folder: no chooser page for either name; "
    'h from outside is not found, "See also h" in a/ links to '
    "a/private/h.m, while g in c/ stays text without any warning",
    defects=(
        "E2E-F1",
        "CHF-20",
    ),
    note="E2E-F1 shows with g (a public and a private file in one folder), "
    "not with the two private h",
)
def test_ch_anchors_06_private_files_with_one_name(tmp_path, snapshot):
    """``a/private/h.m`` and ``b/private/h.m``; ``c/g.m`` and
    ``c/private/g.m``; roles from the page and "See also" in the help of a
    file next to each; ``-n`` is on and the conf turns chooser pages on.
    """
    result = _build("anchors-private", tmp_path, nitpicky=True)
    snapshot(
        {
            **result.pages(["index"]),
            "output.txt": _output(result, STABLE),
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
    defects=("CHF-21",),
)
def test_ch_anchors_07_encoded_names(tmp_path, snapshot):
    """The ``names`` page of the ``anchors`` fixture documents a function in
    ``my folder/``, one in ``données/`` and the class folder ``@Box/``, and
    names them by MATLAB name and by path reference; ``+shapes/`` is on
    ``index``.
    """
    result = _build("anchors", tmp_path)
    snapshot(
        {
            **result.pages(["names"]),
            **_html(
                result,
                "names.html",
                "mat/ref/my~20folder/spaced.m.html",
                "mat/ref/donn~C3~A9es/fonction.m.html",  # codespell:ignore fonction
                "mat/name/fonction.html",  # codespell:ignore fonction
                "mat/ref/@Box/Box.m.open.html",
                "mat/ref/+shapes/Circle.m.html",
            ),
            "output.txt": _output(result, "mat/ref/**/*"),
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
    defects=(
        "CHF-18",
        "CHF-19",
    ),
)
def test_ch_anchors_08_duplicates(tmp_path, snapshot):
    """``tools/scale.m`` twice on ``index``, once by hand there and once on
    ``other``; the class ``Odd.m`` with the method ``m`` next to the file
    ``Odd.m.m``, both documented.
    """
    result = _build("anchors-duplicate", tmp_path)
    snapshot(
        {
            **result.pages(["index", "other"]),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )
