"""CH-FTYPE: file types (.m, .mlapp).

``projects/ftype-m`` holds function files with different signatures.
"""

from characterization.charsnap import build, copy_project, scenario


@scenario(
    "CH-FTYPE-07",
    fixture="ftype-m",
    intent="signatures of .m functions: input and output arguments blocks with "
    "defaults and validators, varargin/varargout, no parentheses, empty "
    "parentheses, output lists, ~, continuation lines, a signature-like first "
    "help line and one given in the directive: signature and page",
    defects=("CHF-10",),
    note="outputs appear in no signature read from the code; arguments-block "
    "defaults, validators and name-value fields appear nowhere",
)
def test_ch_ftype_07_function_signatures(tmp_path, snapshot):
    """``mat:autofunction`` of thirteen function files, one signature form each."""
    src = copy_project("ftype-m", tmp_path)
    result = build(src, tmp_path, nitpicky=True)
    assert result.exception is None
    snapshot({**result.pages(), "warnings.txt": result.warnings()})
