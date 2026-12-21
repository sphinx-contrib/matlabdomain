"""Tests of `skills.command` and of the skill folders it ships.

Most tests run the command on a folder of made-up skills, which replaces the
package's own; the tests of the shipped skills read the real folders. The
scripts of a skill are loaded from their files, as an agent runs them: no
module of the package imports them.
"""

import contextlib
import importlib.util
import io
import os
import runpy
import shutil
import stat
import subprocess
import sys
import zlib
from pathlib import Path
from types import ModuleType

import pytest

from sphinxcontrib.matlab.command import EXIT_OK, EXIT_PROBLEMS, EXIT_USAGE
from sphinxcontrib.matlab.owned_files import is_link
from sphinxcontrib.matlab.package_version import version
from sphinxcontrib.matlab.skills import command

PACKAGE = Path(command.__file__).parent
SHIPPED = sorted(path.parent for path in PACKAGE.glob("*/SKILL.md"))
GROUP_WARNINGS = PACKAGE / "setting-up-a-project" / "scripts" / "group_warnings.py"
LONG = (
    "Set up Sphinx documentation with sphinxcontrib-matlabdomain, the "
    "scmd quickstart command and the matlab-api-check builder, step by step."
)


def write_skill(root: Path, name: str, description: str = "A skill.") -> Path:
    folder = root / name
    (folder / "scripts").mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n\n# {name}\n",
        encoding="utf-8",
    )
    (folder / "scripts" / "run.py").write_bytes(b"print('run')\r\n")
    return folder


@pytest.fixture
def made_up(tmp_path, monkeypatch):
    """Two skills, ``alpha`` and ``beta``, in place of the package's own."""
    root = tmp_path / "package"
    write_skill(root, "beta", LONG)
    write_skill(root, "alpha")
    (root / "__pycache__").mkdir()
    (root / "not-a-skill").mkdir()
    (root / "command.md").write_text("A spec.\n", encoding="utf-8")
    monkeypatch.setattr(command, "_package_root", lambda: root)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    return root


def files(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in folder.rglob("*")
        if path.is_file()
    }


def run(argv: list[str]) -> int:
    return command.main(argv)


def usage_error(argv: list[str]) -> int:
    with pytest.raises(SystemExit) as stop:
        command.main(argv)
    code = stop.value.code
    assert isinstance(code, int)
    return code


# --- Which skills there are ---------------------------------------------------


@pytest.mark.parametrize(
    ("text", "description"),
    [
        pytest.param("---\ndescription: x y\n---\n", "x y", id="plain"),
        pytest.param("---\nname: a\n description :  x \n---\n", "x", id="spaces"),
        pytest.param("---\ndescription: a: b\n---\n", "a: b", id="colon"),
        pytest.param("---\nname: a\n---\ndescription: x\n", "", id="after-the-end"),
        pytest.param("---\ndescription: x\n", "", id="never-closed"),
        pytest.param("# Title\ndescription: x\n", "", id="no-front-matter"),
        pytest.param("", "", id="empty"),
        pytest.param("﻿---\ndescription: x\n---\n", "x", id="byte-order-mark"),
    ],
)
def test_the_description_is_the_line_of_the_front_matter(tmp_path, text, description):
    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "SKILL.md").write_text(text, encoding="utf-8")
    assert command._skills(tmp_path) == {"s": description}


def test_a_skill_is_a_folder_with_a_skill_md_in_the_order_of_the_names(made_up):
    assert list(command._skills(made_up)) == ["alpha", "beta"]


def test_the_package_s_skills_are_its_folders_with_a_skill_md():
    assert list(command._skills(command._package_root())) == [
        path.name for path in SHIPPED
    ]
    assert {"migrating-from-0x", "setting-up-a-project"} <= set(
        command._skills(command._package_root())
    )


# --- list ---------------------------------------------------------------------


def test_list_prints_each_name_and_its_description_wrapped(made_up, capsys):
    assert run(["list"]) == EXIT_OK
    assert capsys.readouterr().out == (
        "alpha\n"
        "    A skill.\n"
        "beta\n"
        "    Set up Sphinx documentation with sphinxcontrib-matlabdomain, the scmd\n"
        "    quickstart command and the matlab-api-check builder, step by step.\n"
    )


def test_a_line_of_list_breaks_only_at_a_space(made_up, capsys):
    word = "-".join(["matlab"] * 15)
    shutil.rmtree(made_up / "beta")
    write_skill(made_up, "beta", f"short {word} and-a-name-with-hyphens " * 3)
    run(["list"])
    lines = capsys.readouterr().out.splitlines()
    assert f"    {word}" in lines
    for line in lines:
        assert len(line) <= command._WIDTH or " " not in line.strip()
        assert not line.endswith("-")


def test_list_of_the_shipped_skills_keeps_every_line_to_79_columns(capsys):
    assert run(["list"]) == EXIT_OK
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "migrating-from-0x"
    assert all(len(line) <= command._WIDTH for line in lines)
    assert any("sphinxcontrib-matlabdomain" in line for line in lines)
    assert any("matlab-api-check" in line for line in lines)


# --- install ------------------------------------------------------------------


def test_install_copies_the_skill_folder_and_prints_one_line(made_up, capsys):
    assert run(["install", "alpha", "beta", "alpha", "-d", "skills"]) == EXIT_OK
    assert capsys.readouterr().out == (
        "Installed alpha in skills/alpha.\nInstalled beta in skills/beta.\n"
    )
    for name in ("alpha", "beta"):
        assert files(Path("skills", name)) == files(made_up / name)
    assert sorted(os.listdir("skills")) == ["alpha", "beta"]


def test_install_without_a_name_copies_every_skill_to_the_default_folder(
    made_up, capsys
):
    assert run(["install"]) == EXIT_OK
    assert capsys.readouterr().out == (
        "Installed alpha in .github/skills/alpha.\n"
        "Installed beta in .github/skills/beta.\n"
    )
    assert sorted(os.listdir(".github/skills")) == ["alpha", "beta"]


def test_install_leaves_out_pycache_folders(made_up):
    cache = made_up / "alpha" / "scripts" / "__pycache__"
    cache.mkdir()
    (cache / "run.cpython-311.pyc").write_bytes(b"\0")
    run(["install", "alpha", "-d", "skills"])
    assert sorted(files(Path("skills", "alpha"))) == ["SKILL.md", "scripts/run.py"]


def test_install_prints_paths_with_a_slash_on_every_system(made_up, capsys):
    run(["install", "alpha", "-d", str(Path("a", "b"))])
    assert capsys.readouterr().out == "Installed alpha in a/b/alpha.\n"
    assert Path("a", "b", "alpha", "SKILL.md").is_file()


def test_install_escapes_what_the_encoding_of_stdout_cannot_hold(made_up, monkeypatch):
    # A redirected stdout of Windows has the system's code page.
    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    assert run(["install", "alpha", "-d", "api-資料"]) == EXIT_OK
    stream.flush()
    assert stream.buffer.getvalue() == (  # type: ignore[attr-defined]
        b"Installed alpha in api-\\u8cc7\\u6599/alpha.\r\n"
        if os.linesep == "\r\n"
        else b"Installed alpha in api-\\u8cc7\\u6599/alpha.\n"
    )
    assert Path("api-資料", "alpha", "SKILL.md").is_file()


def test_an_unknown_name_is_a_usage_error_and_nothing_is_copied(made_up, capsys):
    assert usage_error(["install", "nope", "alpha", "nada", "nope"]) == EXIT_USAGE
    assert capsys.readouterr().err == (
        "usage: scmd skills install [-h] [-d DIR] [-f] [NAME ...]\n"
        "scmd skills install: error: unknown skill nope, nada "
        "(the skills: alpha, beta)\n"
    )
    assert not Path(".github").exists()


@pytest.mark.parametrize("force", [[], ["-f"]])
def test_a_dir_that_is_no_folder_is_an_error_and_nothing_is_copied(
    made_up, capsys, force
):
    Path("skills").write_text("a file\n", encoding="utf-8")
    assert run(["install", "-d", "skills", *force]) == EXIT_USAGE
    assert capsys.readouterr().err == (
        "scmd skills install: error: DIR 'skills' is not a folder.\n"
    )
    assert Path("skills").read_text(encoding="utf-8") == "a file\n"


def make_link(target: Path, link: Path, kind: str) -> None:
    if kind == "junction":
        # A junction needs no right of its own, unlike a symbolic link.
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            check=True,
            capture_output=True,
        )
        return
    try:
        link.symlink_to(target, target_is_directory=target.is_dir())
    except OSError:  # pragma: no cover - Windows without the right to make links
        pytest.skip("this system makes no symbolic links")


KINDS = [
    "folder",
    "file",
    "link",
    "broken-link",
    pytest.param(
        "junction",
        marks=pytest.mark.skipif(os.name != "nt", reason="needs a Windows junction"),
    ),
]


@pytest.mark.parametrize("kind", KINDS)
def test_anything_at_dir_name_stops_the_run_without_force(made_up, capsys, kind):
    Path("skills").mkdir()
    there = Path("skills", "beta")
    elsewhere = Path("elsewhere")
    elsewhere.mkdir()
    if kind == "folder":
        there.mkdir()
    elif kind == "file":
        there.write_text("mine\n", encoding="utf-8")
    else:
        make_link(elsewhere if kind != "broken-link" else Path("gone"), there, kind)
    assert run(["install", "-d", "skills"]) == EXIT_PROBLEMS
    out, err = capsys.readouterr()
    assert out == ""
    assert err == (
        "scmd skills install: error: skills/beta exists\n"
        "Nothing copied; --force replaces them.\n"
    )
    assert os.listdir("skills") == ["beta"]
    assert os.path.lexists(there)


def test_each_name_that_exists_is_reported(made_up, capsys):
    Path("skills", "alpha").mkdir(parents=True)
    Path("skills", "beta").mkdir()
    assert run(["install", "beta", "alpha", "-d", "skills"]) == EXIT_PROBLEMS
    assert capsys.readouterr().err.splitlines() == [
        "scmd skills install: error: skills/beta exists",
        "scmd skills install: error: skills/alpha exists",
        "Nothing copied; --force replaces them.",
    ]


@pytest.mark.parametrize("kind", KINDS)
def test_force_replaces_only_dir_name_and_never_follows_a_link(made_up, capsys, kind):
    skills = Path("skills")
    skills.mkdir()
    (skills / "mine.txt").write_text("mine\n", encoding="utf-8")
    there = skills / "beta"
    elsewhere = Path("elsewhere")
    elsewhere.mkdir()
    (elsewhere / "keep.txt").write_bytes(b"keep\n")
    if kind == "folder":
        (there / "old").mkdir(parents=True)
        (there / "old" / "stale.txt").write_text("old\n", encoding="utf-8")
    elif kind == "file":
        there.write_text("old\n", encoding="utf-8")
    else:
        make_link(elsewhere if kind != "broken-link" else Path("gone"), there, kind)
    assert run(["install", "-d", "skills", "-f"]) == EXIT_OK
    assert capsys.readouterr().out == (
        "Installed alpha in skills/alpha.\nInstalled beta in skills/beta.\n"
    )
    assert not there.is_symlink()
    assert not is_link(os.lstat(there))
    assert files(there) == files(made_up / "beta")
    assert sorted(os.listdir(skills)) == ["alpha", "beta", "mine.txt"]
    assert files(elsewhere) == {"keep.txt": b"keep\n"}


def test_a_copy_that_fails_is_one_error_line_and_what_was_copied_stays(
    made_up, capsys, monkeypatch
):
    copy = shutil.copytree

    def copy_alpha_only(source, target, *args, **options):
        if Path(target).name == "beta":
            raise OSError(13, "Permission\ndenied")
        return copy(source, target, *args, **options)

    monkeypatch.setattr(shutil, "copytree", copy_alpha_only)
    assert run(["install", "-d", "skills"]) == EXIT_PROBLEMS
    out, err = capsys.readouterr()
    assert out == "Installed alpha in skills/alpha.\n"
    assert err == (
        "scmd skills install: error: cannot copy beta to skills/beta "
        "(Permission denied).\n"
    )
    assert os.listdir("skills") == ["alpha"]


def test_a_folder_above_dir_that_is_a_file_fails_the_copy(made_up, capsys):
    Path("top").write_text("a file\n", encoding="utf-8")
    assert run(["install", "alpha", "-d", "top/skills"]) == EXIT_PROBLEMS
    err = capsys.readouterr().err
    assert err.startswith(
        "scmd skills install: error: cannot copy alpha to top/skills/alpha ("
    )
    assert err.count("\n") == 1
    assert Path("top").read_text(encoding="utf-8") == "a file\n"


@pytest.mark.parametrize(
    ("argv", "line"),
    [
        pytest.param(
            ["install", "a\nb", "-d", "skills"],
            "scmd skills install: error: unknown skill a b (the skills: alpha, beta)",
            id="unknown-name",
        ),
        pytest.param(
            ["install", "-d", "sk\nills"],
            "scmd skills install: error: DIR 'sk ills' is not a folder.",
            id="dir-no-folder",
        ),
        pytest.param(
            ["install", "alpha", "-d", "sk\nills/x"],
            "scmd skills install: error: cannot copy alpha to sk ills/x/alpha (",
            id="copy-fails",
        ),
    ],
)
@pytest.mark.skipif(os.name == "nt", reason="Windows allows no line break in a name")
def test_a_line_break_in_a_name_or_dir_leaves_the_error_on_one_line(
    made_up, capsys, argv, line
):
    Path("sk\nills").write_text("a file\n", encoding="utf-8")
    with pytest.raises(SystemExit) if argv[1] == "a\nb" else contextlib.nullcontext():
        run(argv)
    err = capsys.readouterr().err
    assert err.splitlines()[-1].startswith(line)
    assert err.count("\n") == (2 if argv[1] == "a\nb" else 1)


@pytest.mark.parametrize(
    ("patched", "error", "reason"),
    [
        pytest.param(
            "copy2",
            PermissionError(13, "Permission denied", "C:\\skills\\alpha\\a.txt"),
            "Permission denied",
            id="a-file",
        ),
        pytest.param(
            "copytree",
            shutil.Error([("a\\b", "c\\d", "[WinError 5] x: 'a\\\\b'")] * 2),
            "2 of its files or folders could not be copied",
            id="copytree-collects",
        ),
        pytest.param(
            "copytree",
            OSError("no system message"),
            "no system message",
            id="no-message",
        ),
    ],
)
def test_a_copy_that_fails_gives_the_system_s_message_and_no_path(
    made_up, capsys, monkeypatch, patched, error, reason
):
    def refuse(*args, **options):
        raise error

    monkeypatch.setattr(shutil, patched, refuse)
    assert run(["install", "alpha", "-d", "skills"]) == EXIT_PROBLEMS
    err = capsys.readouterr().err
    assert err == (
        f"scmd skills install: error: cannot copy alpha to skills/alpha ({reason}).\n"
    )
    assert "\\" not in err


# --- The command line ---------------------------------------------------------


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        pytest.param([], "the following arguments are required: COMMAND", id="none"),
        pytest.param(["nope"], "argument COMMAND: invalid choice: 'nope'", id="bad"),
        pytest.param(["li"], "argument COMMAND: invalid choice: 'li'", id="short"),
        pytest.param(["install", "--de", "x"], "unrecognized arguments", id="abbr"),
        pytest.param(["list", "x"], "unrecognized arguments: x", id="list-name"),
        pytest.param(
            ["install", "--bad\nflag"],
            "unrecognized arguments: --bad flag",
            id="line-break",
        ),
    ],
)
def test_a_bad_command_line_is_argparse_s_usage_error(made_up, capsys, argv, message):
    assert usage_error(argv) == EXIT_USAGE
    err = capsys.readouterr().err
    assert err.startswith("usage: scmd skills")
    assert message in err.splitlines()[-1]


@pytest.mark.parametrize("flag", ["-V", "--version"])
def test_the_version_line(capsys, flag):
    assert usage_error([flag]) == EXIT_OK
    assert capsys.readouterr().out == f"scmd skills {version()}\n"


@pytest.mark.parametrize(
    ("argv", "usage"),
    [
        ([], "usage: scmd skills [-h] [-V] COMMAND ...\n"),
        (["list"], "usage: scmd skills list [-h]\n"),
        (["install"], "usage: scmd skills install [-h] [-d DIR] [-f] [NAME ...]\n"),
    ],
)
@pytest.mark.parametrize(
    "colour",
    [
        {"NO_COLOR": "1"},
        {"PYTHON_COLORS": "1"},
        {"FORCE_COLOR": "1"},
    ],
)
def test_the_help_has_its_usage_line_and_no_colour_code(
    capsys, monkeypatch, argv, usage, colour
):
    for name in ("NO_COLOR", "PYTHON_COLORS", "FORCE_COLOR"):
        monkeypatch.delenv(name, raising=False)
    for name, value in colour.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("COLUMNS", "80")
    assert usage_error([*argv, "-h"]) == EXIT_OK
    out = capsys.readouterr().out
    assert out.startswith(usage)
    assert "\x1b" not in out
    if argv == ["install"]:
        assert ".github/skills" in out
        assert ".claude/skills" in out
        assert ".agents/skills" in out


# --- The shipped skill folders ------------------------------------------------


@pytest.mark.parametrize("folder", SHIPPED, ids=[path.name for path in SHIPPED])
def test_the_front_matter_names_the_folder_and_has_one_line_of_description(folder):
    lines = (folder / "SKILL.md").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "---"
    header = dict(line.split(": ", 1) for line in lines[1 : lines.index("---", 1)])
    assert header["name"] == folder.name
    description = header["description"]
    assert 1 <= len(description) <= 1024
    # YAML reads a plain value with ": " in it as a mapping.
    assert ": " not in description
    assert command._skills(PACKAGE)[folder.name] == description


@pytest.mark.parametrize("folder", SHIPPED, ids=[path.name for path in SHIPPED])
def test_a_skill_names_only_scripts_of_its_own_folder(folder):
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    scripts = {path.name for path in (folder / "scripts").glob("*.py")}
    named = {
        word.rsplit("/", 1)[-1].strip("`")
        for word in text.split()
        if word.strip("`").endswith(".py") and "scripts/" in word
    }
    assert named <= scripts
    for name in named:
        assert f"{folder.name}/scripts/{name}" in text


def test_scripts_of_one_name_are_the_same_file_in_every_skill():
    seen: dict[str, bytes] = {}
    for script in sorted(PACKAGE.glob("*/scripts/*.py")):
        assert seen.setdefault(script.name, script.read_bytes()) == (
            script.read_bytes()
        ), script


def test_no_script_imports_the_package():
    for script in PACKAGE.glob("*/scripts/*.py"):
        assert "sphinxcontrib" not in script.read_text(encoding="utf-8").replace(
            "sphinxcontrib-matlabdomain", ""
        )


# --- group_warnings.py ----------------------------------------------------------


# A docutils message can hold the lines it is about, with its type at the end
# of its last line; a blank line ends the file.
WARNINGS = """\
Traceback (most recent call last):
/p/src/a.m:1: WARNING: [sphinxcontrib-matlabdomain] a is not callable [mat.not_callable]
/p/src/b.m:1: WARNING: [sphinxcontrib-matlabdomain] b is not callable [mat.not_callable]
/p/docs/index.rst:4: WARNING: py:class reference target not found: 'Foo' [ref.class]
/p/src/c.m:docstring of c:2: ERROR: Unexpected indentation. [docutils]
/p/docs/index.rst:7: ERROR: Unknown directive type "unknown".

.. unknown:: a sample [docutils]
/p/docs/x.rst:1: WARNING: undefined label: 'one'
/p/docs/y.rst:2: WARNING: undefined label: "two"
WARNING: no location, café and 資料

"""


def group_warnings(argv: list[str]) -> int:
    old = sys.argv
    sys.argv = [str(GROUP_WARNINGS), *argv]
    try:
        runpy.run_path(str(GROUP_WARNINGS), run_name="__main__")
    except SystemExit as stop:
        code = stop.code
        assert isinstance(code, int)
        return code
    finally:
        sys.argv = old
    raise AssertionError("the script did not exit")  # pragma: no cover


def test_group_warnings_groups_by_type_then_by_message(tmp_path, capsys):
    file = tmp_path / "warnings.txt"
    file.write_text(WARNINGS, encoding="utf-8")
    assert group_warnings([str(file), "--show", "1"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[:2] == [
        "     2  WARNING: mat.not_callable",
        "          /p/src/a.m:1: WARNING: [sphinxcontrib-matlabdomain] a is not "
        "callable [mat.not_callable]",
    ]
    assert "     2  WARNING: undefined label: <x>" in out
    assert "     1  WARNING: ref.class" in out
    assert "     2  ERROR: docutils" in out
    assert "     1  WARNING: no location, café and 資料" in out
    assert out[-1] == "8 warning(s) in 5 group(s); 1 other line(s)"


def test_group_warnings_shows_three_examples_by_default(tmp_path, capsys):
    file = tmp_path / "warnings.txt"
    file.write_text("WARNING: same\n" * 5, encoding="utf-8")
    assert group_warnings([str(file)]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[:4] == ["     5  WARNING: same", *["          WARNING: same"] * 3]


def test_group_warnings_escapes_what_stdout_cannot_hold(tmp_path, monkeypatch):
    file = tmp_path / "warnings.txt"
    file.write_bytes("WARNING: 資\n".encode() + b"WARNING: \xff\n")
    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    assert group_warnings([str(file)]) == 0
    stream.flush()
    assert b"WARNING: \\u8cc7" in stream.buffer.getvalue()  # type: ignore[attr-defined]
    assert b"WARNING: \\ufffd" in stream.buffer.getvalue()  # type: ignore[attr-defined]


def test_group_warnings_of_a_missing_file_is_a_usage_error(tmp_path, capsys):
    assert group_warnings([str(tmp_path / "none.txt")]) == 2
    err = capsys.readouterr().err
    assert "error: cannot read" in err
    assert "Traceback" not in err


def test_group_warnings_loaded_as_a_module_runs_nothing(capsys):
    script = runpy.run_path(str(GROUP_WARNINGS), run_name="group_warnings")
    assert capsys.readouterr().out == ""
    groups, examples, other = script["group"](["x", "WARNING: x", "y"], 0)
    assert (dict(groups), examples, other) == ({"WARNING: x": 1}, {"WARNING: x": []}, 1)


@pytest.mark.parametrize("colour", ["PYTHON_COLORS", "FORCE_COLOR"])
def test_group_warnings_prints_no_colour_code(tmp_path, capsys, monkeypatch, colour):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv(colour, "1")
    assert group_warnings([str(tmp_path / "none.txt")]) == 2
    assert "\x1b" not in capsys.readouterr().err


# --- the scripts of migrating-from-0x -------------------------------------------

MIGRATING = PACKAGE / "migrating-from-0x" / "scripts"


def load_script(name: str) -> ModuleType:
    """Load a script of ``migrating-from-0x`` as a module, as no package does."""
    spec = importlib.util.spec_from_file_location(name, MIGRATING / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_script(name: str, argv: list[str]) -> int:
    """Run a script of ``migrating-from-0x`` as ``python <script>`` does."""
    old = sys.argv
    sys.argv = [str(MIGRATING / f"{name}.py"), *argv]
    try:
        runpy.run_path(str(MIGRATING / f"{name}.py"), run_name="__main__")
    except SystemExit as stop:
        code = stop.code
        assert isinstance(code, int)
        return code
    finally:
        sys.argv = old
    raise AssertionError("the script did not exit")  # pragma: no cover


REWRITE = load_script("rewrite_pages")
INVENTORIES = load_script("compare_inventories")
HELP_ABOVE = load_script("find_help_before_declaration")

#: A 0.x project: a plain folder target/ with namespaces, a nested namespace,
#: a class folder with a method file, a namespace at the root, and a
#: function and an app of one name at the root and in the folder other/.
OLD_SOURCES = [
    "target/f.m",
    "target/app.mlapp",
    "target/+pkg/g.m",
    "target/+pkg/+sub/s.m",
    "target/@Cls/Cls.m",
    "target/@Cls/open.m",
    "target/@Bare/helper.m",
    "+top/t.m",
    "ping.m",
    "demo.m",
    "demo.mlapp",
    "other/demo.m",
    "other/demo.mlapp",
]


@pytest.fixture
def old_root(tmp_path):
    root = tmp_path / "code"
    for reference in OLD_SOURCES:
        (root / reference).parent.mkdir(parents=True, exist_ok=True)
        (root / reference).write_text("function x\nend\n", encoding="utf-8")
    return root


def rewritten(root: Path, text: str) -> tuple[str, list[str]]:
    page = REWRITE.Page(root, "page.rst")
    return page.rewrite(text), page.notes


@pytest.mark.parametrize(
    ("old", "new"),
    [
        # a + folder: its namespace, by MATLAB name
        (".. automodule:: target.+pkg", ".. mat:autonamespace:: pkg"),
        (".. mat:automodule:: target.pkg", ".. mat:autonamespace:: pkg"),
        (".. module:: target.+pkg", ".. mat:namespace:: pkg"),
        (".. automodule:: target.+pkg.+sub", ".. mat:autonamespace:: pkg.sub"),
        (".. automodule:: +top", ".. mat:autonamespace:: top"),
        (".. automodule:: target.+pkg\t:x", ".. mat:autonamespace:: pkg\t:x"),
        ("```{automodule} target.+pkg", "```{mat:autonamespace} pkg"),
        ("~~~~{mat:module} target.+pkg", "~~~~{mat:namespace} pkg"),
        ("> > ```{automodule} target", "> > ```{mat:autofolder} target/"),
        # another folder, a current module and a class folder: folder forms
        (".. automodule:: target", ".. mat:autofolder:: target/"),
        (".. module:: target", ".. mat:folder:: target/"),
        (".. currentmodule:: target.+pkg", ".. mat:currentfolder:: target/+pkg/"),
        (".. automodule:: target.@Cls", ".. mat:currentfolder:: target/@Cls/"),
        (".. automodule:: target.Cls", ".. mat:currentfolder:: target/@Cls/"),
        (".. automodule:: .", ".. mat:currentfolder:: ."),
        ("   .. module:: target", "   .. mat:folder:: target/"),
        # an argument on the line after the directive, as docutils reads it
        (".. module::\n   target", ".. mat:folder:: target/"),
        (".. mat:automodule::\n\ttarget.+pkg", ".. mat:autonamespace:: pkg"),
        (".. mat:autofunction::\n   target.f", ".. mat:autofunction:: target/f.m"),
        ("> .. module::\n>    target", "> .. mat:folder:: target/"),
        (".. autofunction::\n   :noindex:", ".. autofunction::\n   :noindex:"),
        (".. autofunction::\ntarget.f", ".. autofunction::\ntarget.f"),
        ("> .. module::\n   target", "> .. module::\n   target"),
        ("```{module}\ntarget", "```{module}\ntarget"),
        # its indent in columns, a tab to the next 8, as docutils counts it
        ("   .. mat:module::\n\ttarget", "   .. mat:folder:: target/"),
        ("   .. autofunction::\n\ttarget.f", "   .. autofunction:: target/f.m"),
        ("\t.. module::\n        target", "\t.. module::\n        target"),
        ("- .. module::\n    target", "- .. mat:folder:: target/"),
        # auto directives of one object: a path reference
        (".. autofunction:: target.f", ".. autofunction:: target/f.m"),
        (".. mat:autofunction:: target.f()", ".. mat:autofunction:: target/f.m"),
        (".. autoapplication:: target.app", ".. autoapplication:: target/app.mlapp"),
        (".. autoclass:: target.@Cls", ".. autoclass:: target/@Cls/Cls.m"),
        (".. autoclass:: target.Cls", ".. autoclass:: target/@Cls/Cls.m"),
        (".. autoclass:: target.@Cls.Cls", ".. autoclass:: target/@Cls/Cls.m"),
        (
            ".. automethod:: target.@Cls.Cls.Cls",
            ".. automethod:: target/@Cls/Cls.m.Cls",
        ),
        (
            ".. automethod:: target.@Cls.Cls.open",
            ".. automethod:: target/@Cls/Cls.m.open",
        ),
        (
            ".. autofunction:: target.@Bare.helper",
            ".. autofunction:: target/@Bare/helper.m",
        ),
        (".. automethod:: target.Cls.open", ".. automethod:: target/@Cls/Cls.m.open"),
        (".. autoattribute:: target.f.x", ".. autoattribute:: target/f.m.x"),
        (".. autoenum:: +top.t.Red", ".. autoenum:: +top/t.m.Red"),
        (".. autodata:: target.+pkg.g", ".. autodata:: target/+pkg/g.m"),
        (".. autoscript:: target.pkg.sub.s", ".. autoscript:: target/+pkg/+sub/s.m"),
        ("```{autofunction} target.f", "```{autofunction} target/f.m"),
        # an exception is a class
        (".. autoexception:: target.f", ".. autoclass:: target/f.m"),
        (".. mat:exception:: E", ".. mat:class:: E"),
        ("```{mat:autoexception} target.f", "```{mat:autoclass} target/f.m"),
        # what 1.0 has, as it is
        (".. autoclass:: target/@Cls/Cls.m", ".. autoclass:: target/@Cls/Cls.m"),
        (".. mat:autofunction:: ping.m", ".. mat:autofunction:: ping.m"),
        (".. autofunction:: ping", ".. autofunction:: ping.m"),
        (":func:`~ping.m`", ":func:`~ping.m`"),
        (":attr:`ping.m.x`", ":attr:`ping.m.x`"),
        (".. mat:autoapplication:: demo.mlapp", ".. mat:autoapplication:: demo.mlapp"),
        (":mat:app:`demo.mlapp`", ":mat:app:`demo.mlapp`"),
        (":func:`demo.m`", ":func:`demo.m`"),
        (".. autofunction:: demo", ".. autofunction:: demo.m"),
        # a path reference is found from the root first, as 1.0 finds it
        (
            ".. currentmodule:: other\n.. mat:autoapplication:: demo.mlapp\n"
            ":mat:app:`demo.mlapp` :func:`demo.m`",
            ".. mat:currentfolder:: other/\n.. mat:autoapplication:: demo.mlapp\n"
            ":mat:app:`demo.mlapp` :func:`demo.m`",
        ),
        (
            ".. currentmodule:: other\n:func:`demo`",
            ".. mat:currentfolder:: other/\n:func:`other/demo.m`",
        ),
        (
            ".. currentmodule:: target.@Cls\n.. automethod:: Cls.m.open",
            ".. mat:currentfolder:: target/@Cls/\n"
            ".. automethod:: target/@Cls/Cls.m.open",
        ),
        (".. autofunction::", ".. autofunction::"),
        (".. mat:function:: target.f", ".. mat:function:: target.f"),
        # roles
        (":mat:mod:`target.+pkg`", ":mat:namespace:`pkg`"),
        (":mat:mod:`~target.+pkg.+sub`", ":mat:namespace:`~pkg.sub`"),
        (":mod:`The package <target.+pkg>`", ":mat:namespace:`The package <pkg>`"),
        ("{mat:mod}`target.+pkg`", "{mat:namespace}`pkg`"),
        (":mod:`target`", ":mat:folder:`target/`"),
        (":mod:`Code <target>`", ":mat:folder:`Code <target/>`"),
        (":mod:`target.@Cls`", ":mat:class:`target/@Cls/Cls.m`"),
        (":mat:mod:`~target.Cls`", ":mat:class:`~target/@Cls/Cls.m`"),
        (
            "{mod}`The class <target.@Cls>`",
            "{mat:class}`The class <target/@Cls/Cls.m>`",
        ),
        (":func:`target.f`", ":func:`target/f.m`"),
        (":mat:func:`~target.f`", ":mat:func:`~target/f.m`"),
        (":func:`the f <target.f>`", ":func:`the f <target/f.m>`"),
        (":meth:`target.Cls.open`", ":meth:`target/@Cls/Cls.m.open`"),
        (":meth:`~target.@Cls.Cls.open`", ":meth:`~target/@Cls/Cls.m.open`"),
        (
            ":class:`The class <target.@Cls.Cls>`",
            ":class:`The class <target/@Cls/Cls.m>`",
        ),
        (":scpt:`target.+pkg.+sub.s`", ":scpt:`target/+pkg/+sub/s.m`"),
        (":app:`target.app`", ":app:`target/app.mlapp`"),
        (":obj:`+top.t`", ":obj:`+top/t.m`"),
        (":data:`target.f`", ":data:`target/f.m`"),
        (":const:`target.f.c`", ":const:`target/f.m.c`"),
        (":enum:`+top.t.Red`", ":enum:`+top/t.m.Red`"),
        (":attr:`target.f.x`", ":attr:`target/f.m.x`"),
        (":exc:`target.f`", ":class:`target/f.m`"),
        (":mat:exc:`E`", ":mat:class:`E`"),
        ("{mat:func}`target.f`", "{mat:func}`target/f.m`"),
        ("{exc}`target.f`", "{class}`target/f.m`"),
        # names in any case, as docutils and Sphinx read them
        (".. Mat:AutoFunction:: target.f", ".. Mat:AutoFunction:: target/f.m"),
        (".. AutoModule:: target.+pkg", ".. mat:autonamespace:: pkg"),
        (".. AutoException:: target.f", ".. autoclass:: target/f.m"),
        (":Mat:Func:`target.f`", ":Mat:Func:`target/f.m`"),
        (":MOD:`target`", ":mat:folder:`target/`"),
        ("{EXC}`target.f`", "{class}`target/f.m`"),
        (":ref:`ModIndex`", ":ref:`mat-folderindex`"),
        ("   :Friend-Members: a", "   :access-list-members: a"),
        (
            ".. Default-Domain:: PY\n:func:`target.f`",
            ".. Default-Domain:: PY\n:func:`target.f`",
        ),
        # more than one space after "..", one before "::", as docutils reads it
        ("..  automodule:: target", ".. mat:autofolder:: target/"),
        ("..\tmodule:: target", ".. mat:folder:: target/"),
        (".. autofunction :: target.f", ".. autofunction:: target/f.m"),
        (
            "..  Default-Domain:: py\n:func:`target.f`",
            "..  Default-Domain:: py\n:func:`target.f`",
        ),
        (
            "..  Code-Block :: rst\n\n   :func:`target.f`\n:func:`target.f`",
            "..  Code-Block :: rst\n\n   :func:`target.f`\n:func:`target/f.m`",
        ),
        (
            "* ..  code-block:: rst\n\n     .. automodule:: target\n\n:func:`target.f`",
            "* ..  code-block:: rst\n\n     .. automodule:: target\n\n"
            ":func:`target/f.m`",
        ),
        (
            "* ..  note::\n\n     .. automodule:: target",
            "* ..  note::\n\n     .. mat:autofolder:: target/",
        ),
        # a tab goes to the next 8 columns, as docutils reads it: one space
        # before "::" is a directive, more are none
        (".. autofunction\t:: target.f", ".. autofunction:: target/f.m"),
        (
            "..       Default-Domain\t:: py\n:func:`target.f`",
            "..       Default-Domain\t:: py\n:func:`target.f`",
        ),
        (
            ".. Default-Domain\t:: py\n:func:`target.f`",
            ".. Default-Domain\t:: py\n:func:`target/f.m`",
        ),
        (
            "* .. Code-Block\t:: rst\n\n     .. automodule:: target\n\n"
            ":func:`target.f`",
            "* .. Code-Block\t:: rst\n\n     .. automodule:: target\n\n"
            ":func:`target/f.m`",
        ),
        (
            ".. Code-Block:: rst\n\n   :func:`target.f`\n:func:`target.f`",
            ".. Code-Block:: rst\n\n   :func:`target.f`\n:func:`target/f.m`",
        ),
        (
            "```{Code-Block} rst\n:func:`target.f`\n```\n:func:`target.f`",
            "```{Code-Block} rst\n:func:`target.f`\n```\n:func:`target/f.m`",
        ),
        # a role 1.0 reads as it is: a path, a relative name, no such name
        (":func:`target/f.m`", ":func:`target/f.m`"),
        (":meth:`.open`", ":meth:`.open`"),
        (":class:`missing.Thing`", ":class:`missing.Thing`"),
        (":func:`f`", ":func:`f`"),
        (":class:`target`", ":class:`target`"),
        (":class:`target.+pkg`", ":class:`target.+pkg`"),
        # roles of another domain
        (":py:mod:`target`", ":py:mod:`target`"),
        (":py:class:`target.f`", ":py:class:`target.f`"),
        ("x:func:`target.f`", "x:func:`target.f`"),
        # a default domain of another: only what says mat: is MATLAB's
        (
            ".. default-domain:: py\n:func:`target.f`",
            ".. default-domain:: py\n:func:`target.f`",
        ),
        (
            ".. default-domain:: py\n.. automodule:: target",
            ".. default-domain:: py\n.. automodule:: target",
        ),
        (
            ".. default-domain:: py\n:mat:func:`target.f`",
            ".. default-domain:: py\n:mat:func:`target/f.m`",
        ),
        (
            "```{default-domain} py\n```\n{exc}`target.f`",
            "```{default-domain} py\n```\n{exc}`target.f`",
        ),
        (
            ".. default-domain:: py\n.. default-domain:: mat\n:func:`target.f`",
            ".. default-domain:: py\n.. default-domain:: mat\n:func:`target/f.m`",
        ),
        # its domain on the line after it, as any argument
        (
            ".. default-domain::\n\n:func:`target.f`",
            ".. default-domain::\n\n:func:`target/f.m`",
        ),
        (
            ".. default-domain::\n   py\n:func:`target.f`",
            ".. default-domain::\n   py\n:func:`target.f`",
        ),
        (
            ".. default-domain:: py\n.. Default-Domain::\n   mat\n"
            ".. automodule:: target",
            ".. default-domain:: py\n.. Default-Domain::\n   mat\n"
            ".. mat:autofolder:: target/",
        ),
        (
            ".. default-domain:: py\n```{default-domain}\n   mat\n```\n"
            ":func:`target.f`",
            ".. default-domain:: py\n```{default-domain}\n   mat\n```\n"
            ":func:`target.f`",
        ),
        # a code example stays, and so does the current folder
        (
            ".. currentmodule:: target.+pkg\n\n.. code-block:: rst\n\n"
            "   .. automodule:: target\n\n   :func:`g`\n\nSee :func:`g`.",
            ".. mat:currentfolder:: target/+pkg/\n\n.. code-block:: rst\n\n"
            "   .. automodule:: target\n\n   :func:`g`\n\nSee :func:`target/+pkg/g.m`.",
        ),
        (
            "Write::\n\n\t:func:`target.f`\n:func:`target.f`",
            "Write::\n\n\t:func:`target.f`\n:func:`target/f.m`",
        ),
        (
            "   .. code:: rst\n      :func:`target.f`\n   :func:`target.f`",
            "   .. code:: rst\n      :func:`target.f`\n   :func:`target/f.m`",
        ),
        (
            "> ```rst\n> .. automodule:: target\n> ```\n:func:`target.f`",
            "> ```rst\n> .. automodule:: target\n> ```\n:func:`target/f.m`",
        ),
        (
            "````{code-block} rst\n```{automodule} target\n```\n````\n{func}`target.f`",
            "````{code-block} rst\n```{automodule} target\n```\n````\n"
            "{func}`target/f.m`",
        ),
        (
            "~~~\n:func:`target.f`\n```\n~~~~\n:func:`target.f`",
            "~~~\n:func:`target.f`\n```\n~~~~\n:func:`target/f.m`",
        ),
        (
            "````{note}\n```\n:func:`target.f`\n```\n:func:`target.f`\n````",
            "````{note}\n```\n:func:`target.f`\n```\n:func:`target/f.m`\n````",
        ),
        # in a list item, whose marker is the indent of its body
        (
            "* .. code-block:: rst\n\n     .. automodule:: target\n\n:func:`target.f`",
            "* .. code-block:: rst\n\n     .. automodule:: target\n\n"
            ":func:`target/f.m`",
        ),
        (
            "1. Write::\n\n      :func:`target.f`\n\n   :func:`target.f`",
            "1. Write::\n\n      :func:`target.f`\n\n   :func:`target/f.m`",
        ),
        (
            "- ```rst\n  .. automodule:: target\n  ```\n:func:`target.f`",
            "- ```rst\n  .. automodule:: target\n  ```\n:func:`target/f.m`",
        ),
        ("(a) .. module:: target", "(a) .. mat:folder:: target/"),
        (
            "* .. note::\n\n     .. automodule:: target",
            "* .. note::\n\n     .. mat:autofolder:: target/",
        ),
        ("#. .. autofunction:: target.f", "#. .. autofunction:: target/f.m"),
        # the folder index and the options
        (":ref:`modindex`", ":ref:`mat-folderindex`"),
        (":ref:`Index <modindex>`", ":ref:`Index <mat-folderindex>`"),
        (":ref:`mat-modindex`", ":ref:`mat-folderindex`"),
        ("`Index <mat-modindex.html>`_", "`Index <mat-folderindex.html>`_"),
        ("my-mat-modindex.htmlx", "my-mat-modindex.htmlx"),
        ("   :friend-members: a", "   :access-list-members: a"),
        (">  :friend-members:", ">  :access-list-members:"),
        ("   :inherited-members: Base", "   :inherited-members: Base"),
    ],
)
def test_rewrite_pages_rewrites_each_0x_form(old_root, old, new):
    for end in ("\n", "\r\n", ""):
        text, _ = rewritten(old_root, f"{old}{end}")
        assert text == f"{new}{end}"
        # A second run changes nothing.
        assert rewritten(old_root, text)[0] == text


@pytest.mark.parametrize(
    ("line", "note"),
    [
        (":special-members:", "removed :special-members:"),
        (".. autoexception:: target.f", "autoexception is now autoclass"),
        (".. mat:exception:: E", "exception is now class"),
        (":exc:`target.f`", ":exc: is now :class:"),
        (
            ".. mat:classmethod:: m",
            "check by hand (no such directive): .. mat:classmethod:: m",
        ),
        ("```{decorator} d", "check by hand (no such directive): ```{decorator} d"),
        (
            "..  decorator :: d",
            "check by hand (no such directive): ..  decorator :: d",
        ),
        (
            ".. decoratormethod:: d",
            "check by hand (no such directive): .. decoratormethod:: d",
        ),
        (
            ".. automodule:: target.@Cls",
            "check by hand (an automodule of a class folder or the root documents "
            "nothing now; document its class or its files): "
            ".. automodule:: target.@Cls",
        ),
        (
            ".. automodule:: .",
            "check by hand (an automodule of a class folder or the root documents "
            "nothing now; document its class or its files): .. automodule:: .",
        ),
        (".. module:: nowhere", "check by hand (no such folder): .. module:: nowhere"),
        (".. module::", "check by hand (no folder named): .. module::"),
        ("```{automodule}", "check by hand (no folder named): ```{automodule}"),
        (
            ".. automodule:: target.f",
            "check by hand (no such folder): .. automodule:: target.f",
        ),
        (
            ".. autofunction:: target.nowhere",
            "check by hand (not found below the root): target.nowhere",
        ),
        (".. autofunction:: f", "check by hand (kept as a MATLAB name): f"),
        (
            ".. autoclass:: target.+pkg",
            "check by hand (a folder, not a file): target.+pkg",
        ),
        (":mod:`nowhere`", "check by hand (a module role): :mod:`nowhere`"),
        (":mod:`target.f`", "check by hand (a module role): :mod:`target.f`"),
        (
            ":mod:`target.@Bare`",
            "check by hand (a class folder): :mod:`target.@Bare`",
        ),
        (
            "::\n   :mod:`target`",
            "check by hand (in a code block): :mod:`target`",
        ),
        (
            "* .. code-block:: rst\n\n     .. automodule:: target",
            "check by hand (in a code block): .. automodule:: target",
        ),
        (
            "* .. Code-Block\t:: rst\n\n     .. automodule:: target",
            "check by hand (in a code block): .. automodule:: target",
        ),
    ],
)
def test_rewrite_pages_notes_what_it_removes_and_what_needs_a_hand(
    old_root, line, note
):
    _, notes = rewritten(old_root, f"text\n{line}\n")
    assert notes == [f"page.rst:{line.count(chr(10)) + 2}: {note}"]


@pytest.mark.parametrize(
    ("old", "new", "notes"),
    [
        (
            ".. autoclass:: target.Cls\n   :members:\n   :special-members:\n"
            "   :inherited-members: Base\n",
            ".. autoclass:: target/@Cls/Cls.m\n   :members:\n"
            "   :inherited-members: Base\n",
            ["page.rst:3: removed :special-members:"],
        ),
        (
            ".. default-domain:: py\n\n.. mat:autoclass:: target.Cls\n"
            "   :special-members:\n",
            ".. default-domain:: py\n\n.. mat:autoclass:: target/@Cls/Cls.m\n",
            ["page.rst:4: removed :special-members:"],
        ),
        # an option of another domain's directive stays, and so do its own
        # directives that 1.0 does not have
        (
            ".. default-domain:: py\n\n.. autoclass:: pathlib.PurePath\n"
            "   :members: name\n   :special-members: __str__\n",
            None,
            [],
        ),
        (
            ".. Default-Domain:: PY\n\n.. autoclass:: pathlib.PurePath\n"
            "   :members: name\n   :Special-Members: __str__\n",
            None,
            [],
        ),
        (
            "..  Default-Domain::\n   py\n\n..  autoclass:: pathlib.PurePath\n"
            "   :special-members: __str__\n",
            None,
            [],
        ),
        (
            "..       Default-Domain\t:: py\n\n.. autoclass:: pathlib.PurePath\n"
            "   :special-members: __str__\n",
            None,
            [],
        ),
        (
            ".. autoclass:: target.Cls\n   :Special-Members:\n",
            ".. autoclass:: target/@Cls/Cls.m\n",
            ["page.rst:2: removed :special-members:"],
        ),
        (".. py:class:: C\n   :special-members:\n   :friend-members: a\n", None, []),
        ("```{py:class} C\n:special-members:\n```\n", None, []),
        (".. default-domain:: py\n.. decorator:: d\n.. classmethod:: m\n", None, []),
    ],
)
def test_rewrite_pages_drops_special_members_only_of_a_matlab_directive(
    old_root, old, new, notes
):
    text, noted = rewritten(old_root, old)
    assert (text, noted) == (old if new is None else new, notes)


@pytest.mark.parametrize(
    ("old", "new", "notes"),
    [
        # Markdown has no literal block after "::"; an eval-rst fence does
        (
            "Write::\n\n    {func}`target.f`\n",
            "Write::\n\n    {func}`target/f.m`\n",
            [],
        ),
        (
            "```{eval-rst}\nWrite::\n\n   :func:`target.f`\n```\n",
            None,
            ["page.md:4: check by hand (in a code block): :func:`target.f`"],
        ),
        # a tab goes to the next 8 columns in reST, not in Markdown
        (
            "```{eval-rst}\n.. autofunction\t:: target.f\n```\n",
            "```{eval-rst}\n.. autofunction:: target/f.m\n```\n",
            [],
        ),
        (".. autofunction\t:: target.f\n", None, []),
        # in reST of Markdown the columns start where MyST starts the
        # fence's body: past its block quotes (">" and a space), list item
        # or indent
        (
            "> ```{eval-rst}\n> ..       Default-Domain\t:: py\n>\n"
            "> .. autoclass:: pathlib.PurePath\n>    :special-members: __str__\n"
            "> ```\n",
            None,
            [],
        ),
        (
            "> ```{eval-rst}\n> .. currentmodule:: target.+pkg\n>\n"
            "> * .. Code-Block\t:: rst\n>\n>      .. automodule:: target\n>\n"
            "> See :func:`g`.\n> ```\n",
            "> ```{eval-rst}\n> .. mat:currentfolder:: target/+pkg/\n>\n"
            "> * .. Code-Block\t:: rst\n>\n>      .. automodule:: target\n>\n"
            "> See :func:`target/+pkg/g.m`.\n> ```\n",
            [
                "page.md:6: check by hand (in a code block): "
                ">      .. automodule:: target"
            ],
        ),
        (
            "> ```{eval-rst}\n>..         autofunction\t:: target.f\n> ```\n",
            "> ```{eval-rst}\n>.. autofunction:: target/f.m\n> ```\n",
            [],
        ),
        (
            "- ```{eval-rst}\n  ..         Autofunction\t:: target.f\n  ```\n",
            "- ```{eval-rst}\n  .. Autofunction:: target/f.m\n  ```\n",
            [],
        ),
        (
            "1. ```{eval-rst}\n   .. autofunction\t:: target.f\n   ```\n",
            "1. ```{eval-rst}\n   .. autofunction:: target/f.m\n   ```\n",
            [],
        ),
        (
            ">* ```{eval-rst}\n>   ..         autofunction\t:: target.f\n>   ```\n",
            ">* ```{eval-rst}\n>   .. autofunction:: target/f.m\n>   ```\n",
            [],
        ),
        ("  ```{eval-rst}\n  ..       autofunction\t:: target.f\n  ```\n", None, []),
        (
            "- > ```{eval-rst}\n  > ..         autofunction\t:: target.f\n  > ```\n",
            "- > ```{eval-rst}\n  > .. autofunction:: target/f.m\n  > ```\n",
            [],
        ),
        # an indent is measured past the block quotes too, which may be
        # wider on one line ("   > ") than on the next ("> ")
        (
            "> ```{eval-rst}\n   > ..       Default-Domain\t::\n>    py\n>\n"
            "> .. autoclass:: pathlib.PurePath\n>    :special-members: __str__\n"
            "> ```\n",
            None,
            [],
        ),
        (
            "> ```{eval-rst}\n> .. autofunction::\n   >    target.f\n> ```\n",
            "> ```{eval-rst}\n> .. autofunction:: target/f.m\n> ```\n",
            [],
        ),
        (
            "> ```{eval-rst}\n> .. currentmodule:: target.+pkg\n>\n"
            "   > * .. Code-Block\t:: rst\n>\n>      .. automodule:: target\n>\n"
            "> See :func:`g`.\n> ```\n",
            "> ```{eval-rst}\n> .. mat:currentfolder:: target/+pkg/\n>\n"
            "   > * .. Code-Block\t:: rst\n>\n>      .. automodule:: target\n>\n"
            "> See :func:`target/+pkg/g.m`.\n> ```\n",
            [
                "page.md:6: check by hand (in a code block): "
                ">      .. automodule:: target"
            ],
        ),
        (
            "> ```{eval-rst}\n   > Write::\n>\n>    :func:`target.f`\n> ```\n",
            None,
            ["page.md:4: check by hand (in a code block): >    :func:`target.f`"],
        ),
        # an argument needs the fence's block quotes: a line without them
        # ends the fence
        ("> ```{eval-rst}\n> .. autofunction::\n   target.f\n", None, []),
        # a line without the mark ends the block quote: nothing is cut
        (
            "> ```{eval-rst}\n\n.. autofunction:: target.f\n```\n",
            "> ```{eval-rst}\n\n.. autofunction:: target/f.m\n```\n",
            [],
        ),
        # markdown-it counts a tab in a block quote or a list item in ways of
        # its own: such a line is listed
        (
            "> ```{eval-rst}\n>\t..       autofunction\t:: target.f\n> ```\n",
            None,
            [
                "page.md:2: check by hand (a tab before the text of a line of an "
                "eval-rst fence, which MyST may read otherwise): "
                ">\t..       autofunction\t:: target.f"
            ],
        ),
        (
            "-\t```{eval-rst}\n    See :func:`target.f`.\n  ```\n",
            "-\t```{eval-rst}\n    See :func:`target/f.m`.\n  ```\n",
            [],
        ),
    ],
)
def test_rewrite_pages_reads_rest_only_in_rest(old_root, old, new, notes):
    page = REWRITE.Page(old_root, "page.md")
    assert page.rewrite(old) == (old if new is None else new)
    assert page.notes == notes


def test_rewrite_pages_looks_in_the_folder_of_the_module_above_first(old_root):
    (old_root / "+top" / "f.m").write_text("function f\nend\n", encoding="utf-8")
    text, notes = rewritten(
        old_root,
        ".. automodule:: target.+pkg\n   :members:\n\n"
        ".. autofunction:: g\n\n.. autofunction:: +sub.s\n\nSee :func:`g`.\n\n"
        ".. module:: +top\n\n.. autofunction:: f\n\n.. autofunction:: target.f\n\n"
        ".. currentmodule:: target.@Cls\n\n.. automethod:: open\n\n"
        ".. autoclass:: Cls\n\n.. automethod:: Cls.open\n\n"
        ".. currentmodule:: target.@Bare\n\n.. autofunction:: helper\n",
    )
    assert text == (
        ".. mat:autonamespace:: pkg\n   :members:\n\n"
        ".. autofunction:: target/+pkg/g.m\n\n"
        ".. autofunction:: target/+pkg/+sub/s.m\n\n"
        "See :func:`target/+pkg/g.m`.\n\n"
        ".. mat:namespace:: top\n\n.. autofunction:: +top/f.m\n\n"
        ".. autofunction:: target/f.m\n\n"
        ".. mat:currentfolder:: target/@Cls/\n\n"
        ".. automethod:: target/@Cls/Cls.m.open\n\n"
        ".. autoclass:: target/@Cls/Cls.m\n\n"
        ".. automethod:: target/@Cls/Cls.m.open\n\n"
        ".. mat:currentfolder:: target/@Bare/\n\n"
        ".. autofunction:: target/@Bare/helper.m\n"
    )
    assert notes == []


def test_rewrite_pages_keeps_the_module_above_after_a_folder_it_does_not_find(
    old_root,
):
    text, _ = rewritten(
        old_root, ".. module:: target.+pkg\n.. module:: nowhere\n.. autofunction:: g\n"
    )
    assert text.endswith(".. autofunction:: target/+pkg/g.m\n")


@pytest.mark.parametrize(
    ("reference", "namespace"),
    [
        ("target/+pkg/+sub/", "pkg.sub"),
        ("+top/", "top"),
        ("target/", None),
        ("./", None),
        ("target/@Cls/+p/", None),
        ("+a/plain/+b/", "b"),
    ],
)
def test_rewrite_pages_names_the_namespace_of_a_folder(reference, namespace):
    assert REWRITE.namespace_of(reference) == namespace


@pytest.fixture
def old_docs(tmp_path, old_root):
    docs = tmp_path / "docs"
    (docs / "_build" / "html").mkdir(parents=True)
    (docs / "sub").mkdir()
    (docs / "index.rst").write_bytes(
        b"\xef\xbb\xbf.. automodule:: target\r\n   :special-members:\r\n"
    )
    (docs / "sub" / "page.md").write_text(":mod:`target.+pkg`\n", encoding="utf-8")
    (docs / "same.rst").write_text("Nothing to do.\n", encoding="utf-8")
    (docs / "latin.rst").write_bytes(b".. module:: target\n\xe9\n")
    (docs / "notes.txt").write_text(":mod:`target`\n", encoding="utf-8")
    (docs / "_build" / "html" / "old.rst").write_text(
        ":mod:`target`\n", encoding="utf-8"
    )
    return docs


def test_rewrite_pages_prints_a_diff_and_changes_nothing(
    old_docs, old_root, capsys, monkeypatch
):
    monkeypatch.chdir(old_docs.parent)
    before = files(old_docs)
    assert run_script("rewrite_pages", ["--root", "code", "docs"]) == 0
    assert files(old_docs) == before
    out = capsys.readouterr().out
    assert "--- docs/index.rst\n+++ docs/index.rst\n" in out
    assert (
        "-.. automodule:: target\n-   :special-members:\n+.. mat:autofolder:: target/\n"
    ) in out
    assert "\r" not in out
    assert "--- docs/sub/page.md" in out
    assert "same.rst" not in out
    assert "old.rst" not in out
    assert "notes.txt" not in out
    assert "\n2 page(s) would change\n     1  removed :special-members:\n" in out
    assert out.endswith(
        "\nCheck by hand:\ndocs/latin.rst: check by hand (not UTF-8; left as it is)\n"
    )


def test_rewrite_pages_writes_the_pages_with_their_bom_and_line_ends(
    old_docs, old_root, capsys, monkeypatch
):
    monkeypatch.chdir(old_docs.parent)
    argv = ["--root", "code", "--write", "docs", "docs/same.rst"]
    assert run_script("rewrite_pages", argv) == 0
    assert (old_docs / "index.rst").read_bytes() == (
        b"\xef\xbb\xbf.. mat:autofolder:: target/\r\n"
    )
    assert (old_docs / "sub" / "page.md").read_text(encoding="utf-8") == (
        ":mat:namespace:`pkg`\n"
    )
    assert (old_docs / "latin.rst").read_bytes() == b".. module:: target\n\xe9\n"
    out = capsys.readouterr().out
    assert out.startswith("\n2 page(s) changed\n")


def test_rewrite_pages_notes_a_page_it_cannot_write_and_goes_on(
    old_docs, old_root, capsys, monkeypatch
):
    monkeypatch.chdir(old_docs.parent)
    index = old_docs / "index.rst"
    before = index.read_bytes()
    index.chmod(stat.S_IREAD)
    try:
        if os.access(index, os.W_OK):  # pragma: no cover - as root
            pytest.skip("this user writes every file")
        assert run_script("rewrite_pages", ["--root", "code", "--write", "docs"]) == 1
    finally:
        index.chmod(stat.S_IREAD | stat.S_IWRITE)
    assert index.read_bytes() == before
    assert (old_docs / "sub" / "page.md").read_text(encoding="utf-8") == (
        ":mat:namespace:`pkg`\n"
    )
    out = capsys.readouterr().out
    assert out.startswith("\n1 page(s) changed\n")
    assert "docs/index.rst: check by hand (cannot be written: " in out


@pytest.mark.skipif(sys.platform == "win32", reason="a mode that forbids reading")
def test_rewrite_pages_notes_a_page_it_cannot_read_and_goes_on(
    old_docs, old_root, capsys, monkeypatch
):
    monkeypatch.chdir(old_docs.parent)
    index = old_docs / "index.rst"
    index.chmod(0)
    try:
        if os.access(index, os.R_OK):  # pragma: no cover - as root
            pytest.skip("this user reads every file")
        assert run_script("rewrite_pages", ["--root", "code", "--summary", "docs"]) == 1
    finally:
        index.chmod(0o644)
    out = capsys.readouterr().out
    assert out.startswith("docs/sub/page.md\n\n1 page(s) would change")
    assert "docs/index.rst: check by hand (cannot be read: " in out


def test_rewrite_pages_summary_lists_the_pages_without_a_diff(
    old_docs, old_root, capsys, monkeypatch
):
    monkeypatch.chdir(old_docs.parent)
    assert run_script("rewrite_pages", ["--root", "code", "--summary", "docs"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("docs/index.rst\ndocs/sub/page.md\n\n2 page(s) would change")


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--root", "none", "docs"], "--root none is no folder"),
        (["--root", "code", "docs", "missing.rst"], "missing.rst does not exist"),
        (["--root", "code", "--write", "--summary", "docs"], "not allowed with"),
        (["docs"], "the following arguments are required: --root"),
    ],
)
def test_rewrite_pages_of_a_bad_command_line_is_a_usage_error(
    old_docs, old_root, capsys, monkeypatch, argv, message
):
    monkeypatch.chdir(old_docs.parent)
    assert run_script("rewrite_pages", argv) == 2
    err = capsys.readouterr().err
    assert message in err
    assert "Traceback" not in err


def test_rewrite_pages_escapes_what_stdout_cannot_hold(old_root, monkeypatch):
    page = old_root.parent / "資料.rst"
    page.write_text(":mod:`target`\n", encoding="utf-8")
    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    assert REWRITE.main(["--root", str(old_root), str(page)]) == 0
    stream.flush()
    assert b"\\u8cc7\\u6599.rst" in stream.buffer.getvalue()  # type: ignore[attr-defined]


def make_inventory(path: Path, lines: list[str]) -> Path:
    """Write an ``objects.inv`` of version 2 with the item ``lines``."""
    header = (
        b"# Sphinx inventory version 2\n# Project: p\n# Version: \n"
        b"# The remainder of this file is compressed using zlib.\n"
    )
    body = "".join(f"{line}\n" for line in lines).encode("utf-8")
    path.write_bytes(header + zlib.compress(body))
    return path


OLD_INVENTORY = [
    "target mat:module 0 index.html#module-target -",
    "target.+pkg mat:module 0 index.html#module-target.+pkg -",
    "target.@Cls mat:module 0 index.html#module-target.@Cls -",
    ". mat:module 0 index.html#module-. -",
    "nowhere mat:module 0 index.html#module-nowhere -",
    "target.f mat:function 1 index.html#$ -",
    "target.Cls mat:class 1 index.html#$ -",
    "target.Cls.open mat:method 1 index.html#$ -",
    "target.+pkg.g mat:exception 1 index.html#$ -",
    "target.gone mat:function 1 index.html#$ -",
    "mat-modindex std:label -1 mat-modindex.html MATLAB Module Index",
    "index std:doc -1 index.html Home",
]
NEW_INVENTORY = [
    "target/ mat:folder 0 mat/ref/target/index.html -",
    "./ mat:folder 0 mat/ref/index.html -",
    "+pkg mat:namespace 0 mat/ref/%2Bpkg.html pkg",
    "target/f.m mat:function 1 mat/ref/target/f.m.html f",
    "target/@Cls/Cls.m mat:class 1 mat/ref/target/%40Cls/Cls.m.html Cls",
    "target/@Cls/Cls.m.open mat:method 1 mat/ref/x.html Cls.open",
    "target/+pkg/g.m mat:function 1 mat/ref/x.html pkg.g",
    "mat-folderindex std:label -1 mat-folderindex.html MATLAB Folder Index",
    "index std:doc -1 index.html Home",
]


def test_compare_inventories_counts_the_objects_of_one(tmp_path, capsys):
    # A line that is no item is skipped.
    new = make_inventory(tmp_path / "new.inv", [*NEW_INVENTORY, "no-item"])
    assert run_script("compare_inventories", [str(new)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"{'mat:class':20} {1:6}",
        f"{'mat:folder':20} {2:6}",
        f"{'mat:function':20} {2:6}",
        f"{'mat:method':20} {1:6}",
        f"{'mat:namespace':20} {1:6}",
        f"{'std:doc':20} {1:6}",
        f"{'std:label':20} {1:6}",
    ]


def test_compare_inventories_maps_the_0x_names_through_the_root(
    tmp_path, old_root, capsys
):
    old = make_inventory(tmp_path / "old.inv", OLD_INVENTORY)
    new = make_inventory(tmp_path / "new.inv", NEW_INVENTORY)
    argv = [str(old), str(new), "--root", str(old_root)]
    assert run_script("compare_inventories", argv) == 0
    out = capsys.readouterr().out
    rows = {line.split()[0]: line.split()[1:] for line in out.splitlines()[1:8]}
    assert rows["mat:class"] == ["2", "1", "1", "0"]
    assert rows["mat:folder"] == ["3", "2", "1", "0"]
    assert rows["mat:namespace"] == ["1", "1", "0", "0"]
    assert rows["mat:function"] == ["2", "2", "1", "1"]
    assert rows["mat:method"] == ["1", "1", "0", "0"]
    assert rows["std:label"] == ["1", "1", "0", "0"]
    assert "\nkind changed, mat:class -> mat:function: 1\n" in out
    assert "\nmat:folder, old only:\n  nowhere\n" in out
    assert "\nmat:function, old only:\n  target.gone\n" in out
    assert out.endswith(
        "\n0.x names not found below the root (2):\n"
        "  mat:function target.gone\n  mat:module nowhere\n"
    )


def test_compare_inventories_compares_two_builds_as_they_are(tmp_path, capsys):
    old = make_inventory(
        tmp_path / "a.inv", [f"f{n}.m mat:function 1 x -" for n in range(4)]
    )
    new = make_inventory(tmp_path / "b.inv", ["f0.m mat:script 1 x -"])
    assert run_script("compare_inventories", [str(old), str(new), "--show", "2"]) == 0
    out = capsys.readouterr().out
    assert "\nkind changed, mat:function -> mat:script: 1\n" in out
    assert "\nmat:function, old only:\n  f0.m\n  f1.m\n  (and 2 more)\n" in out
    assert "not found below the root" not in out


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b"", "is no Sphinx inventory"),
        (b"# Sphinx inventory version 1\n# P\n# V\nx y\n", "is no Sphinx inventory"),
        (
            b"# Sphinx inventory version 2\n# P\n# V\n# zlib\nnot zlib",
            "is damaged",
        ),
        (
            b"# Sphinx inventory version 2\n# P\n# V\n# zlib\n"
            + zlib.compress(b"\xff"),
            "is damaged",
        ),
    ],
)
def test_compare_inventories_of_no_inventory_is_a_usage_error(
    tmp_path, capsys, content, message
):
    (tmp_path / "bad.inv").write_bytes(content)
    assert run_script("compare_inventories", [str(tmp_path / "bad.inv")]) == 2
    err = capsys.readouterr().err
    assert message in err
    assert "Traceback" not in err


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["a.inv", "a.inv", "a.inv"], "give one inventory, or two to compare"),
        (["a.inv", "a.inv", "--root", "none"], "--root none is no folder"),
        (["none.inv"], "cannot read none.inv"),
    ],
)
def test_compare_inventories_of_a_bad_command_line_is_a_usage_error(
    tmp_path, capsys, monkeypatch, argv, message
):
    monkeypatch.chdir(tmp_path)
    make_inventory(tmp_path / "a.inv", [])
    assert run_script("compare_inventories", argv) == 2
    err = capsys.readouterr().err
    assert message in err
    assert "Traceback" not in err


def test_compare_inventories_escapes_what_stdout_cannot_hold(tmp_path, monkeypatch):
    new = make_inventory(tmp_path / "new.inv", ["資料.m mat:function 1 x -"])
    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    assert INVENTORIES.main([str(new), str(new), "--root", str(tmp_path)]) == 0
    stream.flush()
    assert b"\\u8cc7\\u6599.m" in stream.buffer.getvalue()  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("content", "first"),
    [
        pytest.param(
            b"% (c) Me\nfunction f\n% F does.\nend\n", "% (c) Me", id="header"
        ),
        pytest.param(b"\n  %#ok<x>\n\n  classdef C\nend\n", "%#ok<x>", id="classdef"),
        pytest.param(b"%% Title\n%% More\nfunction f\n", "%% Title", id="section"),
        pytest.param(b"\xef\xbb\xbf% Bom\nfunction f\n", "% Bom", id="bom"),
        pytest.param(b"% caf\xe9\nfunction f\n", "% café", id="latin-1"),
        pytest.param(
            b"% " + b"x" * 200 + b"\nfunction f\n", "% " + "x" * 98, id="long"
        ),
        pytest.param(
            b"%{\nCopyright holder.\n%}\nfunction f\n% F does.\nend\n",
            "%{ Copyright holder.",
            id="block",
        ),
        pytest.param(
            b"  %{\n%{\nInner.\n  %}\nOuter.\n%}\nclassdef C\n",
            "%{ Inner.",
            id="nested-block",
        ),
        pytest.param(b"%{\n%}\nfunction f\n", "%{", id="empty-block"),
        pytest.param(b"%{ one line\nfunction f\n", "%{ one line", id="not-a-block"),
        pytest.param(b"%{\nfunction f\n", None, id="open-block"),
        pytest.param(b"%{\nx\n%}\nx = 1;\n", None, id="block-script"),
        pytest.param(b"function f\n% F does.\nend\n", None, id="help-below"),
        pytest.param(b"% A script.\nx = 1;\n", None, id="script"),
        pytest.param(b"% Only comments.\n", None, id="only-comments"),
        pytest.param(b"", None, id="empty"),
        pytest.param(b"% functions = 1\nfunctions = 1;\n", None, id="not-a-word"),
    ],
)
def test_find_help_before_declaration_reads_the_first_lines(tmp_path, content, first):
    (tmp_path / "f.m").write_bytes(content)
    found = HELP_ABOVE.help_above(tmp_path / "f.m")
    assert found == first if first is None else found[: HELP_ABOVE.SHOWN] == first


def test_find_help_before_declaration_lists_the_files_and_counts_them(
    tmp_path, capsys, monkeypatch
):
    root = tmp_path / "code"
    for name in ("a.m", "tests/t.m", "sub/b.m", "sub/c.m"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("% Header.\nfunction x\n", encoding="utf-8")
    (root / "sub" / "c.m").write_text("function c\n% C.\n", encoding="utf-8")
    (root / "folder.m").mkdir()
    monkeypatch.chdir(tmp_path)
    argv = ["code", "--exclude", "tests/*", "--exclude", "none"]
    assert run_script("find_help_before_declaration", argv) == 0
    assert capsys.readouterr().out == (
        "a.m: % Header.\nsub/b.m: % Header.\n\n2 file(s)\n"
    )


@pytest.mark.skipif(sys.platform == "win32", reason="a mode that forbids reading")
def test_find_help_before_declaration_counts_a_file_it_cannot_read(tmp_path, capsys):
    (tmp_path / "f.m").write_text("% H.\nfunction f\n", encoding="utf-8")
    (tmp_path / "f.m").chmod(0)
    try:
        if os.access(tmp_path / "f.m", os.R_OK):  # pragma: no cover - as root
            pytest.skip("this user reads every file")
        assert HELP_ABOVE.main([str(tmp_path)]) == 0
    finally:
        (tmp_path / "f.m").chmod(0o644)
    out = capsys.readouterr().out
    assert out.startswith("f.m: cannot be read (")
    assert out.endswith("\n0 file(s); 1 not read\n")


def test_find_help_before_declaration_of_no_folder_is_a_usage_error(tmp_path, capsys):
    argv = [(tmp_path / "none").as_posix()]
    assert run_script("find_help_before_declaration", argv) == 2
    err = capsys.readouterr().err
    assert "none is no folder" in err
    assert "Traceback" not in err


def test_find_help_before_declaration_escapes_what_stdout_cannot_hold(
    tmp_path, monkeypatch
):
    (tmp_path / "資料.m").write_text("% H.\nfunction f\n", encoding="utf-8")
    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    assert HELP_ABOVE.main([str(tmp_path)]) == 0
    stream.flush()
    assert b"\\u8cc7\\u6599.m: % H." in stream.buffer.getvalue()  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    "name", ["rewrite_pages", "compare_inventories", "find_help_before_declaration"]
)
def test_a_script_of_migrating_from_0x_loaded_as_a_module_runs_nothing(name, capsys):
    runpy.run_path(str(MIGRATING / f"{name}.py"), run_name=name)
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    "name", ["rewrite_pages", "compare_inventories", "find_help_before_declaration"]
)
@pytest.mark.parametrize("colour", ["PYTHON_COLORS", "FORCE_COLOR"])
def test_a_script_of_migrating_from_0x_prints_no_colour_code(
    capsys, monkeypatch, name, colour
):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv(colour, "1")
    assert run_script(name, ["--bad"]) == 2
    assert "\x1b" not in capsys.readouterr().err
