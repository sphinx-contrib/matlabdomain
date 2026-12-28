"""``api_check.builder``: the run of the API check, ``-b matlab-api-check``.

It reads the pages as any build does, gives `api_check.rules` every file and
sidecar doc of the project index with what it found out about each, writes
the two reports into the output folder, logs each finding and sets the exit
status. It hides where each value that `rules` asks for comes from, which of
Sphinx's builder methods does what, and when the config of the check is read.
It holds no rule, severity, finding text or report format.
"""

import os
from collections.abc import Set
from pathlib import Path
from typing import TYPE_CHECKING, cast

from docutils import nodes
from sphinx.builders import Builder
from sphinx.errors import ConfigError
from sphinx.util import logging

from sphinxcontrib.matlab import config, domain, reporting, walk
from sphinxcontrib.matlab.api_check import rules
from sphinxcontrib.matlab.domain import Project
from sphinxcontrib.matlab.index import FileRecord
from sphinxcontrib.matlab.model import ClassObject, Object, ProjectWarning
from sphinxcontrib.matlab.naming import PathReference

if TYPE_CHECKING:
    from sphinx.application import Sphinx
    from sphinx.config import Config
    from sphinx.environment import BuildEnvironment

_logger = logging.getLogger(__name__)

_FROM = "matlab_api_check_files_from"
_WILDCARDS = frozenset("*?[")


class ApiCheckBuilder(Builder):
    """The builder ``matlab-api-check``: the API check.

    Attributes
    ----------
    entries : tuple of str or None
        The selection of files, read at ``builder-inited``; `None` for every
        file.
    report : rules.Report or None
        The report of this build, set by `finish`.
    """

    name = config.API_CHECK_BUILDER
    format = ""
    allow_parallel = False
    entries: tuple[str, ...] | None
    report: rules.Report | None

    def init(self) -> None:
        """Start without a selection and a report, and set the epilog."""
        self.entries = None
        self.report = None
        # Sphinx types ``epilog`` as a class variable; this one is the instance's.
        vars(self)["epilog"] = _epilog(Path(self.outdir))

    def get_outdated_docs(self) -> str:
        """Return a text: Sphinx then takes every page as one to write."""
        return "the MATLAB sources"

    def get_target_uri(self, docname: str, typ: str | None = None) -> str:  # noqa: ARG002 - Sphinx's
        """Return ``""``: the builder has no pages."""
        return ""

    def prepare_writing(self, docnames: Set[str]) -> None:
        """Do nothing."""

    def write_documents(self, docnames: Set[str]) -> None:
        """Write no page, and load and resolve no doctree."""

    def write_doc(self, docname: str, doctree: nodes.document) -> None:
        """Do nothing; Sphinx 8.0 calls this for every page."""

    def finish(self) -> None:
        """Check the project, write the two reports and log the findings."""
        project = domain.of(self.env)
        settings = rules.settings(self.config)
        ignore = walk.Patterns(self.config.matlab_api_check_ignore_patterns)
        entries = self.entries
        chosen = _Chosen(entries)
        outcomes: list[rules.Outcome] = []
        parsed: list[tuple[FileRecord, tuple[ProjectWarning, ...]]] = []
        for record in project.index.files.values():
            outcome, warnings = _check_file(
                project, record, chosen.selected(record.reference), settings, ignore
            )
            outcomes.append(outcome)
            if warnings is not None:
                parsed.append((record, warnings))
        outcomes.extend(_check_sidecars(project, self.env, chosen, settings, ignore))
        outcomes.extend(
            rules.unreadable_folder(folder.reference, folder.path)
            for folder in project.index.folders.values()
            if folder.unreadable
        )
        selection = None
        if entries is not None:
            root = project.settings.root
            unmatched = tuple(
                rules.Unmatched(entry, _why(entry, root))
                for entry in entries
                if entry not in chosen.matched
            )
            selection = rules.Selection(
                entries, unmatched, self.config.matlab_api_check_ignore_unmatched
            )
        report = rules.report(
            settings,
            project.file_types.object_types(),
            outcomes,
            selection,
            project.index.missing,
        )
        self.report = report
        _write(Path(self.outdir), report)
        _log(project, parsed, report)


class _Chosen:
    """Which files and sidecar docs the selection takes, and which entries matched."""

    def __init__(self, entries: tuple[str, ...] | None) -> None:
        self._each = (
            None
            if entries is None
            else [
                (
                    entry,
                    walk.Patterns((_pattern(entry),)),
                )
                for entry in entries
            ]
        )
        self.matched: set[str] = set()

    def selected(self, reference: PathReference) -> bool:
        """Return whether one of the entries includes the reference."""
        if self._each is None:
            return True
        found = [entry for entry, one in self._each if one.matches(str(reference))]
        self.matched.update(found)
        return bool(found)


def _pattern(entry: str) -> str:
    """Return the pattern of an entry: one that ends in ``/`` takes all below."""
    return f"{entry}**" if entry.endswith("/") else entry


def _check_file(
    project: Project,
    record: FileRecord,
    selected: bool,
    settings: rules.Settings,
    ignore: walk.Patterns,
) -> tuple[rules.Outcome, tuple[ProjectWarning, ...] | None]:
    """Return the outcome of a file, and its parse warnings when it was checked."""
    object_type = (
        None
        if record.object_type is None
        else project.file_types.object_type(record.object_type)
    )
    target = rules.Target(
        reference=record.reference,
        path=record.path,
        object_type=object_type,
        matlab_name=record.matlab_name,
        member_separator=record.member_separator,
        listed=record.listed,
        callable=record.callable,
        unreadable=record.unreadable,
        selected=selected,
    )
    outcome = rules.before_parse(target, ignore.matches)
    if outcome is not None:
        return outcome, None
    loaded = project.objects.get(record.reference)
    owner = None
    if record.method_of is not None:
        # The index makes a file the class file only for a class's object type.
        owner = cast(ClassObject, project.objects.get(record.method_of).object)
    outcome = rules.check_file(
        target,
        # A file with an object type has a classification, so an object.
        cast(Object, loaded.object),
        loaded.warnings,
        settings,
        ignore.matches,
        owner,
        unreadable=loaded.unreadable,
    )
    return outcome, loaded.warnings


def _check_sidecars(
    project: Project,
    env: "BuildEnvironment",
    chosen: _Chosen,
    settings: rules.Settings,
    ignore: walk.Patterns,
) -> list[rules.Outcome]:
    """Return the outcome of each sidecar doc, in the order of the index."""
    rendered = project.records.rendered
    names = sorted(rendered)
    in_toctree = {page for pages in env.toctree_includes.values() for page in pages}
    missing = project.records.missing_targets()
    outcomes: list[rules.Outcome] = []
    for record in project.index.sidecars.values():
        pages = tuple(
            rules.SidecarPage(
                name=page,
                root=page == env.config.root_doc,
                in_toctree=page in in_toctree,
                orphan="orphan" in env.metadata.get(page, {}),
            )
            for page in names
            if record.reference in rendered[page]
        )
        targets = tuple(
            rules.MissingTarget(item.image, item.target, item.path, item.line)
            for item in missing
            if item.sidecar == record.reference
        )
        sidecar = rules.Sidecar(
            record.reference,
            record.path,
            pages,
            targets,
            chosen.selected(record.reference),
        )
        outcomes.append(rules.check_sidecar(sidecar, settings, ignore.matches))
    return outcomes


def _why(entry: str, root: Path | None) -> rules.Why:
    """Return the reason that an entry selected nothing."""
    if root is None:
        return rules.Why.NO_ROOT
    if entry.endswith("/") or not _WILDCARDS.isdisjoint(entry):
        return rules.Why.NO_MATCH
    path = root.joinpath(*entry.split("/"))
    if path.is_dir():
        return rules.Why.FOLDER
    if path.exists():
        return rules.Why.NOT_INDEXED
    return rules.Why.MISSING


def _write(outdir: Path, report: rules.Report) -> None:
    """Write the two reports, as UTF-8 with LF line ends on every system."""
    outdir.mkdir(parents=True, exist_ok=True)
    for name, text in (
        (rules.REPORT_TXT, report.text()),
        (rules.REPORT_JSON, report.json()),
    ):
        with (outdir / name).open("w", encoding="utf-8", newline="\n") as file:
            file.write(text)


def _log(
    project: Project,
    parsed: list[tuple[FileRecord, tuple[ProjectWarning, ...]]],
    report: rules.Report,
) -> None:
    """Log parse warnings no page gave, the unchecked, the unmatched, the findings."""
    rendered = {
        reference for files in project.records.rendered.values() for reference in files
    }
    for record, warnings in parsed:
        if record.reference not in rendered:
            for warning in warnings:
                if warning.path == record.path:
                    reporting.warn(warning)
    for unchecked in report.unchecked:
        reporting.warn(unchecked.warning(), error=True)
    ignore_unmatched = (
        report.selection is not None and report.selection.ignore_unmatched
    )
    for unmatched in report.unmatched:
        if ignore_unmatched:
            _logger.info("%s %s (ignored)", reporting.PREFIX, unmatched.message())
        else:
            reporting.warn(
                ProjectWarning(rules.SUBTYPE, unmatched.message()), error=True
            )
    for finding in report.findings:
        reporting.warn(finding.warning(), error=finding.severity == "error")


def _epilog(outdir: Path) -> str:
    """Return the epilog: the output folder from the working folder, with ``/``."""
    try:
        shown = Path(os.path.relpath(outdir)).as_posix()
    except ValueError:  # another drive than the working folder's, on Windows
        shown = outdir.as_posix()
    # Sphinx gives the epilog to %-formatting.
    text = f"The MATLAB API check passed; see {shown}/{rules.REPORT_TXT}."
    return text.replace("%", "%%")


# --- The callbacks --------------------------------------------------------------


def check_config(app: "Sphinx") -> None:
    """``builder-inited``: check the API check's values, and read the selection.

    In an API check build a config message raises `ConfigError`; in another
    build it is one ``mat.config`` warning. Only an API check build reads the
    selection, into the builder's ``entries``.

    Raises
    ------
    ConfigError
        In an API check build, for a config message, or a file of
        ``matlab_api_check_files_from`` that cannot be read or holds a line
        that is no pattern.
    """
    project = domain.of(app.env)
    runs = config.runs_of(app.builder)
    table = config.table(project.file_types)
    for message in rules.config_messages(app.config):
        reporting.warn(config.bad_value(table, message.setting, message.message, runs))
    if config.Run.API_CHECK in runs:
        cast(ApiCheckBuilder, app.builder).entries = _entries(app.config)


def _entries(conf: "Config") -> tuple[str, ...] | None:
    """Return the selection: the normalized entries, without duplicates."""
    files = conf.matlab_api_check_files
    listing = conf.matlab_api_check_files_from
    if files is None and listing is None:
        return None
    raw: list[str] = []
    if isinstance(files, str):
        raw.extend(walk.split_patterns(files))
    elif files is not None:
        raw.extend(files)
    found = [walk.normalize_pattern(entry) for entry in raw]
    if listing is not None:
        found.extend(_lines(listing))
    return tuple(dict.fromkeys(found))


def _lines(listing: str) -> list[str]:
    """Return the entries of the file of ``matlab_api_check_files_from``."""
    try:
        text = Path(listing).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigError(f"{_FROM}: cannot read {listing!r}: {error}") from None
    entries: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            try:
                entries.append(walk.normalize_pattern(stripped))
            except walk.PatternError as error:
                raise ConfigError(f"{_FROM}: {error}") from None
    return entries


def set_status(app: "Sphinx", exception: Exception | None) -> None:
    """``build-finished``: exit status 1 when the API check failed."""
    builder = app.builder
    if (
        exception is None
        and isinstance(builder, ApiCheckBuilder)
        and builder.report is not None
        and builder.report.failed
    ):
        app.statuscode = 1
