"""``quickstart.command``: ``scmd quickstart``, from the questions to the report.

It owns the command line, the answers and the answers file, the order of
a run, what a run prints and its exit code. It reads nothing itself but the
answers file: the facts are `quickstart.detect`'s, the report text is
`quickstart.report`'s, and every file and program is `quickstart.write`'s or
`apidoc.command.generate`'s.
"""

import argparse
import codecs
import json
import os
import sys
import time
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path, PurePath
from typing import Any, cast

from sphinxcontrib.matlab import config, reporting
from sphinxcontrib.matlab.api_check.rules import RULES
from sphinxcontrib.matlab.apidoc import command as apidoc
from sphinxcontrib.matlab.apidoc.pages import GROUPS, ApidocOptions, build_pages
from sphinxcontrib.matlab.command import (
    EXIT_OK,
    EXIT_PROBLEMS,
    EXIT_USAGE,
    WarningCount,
    add_version_flag,
    count_warnings,
    counted,
    fail,
)
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes
from sphinxcontrib.matlab.index import ProjectIndex
from sphinxcontrib.matlab.index import build as build_index
from sphinxcontrib.matlab.naming import PathReference
from sphinxcontrib.matlab.package_version import version
from sphinxcontrib.matlab.quickstart import detect, report, write
from sphinxcontrib.matlab.walk import (
    DEFAULT_EXCLUDE,
    PatternError,
    ProjectSettings,
    normalize_pattern,
    split_patterns,
    walk,
)

_ANSWERS_FILE = "scmd-quickstart.toml"
_HEADER = "# Answers of scmd quickstart: --answers FILE reads them back."
_KEYS = (
    "project",
    "author",
    "matlab_version",
    "group",
    "theme",
    "exclude",
    "markdown",
    "sidecars",
    "make",
    "guide",
    "api_pages",
    "napoleon_custom_sections",
)
_FOLDER_KEYS = ("search_path", "off_path_folders")
"""The answers that no question asks for; a file may give them."""
_SECTIONS_KEY = "napoleon_custom_sections"
_BOOLEANS = ("markdown", "sidecars", "guide")
_CHOICES: Mapping[str, tuple[str, ...]] = {
    "group": GROUPS,
    "make": ("uv", "plain"),
    "api_pages": ("commit", "generate"),
}
_SECTIONS_SHAPE = "a list of headings and [heading, style] pairs"
_MARKDOWN = ".md"
_DISTRIBUTION = detect.DISTRIBUTION
_NOT_PRINTED = (
    "Not printed: the command that installs matlabdomain from {source}, since a "
    'shell may change its $, %, `, " or !. Install it from there yourself.'
)


class _Stop(Exception):
    """The run ends with one error line and an exit code."""

    def __init__(self, message: str, code: int = EXIT_USAGE) -> None:
        super().__init__(message)
        self.code = code


# --- What is printed ----------------------------------------------------------


def _printable(text: str) -> str:
    """Return a text with what stdout's encoding cannot hold escaped.

    A redirected stdout of Windows has the code page of the system, which holds
    not every name of a folder or file.
    """
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    return text.encode(encoding, "backslashreplace").decode(encoding)


def _say(line: str) -> None:
    print(_printable(line))


def _posix(path: str | os.PathLike[str]) -> str:
    """Return a path as it is printed: with ``/`` on every system."""
    return PurePath(path).as_posix()


def _relative(path: str, start: str) -> str:
    return _posix(os.path.relpath(path, start))


def _reason(error: OSError) -> str:
    return error.strerror or str(error)


def _clean(text: str) -> str:
    """Return a text that UTF-8 can write: no lone surrogate of a file name."""
    return text.encode("utf-8", "replace").decode("utf-8")


# --- The answers --------------------------------------------------------------


def _section(entry: object) -> detect.Section:
    if isinstance(entry, str):
        return _clean(entry)
    if isinstance(entry, list | tuple) and len(entry) == 2:  # noqa: PLR2004 - a pair
        heading, style = entry
        if isinstance(heading, str) and isinstance(style, str):
            return _clean(heading), _clean(style)
    raise ValueError(f"{_SECTIONS_KEY} must be {_SECTIONS_SHAPE}, not {entry!r}.")


def _check(key: str, value: object) -> object:
    """Return an answer as the run keeps it, or raise ValueError.

    A value of the answers file and a reply go through this one rule.
    """
    if key in _BOOLEANS:
        if not isinstance(value, bool):
            raise ValueError(f"{key} must be true or false, not {value!r}.")
    elif key in _CHOICES:
        if value not in _CHOICES[key]:
            shown = " or ".join(map(repr, _CHOICES[key]))
            raise ValueError(f"{key} must be {shown}, not {value!r}.")
    elif key == "exclude":
        if not isinstance(value, list):
            raise ValueError("exclude must be a list of glob patterns.")
        for pattern in value:
            try:
                normalize_pattern(pattern)
            except PatternError as error:
                raise ValueError(f"exclude: {error}") from error
        value = [_clean(pattern) for pattern in cast("list[str]", value)]
    elif key in _FOLDER_KEYS:
        value = [str(folder) for folder in config.folder_list(key, value)]
    elif key == _SECTIONS_KEY:
        if not isinstance(value, list):
            raise ValueError(f"{key} must be a list, not {value!r}.")
        value = [_section(entry) for entry in value]
    else:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a text, not {value!r}.")
        if key == "matlab_version":
            try:
                detect.matlab_version(value)
            except ValueError as error:
                raise ValueError(f"{key} {error}") from error
        value = _clean(value)
    return value


def _read_answers(file: str) -> dict[str, object]:
    """Return the checked answers of a TOML file."""
    where = f"--answers {_posix(file)}"
    if os.path.isdir(file):
        # As saving says: Windows would say only "Permission denied".
        raise _Stop(f"{where}: it is a folder.")
    try:
        # An editor of Windows may put a byte-order mark first.
        data = tomllib.loads(Path(file).read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise _Stop(f"{where}: {_reason(error)}.") from error
    except (ValueError, RecursionError) as error:
        # ValueError: no TOML, not UTF-8, or a number too long for Python.
        raise _Stop(f"{where}: {error}.") from error
    if unknown := sorted(set(data) - {*_KEYS, *_FOLDER_KEYS}):
        raise _Stop(
            f"{where}: unknown keys {', '.join(unknown)}; the keys are "
            f"{', '.join((*_KEYS, *_FOLDER_KEYS))}."
        )
    answers: dict[str, object] = {}
    for key, value in data.items():
        try:
            answers[key] = _check(key, value)
        except ValueError as error:
            raise _Stop(f"{where}: {error}") from error
    return answers


def _scalar(value: object) -> str:
    """Return a TOML text or boolean."""
    if isinstance(value, bool):
        return "true" if value else "false"
    # JSON leaves DEL as it is, which TOML does not take.
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def _item(value: object) -> str:
    """Return an item of a list: a text, or a pair of napoleon_custom_sections."""
    if isinstance(value, str):
        return _scalar(value)
    pair = ", ".join(_scalar(part) for part in cast("Sequence[object]", value))
    return f"[{pair}]"


def _toml(value: object) -> str:
    """Return an answer as TOML: a value one level deep, without recursion."""
    if isinstance(value, bool | str):
        return _scalar(value)
    items = [_item(item) for item in cast("Sequence[object]", value)]
    if not items:
        return "[]"
    return "[\n" + "".join(f"    {item},\n" for item in items) + "]"


def _dumps(answers: Mapping[str, object]) -> str:
    """Return the answers file: the twelve answers, and the folders if given."""
    keys = (*_KEYS, *(key for key in _FOLDER_KEYS if key in answers))
    lines = [_HEADER, *(f"{key} = {_toml(answers[key])}" for key in keys)]
    return "\n".join(lines) + "\n"


# --- The questions -------------------------------------------------------------


def _yes_no(reply: str) -> bool:
    if reply.lower() in ("y", "yes"):
        return True
    if reply.lower() in ("n", "no"):
        return False
    raise ValueError("Answer y or n.")


def _shown(value: object) -> str:
    """Return a default as a question shows it."""
    if isinstance(value, bool):
        return "Y/n" if value else "y/N"
    if isinstance(value, list):
        return ", ".join(cast("list[str]", value)) or "none"
    return str(value)


def _read(question: str) -> str:
    """Return the reply to a question, asked again while it is no valid text."""
    while True:
        try:
            return input(_printable(question)).strip()
        except UnicodeDecodeError as error:
            _say(f"* {error}")


def _prompt(
    question: str, default: object, parse: Callable[[str], object], shown: str = ""
) -> object:
    """Ask until the reply is taken; an empty reply is the default."""
    text = f"> {question} [{shown or _shown(default)}]: "
    while True:
        reply = _read(text)
        try:
            return parse(reply) if reply else default
        except ValueError as error:
            _say(f"* {error}")


@dataclass
class _Answers:
    """The answers so far: from the file, else a reply, else the default."""

    values: dict[str, object]
    quiet: bool

    def ask(
        self,
        key: str,
        question: str,
        default: object,
        parse: Callable[[str], object] = str,
        shown: str = "",
    ) -> object:
        if key not in self.values:
            self.values[key] = (
                default
                if self.quiet
                else _prompt(
                    question, default, lambda reply: _check(key, parse(reply)), shown
                )
            )
        return self.values[key]

    def text(self, key: str) -> str:
        return cast("str", self.values[key])

    def flag(self, key: str) -> bool:
        return cast("bool", self.values[key])


# --- The docs folder -----------------------------------------------------------


def _inside(path: str, root: str) -> bool:
    """Return whether ``path`` is below ``root``, and not ``root`` itself."""
    try:
        common = os.path.commonpath([path, root])
    except ValueError:  # another drive of Windows
        return False
    folded = os.path.normcase(root)
    return os.path.normcase(common) == folded != os.path.normcase(path)


def _in_use(docs: str) -> bool:
    """Return whether ``docs`` is a file, or holds files and no ``conf.py``."""
    if os.path.isfile(os.path.join(docs, "conf.py")) or not os.path.exists(docs):
        return False
    if not os.path.isdir(docs):
        return True
    try:
        return bool(os.listdir(docs))
    except OSError as error:
        raise _Stop(f"cannot read {_posix(docs)} ({_reason(error)}).") from error


def _refuse_folder(docs: str, root: str) -> None:
    """Stop for a docs folder that no run could write."""
    name = _relative(docs, root)
    if _clean(name) != name:
        raise _Stop(
            f"-o {_posix(_clean(docs))}: the name of the folder is not valid UTF-8."
        )
    above = os.path.dirname(docs)
    while _inside(above, root):
        if os.path.isfile(above):
            raise _Stop(f"-o {_posix(docs)}: {_posix(above)} is a file.")
        above = os.path.dirname(above)


def _docs_folder(args: argparse.Namespace, root: str) -> str:
    """Return the Sphinx source directory to write, asked again when it is in use."""
    docs = os.path.abspath(args.output_dir or os.path.join(root, "docs"))
    while True:
        if not _inside(docs, root):
            raise _Stop(
                f"-o {_posix(docs)}: the Sphinx source directory must be inside ROOT."
            )
        _refuse_folder(docs, root)
        if not _in_use(docs):
            break
        in_use = f"{_relative(docs, root)} is in use: it has files but no conf.py."
        if args.quiet:
            raise _Stop(f"{in_use} Choose another folder with -o.")
        _say(in_use)
        reply = ""
        while not reply:
            reply = _read("> Sphinx source directory, relative to ROOT: ")
        docs = os.path.abspath(os.path.join(root, reply))
    if os.path.isfile(os.path.join(docs, "conf.py")) and not args.force:
        raise _Stop(
            f"{_relative(docs, root)}/conf.py exists, so nothing is written "
            "(--force rewrites the files scmd quickstart writes)."
        )
    return docs


# --- A run ----------------------------------------------------------------------


@dataclass(frozen=True)
class _Run:
    """What the steps of one run share."""

    args: argparse.Namespace
    file_types: FileTypes
    table: config.Table
    root: str
    docs: str
    git: write.GitState
    facts: detect.Facts
    answers: _Answers

    @property
    def docs_rel(self) -> str:
        return _relative(self.docs, self.root)

    def default(self, name: str) -> Any:
        return self.table.row(name).default


def _stop_for_changes(
    args: argparse.Namespace, git: write.GitState, facts: detect.Facts
) -> None:
    """Stop for uncommitted changes of a file a run edits; a dry run says so.

    Only ``uv add`` edits ``pyproject.toml``, and only in a uv project.
    """
    if not (git.dirty and facts.uv and facts.pyproject):
        return
    has = "has" if len(git.dirty) == 1 else "have"
    message = (
        f"{', '.join(git.dirty)} {has} uncommitted changes: commit or stash them "
        "first, so that git status shows exactly the edits of scmd quickstart."
    )
    if not args.dry_run:
        raise _Stop(message)
    _say(f"Would stop: {message}")


def _excluded(run: _Run) -> tuple[str, ...]:
    """Return the exclude patterns of the run."""
    try:
        submodules = [normalize_pattern(path) for path in run.facts.submodules]
    except PatternError as error:
        raise _Stop(f".gitmodules: {error}") from error
    answered = cast("list[str]", run.answers.values["exclude"])
    patterns = (*DEFAULT_EXCLUDE, *submodules, *answered)
    return tuple(normalize_pattern(pattern) for pattern in patterns)


def _search_path(run: _Run) -> detect.SearchPath:
    """Return the search path: the answers file's, else what is detected."""
    given = run.answers.values.get("search_path")
    if given is not None:
        return detect.SearchPath(
            config.folder_list("search_path", given), write.ANSWERS
        )
    settings = ProjectSettings(
        root=Path(run.root), exclude=_excluded(run), source_folder=Path(run.docs)
    )
    found = detect.search_path(settings, run.file_types, run.facts.project_path)
    off_path = _off_path(run)
    return replace(
        found, folders=tuple(each for each in found.folders if each not in off_path)
    )


def _off_path(run: _Run) -> tuple[PathReference, ...]:
    given = run.answers.values.get("off_path_folders", [])
    return config.folder_list("off_path_folders", given)


def _settings(run: _Run, path: detect.SearchPath, sidecars: bool) -> ProjectSettings:
    off_path = _off_path(run)
    try:
        config.check_folders(Path(run.root), path.folders, off_path)
    except config.ConfigError as error:
        # Only folders of the answers file can be wrong; name them by its keys.
        text = str(error)
        for key in _FOLDER_KEYS:
            text = text.replace(f"matlab_src_{key}", key)
        raise _Stop(f"--answers {_posix(run.args.answers)}: {text}") from error
    return ProjectSettings(
        root=Path(run.root),
        search_path=path.folders,
        off_path_folders=off_path,
        exclude=_excluded(run),
        sidecar_suffixes=(_MARKDOWN,) if sidecars else (),
        source_folder=Path(run.docs),
        version=detect.matlab_version(run.answers.values["matlab_version"]),
    )


def _candidates(run: _Run, path: detect.SearchPath) -> int:
    """Count the Markdown files next to the code."""
    walked = walk(_settings(run, path, sidecars=True), run.file_types)
    folders = {found.file.path.parent for found in walked.files}
    return sum(sidecar.path.parent in folders for sidecar in walked.sidecars)


def _ask_first(run: _Run) -> tuple[detect.SearchPath, int]:
    """Ask the questions that come before the index.

    Return the search path and the number of Markdown files.
    """
    answers, facts, root = run.answers, run.facts, run.root
    # The folder of a drive or of the file system has no name.
    name = _clean(os.path.basename(root)) or "project"
    project = answers.ask("project", "Project name", name)
    answers.ask("author", "Author names", run.git.author or f"The {project} authors")
    answers.ask("matlab_version", "MATLAB release the code targets", str(facts.version))
    answers.ask("group", "API pages per namespace or per folder", GROUPS[0])
    answers.ask(
        "exclude",
        "Folders and files not to document (patterns relative to ROOT, "
        "comma-separated)",
        [],
        split_patterns,
    )
    path = _search_path(run)
    candidates = 0
    if answers.ask("markdown", "Markdown pages with MyST", facts.myst, _yes_no):
        candidates = _candidates(run, path)
        answers.ask(
            "sidecars",
            f"Markdown notes next to the code as API pages ({candidates} found)",
            bool(candidates),
            _yes_no,
        )
    elif answers.values.setdefault("sidecars", False):
        raise _Stop("sidecars = true needs markdown = true.")
    answers.ask("make", "Make files through uv or plain", "uv" if facts.uv else "plain")
    answers.ask(
        "guide", "A build guide for contributors (BUILDING_DOCS.md)", True, _yes_no
    )
    answers.ask(
        "api_pages", "API pages committed, or generated before each build", "commit"
    )
    return path, candidates


def _ask_sections(run: _Run, headings: detect.Headings) -> None:
    answers = run.answers
    if not headings.sections:
        answers.values.setdefault(_SECTIONS_KEY, [])
        return
    if not answers.quiet and _SECTIONS_KEY not in answers.values:
        for line in report.section_lines(headings):
            _say(line)
    sections = list(headings.sections)
    answers.ask(
        _SECTIONS_KEY,
        "Use these napoleon_custom_sections",
        sections,
        lambda reply: sections if _yes_no(reply) else [],
        shown="Y/n",
    )


def _guide_install(install: detect.Install) -> detect.Install:
    """Return the install a contributor's guide names: no folder of this machine.

    In place of a folder, or of an address that a shell may change, it names the
    running version as the lowest, so that pip takes no older release, which
    cannot build the pages written here.
    """
    local = install.requirement.startswith(f"{_DISTRIBUTION} @ file:")
    if install.form == "editable" or local or not write.printable(install):
        # A requirement cannot name a local version (+g<sha>).
        lowest = version().split("+")[0]
        return detect.Install("version", f"{_DISTRIBUTION}>={lowest}")
    return install


def _context(
    run: _Run,
    sections: Sequence[detect.Section],
    path: detect.SearchPath,
    options: ApidocOptions,
) -> write.Context:
    answers, facts = run.answers, run.facts
    install = _guide_install(facts.install)
    theme = answers.text("theme")
    markdown = answers.flag("markdown")
    return write.Context(
        project=answers.text("project"),
        author=answers.text("author"),
        copyright=f"{time.strftime('%Y')}, {answers.text('author')}",
        theme=theme,
        root=_relative(run.root, run.docs),
        docs=run.docs_rel,
        matlab_version=answers.text("matlab_version"),
        group=options.group,
        page_size=options.page_size,
        default_exclude=DEFAULT_EXCLUDE,
        exclude=tuple(cast("list[str]", answers.values["exclude"])),
        search_path=tuple(map(str, path.folders)),
        path_source=path.source,
        off_path_folders=tuple(map(str, _off_path(run))),
        export=tuple(config.EXPORT.splitlines()),
        submodules=bool(facts.submodules),
        markdown=markdown,
        sidecars=answers.flag("sidecars"),
        uv=answers.text("make") == "uv",
        generate=answers.text("api_pages") == "generate",
        guide=answers.flag("guide"),
        sections=tuple(sections),
        api_check_rules=RULES,
        external_names=tuple(run.default("matlab_external_names")),
        install=write.pip_lines(write.requirements(theme, markdown, install), install),
    )


def _dependencies(run: _Run) -> bool:
    """Add the docs dependencies, or print how; return whether ``uv add`` ran."""
    facts, answers = run.facts, run.answers
    needed = write.requirements(
        answers.text("theme"), answers.flag("markdown"), facts.install
    )
    commands = write.uv_commands(needed, facts.install)
    shown = [write.shell(command) for command in commands]
    hidden = ""
    if not write.printable(facts.install):
        # The last command installs the package from a folder or an address
        # that a shell may change: it runs without a shell, and is not printed.
        hidden = _install_source(facts.install)
        shown[-1] = f"the command that installs matlabdomain from {hidden}"
    printed = shown[:-1] if hidden else shown
    # Without ROOT/pyproject.toml, uv add would edit a project above ROOT.
    if facts.uv and facts.pyproject:
        if run.args.dry_run:
            header = "Would run:"
        elif not run.git.work_tree:
            header = "Not in a git repository; run:"
        elif run.git.untracked:
            header = (
                f"git does not track {', '.join(run.git.untracked)}, so git "
                "restore could not undo uv add; run:"
            )
        elif (uv := write.uv_path()) is None:
            header = "uv was not found; run:"
        elif write.batch_file(uv):
            header = (
                "uv is a batch file here, not the program uv.exe that make.bat "
                "needs; install uv with its installer, then run:"
            )
        else:
            for command, line in zip(commands, shown, strict=True):
                _say(f"Running {line}")
                ran = write.run_uv(command, Path(run.root))
                if ran.status:
                    raise _Stop(f"{line} failed:\n{ran.output}", EXIT_PROBLEMS)
            return True
        lines: Sequence[str] = printed
    else:
        header = "Install the docs dependencies:"
        if answers.text("make") == "uv":
            lines = printed if facts.pyproject else ["uv init --bare", *printed]
        else:
            # pip_lines leaves out the install from a folder it cannot print.
            lines = write.install_lines(needed, facts.install, facts.pyproject)
    if hidden:
        lines = [*lines, _NOT_PRINTED.format(source=hidden)]
    _say(header)
    for line in lines:
        _say(f"  {line}")
    return False


def _install_source(install: detect.Install) -> str:
    """Return where an install is from: its folder with ``/``, or its address."""
    if install.form == "editable":
        return _posix(install.requirement)
    return install.requirement.partition("@ ")[2]


def _git_lines(run: _Run) -> None:
    """Add the lines of the docs folder's git files; a dry run prints them.

    They go into the docs folder, so that they cover no file of the project
    and need no change of the root's ``.gitignore`` and ``.gitattributes``.
    Being files of the docs folder, they are written outside a git work tree
    too. With committed API pages, the line that ignores them goes: an
    earlier run with generated pages wrote it.
    """
    ignored = ["/_build/"]
    api_line = f"/{write.API_DIR}/"
    if run.answers.text("api_pages") == "generate":
        ignored.append(api_line)
    else:
        _drop_api_line(run, api_line)
    wanted = {".gitignore": ignored, ".gitattributes": [write.GITATTRIBUTES_LINE]}
    for git_file, lines in wanted.items():
        file = Path(run.docs, git_file)
        name = f"{run.docs_rel}/{git_file}"
        missing = write.missing_lines(file, lines)
        if not missing:
            continue
        if run.args.dry_run:
            verb = "Would add to"
        else:
            verb = "Adding to"
            write.append_lines(file, missing)
        for line in missing:
            _say(f"{verb} {name}: {line}")


def _drop_api_line(run: _Run, line: str) -> None:
    """Take the line that ignores the API pages out of ``<docs>/.gitignore``.

    Then git sees the committed pages. A dry run only says so.
    """
    file = Path(run.docs, ".gitignore")
    name = f"{run.docs_rel}/.gitignore"
    if run.args.dry_run:
        if write.missing_lines(file, [line]):
            return
        verb = "Would remove from"
    else:
        if not write.remove_lines(file, [line]):
            return
        verb = "Removing from"
    _say(f"{verb} {name}: {line} (the API pages are committed)")


def _write(
    run: _Run, index: ProjectIndex, context: write.Context, options: ApidocOptions
) -> tuple[write.Written, apidoc.Result, bool]:
    """Run steps 8.4 to 8.7: dependencies, git lines, docs files and pages."""
    args = run.args
    files = write.render(context)
    try:
        installed = _dependencies(run)
        written = write.write_files(Path(run.docs), files, dry_run=args.dry_run)
        verbs = (
            ("Would create", "Would update")
            if args.dry_run
            else ("Creating", "Updating")
        )
        for verb, names in zip(verbs, (written.created, written.updated), strict=True):
            for name in names:
                _say(f"{verb} file {run.docs_rel}/{name}.")
        # After the files: the docs folder exists then.
        _git_lines(run)
        result = apidoc.generate(
            index,
            run.file_types,
            options,
            Path(run.docs, write.API_DIR),
            force=args.force,
            dry_run=args.dry_run,
        )
    except OSError as error:
        path = _posix(error.filename or run.docs)
        raise _Stop(
            f"cannot write {path} ({_reason(error)}).", EXIT_PROBLEMS
        ) from error
    removing = "Would remove file" if args.dry_run else "Removing file"
    for name in result.removed:
        _say(f"{removing} {run.docs_rel}/{write.API_DIR}/{name}.")
    if pages := len(result.created) + len(result.updated):
        verb = "Would write" if args.dry_run else "Writing"
        _say(f"{verb} {counted(pages, 'API page')} in {run.docs_rel}/{write.API_DIR}.")
    return written, result, installed


def _finish(run: _Run, warnings: WarningCount) -> tuple[str, int]:
    """Step 8 and the report: index, ask the rest, write and print.

    Return the summary line without its time, and the number of warnings.
    """
    answers, facts = run.answers, run.facts
    path, candidates = _ask_first(run)
    settings = _settings(run, path, answers.flag("sidecars"))
    index = build_index(settings, run.file_types)
    reporting.warn_all(index.warnings())
    # The other options are the defaults of the config table, as in conf.py.
    options = ApidocOptions(
        group=answers.text("group"), page_size=run.default("matlab_apidoc_page_size")
    )
    # The pages that step 8.7 writes; the theme's cost grows with them.
    pages = len(build_pages(index, run.file_types, options).pages)
    answers.ask("theme", "HTML theme", detect.suggested_theme(pages))
    survey = detect.survey(index)
    headings = detect.napoleon_headings(survey)
    _ask_sections(run, headings)
    sections = cast("list[detect.Section]", answers.values[_SECTIONS_KEY])
    context = _context(run, sections, path, options)
    written, result, installed = _write(run, index, context, options)
    found = report.Report(
        facts=facts,
        index=index,
        survey=survey,
        headings=headings,
        search_path=path,
        candidates=candidates,
        matlab_version=context.matlab_version,
        theme=context.theme,
        markdown=context.markdown,
        sidecars=context.sidecars,
        make=answers.text("make"),
        api_pages=answers.text("api_pages"),
        pages=len(result.pages),
        docs=run.docs_rel,
        dry_run=run.args.dry_run,
        installed=installed,
    )
    for line in report.lines(found, run.file_types):
        _say(line)
    mode = "Dry run: " if run.args.dry_run else ""
    files = len(written.created) + len(written.updated)
    summary = (
        f"{mode}{counted(files, 'file')} in {run.docs_rel}, "
        f"{counted(len(result.pages), 'API page')}; "
        f"{counted(len(index.files), 'file')} indexed"
    )
    return summary, warnings.count


def _differs(file: str, text: str) -> bool:
    """Return whether a file exists and holds something else than the text.

    CRLF counts as LF: a Windows checkout may give a committed file CRLF. A
    byte-order mark counts as nothing, as it does when the answers are read.
    """
    try:
        held = Path(file).read_bytes()
    except OSError:
        # One that is there and cannot be read is not known to hold the text;
        # a path below a file is none.
        return os.path.lexists(file)
    held = held.removeprefix(codecs.BOM_UTF8).replace(b"\r\n", b"\n")
    return held != text.encode("utf-8")


def _save(run: _Run) -> None:
    """Offer to save the answers; the end of input saves nothing."""
    args = run.args
    default = os.path.abspath(args.answers or os.path.join(run.root, _ANSWERS_FILE))
    text = _dumps(run.answers.values)
    try:
        if not _prompt("Save the answers to a file", args.dry_run, _yes_no):
            return
        reply = _read(f"> File [{_posix(default)}]: ")
        file = os.path.join(run.root, reply) if reply else default
        if os.path.isdir(file):
            raise _Stop(f"cannot write {_posix(file)}: it is a folder.", EXIT_PROBLEMS)
        if _differs(file, text) and not _prompt(
            f"{_posix(file)} exists; write it over?", False, _yes_no
        ):
            return
    except EOFError:
        print()
        return
    try:
        Path(file).write_text(text, "utf-8", newline="\n")
    except OSError as error:
        raise _Stop(
            f"cannot write {_posix(file)} ({_reason(error)}).", EXIT_PROBLEMS
        ) from error
    _say(f"Saved the answers: --answers {_posix(file)} reads them back.")


def _start(args: argparse.Namespace, file_types: FileTypes) -> None:
    started = time.perf_counter()
    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        raise _Stop(f"ROOT '{_posix(args.root)}' is not a folder.")
    given = {} if args.answers is None else _read_answers(args.answers)
    docs = _docs_folder(args, root)
    git = write.git_state(Path(root))
    try:
        table = config.table(file_types)
    except FileTypeError as error:
        raise _Stop(str(error)) from error
    facts = detect.facts(Path(root))
    _stop_for_changes(args, git, facts)
    if git.submodules is not None:
        # As conf.py reads .gitmodules at each build: through git.
        facts = replace(facts, submodules=git.submodules)
    answers = _Answers(given, args.quiet)
    run = _Run(args, file_types, table, root, docs, git, facts, answers)
    with count_warnings() as warnings:
        summary, count = _finish(run, warnings)
    seconds = time.perf_counter() - started
    _say(f"{summary}, {counted(count, 'warning')}, {seconds:.2f} s.")
    if not args.quiet:
        _save(run)


# --- The command line -----------------------------------------------------------


def _parser(prog: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        allow_abbrev=False,
        description=(
            "Set up Sphinx documentation for the MATLAB project in ROOT: a Sphinx "
            "source directory (conf.py, index.rst, make files, a build guide, a "
            ".gitignore, a .gitattributes and the API pages of scmd apidoc) and "
            "the docs dependencies. It asks one question per choice, with what it "
            "detects as the default, and prints a report of the project."
        ),
        epilog=(
            "It stops before writing anything when DOCS/conf.py exists (unless "
            "--force) or, in a uv project, when git shows uncommitted changes of "
            "pyproject.toml. Outside DOCS "
            "it changes only pyproject.toml, through uv add, and the answers file "
            "you save. It never touches uv.lock, the project's MATLAB code or CI, "
            "and never commits."
        ),
    )
    parser.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    add_version_flag(parser)
    parser.add_argument(
        "root",
        metavar="ROOT",
        nargs="?",
        default=".",
        help="the MATLAB project root (default: the working folder)",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        metavar="DOCS",
        help="the Sphinx source directory, inside ROOT (default: ROOT/docs)",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="ask nothing: the answers file, then the defaults",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="write nothing; print what would be written and the report",
    )
    parser.add_argument(
        "-a",
        "--answers",
        metavar="FILE",
        help="the answers of a TOML file; ask only for the others",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="when DOCS/conf.py exists, write the command's own files again",
    )
    return parser


def main(
    argv: Sequence[str], file_types: FileTypes, prog: str = "scmd quickstart"
) -> int:
    """Run ``scmd quickstart`` with the arguments ``argv``; return the exit code.

    Parameters
    ----------
    argv : sequence of str
        The command line after the command's name.
    file_types : FileTypes
        The file types of the run.
    prog : str, optional
        The name in usage and error lines.

    Returns
    -------
    int
        `EXIT_OK` for a run that completed, with or without warnings;
        `EXIT_PROBLEMS` when ``uv add`` fails, a file cannot be written or the
        run is interrupted; `EXIT_USAGE` when it stops before writing
        anything. ``-h``, ``-V`` and a bad command line raise `SystemExit`, as
        argparse does.
    """
    args = _parser(prog).parse_args(argv)
    try:
        _start(args, file_types)
    except _Stop as stop:
        return fail(prog, str(stop), stop.code)
    except (KeyboardInterrupt, EOFError):
        print("\n[Interrupted.]")
        return EXIT_PROBLEMS
    return EXIT_OK
