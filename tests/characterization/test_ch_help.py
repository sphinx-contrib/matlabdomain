"""CH-HELP: help text position.

Which comment block of a ``.m`` file becomes the help of its function,
class, method, property, enumeration value or script, and where a warning
about the help points. Each scenario has its own small fixture
``projects/help-<topic>/`` (``conf.py``, ``index.rst`` with the auto
directives, the code in ``src/``). The rules are in
``docs/user-guide/help-text.rst``.
"""

import struct
import zlib

from characterization.charsnap import build, copy_project, scenario, tree_files


def _png():
    """Return the bytes of a 4x4 PNG image (binary: written at run time)."""
    raw = b"".join(b"\0" + bytes((200, 30, 30)) * 4 for _ in range(4))

    def chunk(tag, data):
        crc = struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return struct.pack(">I", len(data)) + tag + data + crc

    header = struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def _index_build(tmp_path, name, files=None, conf=None, case=""):
    """Build the fixture ``name`` (in ``tmp_path/case``) and return its index
    page and warnings for a snapshot, below ``case/`` if given.
    """
    folder = tmp_path / case if case else tmp_path
    src = copy_project(name, folder, files=files)
    result = build(src, folder, conf=conf, nitpicky=True, pages=["index"])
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
    """``lead_wins.m`` (blocks before and after), ``lead_blank.m`` (a blank
    line between the block before and ``function``) and ``licensed.m`` (a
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
    """Four functions whose only comment block follows the declaration at a
    different distance.
    """
    snapshot(_index_build(tmp_path, "help-after"))


@scenario(
    "CH-HELP-03",
    fixture="help-not",
    intent="a comment on the function line is not help (a block after it "
    "is); a comment after the first line of code is not help",
)
def test_ch_help_03_not_help(tmp_path, snapshot):
    """``decl_comment.m`` (only a comment on the declaration line),
    ``decl_then_block.m`` (that comment and a block after it) and
    ``late_comment.m`` (a comment after ``disp(x)``).
    """
    snapshot(_index_build(tmp_path, "help-not"))


@scenario(
    "CH-HELP-04",
    fixture="help-methods",
    intent="methods in a classdef take only the block after their function "
    "line (a block before is ignored); a method file in @Dial/ takes the block "
    "before, as a file's function; a block before a local function and the "
    "local function's help do not become the main function's help",
    defects=("CHF-31",),
)
def test_ch_help_04_methods_and_local_functions(tmp_path, snapshot):
    """``Counter.m`` (methods with help after, before, and both, and a local
    function after the classdef), ``@Dial/turn.m`` (a method file with blocks
    before and after ``function``), ``tally.m`` (help, then a local function
    with a block before it) and ``quiet.m`` (no help, the same local function).
    """
    snapshot(_index_build(tmp_path, "help-methods"))


@scenario(
    "CH-HELP-05",
    fixture="help-members",
    intent="property and enumeration help from a block ending on the line "
    "above (wins over a comment on the member's line), a comment on the "
    "member's line, a block on the next line; a block between two properties "
    "is the help of both; arguments-block comments are not shown",
    defects=("CHF-28",),
)
def test_ch_help_05_member_help(tmp_path, snapshot):
    """``Gauge.m`` (properties with help above, inline, both, a block between
    ``Limit`` and ``Floor``, and a block after the last one), ``Mode.m``
    (enumeration values the same way) and ``scaled.m`` (comments in an
    ``arguments`` block).
    """
    snapshot(_index_build(tmp_path, "help-members"))


@scenario(
    "CH-HELP-06",
    fixture="help-scripts",
    intent="script help is the first comment block, also after a line of "
    "code; a %{ %} block comment at the top of a script gives the whole block "
    "with its { and } (not { alone), with or without code after it; %% lines "
    "lose %%",
    defects=("CHF-23",),
)
def test_ch_help_06_scripts(tmp_path, snapshot):
    """Five scripts: two blocks, code before the first block, a block
    comment before code, only a block comment, and ``%%`` section lines.
    """
    snapshot(_index_build(tmp_path, "help-scripts"))


@scenario(
    "CH-HELP-07",
    fixture="help-classes",
    intent="class help before the classdef line wins over the block after "
    "it, also across a blank line; without one, the block after classdef",
)
def test_ch_help_07_class_help(tmp_path, snapshot):
    """``LeadClass.m`` (blocks before and after ``classdef``),
    ``TrailClass.m`` (after only) and ``LeadBlankClass.m`` (a blank line
    between the block before and ``classdef``).
    """
    snapshot(_index_build(tmp_path, "help-classes"))


@scenario(
    "CH-HELP-08",
    fixture="help-nested",
    intent="a nested function's help is not part of its parent's: the parent "
    "with help keeps only its own, the parent without help has none",
)
def test_ch_help_08_nested_functions(tmp_path, snapshot):
    """``outer.m`` (help, then a nested function with help) and
    ``outer_quiet.m`` (no help; the nested function's help is the first
    comment in the file).
    """
    snapshot(_index_build(tmp_path, "help-nested"))


@scenario(
    "CH-HELP-09",
    fixture="help-napoleon",
    intent="with napoleon, a reST problem on line 6 in an Args: entry is "
    "reported at line 4 (the Args: line) and an unknown target in Returns: "
    "with an empty line (napo.m::); after the sections the line is right; "
    "without napoleon: line 5 (its paragraph's first line), 9 and 11",
    defects=(
        "LOC-4",
        "CHF-29",
    ),
)
def test_ch_help_09_napoleon_lines(tmp_path, snapshot):
    """``napo.m`` with broken emphasis in ``Args:`` (line 6) and after the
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


@scenario(
    "CH-HELP-10",
    fixture="help-include",
    intent="help on api/demo.rst that includes parts/part.txt: its image "
    "and nested include resolve from the page's folder api/, not parts/ (the "
    "image in parts/img/ is not readable, not copied, a dead src); warnings "
    "name part.txt and its lines; matlab-api-check reports nothing about the "
    "included file's broken link or missing image",
    defects=(
        "E2E-F4",
        "CHF-30",
    ),
)
def test_ch_help_10_include(tmp_path, snapshot):
    """``+demo/scale.m`` includes ``parts/part.txt``, which shows
    ``img/pic.png`` (in ``parts/img/``), includes ``nested.txt`` (in
    ``parts/``), links to a missing ``missing.rst`` and shows a missing
    ``img/gone.png``; built with ``html`` and ``matlab-api-check``.
    """
    pic = {"src/+demo/parts/img/pic.png": _png()}
    src = copy_project("help-include", tmp_path / "html", files=pic)
    html = build(src, tmp_path / "html", nitpicky=True, pages=["api/demo"])
    assert html.exception is None
    src = copy_project("help-include", tmp_path / "api-check", files=pic)
    check = build(src, tmp_path / "api-check", builder="matlab-api-check", pages=())
    assert check.exception is None
    snapshot(
        {
            "html/pages/api/demo.txt": html.pages()["pages/api/demo.txt"],
            "html/html/api/demo.html.txt": html.html("api/demo.html"),
            "html/output.txt": html.output_files("_images/*"),
            "html/warnings.txt": html.warnings(),
            "api-check/exit.txt": f"{check.exit}\n",
            "api-check/warnings.txt": check.warnings(),
            "api-check/files/api-check.txt": check.norm(
                tree_files(check.outdir)["files/api-check.txt"]
            ),
        }
    )


@scenario(
    "CH-HELP-11",
    fixture="help-errors",
    intent="reST errors in help: the warning location is "
    "<file>.m:docstring of <reference>:N with the file's line N, for a root "
    "function, a class and its method in +geo, and a function in +geo",
    note="normalization hides G4-n: on Windows the reference reads "
    r"docstring of +geo\Shape.m.grow:9 (backslashes)",
)
def test_ch_help_11_warning_locations(tmp_path, snapshot):
    """``broken.m``, ``+geo/Shape.m`` (class help and the method ``grow``)
    and ``+geo/area.m``, each with one reST problem in its help.
    """
    snapshot(_index_build(tmp_path, "help-errors"))
