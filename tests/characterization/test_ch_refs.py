"""CH-REFS: reference resolution and names of several objects.

``projects/refs-shadow`` has one global ``helper.m`` in two folders, both
described, and roles to them by MATLAB name and by path.
"""

from characterization.charsnap import build, copy_project, scenario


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
