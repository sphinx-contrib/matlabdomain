"""Tests of `skills.command` and of the skill folders it ships.

Most tests run the command on a folder of made-up skills, which replaces the
package's own; the tests of the shipped skills read the real folders. The
scripts of a skill are loaded from their files, as an agent runs them: no
module of the package imports them.
"""

import contextlib
import io
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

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
    assert "setting-up-a-project" in command._skills(command._package_root())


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
    assert lines[0] == "setting-up-a-project"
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
