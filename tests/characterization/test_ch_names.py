"""CH-NAMES: MATLAB names and path references."""

from characterization.charsnap import build, copy_project, scenario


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
