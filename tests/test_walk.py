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
from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from project_folders import folder, whole_project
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
)
from sphinxcontrib.matlab.walk import (
    DEFAULT_EXCLUDE,
    SIDECAR_SUFFIXES,
    Disk,
    MissingFolder,
    PatternError,
    Patterns,
    ProjectSettings,
    SearchPathChange,
    Selection,
    Unlisted,
    Walked,
    code_folders,
    is_within,
    normalize_pattern,
    split_patterns,
    unlisted_folders,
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
    *folders, last = text.removeprefix("/").split("/")
    for name in folders:
        reference = reference.with_folder(name)
    return reference.with_file(last) if last else reference


def listed(*folders: str) -> tuple[PathReference, ...]:
    """Return the references of folders, for a list of the settings."""
    return tuple(map(folder, folders))


def run(
    root: Path, search_path: Sequence[str] | None = None, **settings: Any
) -> dict[str, list[str]]:
    """Walk ``root`` and return what was found as texts.

    Without ``search_path`` every folder below ``root`` is listed.

    A folder is its reference, with ``!`` when it is unreadable and ``*`` when
    it is a Sphinx project. A warning is ``subtype path: message``: its path
    relative to ``root``, and in its message the real path of the parent of
    ``root`` is ``<tmp>``. A warning of a setting has no path.
    """
    if search_path is None:
        given = whole_project(root, **settings)
    else:
        given = ProjectSettings(root, search_path=listed(*search_path), **settings)
    walked = walk(given, FILE_TYPES)
    tmp = Path(os.path.realpath(root.parent)).as_posix()
    return {
        "folders": [
            f"{f.reference}{'!' * f.unreadable}{'*' * f.sphinx_project}"
            for f in walked.folders
        ],
        "files": [str(f.file.reference) for f in walked.files],
        "sidecars": [str(s.reference) for s in walked.sidecars],
        "warnings": [
            f"{w.subtype} "
            + (f"{Path(os.path.relpath(w.path, root)).as_posix()}: " if w.path else "")
            + w.message.replace(tmp, "<tmp>")
            for w in walked.warnings
        ],
    }


# --- The settings of a project ----------------------------------------------


def test_the_constants():
    assert SIDECAR_SUFFIXES == (".md", ".rst")
    assert DEFAULT_EXCLUDE == (
        "README.*",
        "CHANGES.*",
        "CHANGELOG.*",
        "LICENSE.*",
        "CONTRIBUTING.*",
        "CODE_OF_CONDUCT.*",
        "SECURITY.*",
        "**/node_modules",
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
        ("/*.m", "*.m"),
        ("/tools/", "tools/"),
        ("/./a//b/../c.m", "a/c.m"),
        ("/ leading space/*.m", " leading space/*.m"),
        ("two  spaces/**", "two  spaces/**"),
        ('"say hi".m', '"say hi".m'),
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
        ("//a.m", "'//a.m' must be relative to matlab_src_code_project_root."),
        ("C:a.m", "'C:a.m' must be relative to matlab_src_code_project_root."),
        ("c:/a.m", "'c:/a.m' must be relative to matlab_src_code_project_root."),
        ("../a.m", "'../a.m' leaves matlab_src_code_project_root."),
        ("a/../../b", "'a/../../b' leaves matlab_src_code_project_root."),
        ("*/../a.m", "'*/../a.m' leaves matlab_src_code_project_root."),
        ("a/[b/../c", "'a/[b/../c' leaves matlab_src_code_project_root."),
        (".", "'.' names nothing below matlab_src_code_project_root."),
        ("a/..", "'a/..' names nothing below matlab_src_code_project_root."),
        ("//", "'//' must be relative to matlab_src_code_project_root."),
        ("/", "'/' names nothing below matlab_src_code_project_root."),
        ("/c:/a.m", "'/c:/a.m' must be relative to matlab_src_code_project_root."),
        ("/../a.m", "'/../a.m' leaves matlab_src_code_project_root."),
        ("./", "'./' names nothing below matlab_src_code_project_root."),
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
        ("a.m, /x?y.m ,utils/", ["a.m", "/x?y.m", "utils/"]),
        ("a.m\nb.m\r\nc.m\u2028d.m", ["a.m", "b.m", "c.m", "d.m"]),
        (", ,\n", []),
        ('a"b,c"d,e', ['a"b', 'c"d', "e"]),
        (' "a b.m" ', ['"a b.m"']),
    ],
)
def test_split_patterns(text, expected):
    assert split_patterns(text) == expected


# --- Patterns ---------------------------------------------------------------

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
def test_patterns_agree_with_sphinx_matcher(pattern):
    patterns = Patterns([pattern])
    sphinx = Matcher([pattern])
    for text in TEXTS:
        assert patterns.matches(f"/{text}") is sphinx(text), text


def test_patterns_are_normalized():
    assert Patterns(["/a//*.m"]).matches("/a/y.m")
    assert Patterns(["./a//*.m"]).matches("a/y.m")
    assert not Patterns(["a/../a/x.m"]).matches("a/y.m")
    assert not Patterns([]).matches("a")
    with pytest.raises(PatternError, match="leaves"):
        Patterns(["../x"])


# --- Selection --------------------------------------------------------------

LISTED = ProjectSettings(
    None,
    search_path=listed("/a/b/", "/+pkg/plain/", "/private/x/"),
    off_path_folders=listed("/examples/"),
    exclude=("a/b/draft.m", "a/b/+old/", "**/node_modules", "gone"),
)


@pytest.mark.parametrize(
    ("reference", "brings", "excludes", "walks"),
    [
        # Above a listed folder: walked, and it brings nothing.
        ("/", False, False, True),
        ("/a/", False, False, True),
        ("/+pkg/", False, False, True),
        ("/private/", False, False, True),
        # Listed, with its +, @ and private folders at any depth.
        ("/a/b/", True, False, True),
        ("/a/b/+q/", True, False, True),
        ("/a/b/+q/@C/private/", True, False, True),
        ("/+pkg/plain/", True, False, True),
        ("/private/x/", True, False, True),
        ("/private/x/@K/", True, False, True),
        ("/examples/", True, False, True),
        # A plain subfolder is brought by no list, nor what is in it.
        ("/a/b/c/", False, False, False),
        ("/a/b/+q/c/", False, False, False),
        ("/examples/more/", False, False, False),
        ("/@C/", False, False, False),
        ("/z/", False, False, False),
        # An excluded folder, with and without the final slash of the pattern.
        ("/a/b/+old/", True, True, False),
        ("/a/b/+old/+in/", True, True, True),
        ("/gone/", False, True, False),
        ("/a/node_modules/", False, True, False),
    ],
)
def test_the_selection_of_a_folder(reference, brings, excludes, walks):
    selection = Selection(LISTED)
    assert selection.brings(ref(reference)) is brings
    assert selection.excludes(ref(reference)) is excludes
    # `walks` takes the folders above as walked.
    assert selection.walks(ref(reference)) is walks


@pytest.mark.parametrize(
    ("reference", "takes", "excludes"),
    [
        ("/a/b/f.m", True, False),
        ("/a/b/+q/f.m", True, False),
        ("/a/b/draft.m", False, True),
        ("/a/f.m", False, False),
        ("/f.m", False, False),
        ("/a/b/+old/f.m", True, True),
    ],
)
def test_the_selection_of_a_file(reference, takes, excludes):
    selection = Selection(LISTED)
    # `takes` takes the folder as walked.
    assert selection.takes(ref(reference)) is takes
    assert selection.excludes(ref(reference)) is excludes


# --- Disk --------------------------------------------------------------------


def test_disk_finds_a_path_with_the_case_it_has(tmp_path):
    make(tmp_path, "Tools/Sub/f.m", "Tools/g.m/", "plain")
    disk = Disk(tmp_path)

    def found(text: str) -> tuple[bool, str | None]:
        at = disk.locate(ref(text))
        return at.exists, None if at.other_case is None else str(at.other_case)

    assert found("/") == (True, None)
    assert found("/Tools/Sub/") == (True, None)
    assert found("/Tools/Sub/f.m") == (True, None)
    assert found("/tools/sub/") == (True, "/Tools/Sub/")
    assert found("/tools/sub/F.m") == (True, "/Tools/Sub/f.m")
    # A folder is no file, a file no folder, and nothing is below a file.
    assert found("/Tools/g.m") == (False, None)
    assert found("/plain/") == (False, None)
    assert found("/plain/x/") == (False, None)
    assert found("/tools/gone/") == (False, None)
    assert disk.locate(ref("/tools/gone/")).path == tmp_path / "Tools/gone"


@NEEDS_TWINS
def test_disk_knows_a_name_by_its_nfc_form(tmp_path):
    make(tmp_path, f"{NFD}/")
    found = Disk(tmp_path).locate(ref(f"/{NFC}/"))
    assert (found.path, found.exists, found.other_case) == (tmp_path / NFD, True, None)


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
        "folders": ["/", "/+pkg/", "/+pkg/@C/", "/a/", "/b/", "/b/c/"],
        "files": ["/a.m", "/z.m", "/+pkg/@C/C.m", "/a/w.toy", "/b/y.m", "/b/c/x.toyz"],
        "sidecars": [],
        "warnings": [],
    }


def test_a_walked_file_has_its_project_file_and_its_stamp(tmp_path):
    make(tmp_path, "+pkg/f.m")
    (tmp_path / "+pkg/f.m").write_bytes(b"x = 1;\n")
    walked = walk(whole_project(tmp_path), FILE_TYPES)
    (found,) = walked.files
    status = os.stat(tmp_path / "+pkg/f.m")
    reference = ref("/+pkg/f.m")
    assert found.file.path == tmp_path / "+pkg" / "f.m"
    assert found.file.reference == reference
    assert found.file.placement == placement(reference)
    assert (found.mtime_ns, found.size) == (status.st_mtime_ns, 7)
    assert [f.path for f in walked.folders] == [tmp_path, tmp_path / "+pkg"]
    assert walked == walk(whole_project(tmp_path), FILE_TYPES)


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
    walked = walk(whole_project(tmp_path, exclude=("*.p",)), FILE_TYPES)
    siblings = {str(f.file.reference): f.file.siblings for f in walked.files}
    assert siblings == {
        "/foo.bar.m": (),
        "/foo.m": ("foo.mexa64", "foo.p"),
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
    assert run(tmp_path, sidecar_suffixes=(".md",))["sidecars"] == ["/f.md", "/a/b.md"]
    found = run(tmp_path, sidecar_suffixes=SUFFIXES)
    assert found["sidecars"] == ["/f.md", "/g.rst", "/a/b.md"]
    assert found["files"] == ["/f.m", "/a/b.m"]
    walked = walk(whole_project(tmp_path, sidecar_suffixes=SUFFIXES), FILE_TYPES)
    status = os.stat(tmp_path / "g.rst")
    sidecar = walked.sidecars[1]
    assert (sidecar.path, sidecar.reference) == (tmp_path / "g.rst", ref("/g.rst"))
    assert (sidecar.mtime_ns, sidecar.size) == (status.st_mtime_ns, 0)


@pytest.mark.parametrize(
    ("source", "folders", "sidecars"),
    [
        pytest.param(
            None,
            ["/", "/docs/", "/sub/*", "/sub/deep/"],
            ["/a.md", "/docs/i.rst"],
            id="no-source",
        ),
        pytest.param(
            ".",
            ["/", "/docs/", "/sub/*", "/sub/deep/"],
            ["/a.md", "/docs/i.rst"],
            id="source-is-root",
        ),
        pytest.param(
            "docs",
            ["/", "/docs/", "/sub/*", "/sub/deep/"],
            ["/a.md"],
            id="source-below",
        ),
        pytest.param(
            "../elsewhere",
            ["/", "/docs/", "/sub/*", "/sub/deep/"],
            ["/a.md", "/docs/i.rst"],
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
    assert found["files"] == ["/sub/deep/k.m"]


# --- The walk: folders left out ---------------------------------------------


@pytest.mark.parametrize(
    ("names", "settings", "folders", "warnings"),
    [
        pytest.param([".git/a.m", ".hidden.m/b.m"], {}, ["/"], [], id="dot-folders"),
        pytest.param(
            ["node_modules/a.m", "a/node_modules/+p/b.m", "a/c.m"],
            {},
            ["/", "/a/"],
            [],
            id="node-modules",
        ),
        pytest.param(
            ["docs/_build/a.m", "_build/b.m", "docs/x/_build/c.m"],
            {
                "source_folder": "docs",
                "search_path": ["/_build/", "/docs/_build/", "/docs/x/_build/"],
            },
            ["/", "/_build/", "/docs/", "/docs/x/", "/docs/x/_build/"],
            [],
            id="build-of-the-sphinx-source-directory",
        ),
        pytest.param(
            ["tests/a.m", "src/b.m"],
            {"exclude": ("tests/",)},
            ["/", "/src/"],
            [],
            id="excluded",
        ),
        pytest.param(
            ["x.m/a.m", "y.rst/b.m", "notes.MD/c.m", "g.TOYZ/d/", "m/", "z.txt/"],
            {"exclude": ("y.*",)},
            ["/", "/m/", "/z.txt/"],
            [
                "folder_name g.TOYZ: /g.TOYZ/: a folder must not be named like a "
                ".toyz file; its contents are not documented.",
                "folder_name notes.MD: /notes.MD/: a folder must not be named like "
                "a .md file; its contents are not documented.",
                "folder_name x.m: /x.m/: a folder must not be named like a .m "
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
            ["/", "/empty/", "/empty/doctrees/", "/one/"],
            [],
            id="sphinx-output",
        ),
        pytest.param(
            [".buildinfo", "objects.inv", "searchindex.js", "a.m"],
            {},
            ["/"],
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
        "folders": ["/"],
        "files": [],
        "sidecars": [],
        "warnings": [],
    }


# --- The walk: what the lists bring ------------------------------------------


def test_a_listed_folder_brings_its_own_files_and_no_plain_subfolder(tmp_path):
    make(
        tmp_path,
        "root.m",
        "src/above.m",
        "src/tools/f.m",
        "src/tools/f.md",
        "src/tools/+q/@C/C.m",
        "src/tools/+q/private/p.m",
        "src/tools/+q/plain/no.m",
        "src/tools/more/no.m",
        "src/tools/more/no.md",
        "private/x/ax.m",
        "private/no.m",
        "examples/demo.m",
        "x.m/no.m",
        "y.m/yes.m",
    )
    found = run(
        tmp_path,
        ["/src/tools/", "/private/x/", "/y.m/"],
        off_path_folders=listed("/examples/"),
        sidecar_suffixes=SUFFIXES,
    )
    assert found == {
        "folders": [
            "/",
            "/examples/",
            "/private/",
            "/private/x/",
            "/src/",
            "/src/tools/",
            "/src/tools/+q/",
            "/src/tools/+q/@C/",
            "/src/tools/+q/private/",
        ],
        "files": [
            "/examples/demo.m",
            "/private/x/ax.m",
            "/src/tools/f.m",
            "/src/tools/+q/@C/C.m",
            "/src/tools/+q/private/p.m",
        ],
        "sidecars": ["/src/tools/f.md"],
        # x.m/ is in no list, so only y.m/ is reported.
        "warnings": [
            "folder_name y.m: /y.m/: a folder must not be named like a .m file; its "
            "contents are not documented."
        ],
    }


def test_no_list_gives_the_root_alone(tmp_path):
    make(tmp_path, "f.m", "a/g.m")
    found = run(tmp_path, [])
    assert (found["folders"], found["files"]) == (["/"], [])


def test_what_the_settings_name_and_the_disk_does_not_have(tmp_path):
    make(tmp_path, "a/f.m", "file.m", "skipped/", ".hidden/g.m")
    changes = (
        (ref("/a/gone.m"), SearchPathChange()),
        (ref("/a/f.m"), SearchPathChange()),
        (ref("/a/out.m"), SearchPathChange()),
        (ref("/a/"), SearchPathChange()),
    )
    settings = ProjectSettings(
        tmp_path,
        search_path=listed("/a/", "/gone/", "/out/", "/skipped/", "/.hidden/"),
        off_path_folders=listed("/file.m/", "/gone/deep/"),
        search_path_changes=changes,
        exclude=("out", "a/out.m"),
    )
    walked = walk(settings, FILE_TYPES)
    assert [str(found.file.reference) for found in walked.files] == ["/a/f.m"]
    path, off_path = "matlab_src_search_path", "matlab_src_off_path_folders"
    assert walked.missing == (
        MissingFolder(path, ref("/gone/")),
        MissingFolder(off_path, ref("/file.m/")),
        MissingFolder(off_path, ref("/gone/deep/")),
    )
    gone = "does not exist; it brings no files."
    assert [(w.subtype, w.message, w.path) for w in walked.warnings] == [
        ("config", f"{path}: the folder /gone/ {gone}", None),
        (
            "config",
            f"{path}: /.hidden/ is a folder whose name starts with '.', or is below "
            "one, and such a folder is not documented; it brings no files.",
            None,
        ),
        ("config", f"{off_path}: the folder /file.m/ {gone}", None),
        ("config", f"{off_path}: the folder /gone/deep/ {gone}", None),
        (
            "config",
            "matlab_src_search_path_changes: the file /a/gone.m does not exist; its "
            "entry has no effect.",
            None,
        ),
    ]


@NEEDS_DENY
def test_a_folder_above_a_listed_one_is_not_reported(tmp_path, restore_modes):
    """Only what leads to a listed folder is looked at."""
    make(tmp_path, "a\u2028b.m", "x.m/f.m", "lib/tools/g.m", "lib/locked/h.m")
    _deny(restore_modes, tmp_path / "lib/locked", 0)
    assert run(tmp_path, ["/lib/tools/"]) == {
        "folders": ["/", "/lib/", "/lib/tools/"],
        "files": ["/lib/tools/g.m"],
        "sidecars": [],
        "warnings": [],
    }


def test_code_folders_are_those_of_genpath(tmp_path):
    """The order and what is left out: ``windows-R2026b.md``, section 2."""
    make(
        tmp_path,
        "a/x/f.m",
        "a/Y/f.m",
        "a b/f.m",
        "a-b/+q/f.m",
        "deep/er/est/f.m",
        "nocode/data.txt",
        "private/x/f.m",
        "+q/plain/f.m",
        "resources/f.m",
        "a/resources/x/f.m",
        "@C/C.m",
        ".git/f.m",
        "node_modules/f.m",
        "docs/_build/f.m",
        "drafts/f.m",
    )
    settings = ProjectSettings(
        tmp_path,
        search_path=listed("/nocode/"),
        exclude=(*DEFAULT_EXCLUDE, "drafts"),
        source_folder=tmp_path / "docs",
    )
    assert [str(each) for each in code_folders(settings, FILE_TYPES)] == [
        "/",
        "/a/Y/",
        "/a/x/",
        "/a b/",
        "/a-b/",
        "/deep/er/est/",
    ]
    for root in (None, tmp_path / "missing"):
        assert code_folders(ProjectSettings(root), FILE_TYPES) == ()


CODE_TREE = (
    "a/x/f.m",
    "a/x/+q/f.m",
    "a/x/@C/C.m",
    "a/x/@C/sub/f.m",
    "a/x/@C/sub/private/f.m",
    "+q/@D/deep/f.m",
    # CHF-72: below the subfolder, the code of a namespace or class folder
    # has its name at every release, and h.m follows the release.
    "tools/@Shape/helpers/+ns/x10.m",
    "tools/@Shape/helpers/@K2/K2.m",
    "tools/@Shape/helpers/h.m",
    # Nothing below this one has a name from R2026a: a + folder in a class
    # folder, and one in a private folder.
    "tools/@Shape/none/@D/+p/f.m",
    "tools/@Shape/none/private/+x/f.m",
    # A sidecar doc is no code: from R2026a this folder is not named for it,
    # though its stem would be a name.
    "tools/@Shape/notes/+ns/notes.md",
    "a/x/private/f.m",
    "a/x/private/y/f.m",
    "a/Y/f.m",
    "a b/f.m",
    "a-b/+q/f.m",
    "deep/er/est/f.m",
    "nocode/data.txt",
    "private/x/f.m",
    "+q/plain/f.m",
    "resources/f.m",
    "@C/C.m",
    ".git/f.m",
    "node_modules/f.m",
    "docs/_build/f.m",
    "docs/guide.md",
    "guides/intro.md",
    "a/x/notes.md",
    "README.md",
)
EVERY_CODE_FOLDER = [
    "/",
    "/+q/plain/",
    "/a/Y/",
    "/a/x/",
    "/a/x/private/y/",
    "/a b/",
    "/a-b/",
    "/deep/er/est/",
    "/private/x/",
    "/resources/",
    "/tools/@Shape/helpers/",
]


@pytest.mark.parametrize(
    ("search_path", "off_path", "exclude", "version", "suffixes", "left"),
    [
        pytest.param((), (), (), "R2026b", (), EVERY_CODE_FOLDER, id="no-list"),
        # A folder of sidecar docs only is named when its suffix is set; the
        # Sphinx source directory and README.* are no sidecar docs, and from
        # R2026a a subfolder of a class folder is not named for them.
        pytest.param(
            (),
            (),
            (),
            "R2026b",
            (".md",),
            sorted([*EVERY_CODE_FOLDER, "/guides/"], key=lambda text: text.split("/")),
            id="sidecar-docs",
        ),
        # Before R2026a a function in a subfolder of a class folder can be
        # called, so its folder can be listed. From R2026a only a folder that
        # brings code of a namespace or class folder is, as in no-list: not
        # one with a private folder alone (/a/x/@C/sub/), nor one whose + and
        # @ folders have no name (/tools/@Shape/none/).
        pytest.param(
            (),
            (),
            (),
            "R2025b",
            (),
            sorted(
                [
                    *EVERY_CODE_FOLDER,
                    "/+q/@D/deep/",
                    "/a/x/@C/sub/",
                    "/tools/@Shape/none/",
                ],
                key=lambda text: text.split("/"),
            ),
            id="class-subfolders-before-R2026a",
        ),
        # A listed folder takes itself and what its +, @ and private folders
        # hold, not a plain folder below one of them.
        pytest.param(
            ("/", "/a/x/"),
            (),
            (),
            "R2026b",
            (),
            [f for f in EVERY_CODE_FOLDER if f not in ("/", "/a/x/")],
            id="search-path",
        ),
        pytest.param(
            (),
            ("/private/x/", "/a-b/", "/a/x/private/y/"),
            (),
            "R2026b",
            (),
            [
                f
                for f in EVERY_CODE_FOLDER
                if f not in ("/private/x/", "/a-b/", "/a/x/private/y/")
            ],
            id="off-path",
        ),
        pytest.param(
            ("/nocode/",),
            (),
            ("deep", "+q"),
            "R2026b",
            (),
            [f for f in EVERY_CODE_FOLDER if f not in ("/deep/er/est/", "/+q/plain/")],
            id="excluded",
        ),
    ],
)
def test_unlisted_folders_are_those_with_code_in_no_list(
    tmp_path, search_path, off_path, exclude, version, suffixes, left
):
    make(tmp_path, *CODE_TREE)
    settings = ProjectSettings(
        tmp_path,
        search_path=listed(*search_path),
        off_path_folders=listed(*off_path),
        exclude=(*DEFAULT_EXCLUDE, *exclude),
        source_folder=tmp_path / "docs",
        version=MatlabVersion.parse(version),
        sidecar_suffixes=suffixes,
    )
    unlisted = unlisted_folders(settings, FILE_TYPES)
    assert [str(each) for each in unlisted.folders] == left
    assert (unlisted.warnings, unlisted.unreadable) == ((), ())


@NEEDS_DENY
def test_unlisted_folders_name_a_folder_that_cannot_be_read(tmp_path):
    make(tmp_path, "f.m", "closed/below/g.m", "open/h.m")
    closed = tmp_path / "closed"
    closed.chmod(0)
    try:
        unlisted = unlisted_folders(ProjectSettings(tmp_path), FILE_TYPES)
    finally:
        closed.chmod(0o755)
    assert [str(each) for each in unlisted.folders] == ["/", "/open/"]
    assert [str(each) for each in unlisted.unreadable] == ["/closed/"]
    assert [w.subtype for w in unlisted.warnings] == ["parse_error"]


def test_unlisted_folders_warn_as_the_walk_does(tmp_path):
    make(tmp_path, "f.m")
    settings = ProjectSettings(tmp_path, search_path=listed("/gone/"))
    unlisted = unlisted_folders(settings, FILE_TYPES)
    assert [str(each) for each in unlisted.folders] == ["/"]
    assert [w.message for w in unlisted.warnings] == [
        "matlab_src_search_path: the folder /gone/ does not exist; it brings no files."
    ]
    for root in (None, tmp_path / "missing"):
        assert unlisted_folders(ProjectSettings(root), FILE_TYPES) == Unlisted()


# --- The walk: names --------------------------------------------------------


@NEEDS_TWINS
def test_names_that_differ_only_by_unicode_form(tmp_path):
    nfd, nfc = NFD, NFC
    make(tmp_path, f"{nfd}.m", f"{nfc}.m", f"{nfd}/x.m", f"{nfc}/")
    walked = walk(whole_project(tmp_path), FILE_TYPES)
    assert [str(f.reference) for f in walked.folders] == ["/", f"/{nfc}/"]
    assert [f.file.reference for f in walked.files] == [
        ref(f"{nfc}.m"),
        ref(f"{nfc}/x.m"),
    ]
    assert walked.files[0].file.path == tmp_path / f"{nfd}.m"
    assert [(w.subtype, w.message, w.path) for w in walked.warnings] == [
        (
            "parse_error",
            "/caf\xe9/: the names 'cafe\\u0301' and 'caf\\xe9' in its folder differ "
            "only by Unicode form; 'caf\\xe9' is not documented.",
            tmp_path / nfd,
        ),
        (
            "parse_error",
            "/caf\xe9.m: the names 'cafe\\u0301.m' and 'caf\\xe9.m' in its folder "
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
        "folders": ["/"],
        "files": ["/a.m"],
        "sidecars": [],
        "warnings": [
            "folder_name b.m: /b.m/: a folder must not be named like a .m file; "
            "its contents are not documented.",
            "parse_error .: /: the name b'caf\\xe9.m' is not valid UTF-8; it is "
            "not documented.",
            "folder_name z.m: /z.m/: a folder must not be named like a .m file; "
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
        "/",
        "/ leading space/",
        "/en\u2002quad/",
        "/ideographic　/",
        "/leading space/",
        "/two  spaces/",
        "/two spaces/",
        "/\u00a0nbsp/",
    ]
    assert found["files"] == [
        "/ lead.m",
        "/ leading space/test.m",
        "/leading space/test.m",
    ]
    assert found["sidecars"] == ["/ lead.md"]
    assert found["warnings"] == []


def test_a_name_with_a_line_separator_is_left_out(tmp_path):
    make(tmp_path, "a\u2028b.m", "c\u2029d/e.m", "f.m")
    assert run(tmp_path) == {
        "folders": ["/"],
        "files": ["/f.m"],
        "sidecars": [],
        "warnings": [
            "parse_error .: /: the name 'a\\u2028b.m' holds a control character, "
            "which a page cannot write; it is not documented.",
            "parse_error .: /: the name 'c\\u2029d' holds a control character, "
            "which a page cannot write; it is not documented.",
        ],
    }
    # A folder that no list brings is not in the project, whatever its name.
    assert run(tmp_path, ["/"])["warnings"] == [
        "parse_error .: /: the name 'a\\u2028b.m' holds a control character, "
        "which a page cannot write; it is not documented.",
    ]


@pytest.mark.skipif(
    os.name == "nt", reason="Windows refuses U+0001 to U+001F in a name"
)
def test_a_name_with_a_tab_or_a_line_break_is_left_out(tmp_path):
    make(tmp_path, "a\tb.m", "sub/c\nd/e.m", "sub/f.m ", "sub/g. /h.m")
    assert run(tmp_path) == {
        "folders": ["/", "/sub/", "/sub/g. /"],
        "files": ["/sub/g. /h.m"],
        "sidecars": [],
        "warnings": [
            "parse_error .: /: the name 'a\\tb.m' holds a control character, "
            "which a page cannot write; it is not documented.",
            "parse_error sub: /sub/: the name 'c\\nd' holds a control character, "
            "which a page cannot write; it is not documented.",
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
            "folders": ["/", "/lib/"],
            "files": ["/lib/a.m"],
            "sidecars": [],
            "warnings": [
                "parse_error .: /: the name 'f.m.' ends in a dot or a space, which "
                "Windows cannot open by an ordinary path; it is not documented.",
                "parse_error .: /: the name 'lib.' ends in a dot or a space, which "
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
    walked = walk(whole_project(tmp_path), FILE_TYPES)
    assert [(str(f.file.reference), f.file.siblings) for f in walked.files] == [
        ("/f.m", ())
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
    path = ["/", "/a/", "/a/self/", "/a/up/", "/b/", "/b/self/", "/b/up/", "/c/"]
    path += ["/c/d/", "/c/d/top/", "/out/", "/skipped/"]
    settings = ProjectSettings(root, search_path=listed(*path), exclude=exclude)
    walked = walk(settings, FILE_TYPES)
    siblings = {str(f.file.reference): f.file.siblings for f in walked.files}
    assert siblings["/real.m"] == ("real.mexa64",)
    assert run(root, path, exclude=exclude) == {
        "folders": ["/", "/a/", "/b/", "/c/", "/c/d/"],
        "files": ["/copy.m", "/real.m", "/a/f.m", "/b/f.m"],
        "sidecars": [],
        "warnings": [
            "outside_root out: /out/ links to <tmp>/outside, outside "
            "matlab_src_code_project_root; it is not documented.",
            "outside_root out.m: /out.m links to <tmp>/outside.m, outside "
            "matlab_src_code_project_root; it is not documented.",
            "link_cycle a/self: /a/self/ links to <tmp>/root/a, a folder that "
            "contains it; the link is not followed.",
            "link_cycle a/up: /a/up/ links to <tmp>/root, a folder that contains "
            "it; the link is not followed.",
            "link_cycle b/self: /b/self/ links to <tmp>/root/a, a folder that "
            "contains it; the link is not followed.",
            "link_cycle b/up: /b/up/ links to <tmp>/root, a folder that contains "
            "it; the link is not followed.",
            "link_cycle c/d/top: /c/d/top/ links to <tmp>/root/c, a folder that "
            "contains it; the link is not followed.",
        ],
    }


@NEEDS_LINK
def test_a_root_reached_through_a_link(tmp_path):
    make(tmp_path, "real/a/f.m")
    link(tmp_path / "root", tmp_path / "real")
    link(tmp_path / "real/a/inside", tmp_path / "real/a")
    path = listed("/a/", "/a/inside/")
    walked = walk(ProjectSettings(tmp_path / "root", search_path=path), FILE_TYPES)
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
    path = ["/", "/a/", "/a/up/", "/b/", "/b/a/", "/b/a/up/"]
    assert run(root, path) == {
        "folders": ["/", "/a/", "/b/", "/b/a/"],
        "files": ["/a/f.m", "/b/a/f.m"],
        "sidecars": [],
        "warnings": [
            "link_cycle a/up: /a/up/ links to <tmp>/root, a folder that contains "
            "it; the link is not followed.",
            "link_cycle b/a/up: /b/a/up/ links to <tmp>/root, a folder that "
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
    assert run(tmp_path, ["/", "/a/", "/a/ shut /", "/a/locked/"]) == {
        "folders": ["/", "/a/", "/a/ shut /!", "/a/locked/!"],
        "files": ["/b.m", "/a/z.m"],
        "sidecars": [],
        "warnings": [
            f"parse_error a/ shut : /a/ shut / cannot be read ({reason}); its "
            "contents are not documented.",
            f"parse_error a/locked: /a/locked/ cannot be read ({reason}); its "
            "contents are not documented.",
        ],
    }


@NEEDS_DENY
def test_a_root_that_cannot_be_listed(tmp_path, restore_modes):
    make(tmp_path, "root/f.m")
    _deny(restore_modes, tmp_path / "root", 0)
    settings = ProjectSettings(tmp_path / "root", search_path=(ROOT,))
    walked = walk(settings, FILE_TYPES)
    assert [(f.reference, f.unreadable) for f in walked.folders] == [(ROOT, True)]
    assert [w.message.split(" (")[0] for w in walked.warnings] == ["/ cannot be read"]


@NEEDS_DENY
def test_entries_that_give_a_permission_error(tmp_path, restore_modes):
    make(tmp_path, "a/f.m", "a/g/h.m", "a/.hidden.m")
    _deny(restore_modes, tmp_path / "a", 0o400)
    reason = os.strerror(errno.EACCES)
    assert run(tmp_path) == {
        "folders": ["/", "/a/"],
        "files": [],
        "sidecars": [],
        "warnings": [
            f"parse_error a: /a/: 2 of its entries cannot be accessed ({reason}); "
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
