"""CH-HELP: help text position.

Which comment block of a ``.m`` file becomes the help of its function or
script, and where a warning about the help points. Each scenario has its own
small fixture ``projects/help-<topic>/`` (``conf.py``, ``index.rst`` with the
auto directives, the code in ``src/``). The rules are in
``docs/user-guide/help-text.rst``.
"""

from collections.abc import Mapping
from pathlib import Path

from characterization.charsnap import build, copy_project, scenario


def _index_build(
    tmp_path: Path, name: str, conf: Mapping[str, object] | None = None, case: str = ""
) -> dict[str, str]:
    """Build the fixture ``name`` and return its index page and warnings.

    The build runs in ``tmp_path/case`` with the ``-D`` overrides ``conf``;
    the files are below ``case/`` unless ``case`` is empty.
    """
    folder = tmp_path / case if case else tmp_path
    src = copy_project(name, folder)
    result = build(src, folder, conf=conf, nitpicky=True)
    assert result.exception is None
    prefix = f"{case}/" if case else ""
    return {
        f"{prefix}pages/index.txt": result.pages()["pages/index.txt"],
        f"{prefix}warnings.txt": result.warnings(),
    }


@scenario(
    "CH-HELP-01",
    fixture="help-lead",
    intent="a function file with a help block before the function line and "
    "another after it: the block before wins, also across a blank line, so a "
    "licence header at the top of the file becomes the help",
)
def test_ch_help_01_block_before_wins(tmp_path, snapshot):
    """Blocks before and after, a blank line before, a licence header.

    ``lead_wins.m`` (blocks before and after), ``lead_blank.m`` (a blank line
    between the block before and ``function``) and ``licensed.m`` (a
    copyright header, a blank line, then the real help after ``function``).
    """
    snapshot(_index_build(tmp_path, "help-lead"))


@scenario(
    "CH-HELP-02",
    fixture="help-after",
    intent="help only after the function line: on the next line, after two "
    "blank lines, after an arguments block, after blank lines and an "
    "arguments block",
)
def test_ch_help_02_block_after(tmp_path, snapshot):
    """Four functions whose only comment block follows the declaration.

    Each at a different distance.
    """
    snapshot(_index_build(tmp_path, "help-after"))


@scenario(
    "CH-HELP-03",
    fixture="help-not",
    intent="a comment on the function line is not help (a block after it "
    "is); a comment after the first line of code is not help",
)
def test_ch_help_03_not_help(tmp_path, snapshot):
    """Comments that are not help.

    ``decl_comment.m`` (only a comment on the declaration line),
    ``decl_then_block.m`` (that comment and a block after it) and
    ``late_comment.m`` (a comment after ``disp(x)``).
    """
    snapshot(_index_build(tmp_path, "help-not"))


@scenario(
    "CH-HELP-06",
    fixture="help-scripts",
    intent="script help is the first comment block when no code stands before "
    "it (none after a line of code); a %{ %} block comment at the top of a "
    "script gives { alone, with or without code after it; %% lines lose %%",
    defects=("CHF-23", "CHF-67"),
)
def test_ch_help_06_scripts(tmp_path, snapshot):
    """Five scripts by ``mat:autoscript``.

    Two blocks, code before the first block, a block comment before code,
    only a block comment, and ``%%`` section lines.
    """
    snapshot(_index_build(tmp_path, "help-scripts"))


@scenario(
    "CH-HELP-08",
    fixture="help-nested",
    intent="a nested function's help is not part of its parent's: the parent "
    "with help keeps only its own, the parent without help has none",
)
def test_ch_help_08_nested_functions(tmp_path, snapshot):
    """A nested function's help.

    ``outer.m`` (help, then a nested function with help) and
    ``outer_quiet.m`` (no help; the nested function's help is the first
    comment in the file).
    """
    snapshot(_index_build(tmp_path, "help-nested"))


@scenario(
    "CH-HELP-09",
    fixture="help-napoleon",
    intent="with napoleon, a reST problem on line 6 in an Args: entry and an "
    "unknown target on line 9 in Returns: are reported at their entries' "
    "lines, and one after the sections at line 11; without napoleon: line 5 "
    "(its paragraph's first line), 9 and 11",
    defects=("LOC-4", "CHF-29"),
)
def test_ch_help_09_napoleon_lines(tmp_path, snapshot):
    """Warning lines of help that napoleon rewrote.

    ``napo.m`` with broken emphasis in ``Args:`` (line 6) and after the
    sections (line 11), and an unknown target in ``Returns:``; built with
    ``sphinx.ext.napoleon`` (the fixture's conf) and without it.
    """
    without = {"extensions": ["sphinxcontrib.matlab"]}
    snapshot(
        {
            **_index_build(tmp_path, "help-napoleon", case="napoleon"),
            **_index_build(tmp_path, "help-napoleon", conf=without, case="plain"),
        }
    )
