"""CH-SKILLS: ``scmd skills``, listing the agent skills of the package and
copying them into a project.

Every run is ``scmd ...`` in process (``run_cli``) in an empty project
folder below ``tmp_path``; nothing is built. ``COLUMNS`` is fixed, so that
argparse's usage lines do not depend on the terminal, and ``PYTHON_COLORS=0``
keeps Python 3.14's argparse colors out (normalization drops ANSI codes too).

A run's files: ``exit.txt``, ``stdout.txt``, ``stderr.txt`` and, for an
install, ``output.txt`` (the files below the project folder after the run,
one per line) or ``files/...`` (their text, for one installed skill). The
printed paths are relative to the project, so Windows prints them with a
backslash: a pattern turns that into ``/``.

argparse lists the choices of an invalid command with quotes in some Python
releases and without in others (seen: quotes in 3.11.18, 3.13.18, 3.15.2 and
3.16.0a1, none in 3.12.16 and 3.14.3): a pattern drops those quotes.
"""

import os
import subprocess
import sys
from pathlib import Path

from characterization.charsnap import (
    normalize,
    run_cli,
    scenario,
    skip_unless_posix,
    tree_files,
    write_files,
)
from sphinxcontrib.matlab_skills import _cli as skills_cli

#: The skills that ship with the package.
NAMES = ["migrating-from-0x", "setting-up-a-project"]
#: The package folder the skills are copied from.
PACKAGE = Path(skills_cli.__file__).parent
PATTERNS = [
    # A path relative to the project, printed with the system's separator.
    (r"\\", "/"),
    # "(choose from 'list', 'install')" in some Python releases.
    (r"'([\w-]+)'(?=[,)])", r"\1"),
]


def _project(tmp_path, monkeypatch, case="project", files=None):
    """Return a new project folder ``tmp_path/case`` holding ``files``, with
    a fixed terminal width and no colors.
    """
    monkeypatch.setenv("COLUMNS", "80")
    monkeypatch.setenv("PYTHON_COLORS", "0")
    root = tmp_path / case
    root.mkdir()
    write_files(root, files or {})
    return root


def _scmd(argv, cwd):
    """Run ``scmd <argv>`` in ``cwd`` and return the normalized run."""
    return run_cli(argv, cwd, patterns=PATTERNS)


def _listing(folder):
    """Return the relative paths of the files below ``folder``, sorted as
    strings, one per line.
    """
    folder = Path(folder)
    found = [
        path.relative_to(folder).as_posix()
        for path in folder.rglob("*")
        if path.is_file()
    ]
    return "".join(f"{item}\n" for item in sorted(found))


def _package_files(name):
    """Return ``tree_files`` of the skill ``name`` in the package, without
    ``__pycache__``.
    """
    return tree_files(PACKAGE / name, prefix="", skip=("__pycache__",))


def _cases(runs):
    """Return the snapshot files of ``{case: {name: text}}`` in case folders."""
    return {
        f"{case}/{name}": text
        for case, files in runs.items()
        for name, text in files.items()
    }


@scenario(
    "CH-SKILLS-01",
    fixture="none",
    intent="scmd skills list: each skill's name, then its description wrapped "
    "to 79 columns and indented four spaces; exit 0",
    defects=("CHF-48",),
)
def test_ch_skills_01_list(tmp_path, monkeypatch, snapshot):
    """Set up an empty project folder and list the skills."""
    root = _project(tmp_path, monkeypatch)
    snapshot(_scmd(["skills", "list"], root).files())


@scenario(
    "CH-SKILLS-02",
    fixture="none",
    intent="scmd skills install NAME -d DIR copies the skill folder to "
    "DIR/NAME and prints one 'Installed' line per skill; a name given twice is "
    "copied once; no NAME copies every skill",
    note="normalization hides the Windows backslash in printed paths",
)
def test_ch_skills_02_install(tmp_path, monkeypatch, snapshot):
    """Set up empty project folders and install one skill into
    ``.claude/skills`` (``one/``: the copied text in ``files/``), the same
    skill named twice (``twice/``) and every skill into ``.agents/skills``
    (``all/``: the list of copied files; the test checks that each copy is the
    package's folder).
    """
    one = _project(tmp_path, monkeypatch, "one")
    run_one = _scmd(
        ["skills", "install", "setting-up-a-project", "-d", ".claude/skills"], one
    )
    twice = _project(tmp_path, monkeypatch, "twice")
    name = "setting-up-a-project"
    run_twice = _scmd(["skills", "install", name, name, "--dest", "skills"], twice)
    every = _project(tmp_path, monkeypatch, "all")
    run_all = _scmd(["skills", "install", "-d", ".agents/skills"], every)
    for skill in NAMES:
        copied = tree_files(every / ".agents" / "skills" / skill, prefix="")
        assert copied == _package_files(skill)
    snapshot(
        _cases(
            {
                "one": {**run_one.files(), **tree_files(one)},
                "twice": {**run_twice.files(), "output.txt": _listing(twice)},
                "all": {**run_all.files(), "output.txt": _listing(every)},
            }
        )
    )


@scenario(
    "CH-SKILLS-03",
    fixture="none",
    intent="install into DIR where one skill's folder exists: without -f exit "
    "1, one error line per existing folder and nothing copied (not even the "
    "missing skill); with -f that folder is replaced and other folders in DIR "
    "stay",
    defects=("CHF-49",),
    note="normalization hides the Windows backslash in printed paths",
)
def test_ch_skills_03_existing_folder(tmp_path, monkeypatch, snapshot):
    """Set up a project whose ``skills/`` holds ``setting-up-a-project/keep.txt``
    and an unrelated ``other/SKILL.md``, and install every skill into it
    without ``-f`` (``refused/``) and then with ``-f`` (``forced/``).
    """
    files = {
        "skills/setting-up-a-project/keep.txt": "mine\n",
        "skills/other/SKILL.md": "---\nname: other\n---\n",
    }
    root = _project(tmp_path, monkeypatch, files=files)
    refused = _scmd(["skills", "install", "-d", "skills"], root)
    refused_files = {**refused.files(), "output.txt": _listing(root)}
    forced = _scmd(["skills", "install", "-d", "skills", "-f"], root)
    forced_files = {**forced.files(), "output.txt": _listing(root)}
    snapshot(_cases({"refused": refused_files, "forced": forced_files}))


@scenario(
    "CH-SKILLS-04",
    fixture="none",
    intent="install with an unknown skill name: exit 2, one error line naming "
    "the unknown names and the skills (no usage line), nothing copied; "
    "without -d the skill goes to .github/skills/NAME",
    defects=("CHF-49",),
    note="normalization hides the Windows backslash in printed paths",
)
def test_ch_skills_04_unknown_name_and_default_folder(tmp_path, monkeypatch, snapshot):
    """Set up empty project folders and install two unknown names with a known
    one (``unknown/``) and one skill without ``-d`` (``default-folder/``).
    """
    unknown = _project(tmp_path, monkeypatch, "unknown")
    argv = ["skills", "install", "nope", "setting-up-a-project", "nada", "-d", "skills"]
    run_unknown = _scmd(argv, unknown)
    default = _project(tmp_path, monkeypatch, "default-folder")
    run_default = _scmd(["skills", "install", "migrating-from-0x"], default)
    snapshot(
        _cases(
            {
                "unknown": {**run_unknown.files(), "output.txt": _listing(unknown)},
                "default-folder": {
                    **run_default.files(),
                    "output.txt": _listing(default),
                },
            }
        )
    )


@scenario(
    "CH-SKILLS-05",
    fixture="none",
    intent="scmd without a command, with an unknown command, scmd --version, "
    "scmd skills without a subcommand or with an unknown one: argparse usage "
    "and error lines and exit 2, or the version line and exit 0",
    note="usage lines at COLUMNS=80; quotes around argparse's choices dropped "
    "(they differ between Python releases)",
)
def test_ch_skills_05_top_level(tmp_path, monkeypatch, snapshot):
    """Set up an empty project folder and run ``scmd`` and ``scmd skills``
    with no command, an unknown one and ``--version``.
    """
    root = _project(tmp_path, monkeypatch)
    runs = {
        "no-command": [],
        "unknown-command": ["bogus"],
        "version": ["--version"],
        "skills-no-subcommand": ["skills"],
        "skills-unknown-subcommand": ["skills", "bogus"],
        "skills-version": ["skills", "--version"],
    }
    snapshot(_cases({case: _scmd(argv, root).files() for case, argv in runs.items()}))


@scenario(
    "CH-SKILLS-06",
    fixture="none",
    intent="install with -d naming a file, not a folder: a Python traceback "
    "ending in NotADirectoryError and exit 1 (the exit code of 'folder exists')",
    defects=("CHF-47",),
    note="POSIX only (the error text is the system's); stderr cut to its last "
    "line; run as a subprocess (python -m sphinxcontrib.matlab_cli)",
)
def test_ch_skills_06_destination_is_a_file(tmp_path, monkeypatch, snapshot):
    """Set up a project with a file ``skills`` and install a skill with
    ``-d skills``, as a separate process (the exception leaves ``scmd``).
    """
    skip_unless_posix("the error text of a path through a file is the system's")
    root = _project(tmp_path, monkeypatch, files={"skills": "not a folder\n"})
    argv = ["install", "setting-up-a-project", "-d", "skills"]
    result = subprocess.run(
        [sys.executable, "-m", "sphinxcontrib.matlab_cli", "skills", *argv],
        capture_output=True,
        text=True,
        check=False,
        cwd=root,
        env={**os.environ, "PYTHON_COLORS": "0"},
    )
    lines = result.stderr.strip().splitlines()
    assert lines[0] == "Traceback (most recent call last):"
    snapshot(
        {
            "exit.txt": f"{result.returncode}\n",
            "stderr.txt": normalize(lines[-1] + "\n", [(root, "<cwd>")], PATTERNS),
            "output.txt": _listing(root),
        }
    )
