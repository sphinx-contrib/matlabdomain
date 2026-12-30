"""``quickstart.report``: the report of ``scmd quickstart``, as lines of text.

The facts of the project, the inventory of its index, the headings of its help
text, the copyright blocks that run into help, and the next steps. It is pure:
it takes what ``quickstart.detect`` found and what the run did, returns lines
and prints nothing. Every word for an object type is a field of its
``ObjectType``; the module names no object type, no file type and no extension.
"""

import textwrap
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePath

from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.index import ProjectIndex
from sphinxcontrib.matlab.model import NAMESPACE, SIDECAR, ObjectType
from sphinxcontrib.matlab.quickstart.detect import (
    DEFAULT_THEME,
    LARGE_PROJECT_PAGES,
    LARGE_PROJECT_THEME,
    SECTION_FILES,
    Facts,
    Headings,
    Inventory,
    SearchPath,
    Survey,
    inventory,
    section_literal,
)

LIMIT = 10
"""The most items a list of the report shows."""

WIDTH = 79
"""The most characters of a wrapped line."""

_ROW = "  "
_GO_ON = "    "
_STEP_GO_ON = "     "
_COMMAND = "       "


def _plain(number: int, noun: str) -> str:
    """Return ``<number> <noun>``, with ``s`` unless the number is 1."""
    return f"{number} {noun}{'' if number == 1 else 's'}"


def _typed(number: int, object_type: ObjectType) -> str:
    """Return ``<number> <noun>`` with the words of an object type."""
    return f"{number} {object_type.noun if number == 1 else object_type.plural}"


def _items(items: Sequence[str]) -> str:
    """Return at most `LIMIT` items joined with ``, ``, and how many more."""
    shown = ", ".join(items[:LIMIT])
    more = len(items) - LIMIT
    return f"{shown}, and {more} more" if more > 0 else shown


def _wrapped(text: str, first: str, rest: str) -> list[str]:
    """Return a paragraph wrapped at spaces to `WIDTH`, never inside a word."""
    return textwrap.wrap(
        text,
        width=WIDTH,
        initial_indent=first,
        subsequent_indent=rest,
        break_long_words=False,
        break_on_hyphens=False,
    )


def _row(text: str, indent: str = _ROW) -> list[str]:
    """Return a row: indented, and its other lines two columns further in."""
    return _wrapped(text, indent, indent + "  ")


@dataclass(frozen=True)
class Report:
    """Everything the report shows.

    Attributes
    ----------
    facts, survey, headings, search_path
        What ``quickstart.detect`` found.
    index : ProjectIndex
        The built index.
    candidates : int
        The Markdown files next to the code.
    matlab_version, theme : str
        The answers of those names.
    markdown, sidecars : bool
        The answers of those names.
    make : str
        ``"uv"`` or ``"plain"``.
    api_pages : str
        ``"commit"`` or ``"generate"``.
    pages : int
        The API pages that the run wrote, or would write.
    docs : str
        The docs folder relative to the project root, with ``/``.
    dry_run : bool
        Nothing was written.
    installed : bool
        The run added the docs dependencies with ``uv add``.
    """

    facts: Facts
    index: ProjectIndex
    survey: Survey
    headings: Headings
    search_path: SearchPath
    candidates: int
    matlab_version: str
    theme: str
    markdown: bool
    sidecars: bool
    make: str
    api_pages: str
    pages: int
    docs: str
    dry_run: bool
    installed: bool


def _project(report: Report) -> list[str]:
    facts = report.facts
    lines = ["Project:"]
    for named in facts.releases:
        files = ", ".join(f"{name} ({count})" for name, count in named.files)
        lines += _row(f"{named.release} is named in {files}")
    if not facts.releases:
        lines += _row(
            "No MATLAB release is named in the CI files, matlab.toml or a README."
        )
    detected = report.matlab_version == str(facts.version)
    note = f" ({facts.version_note})" if facts.version_note and detected else ""
    lines += _row(f"matlab_version: {report.matlab_version}{note}")
    lines += _row(f"uv project: yes, {facts.uv}" if facts.uv else "uv project: no")
    install = facts.install
    requirement = install.requirement
    if install.form == "editable":
        # A folder of this system, which may have \ on Windows.
        requirement = PurePath(requirement).as_posix()
    lines += _row(f"matlabdomain is installed as: {requirement} ({install.form})")
    if facts.submodules:
        lines += _row(f"Git submodules, left out: {_items(facts.submodules)}")
    path = report.search_path
    folders = _plain(len(path.folders), "folder")
    if path.source:
        lines += _row(f"Search path: {folders}, from {path.source}")
    else:
        lines += _row(
            f"Search path: {folders} in the order of genpath, which is a guess: no "
            "project path was read (matlab.toml, resources/project). conf.py says "
            "how to export the real one from MATLAB."
        )
    if path.left_out:
        lines += _row(
            f"In {path.source}, and excluded or not a folder MATLAB finds: "
            f"{_items(path.left_out)}"
        )
    if report.markdown:
        state = "on" if report.sidecars else "off"
        markdown = _plain(report.candidates, "Markdown file")
        lines += _row(f"Sidecar docs {state}: {markdown} next to the code")
    return lines


def _counts(found: Inventory, file_types: FileTypes) -> str:
    counts = [
        _typed(found.counts[object_type.name], object_type)
        for object_type in file_types.object_types()
        if found.counts.get(object_type.name)
    ]
    return f": {', '.join(counts)}" if counts else ""


def _theme(report: Report) -> list[str]:
    if report.pages <= LARGE_PROJECT_PAGES:
        return []
    pages = _plain(report.pages, "API page")
    if report.theme == LARGE_PROJECT_THEME:
        return _row(
            f"HTML theme {report.theme}: suggested for {pages}. {DEFAULT_THEME} "
            "renders the whole site tree on every page, and its build time grows "
            "with the square of the number of pages."
        )
    if report.theme == DEFAULT_THEME:
        return _row(
            f"HTML theme {DEFAULT_THEME} renders the whole site tree on every "
            "page, and its build time grows with the square of the number of "
            f"pages: {pages} here. {LARGE_PROJECT_THEME} is suggested for this "
            "many pages."
        )
    return []


def _inventory(report: Report, file_types: FileTypes) -> list[str]:
    found = inventory(report.index, file_types)
    unreadable = f", {found.unreadable} unreadable" if found.unreadable else ""
    left_out = f", {found.left_out} left out" if found.left_out else ""
    lines = ["Inventory:"]
    lines += _row(
        f"{_plain(found.files, 'file')} indexed{_counts(found, file_types)}"
        f"{unreadable}{left_out}; {_typed(found.namespaces, NAMESPACE)}"
    )
    if found.sidecars:
        lines += _row(_plain(found.sidecars, SIDECAR.noun))
    if found.shadowing:
        lines += _row(
            f"Names whose file depends on the order of the search path "
            f"({len(found.shadowing)}; the name finds the first, which shadows the "
            "others, and they are linked by path):"
        )
        for name, chosen, shadowed in found.shadowing[:LIMIT]:
            lines += _row(f"{name}: {chosen}, shadows {', '.join(shadowed)}", _GO_ON)
        if (more := len(found.shadowing) - LIMIT) > 0:
            lines += _row(f"and {more} more", _GO_ON)
    if found.not_callable:
        lines += _row(
            f"Not callable ({len(found.not_callable)}; on no API page, document "
            f"by path): "
            f"{_items(found.not_callable)}"
        )
    if found.encoding:
        lines += _row(
            f"Not UTF-8 ({len(found.encoding)}; they decode with a warning): "
            f"{_items(found.encoding)}"
        )
    return lines + _theme(report)


def _headings(report: Report) -> list[str]:
    headings = report.headings
    rows = (
        ("In napoleon_custom_sections", headings.used),
        ("Napoleon's own sections, no entry needed", headings.builtin),
        ("Napoleon cannot match them (rename them in the code)", headings.unmatchable),
        (f"In fewer than {SECTION_FILES} files, not used", headings.unused),
    )
    lines = ["Help headings:"]
    for label, found in rows:
        if found:
            shown = _items([f"{spelling} ({files})" for spelling, files in found])
            lines += _row(f"{label}: {shown}")
    if not any(found for _, found in rows):
        lines += _row("none")
    if legal := report.survey.legal:
        lines += _wrapped(
            f"Copyright blocks that run into help ({len(legal)}; a blank line, "
            "not %, before such a block ends the help there):",
            "",
            _ROW,
        )
        lines += _row(_items(legal))
    return lines


_WINDOWS_MAKE = ".\\make.bat"
"""``make`` on Windows: PowerShell runs no file of the current folder by its
bare name, and ``cmd.exe`` takes this form too."""


@dataclass(frozen=True)
class _Step:
    """A step of the next steps: its text, its commands and their Windows form."""

    text: str
    commands: tuple[str, ...] = ()
    windows: tuple[tuple[str, tuple[str, ...]], ...] = ()


def _build(text: str, options: str) -> _Step:
    """Return a step that builds from scratch with ``SPHINXOPTS``.

    ``make.bat`` runs only its first target and reads ``SPHINXOPTS`` from the
    environment, so on Windows it is set first and the targets run one by one.
    Then it is cleared: left set, ``-W`` would make the help-text audit fail.
    In ``cmd.exe`` each target is run with ``call``: a batch file, such as a
    step of CI, that starts ``make.bat`` without it does not come back.
    """
    targets = (f"{_WINDOWS_MAKE} clean", f"{_WINDOWS_MAKE} html")
    called = tuple(f"call {target}" for target in targets)
    return _Step(
        text,
        (f'make clean html SPHINXOPTS="{options}"',),
        (
            (
                "On Windows, where make.bat runs only its first target, in cmd.exe:",
                (f"set SPHINXOPTS={options}", *called, "set SPHINXOPTS="),
            ),
            (
                "In PowerShell:",
                (
                    f'$env:SPHINXOPTS = "{options}"',
                    *targets,
                    "Remove-Item Env:SPHINXOPTS",
                ),
            ),
        ),
    )


def _make(text: str, target: str) -> _Step:
    """Return a step that runs one target of the make files."""
    return _Step(
        text,
        (f"make {target}",),
        (("On Windows:", (f"{_WINDOWS_MAKE} {target}",)),),
    )


def _next_steps(report: Report) -> list[str]:
    steps: list[_Step] = []
    if report.dry_run:
        steps.append(_Step("Run again without -n to write the files."))
    if report.facts.uv or report.make == "uv":
        after = "" if report.installed else ", after the commands above"
        steps.append(
            _Step(
                f"Lock and install the docs dependencies{after}:",
                ("uv lock", "uv sync --group docs"),
            )
        )
    else:
        steps.append(_Step("Install the docs dependencies (above)."))
    steps += [
        _Step(f"Write an introduction in {report.docs}/index.rst."),
        _build(
            f"Build in {report.docs}, with a warning for each link that does not "
            "resolve:",
            "-n",
        ),
        _build(
            "Fix or explain each warning: the Warnings page of the "
            "sphinxcontrib-matlabdomain docs lists the usual fixes. Then the "
            "strict build is the CI build:",
            "-n -W",
        ),
    ]
    if report.api_pages == "commit":
        steps.append(
            _make(
                "Commit the API pages. In CI, this fails when they are out of date:",
                "apidoc-check",
            )
        )
    steps.append(
        _make(
            "The help-text audit; every rule is a warning at first:",
            "matlab-api-check",
        )
    )
    lines = ["Next steps:"]
    for number, step in enumerate(steps, 1):
        lines += _wrapped(step.text, f"{_ROW}{number}. ", _STEP_GO_ON)
        lines += [f"{_COMMAND}{command}" for command in step.commands]
        for label, commands in step.windows:
            lines.append(f"{_STEP_GO_ON}{label}")
            lines += [f"{_COMMAND}{command}" for command in commands]
    return lines


def lines(report: Report, file_types: FileTypes) -> tuple[str, ...]:
    """Return the report, one printed line per item.

    Parameters
    ----------
    report : Report
        Everything the report shows.
    file_types : FileTypes
        The file types; their object types give the order and the words of
        the counts.

    Returns
    -------
    tuple of str
        The parts ``Project:``, ``Inventory:``, ``Help headings:`` with the
        copyright blocks, and ``Next steps:``.
    """
    return (
        *_project(report),
        *_inventory(report, file_types),
        *_headings(report),
        *_next_steps(report),
    )


def section_lines(headings: Headings) -> tuple[str, ...]:
    """Return what is shown before the question about the custom sections.

    Parameters
    ----------
    headings : Headings
        What napoleon can do with the surveyed headings.

    Returns
    -------
    tuple of str
        A title, then each entry of ``napoleon_custom_sections`` as
        ``conf.py`` writes it; not wrapped.
    """
    return (
        f"Help headings in {SECTION_FILES} or more files, and their variants:",
        *(f"{_ROW}{section_literal(section)}" for section in headings.sections),
    )
