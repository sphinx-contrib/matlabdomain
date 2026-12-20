"""CH-NAMES: MATLAB names and path references.

``projects/names-namespace`` holds functions and a class in a namespace;
``projects/names-release`` holds names whose rules depend on the MATLAB
release that ``matlab_version`` names.
"""

from pathlib import Path

from characterization.charsnap import Build, build, copy_project, scenario


def _namespace_build(tmp_path: Path, add_names: bool) -> dict[str, str]:
    """Build ``names-namespace`` with ``-n``; return the page, inventory, warnings."""
    source = copy_project("names-namespace", tmp_path)
    result: Build = build(
        source,
        tmp_path,
        conf={"matlab_add_namespace_names": add_names},
        nitpicky=True,
    )
    return {
        **result.pages(),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }


@scenario(
    "CH-NAMES-02",
    fixture="names-namespace",
    intent="functions and a class in +nmpkg/+sub/ with matlab_add_namespace_names "
    "on (default): dotted MATLAB names in signatures, index entries, inventory "
    "and links",
)
def test_ch_names_02_namespace_names_on(tmp_path, snapshot):
    """Auto directives of ``+nmpkg/+sub/`` and ``+nmpkg/`` files, the option on.

    Also a folder, a namespace, a hand-written dotted function and roles.
    """
    snapshot(_namespace_build(tmp_path, add_names=True))


@scenario(
    "CH-NAMES-03",
    fixture="names-namespace",
    intent="the same namespace page with matlab_add_namespace_names = False: "
    "what the signatures, index entries, inventory and links show then",
)
def test_ch_names_03_namespace_names_off(tmp_path, snapshot):
    """The page of CH-NAMES-02 with ``matlab_add_namespace_names = False``."""
    snapshot(_namespace_build(tmp_path, add_names=False))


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
    """The same project built once for each release, with ``-n``."""
    files = {}
    for version in ("R2024a", "R2026a"):
        folder = tmp_path / version
        source = copy_project("names-release", folder)
        result = build(source, folder, conf={"matlab_version": version}, nitpicky=True)
        files.update(
            {
                f"{version}/pages/index.txt": result.pages()["pages/index.txt"],
                f"{version}/objects.inv.txt": result.inventory(),
                f"{version}/warnings.txt": result.warnings(),
            }
        )
    snapshot(files)
