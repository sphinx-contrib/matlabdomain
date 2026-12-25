"""CH-CLASSIFY: file classification (script, function, class) in a build.

``projects/_classify_cases`` holds thirteen small files without a conf.py or
a page: the test writes both. The other ``classify-*`` fixtures are projects
of their own; ``classify-lineends`` gets its files at run time, as bytes, so
``.gitattributes`` cannot change their line ends.
"""

import re
from pathlib import Path

from characterization.charsnap import build, copy_project, scenario

CONF = (
    'extensions = ["sphinxcontrib.matlab"]\n'
    'primary_domain = "mat"\n'
    'matlab_src_code_project_root = "."\n'
    'matlab_src_search_path = ["/"]\n'
)

AUTOFOLDER = (
    "Classify cases\n"
    "==============\n"
    "\n"
    ".. mat:autofolder:: ./\n"
    "   :members:\n"
    "   :undoc-members:\n"
)


def _snapshot_build(
    source: Path, tmp_path: Path, nitpicky: bool = False
) -> dict[str, str]:
    """Build ``source``; return its index page, inventory and warnings."""
    result = build(source, tmp_path, nitpicky=nitpicky)
    return {
        **result.pages(),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }


@scenario(
    "CH-CLASSIFY-01",
    fixture="_classify_cases",
    intent="the 13 classify cases (empty, comments, block comments, BOMs, "
    "leading spaces) in mat:autofolder: each file's kind in objects.inv and "
    "on the page; only the empty file warns, at the file",
    defects=("CHF-22", "CHF-23"),
)
def test_ch_classify_01_classify_cases(tmp_path, snapshot):
    """The ``_classify_cases`` files as they are, with a conf and an index."""
    source = copy_project(
        "_classify_cases",
        tmp_path,
        files={"conf.py": CONF, "index.rst": AUTOFOLDER},
    )
    snapshot(_snapshot_build(source, tmp_path))


@scenario(
    "CH-CLASSIFY-02",
    fixture="classify-words",
    intent="functions = 1;, classdefs = 2; and function_handle = @sin; are "
    "scripts (the keyword must be a whole word); function followed by spaces "
    "is a function",
)
def test_ch_classify_02_whole_word(tmp_path, snapshot):
    """Three scripts whose first word starts with a keyword, and a function."""
    source = copy_project("classify-words", tmp_path)
    snapshot(_snapshot_build(source, tmp_path))


@scenario(
    "CH-CLASSIFY-03",
    fixture="classify-mex",
    intent="a help-only .m next to an (empty) .mexa64 of the same name is a "
    "function with that help; a help-only .m without one is a script",
)
def test_ch_classify_03_mex_help_file(tmp_path, snapshot):
    """``cm_mexed.m`` beside ``cm_mexed.mexa64``; ``cm_help.m`` alone."""
    source = copy_project("classify-mex", tmp_path)
    snapshot(_snapshot_build(source, tmp_path, nitpicky=True))


@scenario(
    "CH-CLASSIFY-04",
    fixture="classify-disagree",
    intent="files that declare nothing (function = 1;, classdef = 3;): "
    "mat.invalid_matlab at their line of code, in no listing; a classdef "
    "missing an end is a class with a syntax error; a dotted function name "
    "warns at its line and is a function",
    defects=("CHF-22", "CHF-24"),
)
def test_ch_classify_04_parse_disagrees(tmp_path, snapshot):
    """Files whose first line of code starts with a keyword and is broken.

    Also a dotted ``function cdpkg.cd_dotted()`` in a namespace.
    """
    source = copy_project("classify-disagree", tmp_path)
    snapshot(_snapshot_build(source, tmp_path))


@scenario(
    "CH-CLASSIFY-05",
    fixture="classify-names",
    intent="a classdef named unlike its file warns mat.invalid_matlab and is "
    "named by its file; a function named unlike its file is valid and named "
    "by its file (roles to both names)",
)
def test_ch_classify_05_declared_names(tmp_path, snapshot):
    """Files whose declared name is not the file's name.

    ``classdef CnOther`` in ``cn_misnamed.m``, ``function other_name`` in
    ``cn_renamed.m``, and roles to file and declared names, with ``-n``.
    """
    source = copy_project("classify-names", tmp_path)
    snapshot(_snapshot_build(source, tmp_path, nitpicky=True))


def _lines(*pairs: tuple[bytes, bytes]) -> bytes:
    """Join ``(line, line end)`` pairs into the bytes of a file."""
    return b"".join(line + end for line, end in pairs)


CR, LF, CRLF = b"\r", b"\n", b"\r\n"

LINE_END_FILES = {
    # CR only: a function; a reST problem in the help on line 4, a byte that
    # is not UTF-8 on line 5.
    "le_cr.m": _lines(
        (b"function y = le_cr(x)", CR),
        (b"% LE_CR A function with CR line ends.", CR),
        (b"%", CR),
        (b"%   *unclosed emphasis", CR),
        (b"y = x; % caf\xe9", CR),
        (b"end", CR),
    ),
    # CRLF: a class named unlike its file on line 3, a reST problem in its
    # help on line 6.
    "le_crlf.m": _lines(
        (b"", CRLF),
        (b"", CRLF),
        (b"classdef LeOther", CRLF),
        (b"    % LE_CRLF A class with CRLF line ends.", CRLF),
        (b"    %", CRLF),
        (b"    %   *unclosed emphasis", CRLF),
        (b"end", CRLF),
    ),
    # CR only: a script, help and code.
    "le_script.m": _lines(
        (b"% LE_SCRIPT A script with CR line ends.", CR),
        (b"%   Second help line.", CR),
        (b"x = 1;", CR),
    ),
    # Mixed: a dotted function name on line 3, a reST problem in its help on
    # line 6.
    "+lepkg/le_mixed.m": _lines(
        (b"", LF),
        (b"", CRLF),
        (b"function lepkg.le_mixed()", CR),
        (b"% LE_MIXED A function with mixed line ends.", LF),
        (b"%", CRLF),
        (b"%   *unclosed emphasis", CR),
        (b"end", LF),
    ),
}


@scenario(
    "CH-CLASSIFY-06",
    fixture="classify-lineends",
    intent="CR, CRLF and mixed line ends: each file's kind, its help text and "
    "the line numbers of its warnings (encoding, reST, misnamed class, "
    "dotted name), the same as with LF",
    note="the fallback is <fallback>: ISO-8859-1, or Windows ANSI on Windows",
)
def test_ch_classify_06_line_ends(tmp_path, snapshot):
    """Four files with CR, CRLF and mixed line ends, written as bytes."""
    source = copy_project("classify-lineends", tmp_path, files=LINE_END_FILES)
    files = _snapshot_build(source, tmp_path)
    files["warnings.txt"] = re.sub(
        "decoded as (ISO-8859-1|Windows ANSI),",
        "decoded as <fallback>,",
        files["warnings.txt"],
    )
    snapshot(files)
