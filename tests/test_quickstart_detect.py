"""``quickstart.detect``: what the quickstart finds, by its spec ``detect.md``.

The facts of a folder are read from small trees in ``tmp_path``; the survey,
the search path and the inventory from indexes built from such trees, with
``.m`` files, apps and gadget files of the made-up file type of the test
suite, which needs no change here.
"""

import json
import os
import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from urllib.error import URLError

import pytest
from project_folders import whole_project
from test_mlapp_file_type import app
from toy_file_type import Toy

from sphinxcontrib.matlab.file_type_list import file_types
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.filetypes.mlapp import MlappFileType
from sphinxcontrib.matlab.index import (
    FileRecord,
    ProjectIndex,
    Stamp,
    build,
)
from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    NEWEST_VERSION,
    OLDEST_VERSION,
    ROOT,
    MatlabVersion,
    PathReference,
)
from sphinxcontrib.matlab.quickstart import detect
from sphinxcontrib.matlab.quickstart.detect import (
    DISTRIBUTION,
    Headings,
    Install,
    NamedRelease,
    ProjectPath,
    SearchPath,
    Survey,
    facts,
    inventory,
    napoleon_headings,
    search_path,
    section_literal,
    suggested_theme,
    survey,
)
from sphinxcontrib.matlab.resolution import Context, Found, resolve
from sphinxcontrib.matlab.walk import ProjectSettings

# Windows has no mode that stops the owner from reading, and root reads
# whatever the mode says.
CAN_DENY = os.name != "nt" and os.geteuid() != 0
NEEDS_DENY = pytest.mark.skipif(
    not CAN_DENY, reason="needs a mode that denies access: not Windows, not root"
)


def write(root: Path, files: Mapping[str, str | bytes]) -> Path:
    """Write ``{path from root: text or bytes}`` and return ``root``."""
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8", newline="")
    return root


def index_of(root: Path, files: Mapping[str, str | bytes], **settings) -> ProjectIndex:
    """Write a tree and return its index, with the package's file types."""
    return build(whole_project(write(root, files), **settings), file_types())


# --- The releases ------------------------------------------------------------


@pytest.mark.parametrize(
    ("files", "releases", "version", "note"),
    [
        pytest.param({}, (), DEFAULT_VERSION, "the default; none is named", id="none"),
        pytest.param(
            {
                "Jenkinsfile": "matlab r2025A\nR2025a\n",
                "readme.txt": "R2024b",
                "README.d/x.yml": "R2024b",
            },
            (
                NamedRelease("R2025a", (("Jenkinsfile", 2),)),
                NamedRelease("R2024b", (("readme.txt", 1),)),
            ),
            MatlabVersion(2025, "a"),
            "",
            id="most-often-and-a-readme-folder",
        ),
        pytest.param(
            {".github/workflows/b.yaml": "R2024b", ".travis.yml": "R2025a"},
            (
                NamedRelease("R2024b", ((".github/workflows/b.yaml", 1),)),
                NamedRelease("R2025a", ((".travis.yml", 1),)),
            ),
            MatlabVersion(2025, "a"),
            "",
            id="newest-of-a-tie",
        ),
        pytest.param(
            {"README.md": "R2019b and R2019b", "matlab.toml": "# R2024a\n"},
            (
                NamedRelease("R2019b", (("README.md", 2),)),
                NamedRelease("R2024a", (("matlab.toml", 1),)),
            ),
            OLDEST_VERSION,
            "the oldest supported release; R2019b is named",
            id="older-than-the-oldest",
        ),
        pytest.param(
            {"README.md": "R2027a and R2027a", "matlab.toml": "# R2026a\n"},
            (
                NamedRelease("R2027a", (("README.md", 2),)),
                NamedRelease("R2026a", (("matlab.toml", 1),)),
            ),
            NEWEST_VERSION,
            "the newest supported release; R2027a is named",
            id="newer-than-the-newest",
        ),
        pytest.param(
            {"README.md": "R2026b", ".travis.yml": "R2027a"},
            (
                NamedRelease("R2026b", (("README.md", 1),)),
                NamedRelease("R2027a", ((".travis.yml", 1),)),
            ),
            NEWEST_VERSION,
            "the newest supported release; R2027a is named",
            id="a-tie-with-a-newer-one",
        ),
        pytest.param(
            {"README.md": "R2024a", "matlab.toml": "# R2026b"},
            (
                NamedRelease("R2024a", (("README.md", 1),)),
                NamedRelease("R2026b", (("matlab.toml", 1),)),
            ),
            NEWEST_VERSION,
            "",
            id="the-newest-itself",
        ),
        pytest.param(
            {
                ".gitlab-ci.yml": "R2099b",
                ".circleci/config.yml": "R2026a",
                "azure-pipelines.yml": "R2026a",
            },
            (
                NamedRelease(
                    "R2026a",
                    ((".circleci/config.yml", 1), ("azure-pipelines.yml", 1)),
                ),
                NamedRelease("R2099b", ((".gitlab-ci.yml", 1),)),
            ),
            MatlabVersion(2026, "a"),
            "",
            id="a-newer-one-named-less-often",
        ),
        pytest.param(
            {
                "README": "R2024bx xR2024b R20244a R1999a R2024c matlab-R2024b",
                ".github/workflows/x.yml": b"\xff R2025b \xfe",
                "notes.txt": "R2024a",
                "docs/README.md": "R2024a",
            },
            (
                NamedRelease("R2024b", (("README", 1),)),
                NamedRelease("R2025b", ((".github/workflows/x.yml", 1),)),
            ),
            MatlabVersion(2025, "b"),
            "",
            id="whole-words-other-bytes-and-other-files",
        ),
        pytest.param(
            {
                ".github/workflows/z.yml": "R2025a",
                ".github/workflows/a.yaml": "R2025a",
                "ReadMe.md": "R2025a",
            },
            (
                NamedRelease(
                    "R2025a",
                    (
                        (".github/workflows/a.yaml", 1),
                        (".github/workflows/z.yml", 1),
                        ("ReadMe.md", 1),
                    ),
                ),
            ),
            MatlabVersion(2025, "a"),
            "",
            id="files-sorted-and-a-readme-in-mixed-case",
        ),
    ],
)
def test_the_releases_and_the_default_version(tmp_path, files, releases, version, note):
    found = facts(write(tmp_path, files))
    assert (found.releases, found.version, found.version_note) == (
        releases,
        version,
        note,
    )


@NEEDS_DENY
def test_a_release_file_that_cannot_be_read_is_skipped(tmp_path):
    write(tmp_path, {"Jenkinsfile": "R2025a", "README": "R2024b"})
    (tmp_path / "Jenkinsfile").chmod(0)
    try:
        assert facts(tmp_path).releases == (NamedRelease("R2024b", (("README", 1),)),)
    finally:
        (tmp_path / "Jenkinsfile").chmod(0o644)


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no FIFO")
def test_a_fifo_is_never_opened(tmp_path):
    assert sys.platform != "win32"  # for pyright: os.mkfifo is POSIX's
    names = (
        "README",
        "pyproject.toml",
        ".gitmodules",
        ".github/workflows/ci.yml",
        "resources/project/a.xml",
    )
    for name in names:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        os.mkfifo(tmp_path / name)
    found = facts(tmp_path)
    assert (found.releases, found.pyproject, found.submodules) == ((), False, ())
    assert found.project_path is None


def test_a_root_that_cannot_be_listed_names_no_release(tmp_path):
    assert facts(tmp_path / "missing").releases == ()


@NEEDS_DENY
def test_a_root_that_cannot_be_searched_raises_nothing(tmp_path):
    root = write(
        tmp_path / "root", {"uv.lock": "", "matlab.toml": "", "README": "R2025a"}
    )
    root.chmod(0o600)
    try:
        found = facts(root)
    finally:
        root.chmod(0o755)
    assert (found.releases, found.uv, found.pyproject) == ((), "", False)
    assert (found.submodules, found.project_path) == ((), None)


# --- uv, pyproject.toml and the submodules ----------------------------------

# TOML that tomllib reads with a recursion a thousand calls deep.
DEEP = "x = " + "[" * 1200 + "]" * 1200 + "\n"


@pytest.mark.parametrize(
    ("files", "uv", "pyproject"),
    [
        pytest.param({}, "", False, id="nothing"),
        pytest.param({"pyproject.toml": "[tool.ruff]\n"}, "", True, id="no-uv"),
        pytest.param({"pyproject.toml": "tool = 1\n"}, "", True, id="tool-no-table"),
        pytest.param({"pyproject.toml": "[tool.uv]\n"}, "[tool.uv]", True, id="tool"),
        pytest.param(
            {"pyproject.toml": "[tool]\nuv = false\n"}, "", True, id="tool-uv-no-table"
        ),
        pytest.param({"uv.lock": ""}, "uv.lock", False, id="lock"),
        pytest.param(
            {"uv.lock": "", "pyproject.toml": "[tool.uv]\n"},
            "uv.lock",
            True,
            id="lock-first",
        ),
        pytest.param({"pyproject.toml": "[tool"}, "", False, id="malformed"),
        pytest.param({"pyproject.toml": b"x = '\xff'\n"}, "", False, id="not-utf8"),
        pytest.param({"pyproject.toml/x": ""}, "", False, id="a-folder"),
        pytest.param({"uv.lock/x": ""}, "", False, id="lock-folder"),
        pytest.param({"pyproject.toml": DEEP}, "", False, id="nested-too-deep"),
    ],
)
def test_uv_and_pyproject(tmp_path, files, uv, pyproject):
    found = facts(write(tmp_path, files))
    assert (found.uv, found.pyproject) == (uv, pyproject)


# The conf.py of the quickstart reads them again: test_quickstart_write.py.
GITMODULES = [
    pytest.param(None, (), id="none"),
    pytest.param(
        '[submodule "b"]\n\tpath = ext/b\n[submodule "a"]\n\turl = x\n'
        '[submodule "c"]\n\tPath = ext/100%\n',
        ("ext/b", "ext/100%"),
        id="file-order-without-path-and-percent",
    ),
    pytest.param("path = no section\n", (), id="no-section"),
    pytest.param('[submodule "a"]\n[submodule "a"]\n', (), id="twice"),
    pytest.param(
        b'[submodule "\xff"]\n\tpath = d\xc3\xa9p\n', ("d\xe9p",), id="other-bytes"
    ),
    pytest.param(
        '[submodule "a"]\n\tpath = ext/a ; a comment\n\tpath2 = x # too\n',
        ("ext/a",),
        id="comments",
    ),
    pytest.param(
        '[DEFAULT]\n\tpath = d\n[submodule "a"]\n\turl = x\n',
        ("d",),
        id="no-section-of-defaults",
    ),
    # Values as git reads them, as `git config --file` gives them.
    pytest.param(
        '[submodule "a"]\n\tpath = "ext/a # b"\n[submodule "b"]\n\tpath = "a;b"\n',
        ("ext/a # b", "a;b"),
        id="quoted-comment-characters",
    ),
    pytest.param(
        '[submodule "a"]\n\tpath = ext/\\"q\\"\\\\x\\t\n',
        ('ext/"q"\\x\t',),
        id="escapes",
    ),
    pytest.param(
        '[submodule "a"]\n\tpath = x"y z"w\t b  # c\n',
        ("xy zw\t b",),
        id="quotes-inside-and-inner-white-space",
    ),
    pytest.param(
        '[submodule "a"]\n\tpath = "" a#b\n', ("a",), id="comment-without-space"
    ),
    pytest.param(
        '[submodule "a"]\n\tpath = ext/a\n\t\t  more\n',
        ("ext/a",),
        id="an-indented-line-is-git-s-next-line",
    ),
    pytest.param('[submodule "a"]\n\tpath = "open\n', (), id="open-quote"),
    pytest.param(
        '[submodule "a"]\n\tpath =\n[submodule "b"]\n\tpath = ""\n',
        (),
        id="empty-paths",
    ),
    pytest.param('[submodule "a"]\n\tpath = bad\\q\n', (), id="bad-escape"),
    pytest.param(
        '[submodule "a"]\n\tpath = a\\\n\tb\n', (), id="goes-on-to-the-next-line"
    ),
]


@pytest.mark.parametrize(("text", "submodules"), GITMODULES)
def test_the_submodules(tmp_path, text, submodules):
    if text is not None:
        write(tmp_path, {".gitmodules": text})
    assert facts(tmp_path).submodules == submodules


# --- The MATLAB project path ------------------------------------------------


@pytest.mark.parametrize(
    ("text", "path"),
    [
        pytest.param(
            '[folders]\npath = ["./src/", "..\\\\other", "C:/abs", "/abs",'
            ' "tools\\\\x", "."]\n'
            '[project]\nstartup-files = ["src/up.m", "."]\n',
            ProjectPath(
                "matlab.toml",
                # The root first, though the file has it last.
                ("", "src", "tools/x"),
            ),
            id="relative-only",
        ),
        pytest.param('name = "x"\n', None, id="no-folders"),
        pytest.param("[x", None, id="malformed"),
        pytest.param('folders = "src"\nproject = 1\n', None, id="not-tables"),
        pytest.param(
            '[folders]\npath = ["z", 1, "a/b", "a", "z"]\n',
            ProjectPath("matlab.toml", ("", "z", "a/b", "a")),
            id="not-texts",
        ),
        pytest.param('[folders]\npath = ["../x"]\n', None, id="only-outside"),
        pytest.param(DEEP, None, id="nested-too-deep"),
    ],
)
def test_the_project_path_of_matlab_toml(tmp_path, text, path):
    write(tmp_path, {"matlab.toml": text})
    write(tmp_path, {"resources/project/a.xml": '<Info Ref="other" Type="Relative"/>'})
    assert facts(tmp_path).project_path == path


# What MATLAB R2026a writes for the path folders src and src/sub, a start-up
# and a shut-down file and a referenced project: one <Info> for each file in
# the multi-file layouts, all in Project.xml in the single-file one.
PRJ_FILES = {
    "EEtU/YBxV.xml": '<?xml version="1.0"?>\n<Info Ref="src" Type="Relative"/>\n',
    "EEtU/5sL8.xml": '<?xml version="1.0"?>\n<Info Ref="src/sub" Type="Relative"/>\n',
    "EEtU/5sL8p.xml": '<?xml version="1.0"?>\n<Info location="5f" type="Reference"/>\n',
    "KAXf/RAd2.xml": '<?xml version="1.0"?>\n<Info File="src/up.m" '
    'GroupUUID="default" Icon="" Name="up" Type="StartUp" Visible="0"/>\n',
    "KAXf/6Ypu.xml": '<?xml version="1.0"?>\n<Info File="src/down.m" '
    'GroupUUID="default" Icon="" Name="down" Type="Shutdown" Visible="0"/>\n',
    "U54h/U54h.xml": '<?xml version="1.0"?>\n<Info Ref="../Other" Type="Relative"/>\n',
}


@pytest.mark.parametrize("layout", ["multi-file", "single-file"])
def test_the_project_path_of_a_prj_project(tmp_path, layout):
    folder = tmp_path / "resources" / "project"
    if layout == "single-file":
        body = "".join(text.split("?>")[-1] for text in PRJ_FILES.values())
        write(folder, {"Project.xml": f'<project MetadataType="monolithic">{body}'})
    else:
        write(folder, PRJ_FILES)
    # A folder named like an XML file cannot be read, and a file of another
    # suffix is not read.
    (folder / "odd.xml").mkdir()
    write(folder, {"other.txt": '<Info Ref="txt" Type="Relative"/>'})
    path = facts(tmp_path).project_path
    assert path == ProjectPath("resources/project", ("src", "src/sub"))


def test_the_folders_of_a_prj_project_are_sorted_folder_by_folder(tmp_path):
    """As R2025b and later do: ``matlab-checks-22.md``, section 5."""
    folders = ["zeta", "beta", "Alpha.d", "Alpha-x", "Alpha/sub", "Alpha", "", "_u"]
    tags = {
        f"{n}.xml": f'<Info Ref="{folder}" Type="Relative"/>'
        for n, folder in enumerate([*folders, "AlphaZ", "Alpha b", "zeta"])
    }
    write(tmp_path / "resources" / "project", tags)
    path = facts(tmp_path).project_path
    assert path is not None
    assert path.folders == (
        *("", "Alpha", "Alpha/sub", "Alpha b", "Alpha-x", "Alpha.d", "AlphaZ"),
        *("_u", "beta", "zeta"),
    )


def test_the_tags_of_a_prj_project(tmp_path):
    write(
        tmp_path,
        {
            "resources/project/Root.type.ProjectPath/1.xml": (
                '<Info Ref="" Type="Relative"/>\n'
                '<Info Ref="a &amp; b" Type="Relative"/>\n'
                '<Info File="startup.m" Name="s" Type="StartUp"/>\n'
                '<Info File="bye.m" Type="Shutdown">\n'
                '<Info Type="Relative"/>\n<Info/>\n'
                '<Info File="x.m" Type="Other"/>\n'
                '<Information Ref="no" Type="Relative"/>'
            )
        },
    )
    assert facts(tmp_path).project_path == ProjectPath(
        "resources/project", ("", "a & b")
    )


@pytest.mark.parametrize(
    "files",
    [
        pytest.param({}, id="neither"),
        pytest.param({"resources/project/a.xml": "<Info/>"}, id="no-folder"),
        pytest.param({"resources/project.xml": "x"}, id="not-a-folder"),
        pytest.param({"matlab.toml/x": ""}, id="toml-a-folder"),
    ],
)
def test_no_project_path(tmp_path, files):
    assert facts(write(tmp_path, files)).project_path is None


@NEEDS_DENY
def test_a_matlab_toml_that_cannot_be_read_gives_no_project_path(tmp_path):
    write(tmp_path, {"matlab.toml": '[folders]\npath = ["src"]\n'})
    (tmp_path / "matlab.toml").chmod(0)
    try:
        assert facts(tmp_path).project_path is None
    finally:
        (tmp_path / "matlab.toml").chmod(0o644)


# --- How the package is installed --------------------------------------------


class FakeDistribution:
    """A distribution with the files and the version given."""

    def __init__(
        self, files: Mapping[str, str | bytes], version: object = "1.2.dev3+gabc"
    ):
        self.files = files
        self.version = version

    def read_text(self, name: str) -> str | None:
        """Return a file's text; bytes are decoded as importlib.metadata does."""
        text = self.files.get(name)
        return text.decode("utf-8") if isinstance(text, bytes) else text


# JSON that json.loads reads with a recursion deeper than any stack holds.
DEEP_JSON = "[" * 1_000_000 + "]" * 1_000_000


@pytest.mark.parametrize(
    ("direct_url", "form", "requirement"),
    [
        pytest.param(None, "version", f"{DISTRIBUTION}>=1.2.dev3", id="index"),
        pytest.param(
            {
                "url": "https://github.com/o/r",
                "vcs_info": {"vcs": "git", "commit_id": "abc"},
            },
            "vcs",
            f"{DISTRIBUTION} @ git+https://github.com/o/r@abc",
            id="vcs",
        ),
        pytest.param(
            {"url": "https://github.com/o/r", "vcs_info": {"vcs": "git"}},
            "url",
            f"{DISTRIBUTION} @ https://github.com/o/r",
            id="vcs-without-commit",
        ),
        pytest.param(
            {"url": "https://example.org/x.whl", "archive_info": {}},
            "url",
            f"{DISTRIBUTION} @ https://example.org/x.whl",
            id="archive",
        ),
        pytest.param(
            {"url": "file:/tmp/src", "dir_info": {}},
            "url",
            f"{DISTRIBUTION} @ file:/tmp/src",
            id="folder",
        ),
        pytest.param(
            {"url": "file:/tmp/src", "dir_info": {"editable": "yes"}},
            "url",
            f"{DISTRIBUTION} @ file:/tmp/src",
            id="editable-not-true",
        ),
        pytest.param("{", "version", f"{DISTRIBUTION}>=1.2.dev3", id="malformed"),
        pytest.param([1], "version", f"{DISTRIBUTION}>=1.2.dev3", id="no-object"),
        pytest.param({"url": 1}, "version", f"{DISTRIBUTION}>=1.2.dev3", id="no-url"),
        pytest.param(b"\xff", "version", f"{DISTRIBUTION}>=1.2.dev3", id="not-utf8"),
        pytest.param(
            DEEP_JSON, "version", f"{DISTRIBUTION}>=1.2.dev3", id="nested-too-deep"
        ),
        pytest.param(
            {"url": "file://[", "dir_info": {"editable": True}},
            "url",
            f"{DISTRIBUTION} @ file://[",
            id="editable-url-urlparse-refuses",
        ),
    ],
)
def test_how_the_package_is_installed(monkeypatch, direct_url, form, requirement):
    files: dict[str, str | bytes] = {"INSTALLER": "uv"}
    if direct_url is not None:
        text = (
            direct_url
            if isinstance(direct_url, str | bytes)
            else json.dumps(direct_url)
        )
        files["direct_url.json"] = text
    found = [FakeDistribution(files)]
    monkeypatch.setattr(detect.metadata, "distributions", lambda **_: found)
    assert facts(Path("missing")).install == Install(form, requirement)


@pytest.mark.parametrize(
    ("url", "folder"),
    [
        pytest.param(Path(__file__).parent.as_uri(), Path(__file__).parent, id="here"),
        pytest.param(
            "file://localhost" + Path(__file__).parent.as_uri()[len("file://") :],
            Path(__file__).parent,
            id="localhost",
        ),
        pytest.param("file://server/share/x", Path("//server/share/x"), id="a-share"),
    ],
)
def test_an_editable_install_gives_its_folder(monkeypatch, url, folder):
    text = json.dumps({"url": url, "dir_info": {"editable": True}})
    found = [FakeDistribution({"direct_url.json": text})]
    monkeypatch.setattr(detect.metadata, "distributions", lambda **_: found)
    install = facts(Path("missing")).install
    assert install.form == "editable"
    assert Path(install.requirement) == folder


def test_an_editable_folder_that_is_no_local_path_is_a_url(monkeypatch):
    def url2pathname(path):
        raise URLError("not local")

    url = "file:/x"
    text = json.dumps({"url": url, "dir_info": {"editable": True}})
    found = [FakeDistribution({"direct_url.json": text})]
    monkeypatch.setattr(detect.metadata, "distributions", lambda **_: found)
    monkeypatch.setattr(detect, "url2pathname", url2pathname)
    assert facts(Path("missing")).install == Install("url", f"{DISTRIBUTION} @ {url}")


@pytest.mark.parametrize(
    ("installed", "requirement"),
    [
        pytest.param((False, True), f"{DISTRIBUTION}>=2", id="the-installed-one"),
        pytest.param((False,), f"{DISTRIBUTION}>=1", id="one-without-installer"),
        pytest.param((), DISTRIBUTION, id="none"),
    ],
)
def test_the_distribution_an_installer_made_is_taken(
    monkeypatch, installed, requirement
):
    found = [
        FakeDistribution({"INSTALLER": "uv"} if made else {}, str(number))
        for number, made in enumerate(installed, 1)
    ]
    monkeypatch.setattr(detect.metadata, "distributions", lambda **_: found)
    assert facts(Path("missing")).install.requirement == requirement


def test_a_distribution_without_a_version(monkeypatch):
    found = [FakeDistribution({}, None)]
    monkeypatch.setattr(detect.metadata, "distributions", lambda **_: found)
    assert facts(Path("missing")).install == Install("version", DISTRIBUTION)


def test_the_running_package_is_found():
    # Locally an editable install, in CI a wheel: either way it is found.
    assert facts(Path("missing")).install != Install("version", DISTRIBUTION)


@pytest.mark.parametrize("found", [True, False])
def test_myst_is_found_without_importing_it(monkeypatch, found):
    names = []

    def find_spec(name):
        names.append(name)
        return object() if found else None

    # For the module only: coverage calls importlib's own find_spec at any time.
    util = SimpleNamespace(find_spec=find_spec)
    monkeypatch.setattr(detect, "importlib", SimpleNamespace(util=util))
    assert facts(Path("missing")).myst is found
    assert names == ["myst_parser"]


@pytest.mark.parametrize(
    ("text", "result"),
    [
        pytest.param("R2024b", MatlabVersion(2024, "b"), id="a-version"),
        pytest.param(
            "r2024b", "must look like 'R2026a' or 'R2025b'; got 'r2024b'.", id="case"
        ),
        pytest.param(
            "R2019b",
            "R2019b is older than the oldest supported release R2024a.",
            id="older",
        ),
        pytest.param(
            "R2027a",
            "R2027a is newer than the newest supported release R2026b.",
            id="newer",
        ),
        pytest.param(2024, "must look like 'R2026a' or 'R2025b'; got 2024.", id="int"),
    ],
)
def test_matlab_version_is_namings(text, result):
    if isinstance(result, str):
        with pytest.raises(ValueError, match=result.replace("(", r"\(")) as raised:
            detect.matlab_version(text)
        assert str(raised.value) == result
    else:
        assert detect.matlab_version(text) == result


# --- The survey --------------------------------------------------------------


def function(name: str, *help_lines: str) -> str:
    """Return a function file with help lines below its declaration."""
    return "\n".join([f"function {name}", *help_lines, "end", ""])


@pytest.mark.parametrize(
    ("text", "headings"),
    [
        pytest.param("% Inputs:\nx = 1;\n", (("Inputs", 1),), id="no-code-above"),
        pytest.param(
            "function f\n%   Inputs ::  \nend\n", (("Inputs", 1),), id="two-colons"
        ),
        pytest.param(
            "x = 1;\n\n% Inputs:\n\nfunction f\nend\n", (), id="code-above-blank-below"
        ),
        pytest.param(
            "x = 1;\n% Inputs:\nfunction f\nend\n",
            (("Inputs", 1),),
            id="before-function",
        ),
        pytest.param(
            "classdef C\n\n  % Inputs:\nend\n", (("Inputs", 1),), id="after-classdef"
        ),
        pytest.param(
            "function f\nx = 1;\n% Inputs:\nend\n", (), id="nearest-code-is-not-it"
        ),
        pytest.param("function f\n%{\n% Inputs:\n%}\nend\n", (), id="block-comment"),
        pytest.param(
            "functions = 1;\n% Inputs:\nx = 1;\n", (), id="a-word-that-starts-so"
        ),
        pytest.param(
            "%% Inputs:\n%Outputs:\n", (("Inputs", 1), ("Outputs", 1)), id="percents"
        ),
        pytest.param(
            "% Inputs: x\n% Inputs\n% 1nputs:\n% Inputs:::\n% In.puts:\n", (), id="no"
        ),
        pytest.param(
            f"% A{'b' * 41}:\n% A{'b' * 40}:\n", (("A" + "b" * 40, 1),), id="length"
        ),
        pytest.param(
            "% Name-Value (pairs) / a&b_c:\n",
            (("Name-Value (pairs) / a&b_c", 1),),
            id="characters",
        ),
        pytest.param(
            "\ufeff% Inputs:\r\n% Outputs:\rx = 1;\r\n",
            (("Inputs", 1), ("Outputs", 1)),
            id="bom-and-line-ends",
        ),
        pytest.param("% Größe:\n% Inputs:\n", (("Inputs", 1),), id="ascii-labels"),
    ],
)
def test_the_headings_of_help_blocks(tmp_path, text, headings):
    found = survey(index_of(tmp_path, {"f.m": text}))
    assert found.headings == headings


def test_headings_are_counted_by_file_and_spelled_as_most_files_do(tmp_path):
    files = {
        "a.m": function("a", "% inputs:", "% INPUTS:", "% Returns:"),
        "b.m": function("b", "% Inputs:", "% Returns:"),
        "c.m": function("c", "% inputs:"),
        "d.m": function("d", "% inputs:", "% Zeta:"),
        "e.m": function("e", "% alpha:"),
    }
    found = survey(index_of(tmp_path, files))
    # inputs three times, Inputs and INPUTS once; in four files. A tie of
    # files is sorted by the folded label: alpha before Zeta.
    assert found.headings == (
        ("inputs", 4),
        ("Returns", 2),
        ("alpha", 1),
        ("Zeta", 1),
    )


def test_a_tie_of_spellings_takes_the_first_by_text(tmp_path):
    files = {"a.m": function("a", "% inputs:"), "b.m": function("b", "% Inputs:")}
    assert survey(index_of(tmp_path, files)).headings == (("Inputs", 2),)


@pytest.mark.parametrize(
    ("files", "legal"),
    [
        pytest.param(
            {"legal.m": "% LEGAL help.\n% (c) Copyright 2026\nx = 1;\n"},
            ("/legal.m:2",),
            id="in-the-first-block",
        ),
        pytest.param(
            {"first.m": "% Copyright 2026 starts the block.\nx = 1;\n"},
            (),
            id="the-first-line-of-a-block",
        ),
        pytest.param(
            {"late.m": "x = 1;\n% Help.\n% Copyright 2026, a comment\n"},
            (),
            id="not-help",
        ),
        pytest.param(
            {
                "f.m": function(
                    "f", "% F help.", "% LICENSE: MIT", "% Restrictions apply"
                ),
                "g.m": "% G.\n% See the licence.\n\nfunction g\n% G help.\n"
                "% copyright 2026\nend\n",
                "h.m": function("h", "% H help.", "% Copyrighted.", "% Licenses."),
                "r.m": function("r", "% R help.", "% Some restrictions apply."),
            },
            ("/f.m:3", "/g.m:2", "/r.m:3"),
            id="the-first-of-a-file-and-whole-words",
        ),
    ],
)
def test_the_copyright_lines_that_run_into_help(tmp_path, files, legal):
    assert survey(index_of(tmp_path, files)).legal == legal


def test_the_survey_reads_only_classified_text_files_once(tmp_path, monkeypatch):
    help_text = "% Inputs:\n% Copyright 2026\n"
    files = {
        "f.m": function("f", "% Inputs:", "% Copyright 2026"),
        "+pkg/g.m": function("g", "% Inputs:"),
        "nulbyte.m": function("nulbyte", "% Inputs:\0"),
        # Text that is no app: left out, never read.
        "Bad.mlapp": help_text,
        "App.mlapp": app(),
        "notes.md": help_text,
        "gadget.toy": "gadget\n% Inputs:\nfunction\n",
        "other.toy": "% Inputs:\n",
    }
    index = build(
        whole_project(write(tmp_path, files), sidecar_suffixes=(".md",)),
        FileTypes([MFileType(), MlappFileType(), Toy()]),
    )
    read = []
    original = Path.read_bytes

    def read_bytes(path):
        read.append(path.relative_to(tmp_path).as_posix())
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    found = survey(index)
    assert found == Survey((("Inputs", 3),), ("/f.m:3",))
    assert sorted(read) == ["+pkg/g.m", "App.mlapp", "f.m", "gadget.toy", "nulbyte.m"]


def test_a_file_gone_since_the_index_is_skipped(tmp_path):
    index = index_of(tmp_path, {"f.m": function("f", "% Inputs:"), "g.m": "% Gone:\n"})
    (tmp_path / "g.m").unlink()
    assert survey(index).headings == (("Inputs", 1),)


# --- The napoleon headings ---------------------------------------------------


def test_napoleon_s_own_sections_are_sphinx_s():
    docstring = pytest.importorskip("sphinx.ext.napoleon.docstring")
    assert sorted(docstring.GoogleDocstring("")._sections) == sorted(
        detect.NAPOLEON_SECTIONS
    )


@pytest.mark.parametrize(
    ("headings", "threshold", "expected"),
    [
        pytest.param(
            (
                ("Option", 23),
                ("Returns", 12),
                ("Name-Value Pairs", 12),
                ("Inputs", 10),
                ("Input", 2),
            ),
            10,
            Headings(
                (
                    ("Option", "params_style"),
                    ("Inputs", "params_style"),
                    ("Input", "Inputs"),
                ),
                (("Option", 23), ("Inputs", 10), ("Input", 2)),
                (("Returns", 12),),
                (("Name-Value Pairs", 12),),
                (),
            ),
            id="each-list",
        ),
        pytest.param(
            (("Option", 23), ("Inputs", 10), ("Input", 2)),
            100,
            Headings((), (), (), (), (("Option", 23), ("Inputs", 10), ("Input", 2))),
            id="above-every-count",
        ),
        pytest.param(
            (("Note x", 12), ("Note xs", 3), ("Rare", 1)),
            10,
            Headings(
                ("Note x", ("Note xs", "Note x")),
                (("Note x", 12), ("Note xs", 3)),
                (),
                (),
                (("Rare", 1),),
            ),
            id="a-plural-alias",
        ),
        pytest.param(
            (("Gains", 12), ("gain", 3), ("Gainss", 2), ("Gai", 1)),
            10,
            Headings(
                ("Gains", ("gain", "Gains"), ("Gainss", "Gains")),
                (("Gains", 12), ("gain", 3), ("Gainss", 2)),
                (),
                (),
                (("Gai", 1),),
            ),
            id="a-singular-alias",
        ),
        pytest.param(
            (("Inputs", 3), ("Input", 12)),
            10,
            Headings(
                (("Input", "params_style"),),
                (("Input", 12),),
                (),
                (),
                (("Inputs", 3),),
            ),
            id="an-alias-only-of-a-section-before-it",
        ),
        pytest.param(
            (
                ("Desirable properties of X", 1),
                ("Inputs and outputs", 1),
                ("Name-Value Arguments", 1),
                ("See it", 1),
                ("Algorithm", 1),
                ("One two three four", 1),
                ("The End", 1),
            ),
            10,
            Headings(
                (),
                (),
                (),
                (("Name-Value Arguments", 1),),
                (("Inputs and outputs", 1), ("Algorithm", 1), ("The End", 1)),
            ),
            id="sentences-are-in-no-list",
        ),
        pytest.param(
            (("Parameters", 30), ("Examples", 1), ("Parameter", 12)),
            10,
            Headings(
                ("Parameter",),
                (("Parameter", 12),),
                (("Parameters", 30), ("Examples", 1)),
                (),
                (),
            ),
            id="a-builtin-is-no-section-and-has-no-alias",
        ),
    ],
)
def test_napoleon_headings(headings, threshold, expected):
    assert napoleon_headings(Survey(headings, ()), threshold) == expected


@pytest.mark.parametrize(
    "label",
    [
        "input",
        "inputs",
        "output",
        "outputs",
        "option",
        "options",
        "input argument",
        "input arguments",
        "output argument",
        "output arguments",
        "Name Value",
        "name value pairs",
        "NAME VALUE ARGUMENTS",
    ],
)
def test_parameter_sections_take_params_style(label):
    sections = napoleon_headings(Survey(((label, 10),), ())).sections
    assert sections == ((label, "params_style"),)


@pytest.mark.parametrize(
    "label", ["inputss", "name value pair", "option list", "argument", "outputs x"]
)
def test_other_sections_are_their_spelling(label):
    assert napoleon_headings(Survey(((label, 10),), ())).sections == (label,)


@pytest.mark.parametrize(
    ("section", "literal"),
    [
        pytest.param("Inputs", '"Inputs"', id="text"),
        pytest.param(("Input", "Inputs"), '("Input", "Inputs")', id="alias"),
        pytest.param('Say "x" \\ é', '"Say \\"x\\" \\\\ é"', id="escapes-not-ascii"),
    ],
)
def test_section_literal(section, literal):
    assert section_literal(section) == literal
    assert eval(literal) == section


# --- The search path ----------------------------------------------------------

PATH_FILES = {
    name: function(Path(name).stem)
    for name in (
        "src/f.m",
        "src/+pkg/g.m",
        "src/resources/r.m",
        "data/x/d.m",
        "lib/a/o.m",
        "lib/a b/o.m",
        "nm/node_modules/o.m",
        "up.m",
        "private/q.m",
    )
}


@pytest.mark.parametrize(
    ("folders", "found", "left_out"),
    [
        pytest.param(
            ("", "src", "lib/a", "data"),
            ["/", "/src/", "/lib/a/", "/data/"],
            (),
            id="in-its-order",
        ),
        pytest.param(
            (
                *("src", "src/+pkg", "src/resources", "private", "gone", "up.m"),
                *("SRC/x", "nm/node_modules", ".hidden"),
            ),
            ["/src/"],
            (
                *("src/+pkg", "src/resources", "private", "gone", "up.m"),
                *("SRC/x", "nm/node_modules", ".hidden"),
            ),
            id="what-the-list-cannot-hold",
        ),
        pytest.param(
            None,
            ["/", "/data/x/", "/lib/a/", "/lib/a b/", "/src/"],
            (),
            id="without-one-as-genpath",
        ),
    ],
)
def test_search_path(tmp_path, folders, found, left_out):
    settings = ProjectSettings(write(tmp_path, PATH_FILES))
    path = None if folders is None else ProjectPath("matlab.toml", folders)
    result = search_path(settings, file_types(), path)
    assert [str(folder) for folder in result.folders] == found
    assert result.left_out == left_out
    assert result.source == ("" if path is None else "matlab.toml")
    assert search_path(ProjectSettings(None), file_types(), path) == SearchPath((), "")


# The folder src (or café in decomposed Unicode) and a matlab.toml that names
# it. Its project path is spelt as the index spells it: as the folder lists it,
# where the system finds a name under another case (`folds`), and in NFC. So the
# folder is on the search path when MATLAB finds it. A name that no system can
# list (a null) stays as written, and raises nothing.
NFD = "cafe\u0301"
WRITTEN_PATHS = [
    pytest.param("src", "SRC", True, "src", ["/src/"], id="case-on-a-folding-system"),
    pytest.param("src", "SRC", False, "SRC", [], id="case-on-a-system-that-keeps-it"),
    pytest.param(NFD, NFD, False, "caf\xe9", ["/caf\xe9/"], id="decomposed-unicode"),
    pytest.param("src", "gone/x", True, "gone/x", [], id="not-there"),
    pytest.param(
        "src", "bad\\u0000/nested", True, "bad\0/nested", [], id="a-null-in-a-name"
    ),
]


@pytest.mark.parametrize(("actual", "written", "folds", "path", "found"), WRITTEN_PATHS)
def test_a_project_path_is_spelt_as_the_index_spells_it(
    tmp_path, monkeypatch, actual, written, folds, path, found
):
    toml = f'[folders]\npath = ["{written}"]\n'
    write(tmp_path, {f"{actual}/f.m": function("f"), "matlab.toml": toml})

    def samefile(first, second):
        # The system's answer, the same on each system.
        if folds and str(first).casefold() == str(second).casefold():
            return True
        raise FileNotFoundError(first)

    monkeypatch.setattr(detect.os.path, "samefile", samefile)
    project = facts(tmp_path).project_path
    assert project == ProjectPath("matlab.toml", ("", path))
    result = search_path(ProjectSettings(tmp_path), file_types(), project)
    assert [str(folder) for folder in result.folders] == ["/", *found]


# --- The inventory -----------------------------------------------------------


def test_the_inventory_of_a_project(tmp_path):
    files = {
        "+a/+b/f.m": function("f"),
        "+a/plain/g.m": function("g"),
        "+a/@C/C.m": "classdef C\nmethods\nfunction m(obj)\nend\nend\nend\n",
        "+a/@C/m.m": function("m", "% A method file."),
        "@D/D.m": "classdef D\nend\n",
        "@D/m.m": function("m"),
        "bad-name.m": "x = 1;\n",
        "private/bad-name2.m": "x = 1;\n",
        "Contents.m": "% Help of the folder.\n",
        "sub/Contents.m": "% Help of the folder.\n",
        "latin.m": "% caf\xe9\n".encode("latin-1"),
        "one/h.m": function("h"),
        "two/h.m": function("h"),
        "thing.m": function("thing"),
        "thing.mlapp": app(),
        "Viewer.mlapp": b"no zip",
        "gadget.toy": "gadget\n",
        "one/gadget.toy": "gadget\n",
        "notes.toy": "no gadget\n",
        "guide.md": "# Guide\n",
    }
    types = FileTypes([MFileType(), MlappFileType(), Toy()])
    settings = whole_project(write(tmp_path, files), sidecar_suffixes=(".md",))
    index = build(settings, types)
    found = inventory(index, types)
    assert found.files == 19
    # The method files are functions; Contents.m and the files of scripts
    # are scripts; the app that is no zip and the toy file without a gadget
    # are left out.
    assert list(found.counts.items()) == [
        ("application", 1),
        ("class", 2),
        ("function", 7),
        ("gadget", 2),
        ("script", 5),
    ]
    assert (found.unreadable, found.left_out) == (0, 2)
    assert sum(found.counts.values()) + found.unreadable + found.left_out == 19
    assert (found.namespaces, found.sidecars) == (2, 1)
    # The two files of thing lie in one folder: the order of the path does not
    # change which one the name finds.
    assert found.shadowing == (
        ("gadget", "/gadget.toy", ("/one/gadget.toy",)),
        ("h", "/one/h.m", ("/two/h.m",)),
    )
    assert found.not_callable == ("/bad-name.m", "/private/bad-name2.m")
    assert found.encoding == ("/latin.m",)
    with pytest.raises(TypeError):
        found.counts["script"] = 0  # type: ignore[index] - read-only on purpose


@NEEDS_DENY
def test_a_file_that_cannot_be_read_is_no_duplicate(tmp_path):
    # CH-QSTART-06, CHF-45 and CHF-46: neither file is counted by its type.
    write(tmp_path, {"thing.m": function("thing"), "thing.mlapp": app()})
    write(tmp_path, {"Locked.mlapp": app(), "other.m": function("other")})
    for name in ("thing.m", "Locked.mlapp"):
        (tmp_path / name).chmod(0)
    try:
        found = inventory(build(whole_project(tmp_path), file_types()), file_types())
    finally:
        for name in ("thing.m", "Locked.mlapp"):
            (tmp_path / name).chmod(0o644)
    assert (found.files, found.unreadable, found.left_out) == (4, 2, 0)
    assert dict(found.counts) == {"application": 1, "function": 1}
    assert found.shadowing == ()


STAMP = Stamp(0, 0)


def record(text: str, **fields) -> FileRecord:
    """Return the record of a classified, listed function with its name."""
    *folders, name = text.split("/")
    reference = PathReference(tuple(folders), name)
    stem = reference.stem
    defaults = {
        "object_type": "function",
        "listed": True,
        "matlab_name": stem,
        "callable": True,
    }
    return FileRecord(reference, Path(text), STAMP, **{**defaults, **fields})


@pytest.mark.parametrize(
    ("records", "unreadable", "left_out", "shadowing"),
    [
        pytest.param(
            [record("a/x.m"), record("b/x.m")],
            0,
            0,
            (("x", "/a/x.m", ("/b/x.m",)),),
            id="two-folders",
        ),
        pytest.param(
            [record("b/x.m"), record("a/x.m"), record("x.m")],
            0,
            0,
            (("x", "/x.m", ("/a/x.m", "/b/x.m")),),
            id="three-folders",
        ),
        pytest.param(
            [
                record("a/x.m"),
                record("a/@x/x.m", object_type="class", member_separator="."),
            ],
            0,
            0,
            (),
            id="one-folder",
        ),
        pytest.param([record("a/x.m"), record("c/x.m")], 0, 0, (), id="off-the-path"),
        pytest.param(
            [record("a/x.m"), record("b/private/x.m")], 0, 0, (), id="private"
        ),
        pytest.param(
            [record("a/x.m"), record("b/x.m", object_type=None, unreadable=True)],
            1,
            0,
            (),
            id="unreadable",
        ),
        pytest.param(
            [record("a/x.m"), record("b/x.m", object_type=None, refused=True)],
            0,
            1,
            (),
            id="left-out",
        ),
        pytest.param(
            [record("a/x.m"), record("b/x.m", listed=False)], 0, 0, (), id="not-listed"
        ),
        pytest.param(
            [record("a/x.m"), record("b/x.m", matlab_name=None)],
            0,
            0,
            (),
            id="no-name",
        ),
        pytest.param(
            [
                record("a/x.m"),
                record("@C/C.m", object_type="class", member_separator="."),
                record("@C/x.m", method_of=PathReference(("@C",), "C.m")),
            ],
            0,
            0,
            (),
            id="a-method-file",
        ),
    ],
)
def test_which_names_depend_on_the_order(records, unreadable, left_out, shadowing):
    # c/ is a folder of the project that is not on the search path.
    path = (ROOT, ROOT.with_folder("a"), ROOT.with_folder("b"))
    index = ProjectIndex(
        ProjectSettings(None, search_path=path),
        {each.reference: each for each in records},
        {},
        {},
        {},
    )
    found = inventory(index, file_types())
    assert (found.unreadable, found.left_out, found.shadowing) == (
        unreadable,
        left_out,
        shadowing,
    )
    assert sum(found.counts.values()) + found.unreadable + found.left_out == len(
        records
    )


def test_the_lists_of_files_to_look_at(tmp_path):
    def warned(subtype: str) -> tuple[ProjectWarning, ...]:
        return (ProjectWarning(subtype, "x"),)

    records = [
        record("z.m", callable=False),
        # Not callable.
        record("a.m", callable=False, name_warnings=warned("not_callable")),
        # A file MATLAB reads by name, and one without a classification.
        record("r.m", callable=False, listed=False),
        record("n.m", callable=False, object_type=None),
        record("c.m", warnings=warned("encoding")),
        record("d.m", name_warnings=warned("encoding")),
        replace(record("e.m"), warnings=(*warned("other"), *warned("encoding"))),
    ]
    index = ProjectIndex(
        ProjectSettings(None), {each.reference: each for each in records}, {}, {}, {}
    )
    found = inventory(index, file_types())
    assert (found.not_callable, found.encoding) == (("/a.m", "/z.m"), ("/c.m", "/e.m"))


@pytest.mark.parametrize(
    ("order", "in_c", "chosen", "shadowed"),
    [
        ("ca", "c/@f/f.m", "/c/f.m", ("/c/@f/f.m", "/a/f.m")),
        ("ac", "c/@f/f.m", "/a/f.m", ("/c/f.m", "/c/@f/f.m")),
        # The index lists c/f.m first; the kind of file puts the app first.
        ("ca", "c/f.mlapp", "/c/f.mlapp", ("/c/f.m", "/a/f.m")),
        ("ac", "c/f.mlapp", "/a/f.m", ("/c/f.mlapp", "/c/f.m")),
    ],
)
def test_the_chosen_file_is_the_one_the_lookup_finds(
    tmp_path, order, in_c, chosen, shadowed
):
    # Within c/ the kind of file decides the order, beside c/f.m a class
    # folder or an app; b/ is off the path, so the name never finds b/f.m.
    # Changing the order of the folders changes the file found.
    code: dict[str, str | bytes] = {f"{folder}/f.m": function("f") for folder in "abc"}
    code[in_c] = app() if in_c.endswith(".mlapp") else "classdef f\nend\n"
    settings = ProjectSettings(
        write(tmp_path, code),
        search_path=tuple(ROOT.with_folder(folder) for folder in order),
        off_path_folders=(ROOT.with_folder("b"),),
    )
    index = build(settings, file_types())
    found = inventory(index, file_types())
    assert found.shadowing == (("f", chosen, shadowed),)
    looked_up = resolve(index.names(file_types()), "f", Context())
    assert isinstance(looked_up, Found)
    assert str(looked_up.entry.reference) == chosen


# --- The theme ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("pages", "theme"),
    [(0, "furo"), (43, "furo"), (50, "furo"), (51, "shibuya"), (3872, "shibuya")],
)
def test_suggested_theme(pages, theme):
    assert suggested_theme(pages) == theme
    assert detect.LARGE_PROJECT_PAGES == 50
    assert (detect.DEFAULT_THEME, detect.LARGE_PROJECT_THEME) == ("furo", "shibuya")


# --- What the module promises of itself ------------------------------------


def test_the_same_folder_and_index_give_equal_results(tmp_path):
    files = {**PATH_FILES, "matlab.toml": '[folders]\npath = ["src"]\n'}
    write(tmp_path, files)
    index = build(whole_project(tmp_path), file_types())
    first, second = facts(tmp_path), facts(tmp_path)
    assert first == second
    assert survey(index) == survey(index)
    assert inventory(index, file_types()) == inventory(index, file_types())
    settings = ProjectSettings(tmp_path)
    assert search_path(settings, file_types(), first.project_path) == search_path(
        settings, file_types(), second.project_path
    )


def test_the_module_names_no_file_type_and_runs_nothing():
    source = Path(detect.__file__).read_text(encoding="utf-8")
    for word in ("subprocess", "logging", '".m"', '".mlapp"', "filetypes", "sphinx."):
        assert word not in source
