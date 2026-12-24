"""``filetypes.m.file_type``: the tables and invariants of its spec.

The spec is ``file_type.md``. Every test writes a real ``.m`` file in its
temporary folder and calls `MFileType` with the parser real: a table of first
lines for `classify`, a table of sibling names for the MEX rule, a table of
names for ``listed``, a table of files for the warnings of `classify`, a table
of layouts for `name`, and a table of files for the warnings of `parse`. The
rows marked "MATLAB" follow MATLAB R2026b; the issues of
``.scratch/characterization`` record each check.
"""

import pickle
import re
from pathlib import Path

import pytest

from sphinxcontrib.matlab.file_text import decode
from sphinxcontrib.matlab.filetype import (
    Classified,
    FileTypes,
    ProjectFile,
    ReadSettings,
    classify_file,
    name_file,
    parse_file,
)
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    DATA,
    EVENT,
    FUNCTION,
    METHOD,
    SCRIPT,
    STATIC_METHOD,
    ObjectType,
    ProjectWarning,
)
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    ROOT,
    MatlabVersion,
    not_callable_reason,
    placement,
)

M = MFileType()
SETTINGS = ReadSettings(None, DEFAULT_VERSION)


def m(*lines: str) -> str:
    """Return the lines of a MATLAB text, each ended by LF."""
    return "".join(f"{line}\n" for line in lines)


def written(
    folder: Path,
    content: str | bytes,
    path: str = "demo.m",
    siblings: tuple[str, ...] = (),
) -> ProjectFile:
    """Write a project file at ``path`` below ``folder`` and return it."""
    *folders, name = path.split("/")
    reference = ROOT
    for each in folders:
        reference = reference.with_folder(each)
    reference = reference.with_file(name)
    file = folder.joinpath(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    data = content.encode() if isinstance(content, str) else content
    file.write_bytes(data)
    return ProjectFile(file, reference, placement(reference), siblings)


def classified(
    folder: Path,
    content: str | bytes,
    path: str = "demo.m",
    siblings: tuple[str, ...] = (),
) -> Classified:
    """Write a project file and classify it."""
    return M.classify(written(folder, content, path, siblings), SETTINGS)


# --- classify: the first line of code ---------------------------------------

FIRST_LINES = [
    # (id, text, object type, help-only)
    ("function", m("function f", "end"), FUNCTION, False),
    ("function-before-spaces", m("function   f"), FUNCTION, False),
    ("function-alone", m("function"), FUNCTION, False),
    ("function-with-outputs", m("function[a] = f"), FUNCTION, False),
    ("classdef", m("classdef demo", "end"), CLASS, False),
    ("classdef-with-attributes", m("classdef (Sealed) demo"), CLASS, False),
    ("script", m("x = 1;"), SCRIPT, False),
    ("functions-assigned", m("functions = 1;"), SCRIPT, False),
    ("function-handle", m("function_handle = @sin;"), SCRIPT, False),
    ("classdefs-assigned", m("classdefs = 2;"), SCRIPT, False),
    ("function-digit", m("function2 = 1;"), SCRIPT, False),
    ("function-assigned", m("function = 1;"), FUNCTION, False),
    ("local-functions", m("x = 1;", "function f", "end"), SCRIPT, False),
    ("comment-before", m("% Help.", "%", "function f"), FUNCTION, False),
    ("leading-blanks", m("", "  \t", "\t  function f"), FUNCTION, False),
    ("indented-comment", m("   % Help.", "classdef demo"), CLASS, False),
    ("block-comment", m("%{", "x = 1;", "%}", "function f"), FUNCTION, False),
    ("block-markers-spaced", m("  %{ ", "x = 1;", "\t%}", "classdef c"), CLASS, False),
    ("block-without-end", m("%{", "x = 1;", "function f"), SCRIPT, True),
    ("percent-brace-note", m("%{ note", "function f"), FUNCTION, False),
    ("close-outside-block", m("%}", "classdef c"), CLASS, False),
    # MATLAB: block comments nest; the parser nests them too.
    (
        "nested-block-script",
        m("%{", "%{", "%}", "function f", "%}", "x = 1;"),
        SCRIPT,
        False,
    ),
    (
        "nested-block-function",
        m("%{", "%{", "%}", "x = 1", "%}", "function f"),
        FUNCTION,
        False,
    ),
    ("byte-order-mark", "﻿" + m("function f"), FUNCTION, False),
    # MATLAB: a U+FEFF after the leading mark is an invalid character, so code.
    ("marks-everywhere", m("﻿% A.", "﻿", "fun﻿ction f"), SCRIPT, False),
    ("crlf", "% A.\r\n\r\nclassdef c\r\nend\r\n", CLASS, False),
    ("lone-cr", "% A.\r%{\rx\r%}\rfunction f\r", FUNCTION, False),
    # MATLAB: a form feed and a vertical tab end a line
    # (tests/matlab_runs/matlab-checks-13.md).
    ("form-feed-after-a-comment", "% A.\ffunction f\n", FUNCTION, False),
    ("vertical-tab-after-a-comment", "% A.\vfunction f\n", FUNCTION, False),
    ("form-feeds-at-a-block", "%{\f)\f%}\fclassdef c\n", CLASS, False),
    ("comments-only", m("% Help.", "% More."), SCRIPT, True),
    ("block-comment-only", m("%{", "Help.", "%}"), SCRIPT, True),
    ("empty", "", SCRIPT, False),
    ("blank-lines", "\n \t\r\n\f\v\r", SCRIPT, False),
    ("only-a-mark", "﻿", SCRIPT, False),
    # MATLAB: U+00A0 is an invalid character, not white space.
    ("no-break-space", "\u00a0\n", SCRIPT, False),
    ("separators", m(";"), SCRIPT, False),
]


@pytest.mark.parametrize(
    ("text", "object_type", "help_only"),
    [pytest.param(*row[1:], id=row[0]) for row in FIRST_LINES],
)
def test_the_first_line_of_code_gives_the_classification(
    tmp_path, text, object_type, help_only
):
    result = classified(tmp_path, text)
    assert (result.object_type, result.help_only) == (object_type, help_only)
    assert (result.listed, result.folder_help) == (True, False)


# --- classify: the MEX rule --------------------------------------------------

HELP = m("% Help of the MEX file.")
MEX = [
    # (id, text, siblings, object type)
    *(
        (extension, HELP, (f"demo{extension}",), FUNCTION)
        for extension in (
            ".mexw64",
            ".mexa64",
            ".mexmaci64",
            ".mexmaca64",
            ".mexw32",
            ".mexglx",
            ".mexmaci",
            ".mexmac",
        )
    ),
    ("among-others", HELP, ("demo.c", "demo.mexa64", "demo.txt"), FUNCTION),
    ("no-mex-file", HELP, ("demo.c", "demo.mat"), SCRIPT),
    ("no-siblings", HELP, (), SCRIPT),
    ("other-letter-case", HELP, ("demo.MEXA64",), SCRIPT),
    ("other-stem", HELP, ("Demo.mexa64",), SCRIPT),
    ("not-a-mex-extension", HELP, ("demo.mexa64x",), SCRIPT),
    ("empty-file", "", ("demo.mexa64",), SCRIPT),
    ("blank-file", m("", "  "), ("demo.mexa64",), SCRIPT),
    ("script-code", m("% Help.", "x = 1;"), ("demo.mexa64",), SCRIPT),
    ("class-code", m("classdef demo"), ("demo.mexa64",), CLASS),
]


@pytest.mark.parametrize(
    ("text", "siblings", "object_type"),
    [pytest.param(*row[1:], id=row[0]) for row in MEX],
)
def test_a_help_only_file_beside_a_mex_file_is_a_function(
    tmp_path, text, siblings, object_type
):
    result = classified(tmp_path, text, siblings=siblings)
    assert result.object_type is object_type


# --- classify: the files MATLAB reads by name -------------------------------

NAMES = [
    # (name, listed, folder help)
    ("Contents.m", False, True),
    ("contents.m", False, True),
    ("CONTENTS.m", False, True),
    ("slblocks.m", False, False),
    ("sl_customization.m", False, False),
    ("pathdef.m", False, False),
    ("matlabrc.m", False, False),
    ("rtwmakecfg.m", False, False),
    ("RtwMakeCfg.m", False, False),
    ("Contents2.m", True, False),
    ("my_contents.m", True, False),
    ("startup.m", True, False),
    ("demo.m", True, False),
]


@pytest.mark.parametrize(("name", "listed", "folder_help"), NAMES)
def test_files_matlab_reads_by_name_are_not_listed(tmp_path, name, listed, folder_help):
    result = classified(tmp_path, m("% Help.", "x = 1;"), path=f"+pkg/{name}")
    assert (result.listed, result.folder_help) == (listed, folder_help)
    assert result.object_type is SCRIPT


# --- classify: the warnings --------------------------------------------------

INVALID_UTF8 = b"% caf\xe9\nx = 1;\n"
UTF8_MARK_INVALID = b"\xef\xbb\xbf% A.\r\n% \xff\r\nx = 1;\r\n"


def encoding_warning(data: bytes, encoding: str | None = None) -> tuple[str, int]:
    """Return the message, without the reference, and the line of a decoding."""
    decoded = decode(data, encoding)
    assert decoded.line is not None
    where = f"(line {decoded.line}: {decoded.reason})"
    if decoded.replaced:
        return (
            f" is not valid {decoded.encoding} {where}; undecodable bytes are shown "
            "as U+FFFD.",
            decoded.line,
        )
    return (
        f" is not valid UTF-8 {where}; decoded as {decoded.fallback} like MATLAB.",
        decoded.line,
    )


EMPTY = " is empty; it is documented as a script."
NUL = " contains NUL bytes; it may be a binary file, not MATLAB code."
CLASSIFY_WARNINGS = [
    # (id, path, content, encoding, warnings as (subtype, message, line))
    ("clean", "demo.m", m("x = 1;"), None, []),
    ("empty", "demo.m", "", None, [("empty_code_file", EMPTY, None)]),
    ("blank-lines", "demo.m", "\n\t \r\n", None, [("empty_code_file", EMPTY, None)]),
    (
        "only-a-mark",
        "demo.m",
        b"\xef\xbb\xbf",
        None,
        [("empty_code_file", EMPTY, None)],
    ),
    ("help-only", "demo.m", m("% Help."), None, []),
    ("stray-mark", "demo.m", " ﻿ \n", None, []),
    ("nul", "demo.m", "% A.\rx = 1;\r\ny\0 = 2;\n", None, [("invalid_matlab", NUL, 3)]),
    ("nul-only", "demo.m", "\0", None, [("invalid_matlab", NUL, 1)]),
    (
        "utf16-without-a-mark",
        "demo.m",
        m("% A.", "x = 1;").encode("utf-16-le"),
        None,
        [("invalid_matlab", NUL, 1)],
    ),
    (
        "fallback",
        "demo.m",
        INVALID_UTF8,
        None,
        [("encoding", *encoding_warning(INVALID_UTF8))],
    ),
    (
        "replaced-after-a-mark",
        "demo.m",
        UTF8_MARK_INVALID,
        None,
        [("encoding", *encoding_warning(UTF8_MARK_INVALID))],
    ),
    (
        "replaced-in-the-configured-encoding",
        "demo.m",
        INVALID_UTF8,
        "utf8",
        [("encoding", *encoding_warning(INVALID_UTF8, "utf8"))],
    ),
    ("latin-1-configured", "demo.m", m("% café").encode(), "latin-1", []),
    ("unlisted-empty", "Contents.m", "", None, []),
    ("unlisted-nul", "pathdef.m", "x\0", None, []),
    (
        "unlisted-encoding",
        "slblocks.m",
        INVALID_UTF8,
        None,
        [("encoding", *encoding_warning(INVALID_UTF8))],
    ),
]


@pytest.mark.parametrize(
    ("path", "content", "encoding", "warnings"),
    [pytest.param(*row[1:], id=row[0]) for row in CLASSIFY_WARNINGS],
)
def test_the_warnings_of_classify(tmp_path, path, content, encoding, warnings):
    file = written(tmp_path, content, path)
    result = M.classify(file, ReadSettings(encoding, DEFAULT_VERSION))
    assert result.warnings == tuple(
        ProjectWarning(subtype, f"{file.reference}{text}", file.path, line)
        for subtype, text, line in warnings
    )


def test_the_message_of_an_encoding_warning_says_utf_8_in_capitals(tmp_path):
    file = written(tmp_path, UTF8_MARK_INVALID, "+pkg/demo.m")
    (warning,) = M.classify(file, SETTINGS).warnings
    assert warning.message.startswith("+pkg/demo.m is not valid UTF-8 (line 2: ")


# --- name ---------------------------------------------------------------------

V2026A = MatlabVersion.parse("R2026a")
NAME = [
    # (id, path, object type, MATLAB name, class member, warns)
    ("root", "demo.m", FUNCTION, "demo", False, False),
    ("namespace", "+pkg/+sub/demo.m", FUNCTION, "pkg.sub.demo", False, False),
    ("plain-folder", "src/demo.m", SCRIPT, "demo", False, False),
    ("class-file", "@Cls/Cls.m", CLASS, "Cls", False, False),
    ("method-file", "@Cls/meth.m", FUNCTION, "Cls.meth", True, False),
    ("function-of-the-folder-name", "@Cls/Cls.m", FUNCTION, "Cls", False, False),
    ("script-in-a-class-folder", "@Cls/run_me.m", SCRIPT, "Cls.run_me", False, False),
    (
        "namespaced-method-file",
        "+pkg/@Cls/meth.m",
        FUNCTION,
        "pkg.Cls.meth",
        True,
        False,
    ),
    ("not-an-identifier", "bad-name.m", FUNCTION, None, False, True),
    ("keyword-namespace", "+for/nm_kw.m", FUNCTION, None, False, True),
    ("class-named-unlike-its-folder", "@Bad/Other.m", CLASS, None, False, True),
    ("private", "private/bad-name.m", FUNCTION, None, False, False),
    ("below-private", "private/+pkg/bad-name.m", SCRIPT, None, False, False),
    ("private-callable", "private/helper.m", FUNCTION, "helper", False, False),
    ("unlisted", "+for/Contents.m", SCRIPT, None, False, False),
]


@pytest.mark.parametrize(
    ("path", "object_type", "matlab_name", "class_member", "warns"),
    [pytest.param(*row[1:], id=row[0]) for row in NAME],
)
def test_the_names_of_a_file(
    tmp_path, path, object_type, matlab_name, class_member, warns
):
    file = written(tmp_path, m("% Help."), path)
    listed = M.classify(file, SETTINGS).listed
    result = M.name(file, Classified(object_type, listed=listed), V2026A)
    stem = path.rsplit("/", 1)[-1].removesuffix(".m")
    reason = not_callable_reason(
        file.placement, stem, V2026A, is_class=object_type is CLASS
    )
    assert (result.matlab_name, result.class_member) == (matlab_name, class_member)
    assert result.callable == (matlab_name is not None)
    assert result.not_callable_reason == (reason or "")
    assert bool(result.not_callable_reason) == (matlab_name is None)
    expected = ProjectWarning(
        "not_callable",
        f"{file.reference} is not callable in MATLAB {V2026A} ({reason}); it is "
        "documented by its path reference.",
        file.path,
    )
    assert result.warnings == ((expected,) if warns else ())


def test_name_follows_the_matlab_version(tmp_path):
    file = written(tmp_path, m("x = 1;"), "@Cls/sub/demo.m")
    names = [
        M.name(file, Classified(SCRIPT), MatlabVersion.parse(version)).matlab_name
        for version in ("R2025b", "R2026a")
    ]
    assert names == ["demo", None]


def test_name_reads_no_file(tmp_path):
    file = written(tmp_path, m("x = 1;"), "+pkg/demo.m")
    file.path.unlink()
    assert M.name(file, Classified(SCRIPT), V2026A).matlab_name == "pkg.demo"


# --- parse ----------------------------------------------------------------------


def disagreement(label: str, found: str) -> str:
    """Return the message, without the reference, of a disagreement."""
    return (
        f": its first line of code makes it a {label}, but the file reads as a "
        f"{found}; the file may be invalid MATLAB. It is documented as a {label}."
    )


def syntax_error(line: int | None) -> str:
    """Return the message, without the reference, of a syntax error."""
    at = "" if line is None else f" at line {line}"
    return f" has a syntax error{at}; it is documented as far as it could be read."


DOTTED = (
    " declares the dotted function name pkg.f; MATLAB allows dotted names only in "
    "a classdef file. It is documented under its file name."
)
PARSE_WARNINGS = [
    # (id, path, content, siblings, object type, warnings as (message, line))
    ("function", "demo.m", m("function f", "end"), (), FUNCTION, []),
    ("class", "demo.m", m("classdef demo", "end"), (), CLASS, []),
    ("script", "demo.m", m("x = 1;"), (), SCRIPT, []),
    ("empty", "demo.m", "", (), SCRIPT, []),
    ("help-only", "demo.m", HELP, (), SCRIPT, []),
    ("stray-mark", "demo.m", " ﻿ \n", (), SCRIPT, [(syntax_error(None), None)]),
    ("help-only-beside-mex", "demo.m", HELP, ("demo.mexa64",), FUNCTION, []),
    (
        "function-assigned",
        "demo.m",
        m("function = 1;"),
        (),
        FUNCTION,
        [(disagreement("function", "script"), 1)],
    ),
    (
        "classdef-assigned",
        "demo.m",
        m("% Help.", "classdef = 3;"),
        (),
        CLASS,
        [(disagreement("class", "script"), 2)],
    ),
    (
        "classdef-without-end",
        "demo.m",
        m("% Help.", "classdef demo", "  properties", "    A", "  end"),
        (),
        CLASS,
        [(disagreement("class", "script"), None)],
    ),
    (
        "unbalanced-parenthesis",
        "demo.m",
        m("function y = f(x)", "  y = (x;", "end"),
        (),
        FUNCTION,
        [(syntax_error(2), 2)],
    ),
    (
        "garbage-in-methods",
        "demo.m",
        m("classdef demo", "methods", "  @@@ garbage ((", "end", "end"),
        (),
        CLASS,
        [(syntax_error(3), 3)],
    ),
    (
        "syntax-error-in-a-script",
        "demo.m",
        m("x = (1;"),
        (),
        SCRIPT,
        [(syntax_error(1), 1)],
    ),
    # The error node wraps the whole file: its place is not known.
    ("line-not-known", "demo.m", "\u00a0\n", (), SCRIPT, [(syntax_error(None), None)]),
    (
        "the-parsers-own-warning",
        "+pkg/demo.m",
        m("function pkg.f", "end"),
        (),
        FUNCTION,
        [(DOTTED, 1)],
    ),
    ("unlisted", "Contents.m", m("function = 1;"), (), FUNCTION, []),
    (
        "unlisted-parser-warning",
        "+pkg/Contents.m",
        m("function pkg.f"),
        (),
        FUNCTION,
        [],
    ),
    ("nul", "demo.m", m("x = (1;\0"), (), SCRIPT, []),
    ("nul-in-a-function", "demo.m", m("function f", "\0"), (), FUNCTION, []),
]


@pytest.mark.parametrize(
    ("path", "content", "siblings", "object_type", "warnings"),
    [pytest.param(*row[1:], id=row[0]) for row in PARSE_WARNINGS],
)
def test_the_warnings_of_parse(
    tmp_path, path, content, siblings, object_type, warnings
):
    file = written(tmp_path, content, path, siblings)
    classification = M.classify(file, SETTINGS)
    result = M.parse(file, classification, SETTINGS)
    assert classification.object_type is object_type
    assert result.object.object_type is object_type
    assert isinstance(result.object, object_type.object_class)
    assert [(w.message, w.line) for w in result.warnings] == [
        (f"{file.reference}{text}", line) for text, line in warnings
    ]
    assert all(w.subtype == "invalid_matlab" for w in result.warnings)
    assert all(w.path == file.path for w in result.warnings)


def test_a_help_only_function_has_its_comments_as_help(tmp_path):
    file = written(tmp_path, HELP, siblings=("demo.mexw64",))
    result = M.parse(file, M.classify(file, SETTINGS), SETTINGS)
    assert result.object.object_type is FUNCTION
    assert result.object.help_text == "Help of the MEX file."


def test_parse_reads_the_file_again(tmp_path):
    file = written(tmp_path, m("function f", "end"))
    classification = M.classify(file, SETTINGS)
    file.path.write_text(m("classdef demo", "end"))
    result = M.parse(file, classification, SETTINGS)
    assert result.object.object_type is FUNCTION
    assert [w.message for w in result.warnings] == [
        f"demo.m{disagreement('function', 'class')}"
    ]


def test_parse_decodes_with_the_configured_encoding(tmp_path):
    file = written(tmp_path, m("% Café.", "x = 1;").encode("latin-1"))
    settings = ReadSettings("latin-1", DEFAULT_VERSION)
    result = M.parse(file, M.classify(file, settings), settings)
    assert result.object.help_text == "Café."
    assert result.warnings == ()


def test_parse_reports_no_decoding_problem(tmp_path):
    file = written(tmp_path, INVALID_UTF8)
    assert M.parse(file, M.classify(file, SETTINGS), SETTINGS).warnings == ()


# --- errors -------------------------------------------------------------------


def test_parse_without_an_object_type_is_a_value_error(tmp_path):
    file = written(tmp_path, m("x = 1;"), "+pkg/demo.m")
    message = (
        "+pkg/demo.m: the .m file type parses a classified file, and this one has "
        "no object type."
    )
    with pytest.raises(ValueError, match=re.escape(message)):
        M.parse(file, Classified(), SETTINGS)


@pytest.mark.parametrize("method", ["classify", "parse"])
def test_a_file_that_cannot_be_read_is_an_os_error(tmp_path, method):
    file = written(tmp_path, m("x = 1;"))
    file.path.unlink()
    with pytest.raises(OSError):  # any OSError; its text is the system's
        if method == "classify":
            M.classify(file, SETTINGS)
        else:
            M.parse(file, Classified(SCRIPT), SETTINGS)


# --- the declarations and the contract ---------------------------------------


def test_the_declarations():
    assert MFileType.extensions == (".m",)
    assert MFileType.object_types == (
        FUNCTION,
        CLASS,
        SCRIPT,
        DATA,
        METHOD,
        STATIC_METHOD,
        ATTRIBUTE,
        EVENT,
    )
    assert (MFileType.member_separator, MFileType.settings) == (".", ())


def test_the_instance_holds_nothing():
    assert vars(MFileType()) == {}
    assert vars(pickle.loads(pickle.dumps(M))) == {}


def test_the_file_type_keeps_the_contract_of_the_guard(tmp_path):
    file_types = FileTypes([M])
    file_type = file_types.for_file("demo.m")
    assert file_type is M
    file = written(tmp_path, m("% Help.", "function f(x)", "end"), "+pkg/demo.m")
    classification = classify_file(M, file, SETTINGS)
    assert isinstance(classification, Classified)
    names = name_file(M, file, classification, V2026A)
    parsed = parse_file(M, file, classification, SETTINGS)
    assert (getattr(names, "matlab_name", None), getattr(parsed, "warnings", None)) == (
        "pkg.demo",
        (),
    )


LINE_ENDS = ["\n", "\r\n", "\r"]


@pytest.mark.parametrize("end", LINE_ENDS, ids=["lf", "crlf", "cr"])
def test_the_line_ends_do_not_change_the_result(tmp_path, end):
    text = end.join(["% Help.", "%{", "x", "%}", "", "classdef demo", "  @@@", "end"])
    file = written(tmp_path, text + end, siblings=())
    classification = M.classify(file, SETTINGS)
    parsed = M.parse(file, classification, SETTINGS)
    assert classification.object_type is CLASS
    assert [(w.message, w.line) for w in parsed.warnings] == [
        (f"demo.m{syntax_error(7)}", 7)
    ]


def test_two_instances_give_equal_results(tmp_path):
    file = written(tmp_path, m("% Help.", "x = (1;"), "bad-name.m")
    results = [
        (
            other.classify(file, SETTINGS),
            other.name(file, Classified(SCRIPT), V2026A),
            other.parse(file, Classified(SCRIPT), SETTINGS),
        )
        for other in (M, MFileType())
    ]
    assert results[0] == results[1]


def test_every_object_type_is_one_of_three(tmp_path):
    types: set[ObjectType | None] = {
        classified(tmp_path, text).object_type for _, text, *_ in FIRST_LINES
    }
    assert types == {FUNCTION, CLASS, SCRIPT}
