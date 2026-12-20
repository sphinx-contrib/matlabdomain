"""CH-ANCHORS: stable addresses and chooser pages.

``projects/anchors-shadow`` has one global ``helper.m`` in two folders and a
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
    defects=("E2E-F1", "CHF-20"),
    note="E2E-F1 shows with g (a public and a private file in one folder), "
    "not with the two private h",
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
    defects=("CHF-18", "CHF-19", "FT1-R8"),
)
def test_ch_anchors_08_duplicates(tmp_path, snapshot):
    """One function described more than once, and a method named like a file.

    ``tools/scale.m`` twice on ``index``, once by hand there and once on
    ``other``; the class ``Odd.m`` with the method ``m`` next to the file
    ``Odd.m.m``. The text ``Odd.m.m`` finds the method (CHF-19, kept as
    pinned), so ``mat:autofunction`` of it warns "cannot document" (FT1-R8).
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
