"""CH-NAMES: MATLAB names and path references.

``projects/names-release`` holds names whose rules depend on the MATLAB
release that ``matlab_version`` names.
"""

from characterization.charsnap import build, copy_project, scenario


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
