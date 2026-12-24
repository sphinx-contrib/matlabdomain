"""``filetypes.m.file_type``: the tables and invariants of its spec.

The spec is ``file_type.md``. Every test writes a real ``.m`` file in its
temporary folder and calls `MFileType` with the parser real: a table of texts
for `classify`, a table of sibling names for the rule on MEX files and P-files,
a table of paths for the files MATLAB reads by name, a table of files for the
warnings of `classify`, a table of layouts for `name`, and a table of files for
the warnings of `parse`. The rows marked "MATLAB" follow MATLAB R2026b; the
issues of ``.scratch/characterization`` record each check.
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
from sphinxcontrib.matlab.filetypes.m import file_type
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.filetypes.m.parser import reads_as
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    DATA,
    EVENT,
    FUNCTION,
    METHOD,
    SCRIPT,
    STATIC_METHOD,
    FunctionObject,
    ObjectType,
    ProjectWarning,
)
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    ROOT,
    Definition,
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
    ("function-alone", m("function"), None, False),
    ("function-with-outputs", m("function[a] = f"), FUNCTION, False),
    ("classdef", m("classdef demo", "end"), CLASS, False),
    ("classdef-with-attributes", m("classdef (Sealed) demo"), CLASS, False),
    ("script", m("x = 1;"), SCRIPT, False),
    ("functions-assigned", m("functions = 1;"), SCRIPT, False),
    ("function-handle", m("function_handle = @sin;"), SCRIPT, False),
    ("classdefs-assigned", m("classdefs = 2;"), SCRIPT, False),
    ("function-digit", m("function2 = 1;"), SCRIPT, False),
    ("function-assigned", m("function = 1;"), None, False),
    ("function-indexed", m("% A.", "function(1) = 1;"), None, False),
    ("classdef-assigned", m("classdef = 3;", "x = 1;"), None, False),
    ("classdef-assigned-nul", m("classdef = 3;\0"), None, False),
    (
        "declared-after-a-continuation",
        m("classdef (Sealed) ...", "demo", "end"),
        CLASS,
        False,
    ),
    ("classdef-without-end", m("classdef demo", "properties", "end"), CLASS, False),
    # MATLAB: tests/matlab_runs/matlab-checks-17.md, section 7.
    ("dots-above-a-function", m("... A.", "function f", "end"), FUNCTION, False),
    ("dots-above-a-class", m("... A.", "classdef demo", "end"), CLASS, False),
    ("dots-above-other-code", m("... A.", "disp(1)"), SCRIPT, False),
    ("dots-alone", m("% A.", "... A."), SCRIPT, True),
    ("syntax-error-in-a-function", m("function f", "x = (;", "end"), FUNCTION, False),
    ("local-functions", m("x = 1;", "function f", "end"), SCRIPT, False),
    # MATLAB: tests/matlab_runs/matlab-checks-17.md, section 2, and in R2024a to
    # R2026b matlab-checks-10.md, section 3.
    (
        "local-functions-first",
        m("% Help.", "", "function r = f()", "r = 7;", "end", "", "disp(f())"),
        SCRIPT,
        False,
    ),
    (
        "comments-after-the-function",
        m("function f", "end", "% A.", "%{", "f", "%}"),
        FUNCTION,
        False,
    ),
    # MATLAB: they do not parse, so the first line of code decides.
    ("one-end-too-many", m("function f", "end", "end"), FUNCTION, False),
    # MATLAB refuses it: the same record, section 7.
    ("code-after-demo", m("function demo", "end", "x = 1;"), FUNCTION, False),
    ("broken-code-after", m("function f", "end", "disp(f("), FUNCTION, False),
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
    # MATLAB: a help-only and an empty file are scripts
    # (tests/matlab_runs/matlab-checks-17.md, section 1).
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
def test_the_code_gives_the_classification(tmp_path, text, object_type, help_only):
    result = classified(tmp_path, text)
    assert (result.object_type, result.help_only) == (object_type, help_only)
    assert (result.listed, result.folder_help) == (True, False)
    assert result.invalid is (object_type is None)


# --- classify: when the parser is asked ---------------------------------------

BLOCKS = [
    # (id, text after ``function f``, whether the parser is asked)
    ("no-end", m("x = 1;"), False),
    ("one-end", m("x = 1;", "end"), False),
    ("two-functions", m("end", "", "% A.", "function g", "end"), False),
    ("code-after-a-block", m("if a", "end", "x = 1;", "end"), False),
    ("block-on-one-line", m("if a, x = 1; end", "x = 2;", "end"), False),
    ("block-with-a-comment", m("for i = 1:3 % A.", "end % B.", "x = 2;", "end"), False),
    ("arguments", m("arguments (Input) % A.", "a", "end", "x = 2;", "end"), False),
    (
        "two-blocks-of-arguments",
        m("arguments", "a", "end", "arguments (Output)", "b", "end", "x = 2;", "end"),
        False,
    ),
    # After code the word is a command and opens no block: a script.
    ("arguments-after-code", m("x = 1;", "arguments", "end", "f"), True),
    (
        "arguments-twice-after-code",
        m("x = 1;", "arguments", "arguments", "end", "f"),
        True,
    ),
    ("arguments-after-a-block", m("if a, end", "arguments", "end", "f"), True),
    ("end-as-an-index", m("x(end) = 1;", "y = x( end - 1 );", "end"), False),
    ("end-after-a-colon", m("y = x(1:end);", "z = x(2, end)", "end"), False),
    ("end-in-a-comment", m("x = 1; % The end", "x = 2;", "end"), False),
    ("end-in-a-comment-line", m("% end", "x = 2;", "end"), False),
    (
        "end-in-a-block-comment",
        m("%{", "%{", "end", "%}", "%}", "x = 2;", "end"),
        False,
    ),
    ("separators-after", m("end;", ",;", "% A."), False),
    ("words-that-start-alike", m("iffy = 1;", "endless = 2;", "end"), False),
    ("form-feeds", "if a\fend\fx = 1;\fend\f", False),
    ("cr-line-ends", "if a\rend\rx = 1;\rend\r", False),
    ("code-after", m("end", "f"), True),
    ("code-on-the-line-of-the-end", m("end, f"), True),
    ("code-after-a-block-comment", m("end", "%{", "A.", "%}", "f"), True),
    ("code-after-the-second", m("end", "function g", "end", "f"), True),
    ("end-too-many", m("end", "end"), True),
    ("two-ends-in-a-comment", m("x = 1; % end, end", "x = 2;", "end"), False),
    ("two-indexes-on-a-line", m("x(end) = y(end);", "x = 2;", "end"), False),
    # Asked, and a function all the same: the count errs on this side.
    ("two-blocks-on-a-line", m("for i = 1, if a, end, end", "x = 2;", "end"), True),
    ("end-in-a-text", m("x = 'the end';", "x = 2;", "end"), True),
    ("end-after-a-text-with-a-percent", m("if a, disp('%d'); end", "end"), False),
]


@pytest.mark.parametrize(
    ("text", "asked"), [pytest.param(*row[1:], id=row[0]) for row in BLOCKS]
)
def test_the_parser_is_asked_when_the_rest_may_change_the_type(
    tmp_path, monkeypatch, text, asked
):
    text = "function f\n" + text
    calls = []

    def spy(given):
        calls.append(given)
        return reads_as(given)

    monkeypatch.setattr(file_type, "reads_as", spy)
    assert classified(tmp_path, text).object_type is reads_as(text)
    assert bool(calls) is asked


# --- classify: a MEX file or a P-file beside the file -------------------------
# MATLAB: tests/matlab_runs/matlab-checks-17.md, section 3.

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
            ".p",
        )
    ),
    ("among-others", HELP, ("demo.c", "demo.mexa64", "demo.txt"), FUNCTION),
    ("no-mex-file", HELP, ("demo.c", "demo.mat"), SCRIPT),
    ("no-siblings", HELP, (), SCRIPT),
    ("other-letter-case", HELP, ("demo.MEXA64", "demo.P"), SCRIPT),
    ("other-stem", HELP, ("Demo.mexa64",), SCRIPT),
    ("not-a-mex-extension", HELP, ("demo.mexa64x",), SCRIPT),
    ("empty-file", "", ("demo.mexa64",), SCRIPT),
    ("blank-file", m("", "  "), ("demo.mexa64",), SCRIPT),
    ("script-code", m("% Help.", "x = 1;"), ("demo.mexa64",), SCRIPT),
    ("class-code", m("classdef demo"), ("demo.mexa64",), CLASS),
    ("script-code-beside-a-p-file", m("x = 1;"), ("demo.p",), SCRIPT),
    ("function-code-beside-a-p-file", m("function f"), ("demo.p",), FUNCTION),
]


@pytest.mark.parametrize(
    ("text", "siblings", "object_type"),
    [pytest.param(*row[1:], id=row[0]) for row in MEX],
)
def test_a_help_only_file_beside_a_mex_file_or_a_p_file_is_a_function(
    tmp_path, text, siblings, object_type
):
    result = classified(tmp_path, text, siblings=siblings)
    assert result.object_type is object_type


# --- classify: the files MATLAB reads by name -------------------------------

# MATLAB: tests/matlab_runs/matlab-checks-17.md, sections 4 and 5, for startup,
# finish and Contents. The other names follow its documentation.
IN_PLAIN_FOLDERS = (
    "startup.m",
    "finish.m",
    "pathdef.m",
    "matlabrc.m",
    "slblocks.m",
    "sl_customization.m",
    "rtwmakecfg.m",
)
BY_NAME = [
    # (path, MATLAB name; `None` for a file MATLAB reads by name)
    *((name, None) for name in (*IN_PLAIN_FOLDERS, "Contents.m")),
    *((f"tools/{name}", None) for name in (*IN_PLAIN_FOLDERS, "Contents.m")),
    ("+pkg/tools/startup.m", None),
    ("+pkg/Contents.m", None),
    *((f"+pkg/{name}", f"pkg.{name[:-2]}") for name in IN_PLAIN_FOLDERS),
    *((f"@Cls/{name}", f"Cls.{name[:-2]}") for name in IN_PLAIN_FOLDERS),
    ("@Cls/Contents.m", "Cls.Contents"),
    ("private/startup.m", "startup"),
    ("private/Contents.m", "Contents"),
    ("contents.m", "contents"),
    ("+pkg/contents.m", "pkg.contents"),
    ("CONTENTS.m", "CONTENTS"),
    ("Startup.m", "Startup"),
    ("RtwMakeCfg.m", "RtwMakeCfg"),
    ("Contents2.m", "Contents2"),
    ("my_contents.m", "my_contents"),
    ("demo.m", "demo"),
]


@pytest.mark.parametrize(("path", "matlab_name"), BY_NAME, ids=[p for p, _ in BY_NAME])
def test_a_file_matlab_reads_by_name_is_not_listed_and_has_no_name(
    tmp_path, path, matlab_name
):
    file = written(tmp_path, m("function r = f(o)", "end"), path)
    result = M.classify(file, SETTINGS)
    names = M.name(file, result, DEFAULT_VERSION)
    by_name = matlab_name is None
    assert result.object_type is FUNCTION
    assert result.listed is not by_name
    assert result.folder_help is (by_name and path.endswith("Contents.m"))
    assert (names.matlab_name, names.callable) == (matlab_name, not by_name)
    assert names.class_member is path.startswith("@Cls/")
    assert names.warnings == ()
    assert names.not_callable_reason == (
        "MATLAB reads a file of this name in this folder by its name" if by_name else ""
    )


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
        f" is not valid UTF-8 {where}; decoded as {decoded.fallback}, which MATLAB "
        "mostly uses.",
        decoded.line,
    )


BESIDE = (
    " has code outside its functions, and its function demo has the name of the "
    "file; MATLAB does not run such a file. It is documented as a function."
)


def undeclared(keyword: str, label: str) -> str:
    """Return the message, without the reference, of a file that declares nothing."""
    return (
        f": its first line of code starts with '{keyword}', but the code declares no "
        f"{label}; the file may be invalid MATLAB. It is left out of folder listings "
        f"and API pages, and mat:auto{label} documents it without content."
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
    ("latin-1-beside-utf-8", "demo.m", INVALID_UTF8, "latin-1", []),
    (
        "function-assigned",
        "demo.m",
        m("% A.", "", "function = 1;"),
        None,
        [("invalid_matlab", undeclared("function", "function"), 3)],
    ),
    (
        "classdef-assigned",
        "demo.m",
        "% A.\fclassdef = 1;\r\n",
        None,
        [("invalid_matlab", undeclared("classdef", "class"), 1)],
    ),
    # MATLAB: tests/matlab_runs/matlab-checks-17.md, section 7.
    (
        "code-after-the-function-of-the-file",
        "demo.m",
        m("function r = demo(x)", "r = x^2;", "end", "", "x = 1;", "y = 2;"),
        None,
        [("invalid_matlab", BESIDE, 5)],
    ),
    (
        "code-before-the-function-of-the-file",
        "demo.m",
        m("function f", "end", "f", "function demo", "end"),
        None,
        [("invalid_matlab", BESIDE, 3)],
    ),
    (
        "code-after-a-form-feed",
        "demo.m",
        "function demo\r\nend\fx = 1;\r\n",
        None,
        [("invalid_matlab", BESIDE, 2)],
    ),
    (
        "code-after-a-vertical-tab",
        "demo.m",
        "% \u00e9\vfunction demo\nend\vx = 1;\n",
        None,
        [("invalid_matlab", BESIDE, 2)],
    ),
    (
        "code-after-a-function-named-otherwise",
        "demo.m",
        m("function Demo", "end", "Demo"),
        None,
        [],
    ),
    (
        "nul-in-an-invalid-file",
        "demo.m",
        "function = 1;\0",
        None,
        [("invalid_matlab", NUL, 1)],
    ),
    # MATLAB reads these by name: they are never warned about.
    ("by-name-empty", "Contents.m", "", None, []),
    ("by-name-nul", "pathdef.m", "x\0", None, []),
    ("by-name-encoding", "slblocks.m", INVALID_UTF8, None, []),
    ("by-name-invalid", "startup.m", m("function = 1;"), None, []),
    ("by-name-refused", "startup.m", m("function startup", "end", "x"), None, []),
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
    assert warning.message.startswith("/+pkg/demo.m is not valid UTF-8 (line 2: ")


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
    # Keywords (tests/matlab_runs/matlab-checks-19.md, sections 1 to 2b).
    ("keyword-script", "+pkg/for.m", SCRIPT, "pkg.for", False, False),
    ("keyword-function", "+pkg/for.m", FUNCTION, "pkg.for", False, False),
    ("keyword-class", "+pkg/end.m", CLASS, None, False, True),
    ("end-function", "+pkg/end.m", FUNCTION, "pkg.end", False, False),
    ("keyword-later-in-a-run", "+pkg/+for/f.m", FUNCTION, "pkg.for.f", False, False),
    ("keyword-class-folder", "@for/f.m", FUNCTION, None, True, True),
    ("end-method", "@Cls/end.m", FUNCTION, "Cls.end", True, False),
    ("keyword-method", "@Cls/for.m", FUNCTION, "Cls.for", True, False),
    ("keyword-method-script", "@Cls/for.m", SCRIPT, "Cls.for", False, False),
    ("name-of-a-method", "@Cls/a-b.m", FUNCTION, None, False, True),
    ("top-level-script", "while.m", SCRIPT, None, False, True),
    ("top-level-end", "end.m", FUNCTION, None, False, True),
    # Places.
    ("folder-name", "+1bad/f.m", FUNCTION, None, False, True),
    ("namespace-in-class-folder", "@Cls/+p/f.m", FUNCTION, None, False, True),
    ("class-in-class-subfolder", "@Cls/sub/K.m", CLASS, None, False, True),
    ("class-subfolder", "@Cls/sub/x.m", SCRIPT, None, False, True),
    # Below a private folder only a class, a bad name of its own and a file in
    # a + or @ folder there warn
    # (tests/matlab_runs/matlab-checks-19.md, 3 and 3b, matlab-checks-9.md, 3).
    ("private-callable", "private/helper.m", FUNCTION, "helper", False, False),
    ("private-class", "private/Cls.m", CLASS, None, False, True),
    ("private-name", "private/bad-name.m", FUNCTION, None, False, True),
    ("private-keyword", "private/end.m", FUNCTION, None, False, True),
    ("below-private-name", "private/+pkg/bad-name.m", SCRIPT, None, False, True),
    ("below-bad-private-name", "+1bad/private/a-b.m", SCRIPT, None, False, True),
    ("namespace-in-private", "private/+q/f.m", FUNCTION, None, False, True),
    ("class-in-private", "private/@Y/Y.m", CLASS, None, False, True),
    ("sub-in-private-class", "private/@Y/sub/f.m", FUNCTION, None, False, False),
    ("private-in-private-ns", "private/+q/private/f.m", FUNCTION, None, False, False),
    ("namespace-below-plain", "private/x/+q/f.m", FUNCTION, "q.f", False, False),
    # The folder is at fault, not the method file: a member of its class.
    ("method-in-private", "private/@Y/run.m", FUNCTION, None, True, True),
    ("method-below-bad", "+1bad/@Cls/run.m", FUNCTION, None, True, True),
    ("private-in-private", "private/private/f.m", FUNCTION, None, False, False),
    ("private-below-bad", "+1bad/private/f.m", SCRIPT, None, False, False),
    ("private-below-sub", "@Cls/sub/private/f.m", FUNCTION, None, False, False),
]


@pytest.mark.parametrize(
    ("path", "object_type", "matlab_name", "class_member", "warns"),
    [pytest.param(*row[1:], id=row[0]) for row in NAME],
)
def test_the_names_of_a_file(
    tmp_path, path, object_type, matlab_name, class_member, warns
):
    file = written(tmp_path, m("% Help."), path)
    result = M.name(file, Classified(object_type), V2026A)
    stem = path.rsplit("/", 1)[-1].removesuffix(".m")
    reason = not_callable_reason(
        file.placement, stem, V2026A, defines=Definition(object_type.name)
    )
    assert (result.matlab_name, result.class_member) == (matlab_name, class_member)
    assert result.callable == (matlab_name is not None)
    assert result.not_callable_reason == (reason or "")
    assert bool(result.not_callable_reason) == (matlab_name is None)
    expected = ProjectWarning(
        "not_callable",
        f"{file.reference} is not callable in MATLAB {V2026A} ({reason}); it is left "
        "out of folder listings and API pages, and a page can document it by its "
        "path reference.",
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
        "classdef-without-end",
        "demo.m",
        m("% Help.", "classdef demo", "  properties", "    A", "  end"),
        (),
        CLASS,
        [(syntax_error(None), None)],
    ),
    (
        "local-functions-first",
        "demo.m",
        m("function f", "end", "f"),
        (),
        SCRIPT,
        [],
    ),
    (
        "one-end-too-many",
        "demo.m",
        m("function f", "end", "end"),
        (),
        FUNCTION,
        [(syntax_error(3), 3)],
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
    # MATLAB cannot parse the name; the file is pkg.if all the same.
    (
        "declares-a-keyword-alone",
        "+pkg/if.m",
        m("function if", "x = 1;", "end"),
        (),
        FUNCTION,
        [(syntax_error(1), 1)],
    ),
    (
        "declares-a-keyword",
        "+pkg/if.m",
        m("function r = if(x)", "r = x;", "end"),
        (),
        FUNCTION,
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
    ("unlisted", "Contents.m", m("function f", "x = (;"), (), FUNCTION, []),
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


@pytest.mark.parametrize(
    ("above", "help_text"),
    [
        pytest.param(("% Help.", ""), "Help.", id="block-at-the-top"),
        pytest.param(("% Help.",), "Help.", id="block-that-touches-the-function"),
        pytest.param((), "", id="no-block-at-the-top"),
    ],
)
def test_a_script_never_has_the_help_of_its_local_function(tmp_path, above, help_text):
    # MATLAB shows the local function's in the last case, on purpose not followed
    # (tests/matlab_runs/matlab-checks-17.md, section 2).
    local = ("function r = f()", "% Help of f.", "r = 7;", "end", "", "disp(f())")
    file = written(tmp_path, m(*above, *local))
    result = M.parse(file, M.classify(file, SETTINGS), SETTINGS)
    assert result.object.object_type is SCRIPT
    assert result.object.help_text == help_text


def test_parse_reads_the_file_again(tmp_path):
    file = written(tmp_path, m("function f", "end"))
    classification = M.classify(file, SETTINGS)
    file.path.write_text(m("classdef demo", "end"))
    result = M.parse(file, classification, SETTINGS)
    assert result.object == FunctionObject(object_type=FUNCTION)
    assert result.warnings == ()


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
    assert file_types.for_file("demo.m") is M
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
        (f"/demo.m{syntax_error(7)}", 7)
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


def test_every_object_type_is_one_of_three_or_none(tmp_path):
    types: set[ObjectType | None] = {
        classified(tmp_path, text).object_type for _, text, *_ in FIRST_LINES
    }
    assert types == {FUNCTION, CLASS, SCRIPT, None}
