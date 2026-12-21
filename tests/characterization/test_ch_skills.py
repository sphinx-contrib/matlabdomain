"""CH-SKILLS: ``scmd skills``, listing the package's skills and installing them.

Every run is ``scmd ...`` in process (``run_cli``) in an empty project
folder below ``tmp_path``; nothing is built. ``COLUMNS`` is fixed, so that
argparse's usage lines do not depend on the terminal, and ``PYTHON_COLORS=0``
keeps Python 3.14's argparse colours out (normalization drops ANSI codes too).

A run's files: ``exit.txt``, ``stdout.txt``, ``stderr.txt`` and, for an
install, ``output.txt`` (the files below the project folder after the run,
one per line) or ``files/...`` (their text, for one installed skill). The
command prints paths with ``/`` on every system.

argparse lists the choices of an invalid command with quotes in some Python
releases and without in others (seen: quotes in 3.11.18, 3.13.18, 3.15.2 and
3.16.0a1, none in 3.12.16 and 3.14.3): a pattern drops those quotes.
"""

import re
from pathlib import Path

from characterization.charsnap import Run, run_cli, scenario, tree_files, write_files
from sphinxcontrib.matlab.skills import command as skills_command

#: The skills that ship with the package.
NAMES = ["migrating-from-0x", "setting-up-a-project"]
#: The package folder the skills are copied from.
PACKAGE = Path(skills_command.__file__).parent
#: "(choose from 'list', 'install')" in some Python releases.
_CHOICE_QUOTES = re.compile(r"'([\w-]+)'(?=[,)])")


def _project(tmp_path, monkeypatch, case="project", files=None):
    """Return a new project folder ``tmp_path/case`` holding ``files``.

    The terminal width is fixed, and colours are off.
    """
    monkeypatch.setenv("COLUMNS", "80")
    monkeypatch.setenv("PYTHON_COLORS", "0")
    root = tmp_path / case
    root.mkdir()
    write_files(root, files or {})
    return root


def _scmd(argv, cwd) -> Run:
    """Run ``scmd <argv>`` in ``cwd`` and return the normalized run."""
    run = run_cli(argv, cwd)
    return Run(
        run.exit,
        _CHOICE_QUOTES.sub(r"\1", run.stdout),
        _CHOICE_QUOTES.sub(r"\1", run.stderr),
    )


def _listing(folder):
    """Return the relative paths of the files below ``folder``, one per line.

    They come sorted as strings.
    """
    folder = Path(folder)
    found = [
        path.relative_to(folder).as_posix()
        for path in folder.rglob("*")
        if path.is_file()
    ]
    return "".join(f"{item}\n" for item in sorted(found))


def _package_files(name):
    """Return the files of the package's skill ``name`` as ``tree_files`` does.

    A ``__pycache__`` folder is not read: a test that loads a script leaves
    one, whose files are no text, and the command does not copy it.
    """
    folder = PACKAGE / name
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        .decode("utf-8")
        .replace("\r\n", "\n")
        for path in sorted(folder.rglob("*"), key=lambda found: found.as_posix())
        if path.is_file() and "__pycache__" not in path.relative_to(folder).parts
    }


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
    "to 79 columns at spaces only and indented four spaces; exit 0",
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
)
def test_ch_skills_02_install(tmp_path, monkeypatch, snapshot):
    """Install one skill, one named twice and every skill, each into its project.

    One skill goes into ``.claude/skills`` (``one/``: the copied text in
    ``files/``), the same skill named twice (``twice/``), and every skill into
    ``.agents/skills`` (``all/``: the list of copied files; the test checks
    that each copy is the package's folder).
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
    "1, one error line per existing folder, a last line that says --force "
    "replaces them, and nothing copied (not even the missing skill); with -f "
    "that folder is replaced and other folders in DIR stay",
    defects=("CHF-49",),
)
def test_ch_skills_03_existing_folder(tmp_path, monkeypatch, snapshot):
    """Install every skill into a ``skills/`` that holds one of them already.

    ``skills/`` holds ``setting-up-a-project/keep.txt`` and an unrelated
    ``other/SKILL.md``. The install runs without ``-f`` (``refused/``) and
    then with ``-f`` (``forced/``).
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
    intent="install with an unknown skill name: exit 2, the usage line and one "
    "error line naming the unknown names and the skills, nothing copied; "
    "without -d the skill goes to .github/skills/NAME",
    defects=("CHF-49",),
)
def test_ch_skills_04_unknown_name_and_default_folder(tmp_path, monkeypatch, snapshot):
    """Install unknown names with a known one, and one skill without ``-d``.

    Two unknown names and a known one go to ``unknown/``; the skill without
    ``-d`` to ``default-folder/``.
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
    """Run ``scmd`` and ``scmd skills`` with no command, an unknown one and ``-V``."""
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
    intent="install with -d naming a file, not a folder: one error line that "
    "says DIR is not a folder, exit 2 (a bad command line), no traceback and "
    "nothing copied",
    defects=("CHF-47",),
)
def test_ch_skills_06_destination_is_a_file(tmp_path, monkeypatch, snapshot):
    """Install a skill with ``-d skills`` where ``skills`` is a file."""
    root = _project(tmp_path, monkeypatch, files={"skills": "not a folder\n"})
    argv = ["skills", "install", "setting-up-a-project", "-d", "skills"]
    run = _scmd(argv, root)
    snapshot({**run.files(), "output.txt": _listing(root)})
