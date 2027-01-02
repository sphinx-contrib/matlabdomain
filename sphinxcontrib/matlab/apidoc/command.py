"""``apidoc.command``: ``scmd apidoc``, the command that writes the API pages.

It reads ``conf.py``, builds the index of the project, renders the pages that
`apidoc.pages` describes from jinja2 templates and writes them below one
output folder. It hides how a page's text is made, and how the pages already
in the folder are kept, written over, renamed and removed. `generate` is the
writing alone; `main` is the command line around it.
"""

import argparse
import os
import sys
import time
import traceback
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import jinja2
from sphinx.config import Config
from sphinx.errors import ConfigError

from sphinxcontrib.matlab import config as matlab_config
from sphinxcontrib.matlab import reporting
from sphinxcontrib.matlab.apidoc.pages import ApidocOptions, Page, build_pages
from sphinxcontrib.matlab.command import (
    EXIT_OK,
    EXIT_PROBLEMS,
    add_directory_arguments,
    add_version_flag,
    count_warnings,
    counted,
    directories,
    fail,
    read_conf,
)
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes
from sphinxcontrib.matlab.index import ProjectIndex
from sphinxcontrib.matlab.index import build as build_index
from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.owned_files import (
    API_PAGE_MARKER,
    Outcome,
    is_link,
    remove_owned,
    rename_case,
    write_if_changed,
)
from sphinxcontrib.matlab.walk import ProjectSettings

PREFIX = "[scmd apidoc]"
"""What the messages of this command start with."""

TEMPLATES = Path(__file__).parent / "templates"
"""The folder of the five default templates."""

_WINDOWS = os.name == "nt"
_WINDOWS_LIMIT = 259
_RESERVED = (".", "_")
_RULES = "=-~"
_PUNCTUATION = frozenset("!\"#$%&'()*+,-/:;<=>?@[\\]^_`{|}~")

# --- The filters and the environment -----------------------------------------


def _escape(text: object) -> str:
    """Put a backslash before each ASCII punctuation mark, but a ``.`` inside."""
    text = "".join(f"\\{c}" if c in _PUNCTUATION else c for c in str(text))
    return "\\" + text if text.startswith(".") else text


def _heading(text: object, level: int = 1) -> str:
    """Return the text, a line break and its underline of ``=``, ``-`` or ``~``."""
    text = str(text)
    width = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)
    return f"{text}\n{_RULES[level - 1] * width}"


class _TemplateFailed(jinja2.TemplateError):
    """A template that cannot be loaded, compiled or rendered.

    Attributes
    ----------
    filename : str or None
        The template file that failed, when it is known.
    lineno : int or None
        The line in that file, when it is known.
    """

    def __init__(
        self, message: str, filename: str | None = None, lineno: int | None = None
    ) -> None:
        super().__init__(message)
        self.filename = filename
        self.lineno = lineno


class _Loader(jinja2.FileSystemLoader):
    """The loader of the folders; it names the file that is not UTF-8."""

    def get_source(self, environment, template):  # type: ignore[no-untyped-def]
        try:
            return super().get_source(environment, template)
        except UnicodeDecodeError as error:
            pieces = jinja2.loaders.split_template_path(template)
            found = next(
                os.path.join(folder, *pieces)
                for folder in self.searchpath
                if os.path.isfile(os.path.join(folder, *pieces))
            )
            raise _TemplateFailed(f"UnicodeDecodeError: {error}", found) from error


def _environment(templatedir: Path | None) -> jinja2.Environment:
    """Return the environment: the project's templates first, then the defaults."""
    folders = [TEMPLATES] if templatedir is None else [templatedir, TEMPLATES]
    environment = jinja2.Environment(
        loader=_Loader(folders), undefined=jinja2.StrictUndefined
    )
    environment.filters["e"] = environment.filters["escape"] = _escape
    environment.filters["heading"] = _heading
    return environment


def _failure(error: Exception) -> _TemplateFailed:
    """Return what to raise for an exception of loading or running a template.

    The file and line are those of the innermost template frame of the
    traceback, which jinja2 has rewritten to point into the template files.
    """
    if isinstance(error, jinja2.TemplateError):
        message = str(error.message)
    else:
        message = f"{type(error).__name__}: {error}"
    if isinstance(error, jinja2.TemplateSyntaxError) and error.filename:
        return _TemplateFailed(message, error.filename, error.lineno)
    frames = [
        (frame.f_code.co_filename, line)
        for frame, line in traceback.walk_tb(error.__traceback__)
        if "__jinja_exception__" in frame.f_globals
    ]
    return _TemplateFailed(message, *frames[-1]) if frames else _TemplateFailed(message)


def _render(environment: jinja2.Environment, page: Page) -> str:
    """Return the text of a page: the marker, a blank line, the template's text.

    Whatever loading or running the template raises (a syntax error, a missing
    template, ``{{ 1 / 0 }}``, a file that is not UTF-8) is raised as a
    ``jinja2.TemplateError`` that names the file and line when it knows them.
    """
    try:
        body = environment.get_template(page.template).render(dict(page.context))
    except _TemplateFailed:
        raise
    except Exception as error:
        raise _failure(error) from error
    return f"{API_PAGE_MARKER.text}\n\n{body.strip(chr(10))}\n"


# --- Writing the pages -------------------------------------------------------


@dataclass(frozen=True)
class Result:
    """What `generate` did, as paths relative to the output folder with ``/``.

    Attributes
    ----------
    pages : tuple of str
        The names of all pages, sorted.
    created, updated, unchanged, kept : tuple of str
        The page files; each is in exactly one of them.
    renamed : tuple of str
        Files and folders that got the case of a page's path.
    removed : tuple of str
        Marked files that are no page of this run.
    """

    pages: tuple[str, ...]
    created: tuple[str, ...] = ()
    updated: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()
    kept: tuple[str, ...] = ()
    renamed: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()

    @property
    def changed(self) -> bool:
        """Whether a page is created, written over, renamed or removed."""
        return bool(self.created or self.updated or self.renamed or self.removed)


def _warn(message: str) -> None:
    reporting.warn(ProjectWarning("apidoc", message), prefix=PREFIX)


def _stale_pages(output_dir: Path) -> list[Path]:
    """Return the ``.rst`` files below the folder.

    Links and folders whose names start with ``.`` or ``_`` are not entered.
    """
    found: list[Path] = []
    for folder, names, files in os.walk(output_dir):
        names[:] = sorted(
            name
            for name in names
            if not name.startswith(_RESERVED)
            and not is_link(os.lstat(os.path.join(folder, name)))
        )
        found.extend(Path(folder, f) for f in sorted(files) if f.endswith(".rst"))
    return found


def _as_renamed(
    files: Sequence[Path], output_dir: Path, renamed: Sequence[str]
) -> tuple[Path, ...]:
    """Return the files as a run finds them after the planned renames.

    A dry run renames nothing, so it spells each renamed folder or file as it
    will be, and gives the files the order of a walk over those names.
    """
    found: list[list[str]] = []
    for file in files:
        parts = list(file.relative_to(output_dir).parts)
        for path in renamed:
            new = path.split("/")
            head = parts[: len(new)]
            if [p.casefold() for p in head] == [p.casefold() for p in new]:
                parts[: len(new)] = new
        found.append(parts)
    # The files of a folder come before those of its subfolders.
    found.sort(key=lambda parts: (parts[:-1], parts[-1]))
    return tuple(output_dir.joinpath(*parts) for parts in found)


def _behind_link(output_dir: Path, file: str) -> bool:
    """Return whether a page's file, or a folder of its path, is a link.

    Only what is below ``output_dir`` is looked at: the folder itself may be a
    link, as the user's choice. A part that does not exist is no link, and
    nothing below it exists.
    """
    path = output_dir
    for part in file.split("/"):
        path = path / part
        try:
            if is_link(os.lstat(path)):
                return True
        except OSError:
            return False
    return False


def generate(  # noqa: PLR0913 - the interface of the spec
    index: ProjectIndex,
    file_types: FileTypes,
    options: ApidocOptions,
    output_dir: Path,
    *,
    templatedir: Path | None = None,
    remove_old: bool = True,
    force: bool = False,
    dry_run: bool = False,
) -> Result:
    """Write the pages of an index below ``output_dir`` and say what happened.

    Nothing is printed; the warnings of the page model and of this function go
    to `reporting` with the prefix ``[scmd apidoc]``. Every page is rendered
    before the first is written. A file is written over, renamed or removed
    only when it carries the marker, or with ``force`` (a removal never). A
    page whose file, or a folder above it below ``output_dir``, is a link is
    not written or renamed.

    Parameters
    ----------
    index : ProjectIndex
        The index of the project.
    file_types : FileTypes
        The file types of the run.
    options : ApidocOptions
        What shapes the pages.
    output_dir : Path
        The absolute output folder.
    templatedir : Path or None, optional
        A folder of templates that replace the defaults.
    remove_old : bool, optional
        Remove marked pages that are no page of this run.
    force : bool, optional
        Also write over and rename files without the marker.
    dry_run : bool, optional
        Write, rename and remove nothing; the result is the same.

    Returns
    -------
    Result
        What was, or with ``dry_run`` would be, done.

    Raises
    ------
    jinja2.TemplateError
        When a template cannot be loaded, compiled or rendered.
    OSError
        When a page cannot be read, written, renamed or removed.
    """
    model = build_pages(index, file_types, options)
    reporting.warn_all(model.warnings, prefix=PREFIX)
    environment = _environment(templatedir)
    texts = {page.name: _render(environment, page) for page in model.pages}
    files = {name: f"{name}.rst" for name in texts}
    for file in files.values():
        path = (output_dir / file).as_posix()
        if _WINDOWS and len(path) > _WINDOWS_LIMIT:
            _warn(
                f"{path} has {len(path)} characters; Windows allows "
                f"{_WINDOWS_LIMIT} unless long paths are enabled."
            )
    linked = {file for file in files.values() if _behind_link(output_dir, file)}
    for file in sorted(linked):
        _warn(
            f"{(output_dir / file).as_posix()} is a link, or is below one in the "
            "output folder; it is kept, since a run writes only below the "
            "output folder."
        )
    cases = rename_case(
        output_dir,
        [file for file in files.values() if file not in linked],
        API_PAGE_MARKER,
        force=force,
        dry_run=dry_run,
    )
    for file, reason in cases.failed:
        raise OSError(None, reason, str(output_dir / file))
    skipped = linked | {path for path, _ in cases.kept}
    for path, found in cases.kept:
        _warn(
            f"{(output_dir / found).as_posix()} has no marker line and its name "
            f"differs from {path} only by case; it is kept (-f overwrites it)."
        )
    outcomes: dict[Outcome, list[str]] = {outcome: [] for outcome in Outcome}
    for name, text in texts.items():
        file = files[name]
        if file in skipped:
            outcomes[Outcome.KEPT].append(file)
            continue
        outcome = write_if_changed(
            output_dir / file, text, API_PAGE_MARKER, force=force, dry_run=dry_run
        )
        outcomes[outcome].append(file)
        if outcome is Outcome.KEPT:
            _warn(
                f"{(output_dir / file).as_posix()} has no marker line; "
                "it is kept (-f overwrites it)."
            )
    removed: tuple[Path, ...] = ()
    if remove_old and output_dir.is_dir():
        removed = remove_owned(
            _stale_pages(output_dir),
            API_PAGE_MARKER,
            keep=[output_dir / file for file in files.values()],
            root=output_dir,
            dry_run=dry_run,
        )
        if dry_run:
            removed = _as_renamed(removed, output_dir, cases.renamed)
    return Result(
        tuple(texts),
        tuple(outcomes[Outcome.CREATED]),
        tuple(outcomes[Outcome.UPDATED]),
        tuple(outcomes[Outcome.UNCHANGED]),
        tuple(outcomes[Outcome.KEPT]),
        cases.renamed,
        tuple(path.relative_to(output_dir).as_posix() for path in removed),
    )


# --- The command line --------------------------------------------------------


def _parser(prog: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        allow_abbrev=False,
        description=(
            "Write the API pages of the MATLAB project that conf.py documents: "
            "one page per namespace, or per folder. A page that "
            "starts with the marker line is written again when it changes and "
            "removed when it is no longer a page; any other file is left alone."
        ),
        epilog=(
            "Every setting comes from conf.py: matlab_src_code_project_root and "
            "matlab_apidoc_output_dir (both required), the other matlab_src_* "
            "values, matlab_version and the other matlab_apidoc_* values. Their "
            "relative paths start at SPHINX_SOURCE_DIRECTORY, as in a build, "
            "also with --conf-dir."
        ),
    )
    parser.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    add_version_flag(parser)
    add_directory_arguments(parser)
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="also write over files without the marker",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="write, rename and remove nothing; list what would change",
    )
    parser.add_argument(
        "-k",
        "--check",
        action="store_true",
        help="a dry run that exits with 1 if a page would change",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="no output on stdout; warnings and errors stay on stderr",
    )
    return parser


def _folder(source: Path, conf: Config, name: str) -> Path | None:
    """Return a path setting made absolute from the Sphinx source directory."""
    value = conf[name]
    return None if value is None else Path(os.path.abspath(source / value))


def _settings(
    conf: Config, source: Path, conf_dir: Path, file_types: FileTypes
) -> tuple[
    tuple[ProjectWarning, ...], ProjectSettings, ApidocOptions, Path, Path | None
]:
    """Check what the command uses; return its settings, or raise ConfigError."""
    rows = matlab_config.table(file_types)
    runs = frozenset({matlab_config.Run.APIDOC})
    warnings = (
        *matlab_config.check_start(conf, rows, runs),
        *matlab_config.check_builder(conf, rows, runs),
    )
    conf_py = (conf_dir / "conf.py").as_posix()
    if conf.matlab_src_code_project_root is None:
        raise ConfigError(f"matlab_src_code_project_root is required in {conf_py}.")
    settings = matlab_config.project_settings(conf, source, file_types)
    output_dir = _folder(source, conf, "matlab_apidoc_output_dir")
    if output_dir is None:
        raise ConfigError(f"matlab_apidoc_output_dir is required in {conf_py}.")
    if output_dir.exists() and not output_dir.is_dir():
        raise ConfigError(
            f"matlab_apidoc_output_dir '{output_dir.as_posix()}' is not a folder."
        )
    templatedir = _folder(source, conf, "matlab_apidoc_templatedir")
    if templatedir is not None and not templatedir.is_dir():
        raise ConfigError(
            f"matlab_apidoc_templatedir '{templatedir.as_posix()}' is not a folder."
        )
    options = ApidocOptions(
        group=conf.matlab_apidoc_group,
        separate=conf.matlab_apidoc_separate,
        maxdepth=conf.matlab_apidoc_maxdepth,
        tocfile=conf.matlab_apidoc_tocfile,
        page_size=conf.matlab_apidoc_page_size,
        private=conf.matlab_apidoc_private,
    )
    return warnings, settings, options, output_dir, templatedir


def _say(line: str) -> None:
    """Print a line on stdout; escape what its encoding cannot hold.

    A redirected stdout of Windows has the code page of the system, which holds
    not every name of a folder or file.
    """
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(line.encode(encoding, "backslashreplace").decode(encoding))


def _print_changes(result: Result, output_dir: Path, dry_run: bool) -> None:
    verbs = (
        ("Would create file", "Would update file", "Would rename", "Would remove file")
        if dry_run
        else ("Creating file", "Updating file", "Renaming", "Removing file")
    )
    changes = (result.created, result.updated, result.renamed, result.removed)
    for verb, paths in zip(verbs, changes, strict=True):
        for path in paths:
            _say(f"{verb} {output_dir.as_posix()}/{path}.")


def _summary(
    args: argparse.Namespace,
    result: Result,
    output_dir: Path,
    files: int,
    warnings: int,
    seconds: float,
) -> str:
    linked = sum(_behind_link(output_dir, file) for file in result.kept)
    unmarked = len(result.kept) - linked
    kept = f", {unmarked} kept (-f overwrites)" if unmarked else ""
    kept += f", {linked} kept (a link)" if linked else ""
    renamed = f", {len(result.renamed)} renamed" if result.renamed else ""
    mode = "Check: " if args.check else "Dry run: " if args.dry_run else ""
    return (
        f"{mode}{counted(len(result.pages), 'page')}: {len(result.created)} created, "
        f"{len(result.updated)} updated, {len(result.unchanged)} unchanged"
        f"{kept}{renamed}, {len(result.removed)} removed; {counted(files, 'file')} "
        f"indexed, {counted(warnings, 'warning')}, {seconds:.2f} s."
    )


def _reason(error: OSError) -> str:
    return error.strerror or str(error)


def _template_error(error: _TemplateFailed, templatedir: Path | None) -> str:
    """Return the error line for a template: where it is, and what went wrong."""
    if error.filename is None:
        return str(error)
    file = Path(error.filename)
    line = "" if error.lineno is None else f":{error.lineno}"
    if templatedir is not None and file.is_relative_to(templatedir):
        setting = f"matlab_apidoc_templatedir '{templatedir.as_posix()}'"
        return f"{setting}: {file.as_posix()}{line}: {error}"
    name = file.relative_to(TEMPLATES).as_posix()
    return f"the package's template {name}{line}: {error}"


def main(argv: Sequence[str], file_types: FileTypes, prog: str = "scmd apidoc") -> int:
    """Run ``scmd apidoc`` with the arguments ``argv``; return the exit code.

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
        `EXIT_OK`; `EXIT_PROBLEMS` for ``--check`` that finds a page to
        change and for a page that cannot be written; `EXIT_USAGE` for an
        error of ``conf.py``, of a value or of a template. ``-h``, ``-V`` and
        a bad command line raise `SystemExit`, as argparse does.
    """
    args = _parser(prog).parse_args(argv)
    try:
        folders = directories(args)
        source = Path(os.path.abspath(folders.source))
        with count_warnings() as early:
            conf = read_conf(folders.conf, file_types)
        found, settings, options, output_dir, templatedir = _settings(
            conf, source, folders.conf, file_types
        )
    except (ConfigError, FileTypeError) as error:
        return fail(prog, str(error))
    dry_run = args.dry_run or args.check
    start = time.perf_counter()
    try:
        with count_warnings(conf.suppress_warnings) as counter:
            reporting.warn_all(found, prefix=PREFIX)
            index = build_index(settings, file_types)
            reporting.warn_all(index.warnings())
            result = generate(
                index,
                file_types,
                options,
                output_dir,
                templatedir=templatedir,
                remove_old=conf.matlab_apidoc_remove_old,
                force=args.force,
                dry_run=dry_run,
            )
    except _TemplateFailed as error:
        message = _template_error(error, templatedir)
        return fail(prog, " ".join(message.splitlines()))
    except OSError as error:
        path = Path(error.filename) if error.filename else output_dir
        return fail(
            prog, f"cannot write {path.as_posix()} ({_reason(error)}).", EXIT_PROBLEMS
        )
    elapsed = time.perf_counter() - start
    if not args.quiet:
        _print_changes(result, output_dir, dry_run)
        count = early.count + counter.count
        _say(_summary(args, result, output_dir, len(index.files), count, elapsed))
    if args.check and result.changed:
        message = f"{prog}: the pages in {output_dir.as_posix()} are out of date."
        print(message, file=sys.stderr)
        return EXIT_PROBLEMS
    return EXIT_OK
