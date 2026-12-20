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
