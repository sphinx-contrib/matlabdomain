"""``walk``: the tables and invariants of its spec, ``walk.md``.

Each walk runs on a small tree in ``tmp_path`` with the ``.m`` file type and
the made-up file type of the test suite, `toy_file_type.Toy`, which takes
``.toy`` and ``.toyz`` files. A row that needs a link, a mode that denies
access, a name that is not UTF-8 or a FIFO is skipped where the system cannot
make it; the lines it covers run on the other systems of CI.
"""

import errno
import os
import pickle
import subprocess
import sys
import tempfile
import unicodedata
from collections.abc import Callable
from contextlib import suppress
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from sphinx.util.matching import Matcher
from toy_file_type import COLOUR, Toy

from sphinxcontrib.matlab.filetype import FileTypes, ReadSettings
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    ROOT,
    MatlabVersion,
    PathReference,
    placement,
    quote,
)
from sphinxcontrib.matlab.walk import (
    DEFAULT_EXCLUDE,
    DEFAULT_INCLUDE,
    SIDECAR_SUFFIXES,
    PatternError,
    ProjectSettings,
    Selection,
    Walked,
    is_within,
    normalize_pattern,
    split_patterns,
    walk,
)

FILE_TYPES = FileTypes([MFileType(), Toy()])
# Windows has no mode that stops the owner from listing or examining, and
# root lists whatever the mode says.
CAN_DENY = os.name != "nt" and os.geteuid() != 0
NEEDS_DENY = pytest.mark.skipif(
    not CAN_DENY, reason="needs a mode that denies access: not Windows, not root"
)
SUFFIXES = (".md", ".rst")
NFD = "cafe\u0301"
NFC = unicodedata.normalize("NFC", NFD)


def _probe(make_names: Callable[[Path], bool]) -> bool:
    """Return whether ``make_names`` works in a temporary folder."""
    works = False
    with tempfile.TemporaryDirectory() as folder, suppress(OSError, ValueError):
        works = make_names(Path(folder))
    return works


def _make_link(folder: Path) -> bool:
    (folder / "link").symlink_to(folder, target_is_directory=True)
    return True


def _make_twins(folder: Path) -> bool:
    (folder / NFD).touch()
    (folder / NFC).touch()
    return len(os.listdir(folder)) == 2


def _make_bytes_name(folder: Path) -> bool:
    os.close(os.open(os.fsencode(folder) + b"/caf\xe9.m", os.O_CREAT))
    return True


# Windows makes a symbolic link only with a right that not every account has.
NEEDS_LINK = pytest.mark.skipif(
    not _probe(_make_link), reason="needs the right to make a symbolic link"
)
# macOS takes names that differ only by Unicode form as one.
NEEDS_TWINS = pytest.mark.skipif(
    not _probe(_make_twins),
    reason="needs a file system that keeps names that differ by Unicode form",
)
# macOS and Windows refuse a name that is not valid UTF-8.
NEEDS_BYTES_NAME = pytest.mark.skipif(
    not _probe(_make_bytes_name), reason="needs a name that is not valid UTF-8"
)


def make(root: Path, *names: str) -> None:
    """Make each name below ``root``: a folder ends in ``/``, a file is empty."""
    for name in names:
        path = root / name
        if name.endswith("/"):
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()


def link(path: Path, target: Path) -> None:
    """Make ``path`` a symbolic link to ``target``."""
    path.symlink_to(target, target_is_directory=target.is_dir())


def ref(text: str) -> PathReference:
    """Return the reference of a folder (``a/``) or file (``a/b.m``) text."""
    reference = ROOT
    *folders, last = text.split("/")
    for name in folders:
        reference = reference.with_folder(name)
    return reference.with_file(last) if last else reference


def run(root: Path, **settings: Any) -> dict[str, list[str]]:
    """Walk ``root`` and return what was found as texts.

    A folder is its reference, with ``!`` when it is unreadable and ``*`` when
    it is a Sphinx project. A warning is ``subtype path: message``: its path
    relative to ``root``, and in its message the real path of the parent of
    ``root`` is ``<tmp>``.
    """
    walked = walk(ProjectSettings(root, **settings), FILE_TYPES)
    tmp = Path(os.path.realpath(root.parent)).as_posix()
    return {
        "folders": [
            f"{f.reference}{'!' * f.unreadable}{'*' * f.sphinx_project}"
            for f in walked.folders
        ],
        "files": [str(f.file.reference) for f in walked.files],
        "sidecars": [str(s.reference) for s in walked.sidecars],
        "warnings": [
            f"{w.subtype} {Path(os.path.relpath(w.path, root)).as_posix()}: "
            f"{w.message.replace(tmp, '<tmp>')}"
            for w in walked.warnings
            if w.path is not None
        ],
    }


# --- The settings of a project ----------------------------------------------


def test_the_constants():
    assert SIDECAR_SUFFIXES == (".md", ".rst")
    assert DEFAULT_INCLUDE == ("**/*",)
    assert DEFAULT_EXCLUDE == (
        "README.*",
        "CHANGES.*",
        "CHANGELOG.*",
        "LICENSE.*",
        "CONTRIBUTING.*",
        "CODE_OF_CONDUCT.*",
        "SECURITY.*",
    )


def test_project_settings_compare_by_value_and_can_be_pickled(tmp_path):
    settings = ProjectSettings(
        tmp_path, sidecar_suffixes=(".md",), own=(("matlab_toy_colour", "blue"),)
    )
    assert pickle.loads(pickle.dumps(settings)) == settings
    assert settings == replace(settings)
    assert settings != replace(settings, fallback_encoding="latin-1")
    assert ProjectSettings(None).version == DEFAULT_VERSION


@pytest.mark.parametrize(
    ("own", "file_type", "expected"),
    [
        pytest.param(
            (("matlab_toy_colour", "blue"), ("matlab_other", 1)),
            Toy(),
            (("matlab_toy_colour", "blue"),),
            id="given",
        ),
        pytest.param((), Toy(), ((COLOUR.name, COLOUR.default),), id="default"),
        pytest.param((("matlab_toy_colour", "blue"),), MFileType(), (), id="none"),
    ],
)
def test_read_settings_take_the_declared_values(own, file_type, expected):
    version = MatlabVersion(2025, "b")
    settings = ProjectSettings(
        None, fallback_encoding="cp1252", version=version, own=own
    )
    assert settings.read_settings(file_type) == ReadSettings(
        "cp1252", version, expected
    )


# --- normalize_pattern ------------------------------------------------------


@pytest.mark.parametrize(
    ("pattern", "expected"),
    [
        ("*.m", "*.m"),
        ("**/*", "**/*"),
        ("a//b/./c.m", "a/b/c.m"),
        ("./a/", "a/"),
        ("a/b/../c.m", "a/c.m"),
        ("a/b/../../c/", "c/"),
        ("a/../*/x", "*/x"),
        ("cafe\u0301.m", "caf\xe9.m"),
        ("README.*", "README.*"),
        ('" leading space/*.m"', " leading space/*.m"),
        ('"two  spaces/**"', "two  spaces/**"),
        ('"say ""hi"".m"', 'say "hi".m'),
    ],
)
def test_normalize_pattern(pattern, expected):
    assert normalize_pattern(pattern) == expected
    assert normalize_pattern(expected) == expected


@pytest.mark.parametrize(
    ("pattern", "message"),
    [
        (None, "None is not a glob pattern."),
        (3, "3 is not a glob pattern."),
        ("", "'' is not a glob pattern."),
        ("[z-a].m", "'[z-a].m' is not a glob pattern."),
        ("a\\b.m", "'a\\\\b.m' must use '/' as the separator."),
        ("/a.m", "'/a.m' must be relative to matlab_src_code_project_root."),
        ("C:a.m", "'C:a.m' must be relative to matlab_src_code_project_root."),
        ("c:/a.m", "'c:/a.m' must be relative to matlab_src_code_project_root."),
        ("../a.m", "'../a.m' leaves matlab_src_code_project_root."),
        ("a/../../b", "'a/../../b' leaves matlab_src_code_project_root."),
        ("*/../a.m", "'*/../a.m' leaves matlab_src_code_project_root."),
        ("a/[b/../c", "'a/[b/../c' leaves matlab_src_code_project_root."),
        (".", "'.' names nothing below matlab_src_code_project_root."),
        ("a/..", "'a/..' names nothing below matlab_src_code_project_root."),
        ("//", "'//' must be relative to matlab_src_code_project_root."),
        ("./", "'./' names nothing below matlab_src_code_project_root."),
        ('"a.m', "'\"a.m' must end with its closing double quote."),
        ('"a.m"/b.m', "'\"a.m\"/b.m' must end with its closing double quote."),
        ('""', "'\"\"' must end with its closing double quote."),
        ('"a\nb.m"', "'\"a\\nb.m\"' must end with its closing double quote."),
        ('"/a.m"', "'\"/a.m\"' must be relative to matlab_src_code_project_root."),
    ],
)
def test_normalize_pattern_refuses(pattern, message):
    with pytest.raises(PatternError) as raised:
        normalize_pattern(pattern)
    assert str(raised.value) == message
    assert isinstance(raised.value, ValueError)


# --- split_patterns ---------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ('a.m, "x,y.m" ,utils/', ["a.m", '"x,y.m"', "utils/"]),
        ("a.m\nb.m\r\nc.m\u2028d.m", ["a.m", "b.m", "c.m", "d.m"]),
        ('"a\nb.m", c.m', ['"a\nb.m"', "c.m"]),
        ('"say ""hi"", x.m",y.m', ['"say ""hi"", x.m"', "y.m"]),
        ('" a.m " , ', ['" a.m "']),
        (' "open, x.m  ', ['"open, x.m  ']),
        (", ,\n", []),
        ('a"b,c"d,e', ['a"b', 'c"d', "e"]),
        ('x.m,  "a, b.m" ,c.m', ["x.m", '"a, b.m"', "c.m"]),
        ('"a" "b,c"', ['"a" "b', 'c"']),
    ],
)
def test_split_patterns(text, expected):
    assert split_patterns(text) == expected


# --- Selection --------------------------------------------------------------

PATTERNS = [
    "*.m",
    "**/*.m",
    "**",
    "*",
    "a/*",
    "a/**",
    "a/**/b.m",
    "?.m",
    "[ab].m",
    "[!a].m",
    "[^a].m",
    "[]a].m",
    "[!]a].m",
    "[a-c]*",
    "a[.m",
    "a.m/",
    "**/",
    "**/a/",
    "a/b.m",
    "caf\xe9/*",
    "+pkg/@C/*.m",
    "x.m",
]
TEXTS = [
    "",
    "a",
    "a/",
    "a.m",
    "b.m",
    "c.m",
    "/.m",
    "].m",
    "^.m",
    "ab.m",
    "a[.m",
    "a.m/",
    "a/b.m",
    "a/c.m",
    "a/x/b.m",
    "x/a/",
    "x/a.m",
    "caf\xe9/d.m",
    "+pkg/@C/m.m",
    "x.m",
    "X.M",
    "x.m.member",
]


@pytest.mark.parametrize("pattern", PATTERNS)
def test_selection_agrees_with_sphinx_matcher(pattern):
    include = Selection([pattern], [])
    exclude = Selection(["**"], [pattern])
    sphinx = Matcher([pattern])
    for text in TEXTS:
        assert include.matches(text) is sphinx(text), text
        assert exclude.matches(text) is not sphinx(text), text


def test_selection_normalizes_its_patterns():
    assert Selection(["./a//*.m"], ["a/../a/x.m"]).matches("a/y.m")
    assert not Selection(["./a//*.m"], ["a/../a/x.m"]).matches("a/x.m")
    with pytest.raises(PatternError, match="leaves"):
        Selection([], ["../x"])


SCENARIO = Selection(["*.m", "scratch/**"], ["scratch/draft.m"])


@pytest.mark.parametrize(
    ("selection", "folder", "expected"),
    [
        (SCENARIO, "", True),
        (SCENARIO, "scratch/", True),
        (SCENARIO, "scratch/deep/", True),
        (SCENARIO, "tests/", False),
        (Selection(["**/*"], ["tests/"]), "tests/", False),
        (Selection(["**/*"], ["tests"]), "tests/", False),
        (Selection(["**/*"], ["tests"]), "tests2/", True),
        (Selection(["a/b/c.m"], []), "a/", True),
        (Selection(["a/b/c.m"], []), "a/b/", True),
        (Selection(["a/b/c.m"], []), "a/b/d/", False),
        (Selection(["a/b/c.m"], []), "x/", False),
        (Selection(["a/*/b.m"], []), "a/x/y/", True),
        (Selection(["a/b*"], []), "a/", True),
        (Selection(["a/b*"], []), "a/x/", False),
        (Selection(["a/**.m"], []), "a/x/", True),
        (Selection([], []), "", False),
        (Selection(["**"], ["**/"]), "", False),
    ],
)
def test_selection_walks(selection, folder, expected):
    assert selection.walks(ref(folder)) is expected


@pytest.mark.parametrize(
    ("selection", "reference", "expected"),
    [
        (SCENARIO, "a.m", True),
        (SCENARIO, "scratch/idea.m", True),
        (SCENARIO, "scratch/draft.m", False),
        (SCENARIO, "tests/t.m", False),
        (SCENARIO, "a/b.m", False),
        # A pattern matches the file, but the walk does not enter its folder.
        (Selection(["**/*.m"], ["tests/"]), "tests/t.m", False),
        (Selection(["**/*.m"], ["tests/"]), "src/t.m", True),
        (Selection(["**/*.m"], []), "a/b.m", True),
    ],
)
def test_selection_includes(selection, reference, expected):
    assert selection.includes(ref(reference)) is expected


def test_selection_matches_a_text_without_its_folders():
    selection = Selection(["**/*.m"], ["tests/"])
    assert selection.matches("tests/t.m")
    assert not selection.includes(ref("tests/t.m"))


def test_selection_literal_folders():
    include = ["*.m", "scratch/**", "a/b/c.m", "scratch/x", "a/b/*/d"]
    assert Selection(include, []).literal_folders == ("", "a/b/", "scratch/")
    assert Selection([], ["x/"]).literal_folders == ()


# --- The walk: what it takes ------------------------------------------------


def test_a_root_that_is_none_or_no_folder_gives_nothing(tmp_path):
    make(tmp_path, "f.m")
    for root in (None, tmp_path / "missing", tmp_path / "f.m"):
        assert walk(ProjectSettings(root), FILE_TYPES) == Walked()


def test_the_walk_order_and_what_each_file_type_takes(tmp_path):
    make(
        tmp_path,
        "z.m",
        "b/y.m",
        "b/c/x.toyz",
        "a/w.toy",
        "a.m",
        "Foo.M",
        "notes.txt",
        "README.m",
        "+pkg/@C/C.m",
    )
    assert run(tmp_path) == {
        "folders": ["./", "+pkg/", "+pkg/@C/", "a/", "b/", "b/c/"],
        "files": ["a.m", "z.m", "+pkg/@C/C.m", "a/w.toy", "b/y.m", "b/c/x.toyz"],
        "sidecars": [],
        "warnings": [],
    }


def test_a_walked_file_has_its_project_file_and_its_stamp(tmp_path):
    make(tmp_path, "+pkg/f.m")
    (tmp_path / "+pkg/f.m").write_bytes(b"x = 1;\n")
    walked = walk(ProjectSettings(tmp_path), FILE_TYPES)
    (found,) = walked.files
    status = os.stat(tmp_path / "+pkg/f.m")
    reference = ref("+pkg/f.m")
    assert found.file.path == tmp_path / "+pkg" / "f.m"
    assert found.file.reference == reference
    assert found.file.placement == placement(reference)
    assert (found.mtime_ns, found.size) == (status.st_mtime_ns, 7)
    assert [f.path for f in walked.folders] == [tmp_path, tmp_path / "+pkg"]
    assert walked == walk(ProjectSettings(tmp_path), FILE_TYPES)


def test_siblings_are_the_files_of_the_folder_with_the_stem(tmp_path):
    make(
        tmp_path,
        "foo.m",
        "foo.mexa64",
        "foo.p",
        "foo",
        "foo.bar.m",
        "foo.mexw64/",
        "food.mexa64",
        "README.foo",
        "x/foo.mexmaci64",
    )
    walked = walk(ProjectSettings(tmp_path, exclude=("*.p",)), FILE_TYPES)
    siblings = {str(f.file.reference): f.file.siblings for f in walked.files}
    assert siblings == {
        "foo.bar.m": (),
        "foo.m": ("foo.mexa64", "foo.p"),
    }


def test_sidecar_docs(tmp_path):
    make(
        tmp_path,
        "f.m",
        "f.md",
        "g.rst",
        "h.MD",
        "README.md",
        "a/b.md",
        "a/b.m",
    )
    assert run(tmp_path)["sidecars"] == []
    assert run(tmp_path, sidecar_suffixes=(".md",))["sidecars"] == ["f.md", "a/b.md"]
    found = run(tmp_path, sidecar_suffixes=SUFFIXES)
    assert found["sidecars"] == ["f.md", "g.rst", "a/b.md"]
    assert found["files"] == ["f.m", "a/b.m"]
    walked = walk(ProjectSettings(tmp_path, sidecar_suffixes=SUFFIXES), FILE_TYPES)
    status = os.stat(tmp_path / "g.rst")
    sidecar = walked.sidecars[1]
    assert (sidecar.path, sidecar.reference) == (tmp_path / "g.rst", ref("g.rst"))
    assert (sidecar.mtime_ns, sidecar.size) == (status.st_mtime_ns, 0)


@pytest.mark.parametrize(
    ("source", "folders", "sidecars"),
    [
        pytest.param(
            None,
            ["./", "docs/", "sub/*", "sub/deep/"],
            ["a.md", "docs/i.rst"],
            id="no-source",
        ),
        pytest.param(
            ".",
            ["./", "docs/", "sub/*", "sub/deep/"],
            ["a.md", "docs/i.rst"],
            id="source-is-root",
        ),
        pytest.param(
            "docs", ["./", "docs/", "sub/*", "sub/deep/"], ["a.md"], id="source-below"
        ),
        pytest.param(
            "../elsewhere",
            ["./", "docs/", "sub/*", "sub/deep/"],
            ["a.md", "docs/i.rst"],
            id="source-outside",
        ),
    ],
)
def test_a_sphinx_source_folder_holds_no_sidecar_docs(
    tmp_path, source, folders, sidecars
):
    root = tmp_path / "root"
    make(
        root,
        "conf.py",
        "a.md",
        "docs/i.rst",
        "docs/conf.py.txt",
        "sub/conf.py",
        "sub/s.rst",
        "sub/deep/d.md",
        "sub/deep/k.m",
    )
    folder = None if source is None else root / source
    found = run(root, sidecar_suffixes=SUFFIXES, source_folder=folder)
    assert found["folders"] == folders
    assert found["sidecars"] == sidecars
    assert found["files"] == ["sub/deep/k.m"]


# --- The walk: folders left out ---------------------------------------------


@pytest.mark.parametrize(
    ("names", "settings", "folders", "warnings"),
    [
        pytest.param([".git/a.m", ".hidden.m/b.m"], {}, ["./"], [], id="dot-folders"),
        pytest.param(
            ["docs/_build/a.m", "_build/b.m", "docs/x/_build/c.m"],
            {"source_folder": "docs"},
            ["./", "_build/", "docs/", "docs/x/", "docs/x/_build/"],
            [],
            id="build-of-the-source-folder",
        ),
        pytest.param(
            ["tests/a.m", "src/b.m"],
            {"exclude": ("tests/",)},
            ["./", "src/"],
            [],
            id="excluded",
        ),
        pytest.param(
            ["x.m/a.m", "y.rst/b.m", "notes.MD/c.m", "g.TOYZ/d/", "m/", "z.txt/"],
            {"exclude": ("y.*",)},
            ["./", "m/", "z.txt/"],
            [
                "folder_name g.TOYZ: g.TOYZ/: a folder must not be named like a "
                ".toyz file; its contents are not documented.",
                "folder_name notes.MD: notes.MD/: a folder must not be named like "
                "a .md file; its contents are not documented.",
                "folder_name x.m: x.m/: a folder must not be named like a .m "
                "file; its contents are not documented.",
            ],
            id="named-like-a-file",
        ),
        pytest.param(
            [
                "html/.buildinfo",
                "html/a.m",
                "pickle/environment.pickle",
                "both/objects.inv",
                "both/searchindex.js",
                "one/objects.inv",
                "out/doctrees/environment.pickle",
                "dot/.doctrees/environment.pickle",
                "empty/doctrees/",
                "folder/environment.pickle/",
                " spaced html/.buildinfo",
            ],
            {},
            ["./", "empty/", "empty/doctrees/", "one/"],
            [],
            id="sphinx-output",
        ),
        pytest.param(
            [".buildinfo", "objects.inv", "searchindex.js", "a.m"],
            {},
            ["./"],
            [],
            id="the-root-is-no-output-folder",
        ),
    ],
)
def test_folders_left_out(tmp_path, names, settings, folders, warnings):
    make(tmp_path, *names)
    if "source_folder" in settings:
        settings = {**settings, "source_folder": tmp_path / settings["source_folder"]}
    found = run(tmp_path, **settings)
    assert found["folders"] == folders
    assert found["warnings"] == warnings


def test_nothing_below_a_folder_left_out_is_in_the_project(tmp_path):
    make(tmp_path, "html/.buildinfo", "html/_sources/a.md", "html/_downloads/b.m")
    assert run(tmp_path, sidecar_suffixes=SUFFIXES) == {
        "folders": ["./"],
        "files": [],
        "sidecars": [],
        "warnings": [],
    }


# --- The walk: names --------------------------------------------------------


@NEEDS_TWINS
def test_names_that_differ_only_by_unicode_form(tmp_path):
    nfd, nfc = NFD, NFC
    make(tmp_path, f"{nfd}.m", f"{nfc}.m", f"{nfd}/x.m", f"{nfc}/")
    walked = walk(ProjectSettings(tmp_path), FILE_TYPES)
    assert [str(f.reference) for f in walked.folders] == ["./", f"{nfc}/"]
    assert [f.file.reference for f in walked.files] == [
        ref(f"{nfc}.m"),
        ref(f"{nfc}/x.m"),
    ]
    assert walked.files[0].file.path == tmp_path / f"{nfd}.m"
    assert [(w.subtype, w.message, w.path) for w in walked.warnings] == [
        (
            "parse_error",
            "caf\xe9/: the names 'cafe\\u0301' and 'caf\\xe9' in its folder differ "
            "only by Unicode form; 'caf\\xe9' is not documented.",
            tmp_path / nfd,
        ),
        (
            "parse_error",
            "caf\xe9.m: the names 'cafe\\u0301.m' and 'caf\\xe9.m' in its folder "
            "differ only by Unicode form; 'caf\\xe9.m' is not documented.",
            tmp_path / f"{nfd}.m",
        ),
    ]
    assert all(w.line is None for w in walked.warnings)


@NEEDS_BYTES_NAME
def test_a_name_that_is_not_utf_8(tmp_path):
    _make_bytes_name(tmp_path)
    make(tmp_path, "a.m", "b.m/", "z.m/")
    assert run(tmp_path) == {
        "folders": ["./"],
        "files": ["a.m"],
        "sidecars": [],
        "warnings": [
            "folder_name b.m: b.m/: a folder must not be named like a .m file; "
            "its contents are not documented.",
            "parse_error .: ./: the name b'caf\\xe9.m' is not valid UTF-8; it is "
            "not documented.",
            "folder_name z.m: z.m/: a folder must not be named like a .m file; "
            "its contents are not documented.",
        ],
    }


def test_names_with_white_space(tmp_path):
    make(
        tmp_path,
        " leading space/test.m",
        "leading space/test.m",
        "two  spaces/",
        "two spaces/",
        "\xa0nbsp/",
        "ideographic\u3000/",
        "en\u2000quad/",
        " lead.m",
        " lead.md",
    )
    found = run(tmp_path, sidecar_suffixes=SUFFIXES)
    assert found["folders"] == [
        "./",
        " leading space/",
        "en\u2002quad/",
        "ideographic\u3000/",
        "leading space/",
        "two  spaces/",
        "two spaces/",
        "\xa0nbsp/",
    ]
    assert found["files"] == [
        " lead.m",
        " leading space/test.m",
        "leading space/test.m",
    ]
    assert found["sidecars"] == [" lead.md"]
    assert found["warnings"] == [
        f"name_spacing {name.rstrip('/')}: {name}: the name {name.rstrip('/')!a} "
        "has white space at its start or end; write the reference in double "
        f'quotes: "{name}".'
        # a folder's warning starts its own, after its parent's entries
        for name in (
            " lead.m",
            " lead.md",
            " leading space/",
            "ideographic\u3000/",
            "\xa0nbsp/",
        )
    ]
    assert quote("en\u2002quad/") == '"en\u2002quad/"'


def test_a_name_with_a_line_separator_is_left_out(tmp_path):
    make(tmp_path, "a\u2028b.m", "c\u2029d/e.m", "f.m")
    assert run(tmp_path) == {
        "folders": ["./"],
        "files": ["f.m"],
        "sidecars": [],
        "warnings": [
            "parse_error .: ./: the name 'a\\u2028b.m' holds a control character, "
            "which a page cannot write; it is not documented.",
            "parse_error .: ./: the name 'c\\u2029d' holds a control character, "
            "which a page cannot write; it is not documented.",
        ],
    }


@pytest.mark.skipif(
    os.name == "nt", reason="Windows refuses U+0001 to U+001F in a name"
)
def test_a_name_with_a_tab_or_a_line_break_is_left_out(tmp_path):
    make(tmp_path, "a\tb.m", "sub/c\nd/e.m", "sub/f.m ", "sub/g. /h.m")
    assert run(tmp_path) == {
        "folders": ["./", "sub/", "sub/g. /"],
        "files": ["sub/g. /h.m"],
        "sidecars": [],
        "warnings": [
            "parse_error .: ./: the name 'a\\tb.m' holds a control character, "
            "which a page cannot write; it is not documented.",
            "parse_error sub: sub/: the name 'c\\nd' holds a control character, "
            "which a page cannot write; it is not documented.",
            "name_spacing sub/g. : sub/g. /: the name 'g. ' has white space at "
            'its start or end; write the reference in double quotes: "sub/g. /".',
        ],
    }


@pytest.mark.skipif(
    os.name != "nt", reason="only Windows drops a final dot or space from a path"
)
def test_a_name_that_ends_in_a_dot_or_a_space_on_windows(tmp_path):
    # Only an extended path makes such a name; an ordinary one would trim it.
    def extended(name: str) -> str:
        return "\\\\?\\" + str(tmp_path / name)

    make(tmp_path, "lib/a.m")
    os.mkdir(extended("lib."))
    for name in ("lib.\\b.m", "f.m."):
        with open(extended(name), "w"):
            pass
    try:
        assert run(tmp_path) == {
            "folders": ["./", "lib/"],
            "files": ["lib/a.m"],
            "sidecars": [],
            "warnings": [
                "parse_error .: ./: the name 'f.m.' ends in a dot or a space, which "
                "Windows cannot open by an ordinary path; it is not documented.",
                "parse_error .: ./: the name 'lib.' ends in a dot or a space, which "
                "Windows cannot open by an ordinary path; it is not documented.",
            ],
        }
    finally:
        for name in ("lib.\\b.m", "f.m."):
            os.remove(extended(name))
        os.rmdir(extended("lib."))


@pytest.mark.skipif(sys.platform == "win32", reason="needs os.mkfifo: not Windows")
def test_an_entry_that_is_no_file_and_no_folder_is_not_in_the_project(tmp_path):
    # pyright on Windows knows no os.mkfifo; this assert tells it the platform.
    assert sys.platform != "win32"
    make(tmp_path, "f.m")
    os.mkfifo(tmp_path / "f.mexa64")
    os.mkfifo(tmp_path / "g.m")
    link(tmp_path / "f.mexmaci64", tmp_path / "g.m")
    walked = walk(ProjectSettings(tmp_path), FILE_TYPES)
    assert [(str(f.file.reference), f.file.siblings) for f in walked.files] == [
        ("f.m", ())
    ]


# --- The walk: links --------------------------------------------------------


@NEEDS_LINK
def test_links(tmp_path):
    root = tmp_path / "root"
    make(root, "a/f.m", "c/d/", "real.m", "build.bin")
    make(tmp_path, "outside/o.m", "outside.m")
    link(root / "a/up", root)
    link(root / "a/self", root / "a")
    link(root / "b", root / "a")
    link(root / "c/d/top", root / "c")
    link(root / "out", tmp_path / "outside")
    link(root / "out.m", tmp_path / "outside.m")
    link(root / "copy.m", root / "real.m")
    link(root / "broken.m", root / "missing.m")
    link(root / "skipped", tmp_path / "outside")
    link(root / "real.mexa64", root / "build.bin")
    link(root / "real.mexw64", root / "c")
    exclude = ("skipped", "real.mexw64")
    walked = walk(ProjectSettings(root, exclude=exclude), FILE_TYPES)
    siblings = {str(f.file.reference): f.file.siblings for f in walked.files}
    assert siblings["real.m"] == ("real.mexa64",)
    assert run(root, exclude=exclude) == {
        "folders": ["./", "a/", "b/", "c/", "c/d/"],
        "files": ["copy.m", "real.m", "a/f.m", "b/f.m"],
        "sidecars": [],
        "warnings": [
            "outside_root out: out/ links to <tmp>/outside, outside "
            "matlab_src_code_project_root; it is not documented.",
            "outside_root out.m: out.m links to <tmp>/outside.m, outside "
            "matlab_src_code_project_root; it is not documented.",
            "link_cycle a/self: a/self/ links to <tmp>/root/a, a folder that "
            "contains it; the link is not followed.",
            "link_cycle a/up: a/up/ links to <tmp>/root, a folder that contains "
            "it; the link is not followed.",
            "link_cycle b/self: b/self/ links to <tmp>/root/a, a folder that "
            "contains it; the link is not followed.",
            "link_cycle b/up: b/up/ links to <tmp>/root, a folder that contains "
            "it; the link is not followed.",
            "link_cycle c/d/top: c/d/top/ links to <tmp>/root/c, a folder that "
            "contains it; the link is not followed.",
        ],
    }


@NEEDS_LINK
def test_a_root_reached_through_a_link(tmp_path):
    make(tmp_path, "real/a/f.m")
    link(tmp_path / "root", tmp_path / "real")
    link(tmp_path / "real/a/inside", tmp_path / "real/a")
    walked = walk(ProjectSettings(tmp_path / "root"), FILE_TYPES)
    assert [f.file.path for f in walked.files] == [tmp_path / "root/a/f.m"]
    assert [w.subtype for w in walked.warnings] == ["link_cycle"]


@pytest.mark.skipif(os.name != "nt", reason="needs a Windows junction")
def test_windows_junctions(tmp_path):
    root = tmp_path / "root"
    make(root, "a/f.m", "b/")
    for path, target in ((root / "a/up", root), (root / "b/a", root / "a")):
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(path), str(target)], check=True
        )
    assert run(root) == {
        "folders": ["./", "a/", "b/", "b/a/"],
        "files": ["a/f.m", "b/a/f.m"],
        "sidecars": [],
        "warnings": [
            "link_cycle a/up: a/up/ links to <tmp>/root, a folder that contains "
            "it; the link is not followed.",
            "link_cycle b/a/up: b/a/up/ links to <tmp>/root, a folder that "
            "contains it; the link is not followed.",
        ],
    }


# --- The walk: what cannot be read ------------------------------------------


@pytest.fixture
def restore_modes():
    """Give back every mode a test took away, so that ``tmp_path`` is removed."""
    changed: list[tuple[Path, int]] = []
    yield changed
    for path, mode in reversed(changed):
        path.chmod(mode)


def _deny(changed: list[tuple[Path, int]], path: Path, mode: int) -> None:
    changed.append((path, path.stat().st_mode))
    path.chmod(mode)


@NEEDS_DENY
def test_a_folder_that_cannot_be_listed(tmp_path, restore_modes):
    make(tmp_path, "a/locked/f.m", "a/ shut /g.m", "a/z.m", "b.m")
    _deny(restore_modes, tmp_path / "a/locked", 0)
    _deny(restore_modes, tmp_path / "a/ shut ", 0)
    reason = os.strerror(errno.EACCES)
    assert run(tmp_path) == {
        "folders": ["./", "a/", "a/ shut /!", "a/locked/!"],
        "files": ["b.m", "a/z.m"],
        "sidecars": [],
        "warnings": [
            # an unreadable folder is taken, so its name still gets the warning
            "name_spacing a/ shut : a/ shut /: the name ' shut ' has white space "
            'at its start or end; write the reference in double quotes: "a/ shut /".',
            f"parse_error a/ shut : a/ shut / cannot be read ({reason}); its "
            "contents are not documented.",
            f"parse_error a/locked: a/locked/ cannot be read ({reason}); its "
            "contents are not documented.",
        ],
    }


@NEEDS_DENY
def test_a_root_that_cannot_be_listed(tmp_path, restore_modes):
    make(tmp_path, "root/f.m")
    _deny(restore_modes, tmp_path / "root", 0)
    walked = walk(ProjectSettings(tmp_path / "root"), FILE_TYPES)
    assert [(f.reference, f.unreadable) for f in walked.folders] == [(ROOT, True)]
    assert [w.message.split(" (")[0] for w in walked.warnings] == ["./ cannot be read"]


@NEEDS_DENY
def test_entries_that_give_a_permission_error(tmp_path, restore_modes):
    make(tmp_path, "a/f.m", "a/g/h.m", "a/.hidden.m")
    _deny(restore_modes, tmp_path / "a", 0o400)
    reason = os.strerror(errno.EACCES)
    assert run(tmp_path) == {
        "folders": ["./", "a/"],
        "files": [],
        "sidecars": [],
        "warnings": [
            f"parse_error a: a/: 2 of its entries cannot be accessed ({reason}); "
            "these are not documented."
        ],
    }


# --- is_within --------------------------------------------------------------


def test_is_within(tmp_path):
    make(tmp_path, "a/b/", "ab/")
    assert is_within(tmp_path / "a", tmp_path / "a")
    assert is_within(tmp_path / "a/b", tmp_path / "a")
    assert is_within(tmp_path / "a/b/missing", tmp_path / "a")
    assert not is_within(tmp_path / "a", tmp_path / "a/b")
    assert not is_within(tmp_path / "ab", tmp_path / "a")
    assert not is_within(tmp_path / "missing/x", tmp_path / "a")


@NEEDS_LINK
def test_is_within_follows_links(tmp_path):
    make(tmp_path, "a/", "b/")
    link(tmp_path / "a/to_b", tmp_path / "b")
    assert not is_within(tmp_path / "a/to_b", tmp_path / "a")
    assert is_within(tmp_path / "a/to_b", tmp_path / "b")
