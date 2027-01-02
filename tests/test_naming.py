"""``naming``: the tables and invariants of its spec, ``naming.md``."""

import itertools
import pickle
import re
import unicodedata
from dataclasses import FrozenInstanceError

import pytest

from sphinxcontrib.matlab.naming import (
    ANCHOR_PREFIX,
    DEFAULT_VERSION,
    NEWEST_VERSION,
    OLDEST_VERSION,
    ROOT,
    Definition,
    FolderKind,
    MatlabVersion,
    PathReference,
    PlacedFolder,
    Placement,
    ReferenceSyntax,
    anchor,
    bringing_folder,
    folder_namespace,
    is_identifier,
    is_keyword,
    is_member_key,
    is_path,
    matlab_name,
    member_name,
    name_reference,
    namespace_name,
    namespace_reference,
    not_callable_reason,
    parse_reference,
    placement,
    resolve_relative,
    sidecar_anchor,
    split_path,
    valid_stem,
)

# The two shipped file types, and a separator of `/` like that of the made-up
# file type of the test suite.
SYNTAX = ReferenceSyntax(((".m", "."), (".mlapp", "."), (".slx", "/")))

R2024A = MatlabVersion.parse("R2024a")
R2024B = MatlabVersion.parse("R2024b")
R2025A = MatlabVersion.parse("R2025a")
R2025B = MatlabVersion.parse("R2025b")
R2026A = MatlabVersion.parse("R2026a")
R2026B = MatlabVersion.parse("R2026b")
VERSIONS = [R2024A, R2024B, R2025A, R2025B, R2026A, R2026B]

FUNCTION, CLASS, SCRIPT = Definition


def ref(text: str) -> PathReference:
    """Return the reference that ``text`` parses to with `SYNTAX`."""
    parsed = parse_reference(text, SYNTAX)
    assert parsed is not None, text
    return parsed


def file_in(folder: str, name: str) -> PathReference:
    """Return the file ``name`` in ``folder`` (``""`` is the root).

    Made with the ``with_`` methods, so the file name is not parsed.
    """
    reference = ROOT
    for part in filter(None, folder.split("/")):
        reference = reference.with_folder(part)
    return reference.with_file(name)


def name_of(
    path: str,
    version=DEFAULT_VERSION,
    *,
    defines: Definition | None = FUNCTION,
):
    """Return `matlab_name` and `not_callable_reason` of the file at ``path``."""
    folder, _, name = path.rpartition("/")
    reference = file_in(folder, name)
    where = placement(reference)
    stem = reference.stem
    assert stem is not None
    return (
        matlab_name(where, stem, version, defines=defines),
        not_callable_reason(where, stem, version, defines=defines),
    )


# --- The MATLAB version -----------------------------------------------------


@pytest.mark.parametrize("text", ["R2024a", "R2024b", "R2026a", "R2026b"])
def test_a_version_is_read_and_written_back(text):
    version = MatlabVersion.parse(text)
    assert str(version) == text
    assert MatlabVersion.parse(str(version)) == version


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("r2026a", "must look like 'R2026a' or 'R2025b'; got 'r2026a'."),
        ("2026a", "must look like 'R2026a' or 'R2025b'; got '2026a'."),
        ("R2026c", "must look like 'R2026a' or 'R2025b'; got 'R2026c'."),
        ("R2026A", "must look like 'R2026a' or 'R2025b'; got 'R2026A'."),
        ("R2026a ", "must look like 'R2026a' or 'R2025b'; got 'R2026a '."),
        ("R2026a\n", "must look like 'R2026a' or 'R2025b'; got 'R2026a\\n'."),
        ("R202a", "must look like 'R2026a' or 'R2025b'; got 'R202a'."),
        (
            "R\uff12\uff10\uff12\uff16a",
            "must look like 'R2026a' or 'R2025b'; got 'R\uff12\uff10\uff12\uff16a'.",
        ),
        ("", "must look like 'R2026a' or 'R2025b'; got ''."),
        (None, "must look like 'R2026a' or 'R2025b'; got None."),
        (2026, "must look like 'R2026a' or 'R2025b'; got 2026."),
        (R2026A, "must look like 'R2026a' or 'R2025b'; got MatlabVersion("),
        ("R2023b", "R2023b is older than the oldest supported release R2024a."),
        ("R0999a", "R0999a is older than the oldest supported release R2024a."),
        ("R2027a", "R2027a is newer than the newest supported release R2026b."),
        ("R9999a", "R9999a is newer than the newest supported release R2026b."),
    ],
)
def test_a_wrong_version_is_refused(value, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        MatlabVersion.parse(value)


def test_versions_order_by_year_then_half():
    assert sorted([R2026B, R2024A, R2025B, R2024B, R2026A, R2025A]) == VERSIONS
    assert R2025B < R2026A
    assert max(R2025B, R2025A) == R2025B


def test_the_supported_releases_and_the_default_version():
    assert (str(OLDEST_VERSION), str(NEWEST_VERSION)) == ("R2024a", "R2026b")
    assert MatlabVersion.parse("R2024a") == OLDEST_VERSION
    assert MatlabVersion.parse("R2026b") == NEWEST_VERSION == DEFAULT_VERSION


# Run in MATLAB: tests/matlab_runs/matlab-checks-10.md, sections 2 and 4; R2025a is
# from MathWorks' documentation.
@pytest.mark.parametrize(
    ("version", "name_length_max", "class_subfolders_callable"),
    [
        (R2024A, 63, True),
        (R2024B, 63, True),
        (R2025A, 2048, True),
        (R2025B, 2048, True),
        (R2026A, 2048, False),
        (R2026B, 2048, False),
    ],
    ids=str,
)
def test_the_rules_that_depend_on_the_version(
    version, name_length_max, class_subfolders_callable
):
    assert version.name_length_max == name_length_max
    assert version.class_subfolders_callable is class_subfolders_callable


# --- Path references --------------------------------------------------------


def test_a_syntax_gives_its_extensions_and_separators():
    assert SYNTAX.extensions == (".m", ".mlapp", ".slx")
    assert SYNTAX.separator(".mlapp") == "."
    assert SYNTAX.separator(".slx") == "/"
    with pytest.raises(KeyError):
        SYNTAX.separator(".M")


# One row for each form that has a path; the object without a file is below.
@pytest.mark.parametrize(
    ("reference", "text", "is_folder"),
    [
        pytest.param(PathReference(), "/", True, id="root"),
        pytest.param(PathReference(("a", "+b")), "/a/+b/", True, id="folder"),
        pytest.param(PathReference(("a",), "F.m"), "/a/F.m", False, id="file"),
        pytest.param(
            PathReference(("a",), "F.m", "area", "."), "/a/F.m.area", False, id="member"
        ),
        pytest.param(
            PathReference(("+a", "+b"), namespace=True), "/+a/+b", False, id="namespace"
        ),
    ],
)
def test_the_five_forms_of_a_reference_with_a_path(reference, text, is_folder):
    assert str(reference) == text
    assert parse_reference(text, SYNTAX) == reference
    assert reference.is_folder is is_folder


def test_an_object_without_a_file_is_its_matlab_name():
    manual = name_reference("nmpkg.Manual")
    assert manual is not None
    assert str(manual) == "nmpkg.Manual"
    assert manual == PathReference(name="nmpkg.Manual")
    assert (manual.stem, manual.extension, manual.parent) == (None, None, None)
    assert (manual.is_folder, manual.folder) == (False, manual)
    # A member of it is named like any member, and has no file either.
    assert manual.with_member("run", ".") == name_reference("nmpkg.Manual.run")


@pytest.mark.parametrize(
    ("text", "folder", "parent"),
    [
        ("/", "/", None),
        ("/a/", "/a/", "/"),
        ("/a/+b/", "/a/+b/", "/a/"),
        ("/F.m", "/", "/"),
        ("/a/F.m", "/a/", "/a/"),
        ("/a/F.m.area", "/a/", "/a/F.m"),
        ("/lib.slx/Group/Gain", "/", "/lib.slx"),
        ("/+a/+b", "/+a/+b", None),
    ],
)
def test_the_folder_and_the_parent_of_a_reference(text, folder, parent):
    reference = ref(text)
    assert str(reference.folder) == folder
    assert (parent if reference.parent is None else str(reference.parent)) == parent


@pytest.mark.parametrize(
    ("reference", "stem", "extension"),
    [
        (ROOT.with_file("F.m"), "F", ".m"),
        (ROOT.with_file("Odd.m.m"), "Odd.m", ".m"),
        (ROOT.with_file("My App.mlapp"), "My App", ".mlapp"),
        (ROOT.with_file("Manual"), "Manual", None),
        (ROOT.with_file(".hidden"), "", ".hidden"),
        (ROOT.with_file("F.m").with_member("x.y", "."), "F", ".m"),
        (ROOT, None, None),
        (ROOT.with_folder("a.m"), None, None),
        (ref("/+a/+b"), None, None),
    ],
)
def test_the_stem_and_the_extension_of_a_file(reference, stem, extension):
    assert (reference.stem, reference.extension) == (stem, extension)


def test_the_with_methods_make_references_from_names():
    folder = ROOT.with_folder("a b").with_folder("+p")
    file = folder.with_file("F.m")
    member = file.with_member("Inner.prop", ".")
    assert [str(folder), str(file), str(member)] == [
        "/a b/+p/",
        "/a b/+p/F.m",
        "/a b/+p/F.m.Inner.prop",
    ]
    assert member == ref("/a b/+p/F.m.Inner.prop")
    assert ROOT.with_file("lib.slx").with_member("Group/Gain", "/") == ref(
        "/lib.slx/Group/Gain"
    )
    # A folder named like a file reads back as the folder.
    assert ROOT.with_folder("lib.slx").with_folder("x") == ref("/lib.slx/x/")


def test_the_with_methods_make_nfc():
    reference = ROOT.with_folder("cafe\u0301").with_file("e\u0301.m")
    member = reference.with_member("e\u0301", "\u0301")
    assert reference.folders == ("caf\u00e9",)
    assert reference.file == "\u00e9.m"
    assert (member.member, member.separator) == ("\u00e9", "\u0301")


FILE = ROOT.with_file("F.m")


# The table of `is_member_key` in the spec, and keys that NFC changes.
MEMBER_KEYS = [
    ("myMethod", True),
    ("Inner.prop", True),
    ("Group/Gain", True),
    ("a b", True),
    ("/x", True),
    ("\u00e9", True),
    ("e\u0301", True),
    ("\u212b", True),
    ("", False),
    (" x", False),
    ("x\t", False),
    ("x\n", False),
    ("a\nb", False),
    ("a\u2028b", False),
    ("x/", False),
    ("\u2000x", False),
    ("x\u2001", False),
    ("a\u2000b", True),
]


@pytest.mark.parametrize(("key", "expected"), MEMBER_KEYS)
def test_a_member_key_is_one_line_without_outer_space_or_final_slash(key, expected):
    assert is_member_key(key) is expected
    assert is_member_key(unicodedata.normalize("NFC", key)) is expected


@pytest.mark.parametrize(("key", "expected"), MEMBER_KEYS)
def test_with_member_takes_exactly_the_member_keys(key, expected):
    if expected:
        assert FILE.with_member(key, ".").member == unicodedata.normalize("NFC", key)
    else:
        with pytest.raises(ValueError, match="is not a member key"):
            FILE.with_member(key, ".")


@pytest.mark.parametrize(
    ("make", "message"),
    [
        (lambda: FILE.with_folder("x"), "with_folder: '/F.m' is not a folder"),
        (lambda: FILE.with_file("x.m"), "with_file: '/F.m' is not a folder"),
        (
            lambda: FILE.with_member("x", ".").with_file("y"),
            "with_file: '/F.m.x' is not a folder",
        ),
        (
            lambda: ref("/+a").with_folder("x"),
            "with_folder: '/+a' is not a folder",
        ),
        (lambda: ROOT.with_folder(""), "with_folder: '' is not a name"),
        (lambda: ROOT.with_folder("."), "with_folder: '.' is not a name"),
        (lambda: ROOT.with_folder(".."), "with_folder: '..' is not a name"),
        (lambda: ROOT.with_folder("a/b"), "with_folder: 'a/b' is not a name"),
        (lambda: ROOT.with_file(""), "with_file: '' is not a name"),
        (lambda: ROOT.with_file(".."), "with_file: '..' is not a name"),
        (lambda: ROOT.with_file("a/F.m"), "with_file: 'a/F.m' is not a name"),
        (lambda: ROOT.with_member("x", "."), "with_member: '/' is not a file"),
        (
            lambda: FILE.with_member("x", ".").with_member("y", "."),
            "with_member: '/F.m.x' is not a file",
        ),
        (lambda: FILE.with_member("x", ""), "with_member: the separator is empty"),
        (lambda: FILE.with_member("", "."), "with_member: '' is not a member key"),
        (lambda: FILE.with_member(" x", "."), "with_member: ' x' is not a member"),
        (lambda: FILE.with_member("x\t", "."), "with_member: 'x\\t' is not a member"),
        (lambda: FILE.with_member("a\nb", "."), "with_member: 'a\\nb' is not a"),
        (lambda: FILE.with_member("x/", "."), "with_member: 'x/' is not a member"),
        (
            lambda: ROOT.with_file("lib.slx").with_member("G/", "/"),
            "with_member: 'G/' is not a member key",
        ),
        (
            lambda: FILE.with_member("a\u2028b", "."),
            "with_member: 'a\\u2028b' is not a",
        ),
    ],
)
def test_the_with_methods_refuse_what_is_no_reference(make, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        make()


# Each row: the text, and the reference as (folders, file, member, separator)
# or "folder", "namespace" or None.
PARSE = [
    ("/target/+package/ClassBar.m", (("target", "+package"), "ClassBar.m", None, "")),
    (
        "/target/+package/ClassBar.m.myMethod",
        (("target", "+package"), "ClassBar.m", "myMethod", "."),
    ),
    ("/Cls.m.Inner.prop", ((), "Cls.m", "Inner.prop", ".")),
    ("/apps/My App.mlapp", (("apps",), "My App.mlapp", None, "")),
    ("/apps/My App.mlapp.run", (("apps",), "My App.mlapp", "run", ".")),
    ("/two  sp/ lead.m", (("two  sp",), " lead.m", None, "")),
    ("/a.m/b/F.m.x", (("a.m", "b"), "F.m", "x", ".")),
    ("/a.m.x/b/F.m", (("a.m.x", "b"), "F.m", None, "")),
    ("/a.m old/F.m", (("a.m old",), "F.m", None, "")),
    ("/a.m old/F.m.x", (("a.m old",), "F.m", "x", ".")),
    ("/v.m(2)/F.m", (("v.m(2)",), "F.m", None, "")),
    ("/F.m copy.m", ((), "F.m copy.m", None, "")),
    ("/f.m (old).m", ((), "f.m (old).m", None, "")),
    # The accepted costs: the shortest start wins.
    ("/Odd.m.m", ((), "Odd.m", "m", ".")),
    ("/App.mlapp.m", ((), "App.mlapp", "m", ".")),
    ("/Cls.m.md", ((), "Cls.m", "md", ".")),
    ("/F.m.x/y", None),
    # An ``@`` is a character of the key.
    ("/Sub.m.level@Base", ((), "Sub.m", "level@Base", ".")),
    ("/lib.slx/Group/Gain", ((), "lib.slx", "Group/Gain", "/")),
    ("/x/lib.slx/a.m", (("x",), "lib.slx", "a.m", "/")),
    ("/lib.slx", ((), "lib.slx", None, "")),
    ("/lib.slx.x", None),
    ("/lib.slx/a b", ((), "lib.slx", "a b", "/")),
    ("/x/Cls.m/", "folder"),
    ("/target/+package/", "folder"),
    ("/lib.slx/", "folder"),
    ("/lib.slx/x/", "folder"),
    ("/x/F.m.y/", "folder"),
    ("/v.m(2)/", "folder"),
    ("/my folder/", "folder"),
    ("/+a/+b", "namespace"),
    ("/+a", "namespace"),
    ("/target/x.mat", None),
    ("package.ClassBar", None),
    ("target/F.m", None),
    ("target/", None),
    ("+a", None),
    ("/target/+package", None),
    ("/Cls.m.", None),
    ("/.m", None),
    ("/a/.m", None),
    ("/F.M", None),
    ("/a//f.m", None),
    ("//f.m", None),
    ("./a/f.m", None),
    ("../f.m", None),
    ("/./f.m", None),
    ("/a/../f.m", None),
    ("/a//", None),
    ("//", None),
    ("./", None),
    ("../", None),
    ("", None),
    ("/+", None),
    ("/+a/+", None),
    ("/+a.b", None),
    ("/+a/b", None),
    ("/F.m. x", None),
    ("/F.m.x ", None),
    ("/F.m.x y", None),
    ("/F.m.x(y)", None),
    ("/F.m(y)", None),
    ("/F.m.a\nb", None),
    ("/lib.slx/a/b ", None),
]


@pytest.mark.parametrize(("text", "expected"), PARSE)
def test_a_text_is_parsed(text, expected):
    parsed = parse_reference(text, SYNTAX)
    if expected is None:
        assert parsed is None
    elif expected == "folder":
        assert parsed == PathReference(tuple(text.split("/")[1:-1]))
    elif expected == "namespace":
        assert parsed == PathReference(tuple(text.split("/")[1:]), namespace=True)
    else:
        assert parsed == PathReference(*expected)


@pytest.mark.parametrize(
    ("separators", "text", "file"),
    [
        pytest.param(
            ((".m", "x"), (".mx", ".")), "/F.mx.y", "F.m", id="first-in-order"
        ),
        pytest.param(
            ((".mx", "."), (".m", "x")), "/F.mx.y", "F.mx", id="order-swapped"
        ),
        pytest.param(((".m", "."),), "/a.m.b.m", "a.m", id="leftmost-place"),
        pytest.param((), "/F.m", None, id="no-extension-is-built-in"),
        pytest.param(((".xyz", "/"),), "/a/F.xyz/k", "F.xyz", id="made-up"),
        pytest.param(((".xyz", "/"),), "/a/F.m", None, id="m-unknown"),
    ],
)
def test_the_syntax_decides_where_the_file_ends(separators, text, file):
    parsed = parse_reference(text, ReferenceSyntax(separators))
    assert (None if parsed is None else parsed.file) == file


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("/tools/f.m", ("/tools/f.m", "")),
        ("/tools/f.m(x, y) -> z", ("/tools/f.m", "(x, y) -> z")),
        ("./f.m (x)", ("./f.m", " (x)")),
        ("../f.m -> y", ("../f.m", " -> y")),
        ("/Cls.m.area(x)", ("/Cls.m.area", "(x)")),
        ("/Cls.m.Inner.prop -> y", ("/Cls.m.Inner.prop", " -> y")),
        # White space and "(" in a name before the file's extension.
        ("/my folder/ f  g.m(x)", ("/my folder/ f  g.m", "(x)")),
        ("/old (copy)/f.m(x)", ("/old (copy)/f.m", "(x)")),
        ("/a.m old/f.m(x)", ("/a.m old/f.m", "(x)")),
        ("/a.m/f.m", ("/a.m/f.m", "")),
        ("/F.m.x/f.m", ("/F.m.x/f.m", "")),
        ("/f.m(x, 'g.m')", ("/f.m", "(x, 'g.m')")),
        # The accepted costs: the shortest start wins.
        ("/Odd.m.m(x)", ("/Odd.m.m", "(x)")),
        ("/v.m(2)/f.m", ("/v.m", "(2)/f.m")),
        # A member separator that starts with "/".
        ("/lib.slx/Group/Gain (x)", ("/lib.slx/Group/Gain", " (x)")),
        ("/lib.slx/Gain", ("/lib.slx/Gain", "")),
        # No file: a folder, a namespace, another extension.
        ("/tools/", None),
        ("/tools/(x)", None),
        ("/+a/+b", None),
        ("/tools/x.mat", None),
        ("/.m", None),
        ("/Cls.m.", None),
        ("/lib.slx/x/", None),
    ],
)
def test_a_signature_is_split_after_its_path(text, expected):
    assert split_path(text, SYNTAX) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        *(("/", True), ("/f.m", True), ("./f.m", True), ("../f.m", True)),
        *(("", False), (".", False), ("..", False), (".area", False)),
        *(("a/f.m", False), ("geom.Circle", False), ("+a/+b", False)),
    ],
)
def test_a_path_starts_with_one_of_three_texts(text, expected):
    assert is_path(text) is expected


def test_a_text_in_nfd_is_the_reference_in_nfc():
    nfd = parse_reference("/cafe\u0301/F.m.e\u0301", SYNTAX)
    assert nfd == ref("/caf\u00e9/F.m.\u00e9")
    assert str(nfd) == "/caf\u00e9/F.m.\u00e9"


@pytest.mark.parametrize("text", [text for text, expected in PARSE if expected])
def test_a_parsed_reference_reads_back_from_its_text(text):
    reference = ref(text)
    assert str(reference) == text
    assert parse_reference(str(reference), SYNTAX) == reference


def test_a_file_named_like_a_member_does_not_read_back():
    # CHF-19: the file Odd.m.m has the text of the member m of Odd.m.
    file = ROOT.with_file("Odd.m.m")
    assert str(file) == str(ref("/Odd.m.m"))
    assert parse_reference(str(file), SYNTAX) != file
    assert anchor(file) == anchor(ref("/Odd.m.m"))


@pytest.mark.parametrize(
    ("text", "current", "expected"),
    [
        ("/f.m", "/alpha/", "/f.m"),
        ("/", "/alpha/", "/"),
        ("./alpha/f.m", "/", "/alpha/f.m"),
        ("././f.m", "/alpha/", "/alpha/f.m"),
        ("../beta/f.m", "/alpha/", "/beta/f.m"),
        ("../../f.m", "/a/b/", "/f.m"),
        ("./../f.m", "/a/b/", "/a/f.m"),
        ("./", "/alpha/", "/alpha/"),
        ("../", "/alpha/", "/"),
        ("./+a/+b/", "/alpha/", "/alpha/+a/+b/"),
        ("./a/./f.m", "/", "/a/./f.m"),
        ("./.hidden/f.m", "/alpha/", "/alpha/.hidden/f.m"),
        # Above the project root.
        ("../beta/f.m", "/", None),
        ("../../f.m", "/alpha/", None),
        ("../", "/", None),
        # No path: a MATLAB name, or nothing.
        ("f.m", "/alpha/", None),
        ("alpha/f.m", "/", None),
        (".", "/alpha/", None),
        ("..", "/alpha/", None),
        ("", "/alpha/", None),
        ("+a/+b", "/alpha/", None),
    ],
)
def test_a_relative_text_is_resolved(text, current, expected):
    assert resolve_relative(text, ref(current)) == expected


@pytest.mark.parametrize(
    "current",
    [ROOT.with_file("F.m"), ROOT.with_file("F.m").with_member("x", "."), ref("/+a")],
    ids=str,
)
def test_only_a_folder_is_a_current_folder(current):
    message = f"resolve_relative: {str(current)!r} is not a folder"
    with pytest.raises(ValueError, match=re.escape(message)):
        resolve_relative("./f.m", current)


@pytest.mark.parametrize(
    "reference",
    [
        *(ref(text) for text, expected in PARSE if expected),
        ROOT.with_folder(".hidden").with_file("..x"),
    ],
    ids=str,
)
def test_a_reference_resolves_from_the_root_to_itself(reference):
    assert resolve_relative(str(reference), ROOT) == str(reference)


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("a.b", "/+a/+b"),
        ("shapes", "/+shapes"),
        ("a.for.b", "/+a/+for/+b"),
        ("my pkg", "/+my pkg"),
        ("", None),
        ("a.", None),
        (".a", None),
        ("a..b", None),
        ("a/b.c", None),
    ],
)
def test_a_namespace_reference_and_its_name(name, text):
    reference = namespace_reference(name)
    if text is None:
        assert reference is None
    else:
        assert reference is not None
        assert str(reference) == text
        assert reference == ref(text)
        assert namespace_name(reference) == name


def test_a_namespace_reference_is_nfc():
    reference = namespace_reference("cafe\u0301")
    assert reference == ref("/+caf\u00e9")


@pytest.mark.parametrize("text", ["/", "/+a/+b/", "/+a/F.m", "/+a/F.m.x"])
def test_another_reference_has_no_namespace_name(text):
    assert namespace_name(ref(text)) is None


def test_an_object_without_a_file_has_no_namespace_name():
    manual = name_reference("a.b")
    assert manual is not None
    assert namespace_name(manual) is None


@pytest.mark.parametrize(
    ("text", "name"),
    [
        *(("Manual", "Manual"), ("nmpkg.sub.written", "nmpkg.sub.written")),
        *(("cafe\u0301", "caf\u00e9"), ("my name", "my name")),
        *(("", None), ("/f.m", None), ("./x", None), (".x", None), (" x", None)),
        *(("x ", None), ("a\nb", None), ("tools/", None), ("tools/f", None)),
    ],
)
def test_the_reference_of_an_object_without_a_file(text, name):
    reference = name_reference(text)
    assert (None if reference is None else str(reference)) == name


# --- The folder layout ------------------------------------------------------


def test_the_placement_of_a_reference():
    where = placement(ref("/x/+a/@C/private/Private/sub/F.m.x"))
    assert where.folders == (
        PlacedFolder(FolderKind.PLAIN, "x"),
        PlacedFolder(FolderKind.NAMESPACE, "a"),
        PlacedFolder(FolderKind.CLASS, "C"),
        PlacedFolder(FolderKind.PRIVATE, "private"),
        PlacedFolder(FolderKind.PLAIN, "Private"),
        PlacedFolder(FolderKind.PLAIN, "sub"),
    )
    assert [folder.text for folder in where.folders] == [
        "x",
        "+a",
        "@C",
        "private",
        "Private",
        "sub",
    ]
    assert where.last == PlacedFolder(FolderKind.PLAIN, "sub")
    assert where.private


@pytest.mark.parametrize(
    ("text", "last", "private"),
    [
        ("/F.m", None, False),
        ("/", None, False),
        ("/a/Private/", PlacedFolder(FolderKind.PLAIN, "Private"), False),
        ("/private/", PlacedFolder(FolderKind.PRIVATE, "private"), True),
        ("/+a/+b", PlacedFolder(FolderKind.NAMESPACE, "b"), False),
        ("/private/+a/", PlacedFolder(FolderKind.NAMESPACE, "a"), True),
        ("/x/private/+a/@C/", PlacedFolder(FolderKind.CLASS, "C"), True),
        ("/private/x/", PlacedFolder(FolderKind.PLAIN, "x"), True),
        ("/private/x/+a/", PlacedFolder(FolderKind.NAMESPACE, "a"), True),
    ],
)
def test_the_last_folder_and_the_private_folders(text, last, private):
    where = placement(ref(text))
    assert (where.last, where.private) == (last, private)


@pytest.mark.parametrize(
    ("text", "version", "expected"),
    [
        ("/x/+a/+b/", R2026A, "a.b"),
        ("/+pkg/", R2026A, "pkg"),
        ("/+pkg/+for/", R2026A, "pkg.for"),
        ("/+a/x/+b/", R2026A, "b"),
        ("/+pkg/@C/", R2026A, None),
        ("/src/", R2026A, None),
        ("/", R2026A, None),
        ("/private/", R2026A, None),
        ("/private/+a/", R2026A, None),
        ("/private/x/+a/", R2026A, "a"),
        ("/+for/", R2026A, None),
        ("/+for/+a/", R2026A, None),
        ("/+1bad/", R2026A, None),
        ("/@Cls/+pkg/", R2026A, None),
        # CHF-72: a plain folder ends the row, at every release.
        ("/@Cls/sub/+pkg/", R2024A, "pkg"),
        ("/@Cls/sub/+pkg/", R2026A, "pkg"),
        ("/@Cls/sub/@D/+pkg/", R2024A, None),
        ("/+" + "a" * 64 + "/", R2024B, None),
        ("/+" + "a" * 64 + "/", R2025A, "a" * 64),
    ],
)
def test_the_namespace_of_a_folder(text, version, expected):
    assert folder_namespace(placement(ref(text)), version) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("/a/private/", "/a/"),
        ("/a/+p/+q/", "/a/"),
        ("/a/+p/@C/", "/a/"),
        ("/a/@C/sub/", "/a/@C/sub/"),
        ("/a/@C/private/", "/a/"),
        ("/a/+p/private/", "/a/"),
        ("/private/mcode/", "/private/mcode/"),
        ("/private/", "/"),
        ("/+p/", "/"),
        ("/", "/"),
        ("/a/b/", "/a/b/"),
        ("/a/+p/F.m", "/a/"),
        ("/a/+p/F.m.x", "/a/"),
        ("/+a/+b", "/"),
    ],
)
def test_the_folder_that_brings_a_folder(text, expected):
    assert str(bringing_folder(ref(text))) == expected


# --- Names ------------------------------------------------------------------

KEYWORDS = [
    *("break", "case", "catch", "classdef", "continue", "else", "elseif", "end"),
    *("for", "function", "global", "if", "otherwise", "parfor", "persistent"),
    *("return", "spmd", "switch", "try", "while"),
]


@pytest.mark.parametrize(
    ("name", "identifier"),
    [
        ("a", True),
        ("A1_b", True),
        ("x_", True),
        ("for", True),
        ("lambda", True),
        ("_x", False),
        ("1a", False),
        ("a-b", False),
        ("a b", False),
        ("a.b", False),
        ("", False),
        ("caf\u00e9", False),
        ("\uff41", False),
        ("a\u0661", False),
        ("a\n", False),
    ],
)
def test_an_identifier_is_ascii(name, identifier):
    assert all(is_identifier(name, version) is identifier for version in VERSIONS)


@pytest.mark.parametrize(
    ("length", "first_version"),
    [(1, R2024A), (63, R2024A), (64, R2025A), (2048, R2025A), (2049, None)],
)
def test_an_identifier_is_one_at_every_later_version(length, first_version):
    name = "a" * length
    assert [is_identifier(name, version) for version in VERSIONS] == [
        first_version is not None and version >= first_version for version in VERSIONS
    ]


@pytest.mark.parametrize("version", VERSIONS, ids=str)
def test_the_keywords_are_the_same_at_every_version(version):
    assert all(is_keyword(name, version) for name in KEYWORDS)
    assert all(is_identifier(name, version) for name in KEYWORDS)
    assert not any(
        is_keyword(name, version)
        for name in ["End", "FOR", "lambda", "import", "methods", "properties", ""]
    )


# Each row: the file's path, what it defines, and its MATLAB name at R2026a.
NAMES = [
    # The examples of the spec.
    ("+pkg/+sub/demo.m", FUNCTION, "pkg.sub.demo"),
    ("+pkg/@Class/Class.m", CLASS, "pkg.Class"),
    ("+pkg/@Class/helper.m", FUNCTION, "pkg.Class.helper"),
    ("@Class/end.m", FUNCTION, "Class.end"),
    ("+pkg/+for/demo.m", FUNCTION, "pkg.for.demo"),
    ("+pkg/private/pf.m", FUNCTION, "pf"),
    ("@C/private/cp.m", FUNCTION, "cp"),
    ("private/mcode/tut.m", FUNCTION, "tut"),
    ("+for/f.m", FUNCTION, None),
    ("+1bad/f.m", FUNCTION, None),
    ("@Bad/Other.m", CLASS, None),
    ("@Outer/@Inner/Inner.m", CLASS, None),
    ("@C/+p/f.m", FUNCTION, None),
    ("@C/sub/f.m", FUNCTION, None),
    ("private/PrivCls.m", CLASS, None),
    ("private/private/z.m", FUNCTION, None),
    ("end.m", FUNCTION, None),
    ("bad-name.m", FUNCTION, None),
    # The rows of the folder table.
    ("+a/x/f.m", FUNCTION, "f"),
    ("my folder/demo.m", FUNCTION, "demo"),
    ("my folder/+pkg/demo.m", FUNCTION, "pkg.demo"),
    ("+for/x/f.m", FUNCTION, "f"),
    ("+for/x/bad-name.m", FUNCTION, None),
    ("x/+for/f.m", FUNCTION, None),
    ("class/C.m", CLASS, "C"),
    ("+pkg/C.m", CLASS, "pkg.C"),
    ("@C/C.m", FUNCTION, "C"),
    ("+p/@C/C.m", FUNCTION, "p.C.C"),
    ("@C/bad-name.m", FUNCTION, None),
    ("@for/for.m", CLASS, None),
    ("@1bad/m.m", FUNCTION, None),
    ("+for/@C/C.m", CLASS, None),
    ("+1bad/@C/m.m", FUNCTION, None),
    ("+my pkg/demo.m", FUNCTION, None),
    ("@My Class/My Class.m", CLASS, None),
    ("+pkg/_x.m", FUNCTION, None),
    ("+pkg/private/PC.m", CLASS, None),
    ("+1bad/private/x.m", FUNCTION, None),
    ("@C/sub/private/y.m", FUNCTION, None),
    ("@C/private/sub/f.m", FUNCTION, None),
    ("@C/private/private/f.m", FUNCTION, None),
    # A + or @ folder in a private folder, also in another such folder there;
    # an ordinary folder in between starts afresh
    # (tests/matlab_runs/matlab-checks-19.md, sections 3 and 3b).
    ("private/@X/X.m", CLASS, None),
    ("private/@X/X.m", FUNCTION, None),
    ("private/@X/run.m", FUNCTION, None),
    ("private/+q/f.m", FUNCTION, None),
    ("private/+q/for.m", SCRIPT, None),
    ("private/+q/+r/f.m", FUNCTION, None),
    ("private/+q/@X/X.m", CLASS, None),
    ("private/+q/private/f.m", FUNCTION, None),
    ("+n/@C/private/+q/f.m", FUNCTION, None),
    ("private/x/+q/f.m", FUNCTION, "q.f"),
    ("private/x/@X/X.m", CLASS, "X"),
    ("private/+q/x/f.m", FUNCTION, "f"),
    # Keywords as names: tests/matlab_runs/matlab-checks-19.md, sections 1 to 3,
    # and matlab-checks-3.md.
    ("+pkg/for.m", SCRIPT, "pkg.for"),
    ("+pkg/+sub/end.m", SCRIPT, "pkg.sub.end"),
    ("+pkg/end.m", FUNCTION, "pkg.end"),
    ("+pkg/for.m", FUNCTION, "pkg.for"),
    ("+pkg/end.m", CLASS, None),
    ("+pkg/end.m", None, None),
    ("+pkg/x/for.m", SCRIPT, None),
    ("+pkg/private/for.m", FUNCTION, None),
    ("+for/for.m", FUNCTION, None),
    ("+pkg/@Class/end.m", FUNCTION, "pkg.Class.end"),
    ("+pkg/@Class/if.m", FUNCTION, "pkg.Class.if"),
    ("@C/for.m", FUNCTION, "C.for"),
    ("@C/end.m", SCRIPT, "C.end"),
    ("@C/for.m", CLASS, None),
    ("@C/x/for.m", FUNCTION, None),
    ("@C/private/for.m", FUNCTION, None),
    ("@C/end.m", None, None),
    ("for.m", SCRIPT, None),
    ("for.m", CLASS, None),
    ("private/for.m", SCRIPT, None),
    ("private/end.m", FUNCTION, None),
    # Python's keywords are ordinary MATLAB identifiers.
    ("+lambda/+import/def.m", FUNCTION, "lambda.import.def"),
    ("+None/@pass/pass.m", CLASS, "None.pass"),
    ("import/from/yield.m", FUNCTION, "yield"),
    # Checked in MATLAB R2026b Update 3; the same at R2026a.
    ("+nm1/+for/scooby.m", FUNCTION, "nm1.for.scooby"),
    ("+for/scooby.m", FUNCTION, None),
    ("+nm1/+end/@obj/obj.m", CLASS, "nm1.end.obj"),
    ("@while/while.m", CLASS, None),
    ("+for/x/fx.m", FUNCTION, "fx"),
]


@pytest.mark.parametrize(("path", "defines", "expected"), NAMES)
def test_the_matlab_name_of_a_file(path, defines, expected):
    name, reason = name_of(path, defines=defines)
    assert name == expected
    assert (reason is None) is (expected is not None)


# The layouts checked against MATLAB R2026a (tests/naming_oracle_edge_cases.json
# on big-update), with the name MATLAB gives each file. MATLAB names a method
# file of a class folder by its stem; the documented name puts the class's
# name in front.
ORACLE = [
    ("demo.m", FUNCTION, "demo"),
    ("scriptFile.m", FUNCTION, "scriptFile"),
    ("PathCls.m", CLASS, "PathCls"),
    ("bad-name.m", FUNCTION, None),
    ("1bad.m", FUNCTION, None),
    ("end.m", FUNCTION, None),
    ("+pkg/demo.m", FUNCTION, "pkg.demo"),
    ("+pkg/pkgScript.m", FUNCTION, "pkg.pkgScript"),
    ("+pkg/+sub/demo.m", FUNCTION, "pkg.sub.demo"),
    ("+pkg/PCls.m", CLASS, "pkg.PCls"),
    ("+pkg/+for/demo.m", FUNCTION, "pkg.for.demo"),
    ("+for/demo.m", FUNCTION, None),
    ("+1bad/demo.m", FUNCTION, None),
    ("+pkg/+1bad/demo.m", FUNCTION, None),
    ("+a/x/+b/f.m", FUNCTION, "b.f"),
    ("+pkg/en/Bg.m", CLASS, "Bg"),
    ("+pkg/en/+inner/g.m", FUNCTION, "inner.g"),
    ("@Class/Class.m", CLASS, "Class"),
    ("@Class/helper.m", FUNCTION, "Class.helper"),
    ("@Class/end.m", FUNCTION, "Class.end"),
    ("@Class/sub/helper2.m", FUNCTION, None),
    ("@Class/sub/subScript.m", FUNCTION, None),
    ("@Class/sub/K.m", CLASS, None),
    ("@Class/+pkg2/demo.m", FUNCTION, None),
    ("+pkg/@Class/Class.m", CLASS, "pkg.Class"),
    ("+pkg/@Class/helper.m", FUNCTION, "pkg.Class.helper"),
    ("+pkg/@Class/sub/h3.m", FUNCTION, None),
    ("@Old/Old.m", FUNCTION, "Old"),
    ("@Old/m1.m", FUNCTION, "Old.m1"),
    # The one row that differs: MATLAB does not call this function.
    pytest.param("+pkg/@Old2/Old2.m", FUNCTION, "pkg.Old2.Old2", id="differs-Old2"),
    ("@Bad/Other.m", CLASS, None),
    ("@1bad/m.m", FUNCTION, None),
    ("private/pp.m", FUNCTION, "pp"),
    ("private/privScript.m", FUNCTION, "privScript"),
    ("private/PrivCls.m", CLASS, None),
    ("private/bad-name.m", FUNCTION, None),
    ("private/mcode/tut.m", FUNCTION, "tut"),
    ("private/private/z.m", FUNCTION, None),
    ("+pkg/private/pf.m", FUNCTION, "pf"),
    ("+1bad/private/x.m", FUNCTION, None),
    ("@Class/private/cp.m", FUNCTION, "cp"),
    ("+pkg/@Class/private/cp2.m", FUNCTION, "cp2"),
    ("@Class/sub/private/y.m", FUNCTION, None),
    # The two rows set aside on big-update.
    ("@Outer/@Inner/Inner.m", CLASS, None),
    ("@Outer/@Inner/im.m", FUNCTION, None),
]


@pytest.mark.parametrize(("path", "defines", "expected"), ORACLE)
def test_the_name_agrees_with_matlab_r2026a(path, defines, expected):
    assert name_of(path, R2026A, defines=defines)[0] == expected


@pytest.mark.parametrize(
    ("path", "defines", "before", "from_r2026a"),
    [
        ("@C/sub/x.m", FUNCTION, "x", None),
        ("@C/sub/deeper/x.m", FUNCTION, "x", None),
        ("+pkg/@C/sub/x.m", FUNCTION, "x", None),
        ("@C/+p/x/f.m", FUNCTION, "f", None),
        ("@C/private/sub/f.m", FUNCTION, "f", None),
        ("@C/sub/K.m", CLASS, None, None),
        # tests/matlab_runs/matlab-checks-18.md, section 1.
        ("@C/sub/private/y.m", FUNCTION, "y", None),
        ("@C/sub/private/y.m", SCRIPT, "y", None),
        ("@C/sub/private/Y.m", CLASS, None, None),
        ("@C/sub/deeper/private/y.m", FUNCTION, "y", None),
        ("@C/private/sub/private/y.m", FUNCTION, "y", None),
        ("+n/@D/sub/private/y.m", FUNCTION, "y", None),
        ("@C/private/private/y.m", FUNCTION, None, None),
        # tests/matlab_runs/matlab-checks-19.md, section 3b.
        ("private/@C/sub/f.m", FUNCTION, "f", None),
        # CHF-72: tests/matlab_runs/matlab-checks-30.md. The code of a
        # namespace or class folder below the subfolder has its name at every
        # release; the files directly in it follow the release.
        ("tools/@Shape/helpers/+ns/x10.m", FUNCTION, "ns.x10", "ns.x10"),
        ("tools/@Shape/helpers/@K2/K2.m", CLASS, "K2", "K2"),
        ("tools/@Shape/helpers/h.m", FUNCTION, "h", None),
        ("@C/sub/+p/s.m", SCRIPT, "p.s", "p.s"),
        ("@C/sub/+p/+q/g.m", FUNCTION, "p.q.g", "p.q.g"),
        ("@C/sub/+p/@L/L.m", CLASS, "p.L", "p.L"),
        ("@C/sub/+p/private/y.m", FUNCTION, "y", "y"),
        ("@C/sub/@D/m.m", FUNCTION, "D.m", "D.m"),
        ("@C/sub/deeper/+p/f.m", FUNCTION, "p.f", "p.f"),
        ("@C/@I/x/h.m", FUNCTION, "h", None),
        ("@C/private/sub/+p/f.m", FUNCTION, "p.f", "p.f"),
        ("@C/@I/x/+p/f.m", FUNCTION, "p.f", "p.f"),
        ("+n/@D/sub/@K/K.m", CLASS, "K", "K"),
        ("@C/+q/x/+p/f.m", FUNCTION, "p.f", "p.f"),
        # A class file that is in no class folder of its own never is.
        ("@C/sub/+p/F.m", CLASS, None, None),
        ("@C/+q/x/+p/F.m", CLASS, None, None),
        # A + or @ folder directly in a class folder still gives no name.
        ("@C/sub/@D/+p/f.m", FUNCTION, None, None),
        ("@C/sub/@D/@E/E.m", CLASS, None, None),
        ("@C/helper.m", FUNCTION, "C.helper", "C.helper"),
    ],
)
def test_files_in_subfolders_of_a_class_folder(path, defines, before, from_r2026a):
    names = [name_of(path, version, defines=defines)[0] for version in VERSIONS]
    assert names == [before] * 4 + [from_r2026a] * 2


@pytest.mark.parametrize("length", [63, 64, 2048, 2049])
@pytest.mark.parametrize(
    ("path", "defines", "expected"),
    [
        ("+{a}/f.m", FUNCTION, "{a}.f"),
        ("+pkg/{a}.m", FUNCTION, "pkg.{a}"),
        ("@{a}/{a}.m", CLASS, "{a}"),
        ("@C/{a}.m", FUNCTION, "C.{a}"),
        ("private/{a}.m", FUNCTION, "{a}"),
        ("+{a}/private/f.m", FUNCTION, "f"),
    ],
)
def test_a_name_is_as_long_as_the_version_allows(length, path, defines, expected):
    a = "a" * length
    for version, limit in [(R2024B, 63), (R2025A, 2048)]:
        want = expected.format(a=a) if length <= limit else None
        assert name_of(path.format(a=a), version, defines=defines)[0] == want


# Each row: the rule of the reasons table in the id, the file's path, what it
# defines, the version, and the reason.
NO_PRIVATE_CLASS = "MATLAB allows no class in a private folder"
PRIVATE_IN_PRIVATE = "MATLAB finds no private folder in a private folder"
KEYWORD_FOR = "folder name 'for' is a MATLAB keyword"


def in_private(folder: str) -> str:
    """Return the reason of a file in a ``+`` or ``@`` folder in a private folder."""
    return f"{folder} is in a private folder, where MATLAB finds none"


REASONS = [
    (
        "1-ns",
        "@C/+p/f.m",
        FUNCTION,
        R2026A,
        "namespace folder +p is inside a class folder",
    ),
    ("1-class", "@O/@I/I.m", CLASS, R2026A, "class folder @I is inside a class folder"),
    (
        "1-deep",
        "+p/@C/+q/@D/D.m",
        CLASS,
        R2026A,
        "namespace folder +q is inside a class folder",
    ),
    # A plain folder ends the row; a class folder starts a new one.
    (
        "1-sub",
        "@C/sub/@D/+p/f.m",
        FUNCTION,
        R2024A,
        "namespace folder +p is inside a class folder",
    ),
    (
        "2-keyword",
        "+for/f.m",
        FUNCTION,
        R2026A,
        "folder name 'for' is a MATLAB keyword",
    ),
    (
        "2-below-plain",
        "x/+for/f.m",
        FUNCTION,
        R2026A,
        "folder name 'for' is a MATLAB keyword",
    ),
    (
        "2-chars",
        "+1bad/f.m",
        FUNCTION,
        R2026A,
        "folder name '1bad' is not a valid MATLAB identifier",
    ),
    (
        "2-in-run",
        "+pkg/+1bad/f.m",
        FUNCTION,
        R2026A,
        "folder name '1bad' is not a valid MATLAB identifier",
    ),
    (
        "2-run-of-class",
        "+for/@C/C.m",
        CLASS,
        R2026A,
        "folder name 'for' is a MATLAB keyword",
    ),
    (
        "2-class-keyword",
        "@end/end.m",
        CLASS,
        R2026A,
        "folder name 'end' is a MATLAB keyword",
    ),
    (
        "2-class-in-run",
        "+pkg/@for/for.m",
        CLASS,
        R2026A,
        "folder name 'for' is a MATLAB keyword",
    ),
    (
        "2-length",
        "+x/+" + "b" * 64 + "/f.m",
        FUNCTION,
        R2024A,
        f"folder name {'b' * 64!r} is longer than 63 characters",
    ),
    # Below a subfolder of a class folder a new row starts: its folders are
    # checked as at the root, and the subfolder's own rule is not theirs.
    (
        "2-below-sub",
        "@C/sub/+for/f.m",
        FUNCTION,
        R2026A,
        "folder name 'for' is a MATLAB keyword",
    ),
    # Rules 1 and 2 look at the file's row alone: the class folders above it
    # are rule 3's, and another name of theirs would change nothing.
    (
        "2-row",
        "@C/@I/sub/+for/f.m",
        FUNCTION,
        R2025B,
        "folder name 'for' is a MATLAB keyword",
    ),
    (
        "3-above-keyword",
        "+for/@C/sub/+p/C.m",
        CLASS,
        R2024A,
        "below a subfolder of a class folder, a class needs a class folder of its own",
    ),
    (
        "3-above-class-name",
        "@for/sub/f.m",
        FUNCTION,
        R2026A,
        "files in subfolders of a class folder are not callable since R2026a",
    ),
    (
        "5-below-nested",
        "@C/+p/sub/end.m",
        FUNCTION,
        R2025B,
        "its name 'end' is a MATLAB keyword",
    ),
    (
        "2-class-length",
        "@" + "B" * 64 + "/f.m",
        FUNCTION,
        R2024B,
        f"folder name {'B' * 64!r} is longer than 63 characters",
    ),
    (
        "3-class",
        "@C/sub/D.m",
        CLASS,
        R2025B,
        "below a subfolder of a class folder, a class needs a class folder of its own",
    ),
    (
        "3-file",
        "@C/sub/f.m",
        FUNCTION,
        R2026A,
        "files in subfolders of a class folder are not callable since R2026a",
    ),
    (
        "3-private-below",
        "@C/sub/private/y.m",
        FUNCTION,
        R2026B,
        "files in subfolders of a class folder are not callable since R2026a",
    ),
    ("4", "@C/D.m", CLASS, R2026A, "a class in @C must be named C"),
    ("4-run", "+p/@C/c.m", CLASS, R2026A, "a class in @C must be named C"),
    ("4-below-sub", "@C/sub/@D/c.m", CLASS, R2024A, "a class in @D must be named D"),
    (
        "3-class-in-namespace",
        "@C/sub/+p/F.m",
        CLASS,
        R2024A,
        "below a subfolder of a class folder, a class needs a class folder of its own",
    ),
    # Rule 4 before rule 5, below a private folder too.
    ("4-name", "private/x/@C/a-b.m", CLASS, R2026A, "a class in @C must be named C"),
    (
        "5-chars",
        "bad-name.m",
        FUNCTION,
        R2026A,
        "its name 'bad-name' is not a valid MATLAB identifier",
    ),
    ("5-keyword", "end.m", FUNCTION, R2026A, "its name 'end' is a MATLAB keyword"),
    # The folders above the last plain folder with no class folder above it
    # play no part: +for/x/f.m is f.
    (
        "5-below-plain",
        "+for/x/bad-name.m",
        FUNCTION,
        R2026A,
        "its name 'bad-name' is not a valid MATLAB identifier",
    ),
    ("5-keyword-ns", "+pkg/for.m", CLASS, R2026A, "its name 'for' is a MATLAB keyword"),
    # A keyword after the first name of a run is no reason.
    (
        "5-keyword-run",
        "+pkg/+for/end.m",
        CLASS,
        R2026A,
        "its name 'end' is a MATLAB keyword",
    ),
    (
        "5-class-folder",
        "@C/a-b.m",
        FUNCTION,
        R2026A,
        "its name 'a-b' is not a valid MATLAB identifier",
    ),
    (
        "5-sub",
        "@C/sub/a-b.m",
        FUNCTION,
        R2025B,
        "its name 'a-b' is not a valid MATLAB identifier",
    ),
    (
        "5-private-below-sub",
        "@C/sub/+p/private/end.m",
        FUNCTION,
        R2026A,
        "its name 'end' is a MATLAB keyword",
    ),
    (
        "5-private",
        "private/end.m",
        FUNCTION,
        R2026A,
        "its name 'end' is a MATLAB keyword",
    ),
    ("5-nothing", "@C/end.m", None, R2026A, "its name 'end' is a MATLAB keyword"),
    ("5-plain", "+pkg/x/for.m", SCRIPT, R2026A, "its name 'for' is a MATLAB keyword"),
    (
        "5-length",
        "c" * 64 + ".m",
        FUNCTION,
        R2024A,
        f"its name {'c' * 64!r} is longer than 63 characters",
    ),
    (
        "5-chars-first",
        "a-" + "c" * 64 + ".m",
        FUNCTION,
        R2024A,
        f"its name {'a-' + 'c' * 64!r} is not a valid MATLAB identifier",
    ),
    # A class directly in a private folder, before every rule on folders and
    # names (tests/matlab_runs/matlab-checks-9.md, section 3).
    ("class", "private/PrivCls.m", CLASS, R2026A, NO_PRIVATE_CLASS),
    ("class-name", "private/a-b.m", CLASS, R2026A, NO_PRIVATE_CLASS),
    ("class-folder", "+for/private/PC.m", CLASS, R2026A, NO_PRIVATE_CLASS),
    ("class-in-class-folder", "@C/private/PC.m", CLASS, R2026A, NO_PRIVATE_CLASS),
    ("class-below-sub", "@C/sub/private/PC.m", CLASS, R2025B, NO_PRIVATE_CLASS),
    # A + or @ folder in a private folder, before every other rule: a right
    # name would not make the file callable.
    ("folder-class", "private/@Y/Y.m", CLASS, R2026A, in_private("class folder @Y")),
    (
        "folder-method",
        "private/@Y/m.m",
        FUNCTION,
        R2026A,
        in_private("class folder @Y"),
    ),
    (
        "folder-ns",
        "private/+q/f.m",
        FUNCTION,
        R2024A,
        in_private("namespace folder +q"),
    ),
    (
        "folder-name",
        "private/+q/a-b.m",
        SCRIPT,
        R2026A,
        in_private("namespace folder +q"),
    ),
    (
        "folder-bad",
        "private/+for/f.m",
        SCRIPT,
        R2026A,
        in_private("namespace folder +for"),
    ),
    (
        "folder-class-name",
        "private/@Y/Z.m",
        CLASS,
        R2026A,
        in_private("class folder @Y"),
    ),
    ("folder-run", "private/+q/@Y/Y.m", CLASS, R2026A, in_private("class folder @Y")),
    (
        "folder-deep",
        "@C/private/+q/f.m",
        FUNCTION,
        R2026A,
        in_private("namespace folder +q"),
    ),
    (
        "folder-not-sub",
        "private/@Y/sub/f.m",
        FUNCTION,
        R2026A,
        "files in subfolders of a class folder are not callable since R2026a",
    ),
    (
        "folder-private",
        "private/+q/private/f.m",
        FUNCTION,
        R2026A,
        in_private("namespace folder +q"),
    ),
    ("private", "private/private/z.m", FUNCTION, R2026A, PRIVATE_IN_PRIVATE),
    ("private-name", "+q/private/private/a-b.m", SCRIPT, R2026A, PRIVATE_IN_PRIVATE),
    (
        "private-deep",
        "private/@Y/private/private/f.m",
        None,
        R2026A,
        PRIVATE_IN_PRIVATE,
    ),
    # A wrong folder is the reason before a wrong name of the file's own, below
    # a private folder as elsewhere.
    ("2-private", "+for/private/y.m", FUNCTION, R2026A, KEYWORD_FOR),
    ("2-private-name", "+for/private/a-b.m", FUNCTION, R2026A, KEYWORD_FOR),
    ("2-below-private", "private/x/+for/f.m", SCRIPT, R2026A, KEYWORD_FOR),
    (
        "3-private-name",
        "@C/sub/private/a-b.m",
        FUNCTION,
        R2026A,
        "files in subfolders of a class folder are not callable since R2026a",
    ),
    (
        "5-private-below-sub",
        "@C/sub/private/a-b.m",
        FUNCTION,
        R2025B,
        "its name 'a-b' is not a valid MATLAB identifier",
    ),
    # Rule 3 skips the private folder of a class folder: @C/private/cp.m is
    # callable at R2026a.
    (
        "3-not-class-private-5",
        "@C/private/end.m",
        FUNCTION,
        R2026A,
        "its name 'end' is a MATLAB keyword",
    ),
    (
        "3-not-class-private-5-run",
        "+p/@C/private/a-b.m",
        FUNCTION,
        R2026A,
        "its name 'a-b' is not a valid MATLAB identifier",
    ),
]


@pytest.mark.parametrize(
    ("path", "defines", "version", "reason"),
    [pytest.param(*row[1:], id=row[0]) for row in REASONS],
)
def test_why_a_file_is_not_callable(path, defines, version, reason):
    assert name_of(path, version, defines=defines) == (None, reason)


# Folders of every kind, valid and not, to combine into layouts.
FOLDERS = ["+a", "+for", "+1b", "@C", "@for", "x", "private"]
STEMS = ["C", "f", "for", "end", "bad-x"]


@pytest.mark.parametrize("depth", [0, 1, 2, 3])
def test_a_file_has_a_name_or_a_reason_and_never_both(depth):
    for names in itertools.product(FOLDERS, repeat=depth):
        for stem, version, defines in itertools.product(
            STEMS, [R2025B, R2026A], [None, *Definition]
        ):
            path = "/".join((*names, f"{stem}.m"))
            name, reason = name_of(path, version, defines=defines)
            assert (name is None) is (reason is not None), path
            if reason is not None and reason.startswith("its name "):
                where = placement(ref(f"/{path}"))
                assert not valid_stem(where, stem, version, defines=defines), path


@pytest.mark.parametrize(
    ("path", "defines", "expected"),
    [
        ("+for/f.m", FUNCTION, True),
        ("private/f.m", CLASS, True),
        ("@Bad/Other.m", CLASS, True),
        ("a-b.m", FUNCTION, False),
        ("private/a-b.m", SCRIPT, False),
        ("+for/for.m", SCRIPT, True),
        ("+for/end.m", FUNCTION, True),
        ("+pkg/if.m", FUNCTION, True),
        ("@C/while.m", SCRIPT, True),
        ("private/@C/for.m", FUNCTION, True),
        ("+pkg/end.m", CLASS, False),
        ("+pkg/if.m", None, False),
        ("private/end.m", FUNCTION, False),
        ("end.m", SCRIPT, False),
    ],
)
def test_the_name_of_a_file_is_valid_whatever_the_folders_above(
    path, defines, expected
):
    folder, _, name = path.rpartition("/")
    where = placement(file_in(folder, name))
    stem = name.removesuffix(".m")
    assert valid_stem(where, stem, R2026A, defines=defines) is expected


@pytest.mark.parametrize(
    ("owner", "key", "separator", "expected"),
    [
        ("pkg.Cls", "area", ".", "pkg.Cls.area"),
        ("Cls", "Inner.prop", ".", "Cls.Inner.prop"),
        ("lib", "Group/Gain", "/", "lib/Group/Gain"),
    ],
)
def test_the_matlab_name_of_a_member(owner, key, separator, expected):
    assert member_name(owner, key, separator) == expected


# --- Anchors ----------------------------------------------------------------


def read_anchor(text: str) -> str:
    """Return the reference text that an anchor was made from."""
    assert text.startswith(ANCHOR_PREFIX)
    return re.sub(
        "~([0-9A-F]{2})",
        lambda match: chr(int(match[1], 16)),
        text.removeprefix(ANCHOR_PREFIX),
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("/target/+package/ClassBar.m", "mat-/target/+package/ClassBar.m"),
        ("/target/+package/", "mat-/target/+package/"),
        ("/src/@Cls/Cls.m.myMethod", "mat-/src/@Cls/Cls.m.myMethod"),
        ("/+package/+subpkg", "mat-/+package/+subpkg"),
        ("/", "mat-/"),
        ("/my folder/f.m", "mat-/my~20folder/f.m"),
        ("/caf\u00e9/f.m", "mat-/caf\u00e9/f.m"),
        ("/a#b%c~d/f.m", "mat-/a~23b~25c~7Ed/f.m"),
        ('/q"<>\\^`{|}/f.m', "mat-/q~22~3C~3E~5C~5E~60~7B~7C~7D/f.m"),
        ("/tab\there\x7f\x00/f.m", "mat-/tab~09here~7F~00/f.m"),
        ("/\u00a0\u6f22\U0001f600/f.m", "mat-/\u00a0\u6f22\U0001f600/f.m"),
        ("/ok-._!$&'()*+,;=:@/f.m", "mat-/ok-._!$&'()*+,;=:@/f.m"),
        ("/lib.slx/Group/Gain", "mat-/lib.slx/Group/Gain"),
    ],
)
def test_the_anchor_of_a_reference(text, expected):
    reference = ref(text)
    assert anchor(reference) == expected
    assert read_anchor(expected) == text


@pytest.mark.parametrize("code", range(128))
def test_every_ascii_character_is_kept_or_escaped(code):
    char = chr(code)
    kept = char.isalnum() or char in "-._!$&'()*+,;=:@/"
    reference = ROOT.with_folder("x").with_file(f"{char}y" if char != "/" else "y")
    text = anchor(reference)
    if char == "/":
        assert text == "mat-/x/y"
    else:
        assert text == ("mat-/x/" + (char if kept else f"~{code:02X}") + "y")
    assert read_anchor(text) == str(reference)
    assert not any(c.isascii() and c.isspace() for c in text)


def test_the_anchor_of_an_object_without_a_file_is_its_name():
    manual = name_reference("nmpkg.Manual")
    assert manual is not None
    assert anchor(manual) == "mat-nmpkg.Manual"


def test_a_sidecar_doc_has_an_anchor_of_its_own():
    sidecar = ROOT.with_file("Cls.m.md")
    assert sidecar_anchor(sidecar) == "mat-sidecar-/Cls.m.md"
    assert str(sidecar) == str(ref("/Cls.m.md"))
    assert anchor(ref("/Cls.m.md")) == "mat-/Cls.m.md"
    assert sidecar_anchor(ROOT.with_folder("a b").with_file("n.md")) == (
        "mat-sidecar-/a~20b/n.md"
    )


def test_two_references_share_an_anchor_only_with_their_text():
    references = [
        ROOT.with_folder("x").with_file("Cls.m"),
        ROOT.with_folder("x").with_folder("Cls.m"),
        ROOT.with_folder("x").with_file("Cls.m").with_member("meth", "."),
        ROOT.with_folder("x").with_file("Cls.m.meth"),
        ROOT.with_folder("my folder").with_file("f.m"),
        ROOT.with_folder("my~20folder").with_file("f.m"),
        ROOT.with_folder("my-folder").with_file("f.m"),
        ROOT.with_folder("a~7E").with_file("f.m"),
        ROOT.with_folder("a~").with_file("f.m"),
        ROOT,
        ROOT.with_file("f.m"),
        ref("/+a/+b"),
        ref("/+a/+b/"),
    ]
    by_text = {str(reference): anchor(reference) for reference in references}
    assert len(set(by_text.values())) == len(by_text) == len(references) - 1


# --- The dataclasses --------------------------------------------------------

VALUES = [
    R2026A,
    SYNTAX,
    ref("/a/F.m.x"),
    ref("/+a/+b"),
    PlacedFolder(FolderKind.CLASS, "C"),
    placement(ref("/a/+p/@C/F.m")),
    Placement(),
]


@pytest.mark.parametrize("value", VALUES, ids=lambda value: type(value).__name__)
def test_a_value_is_frozen_hashable_picklable_and_compares_by_value(value):
    copy = pickle.loads(pickle.dumps(value))
    assert copy == value
    assert hash(copy) == hash(value)
    assert copy is not value
    field = next(iter(vars(value)))
    with pytest.raises(FrozenInstanceError):
        setattr(value, field, None)
