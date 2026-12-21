"""Harness of the characterization suite.

It runs ``sphinx-build`` or ``scmd`` on a copy of a fixture project, normalizes
what a user sees, and compares it with the snapshot files of the scenario.

Every scenario is one test function, decorated with `scenario`, whose name
starts with its ID (``CH-CONFIG-03`` is ``test_ch_config_03_...``). Its
snapshot is the folder ``snapshots/<ID>/``: one plain text file per thing
snapshotted (``stdout.txt``, ``stderr.txt``, ``exit.txt``, ...). A scenario of
several runs keeps each run's files in a case folder: ``<case>/exit.txt``.
With ``SNAPSHOT_UPDATE=1`` in the environment, the tests write the snapshots
and ``README.md`` instead of comparing them.

The text is normalized so that one snapshot passes on Linux, Windows and
macOS: the folders of a run become ``<src>``, ``<out>``, ``<tmp>`` and
``<cwd>`` (with ``/`` in the rest of such a path, also where a message doubles
its backslashes), line ends become LF, ANSI colours go (and ``NO_COLOR`` is
set, see ``tests/conftest.py``), the package's version becomes
``<version>``, Sphinx's ``<sphinx-version>`` and the path of Sphinx's crash
report ``<systemtmp>/sphinx-err-<id>.log``; the reference after "docstring of"
in a warning gets ``/`` (G4-n). A page's pseudo-XML (`build`) leaves out
attributes that change with the Sphinx and docutils releases
(``translation_progress``, ``xmlns:*``).

The snapshots were taken on ``big-update`` (branch
``big-update-characterize``) and are amended by the ready issues of each
scenario. Sphinx's own messages change with its releases; a scenario that
snapshots one names the releases it holds for.
"""

import contextlib
import dataclasses
import difflib
import importlib
import inspect
import io
import os
import re
import shutil
import sys
import tempfile
import zlib
from collections.abc import Callable, Iterable, Mapping, Sequence
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest
import sphinx
from sphinx.application import Sphinx
from sphinx.cmd.build import build_main
from sphinx.util.docutils import docutils_namespace, patch_docutils

import sphinxcontrib.matlab
from sphinxcontrib.matlab.cli import main as scmd_main

HERE = Path(__file__).parent
PROJECTS = HERE / "projects"
SNAPSHOTS = HERE / "snapshots"
INDEX = HERE / "README.md"
UPDATE = os.environ.get("SNAPSHOT_UPDATE", "") not in ("", "0")

#: Sphinx 8.0 and 8.1 print an error that stops a build in two lines; from 8.2
#: on it is inside Sphinx's crash report (CHF-01, wontfix).
CRASH_REPORT = pytest.mark.skipif(
    tuple(map(int, sphinx.version_info[:2])) < (8, 2),
    reason="the snapshot is of Sphinx's crash report, printed from Sphinx 8.2 on",
)

#: Feature areas, by the middle part of the scenario ID, in index order.
AREAS = {
    "NAMES": "MATLAB names and path references",
    "REFS": "Reference resolution and ambiguous names",
    "ANCHORS": "Anchors, stable addresses and chooser pages",
    "CONFIG": "Config and its errors",
    "CLASSIFY": "File classification",
    "FTYPE": "File types (.m, .mlapp)",
    "HELP": "Help text position",
    "FAULT": "Fault tolerance",
    "INCR": "Incremental and parallel builds",
    "SIDECAR": "Sidecar docs",
    "NSPACE": "Namespace and folder pages",
    "CLASS": "Class documentation",
    "APIDOC": "scmd apidoc",
    "APICHECK": "matlab-api-check",
    "QSTART": "scmd quickstart",
    "SKILLS": "scmd skills",
}

_ID = re.compile(r"CH-([A-Z]+)-(\d\d)")
_DEFECT = re.compile(r"(FT1-R\d+|E2E-F\d+|G4-[a-z]+|LOC-\d+|CHF-\d\d)")


# --- scenarios -------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Scenario:
    """One scenario.

    Its ID, the fixture it runs on, its intent in one line, the known defects
    of its row and an optional note for the index.
    """

    id: str
    fixture: str
    intent: str
    defects: tuple[str, ...] = ()
    note: str = ""

    @property
    def area(self) -> str:
        """The feature area: the middle part of the ID."""
        return self.id.split("-")[1]


#: Every scenario of the imported test modules, by ID.
REGISTRY: dict[str, Scenario] = {}


def _is_named_for(test_name: str, scenario_id: str) -> bool:
    prefix = "test_" + scenario_id.lower().replace("-", "_")
    return test_name == prefix or test_name.startswith(prefix + "_")


def scenario_of(test_name: str) -> Scenario:
    """Return the scenario of the test function named ``test_name``.

    A test named for no scenario fails.
    """
    found = [item for key, item in REGISTRY.items() if _is_named_for(test_name, key)]
    if not found:
        pytest.fail(f"{test_name} has no @scenario")
    return found[0]


def scenario(
    scenario_id: str,
    *,
    fixture: str,
    intent: str,
    defects: Sequence[str] = (),
    note: str = "",
) -> Callable[[Callable], Callable]:
    """Mark a test function as the scenario ``scenario_id``.

    ``fixture`` is the project it runs on: a folder name below ``projects/``,
    or several joined by ``", "`` when the test lays one over another, or
    ``none`` for a scenario that makes its own folder.
    ``defects`` are IDs from ``open-items.md`` (FT1-R*, E2E-F*, G4-*, LOC-*),
    or ``CHF-NN`` for the issue ``.scratch/characterization/issues/NN-*.md``.
    """
    match = _ID.fullmatch(scenario_id)
    if match is None or match[1] not in AREAS:
        raise ValueError(f"{scenario_id!r} is not a scenario ID (CH-<AREA>-NN)")
    for defect in defects:
        if not _DEFECT.fullmatch(defect):
            raise ValueError(f"{scenario_id}: {defect!r} is not a defect ID")
    for name in fixture.split(", "):
        if name != "none" and not (PROJECTS / name).is_dir():
            raise ValueError(f"{scenario_id}: fixture {name!r} does not exist")
    found = Scenario(scenario_id, fixture, intent, tuple(defects), note)

    def mark(func: Callable) -> Callable:
        if not _is_named_for(func.__name__, scenario_id):
            prefix = "test_" + scenario_id.lower().replace("-", "_")
            raise ValueError(f"{func.__name__} must start with {prefix}")
        if REGISTRY.get(scenario_id, found) != found:
            raise ValueError(f"{scenario_id} is used twice")
        REGISTRY[scenario_id] = found
        return func

    return mark


# --- projects --------------------------------------------------------------


def fixture_path(name: str) -> Path:
    """Return the folder of the fixture ``name``."""
    return PROJECTS / name


def write_files(root: Path, files: Mapping[str, str | bytes]) -> None:
    """Write ``{relative path: text or bytes}`` below ``root``.

    A text is written as UTF-8 with the line ends given. Bytes are for a file
    whose bytes matter, which is not committed.
    """
    for path, content in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8", newline="")


def copy_project(
    name: str,
    tmp_path: Path,
    dest: str = "src",
    files: Mapping[str, str | bytes] | None = None,
) -> Path:
    """Copy the fixture ``name`` to ``tmp_path/dest`` and return the copy.

    ``files`` (``{relative path: text or bytes}``) are written over the copy: a
    scenario's small change to a shared fixture. Builds write only below
    ``tmp_path``.
    """
    root = tmp_path / dest
    shutil.copytree(
        fixture_path(name),
        root,
        ignore=shutil.ignore_patterns("_build", "__pycache__"),
        symlinks=True,
    )
    write_files(root, files or {})
    return root


def tree_files(folder: Path, prefix: str = "files/") -> dict[str, str]:
    """Return ``{prefix + relative path: text}`` of the files below ``folder``.

    Paths have ``/`` and the text LF line ends: the pages a command wrote. They
    are sorted as text; a ``Path`` sorts without case on Windows.
    """
    return {
        prefix + path.relative_to(folder).as_posix(): path.read_bytes()
        .decode("utf-8")
        .replace("\r\n", "\n")
        for path in sorted(folder.rglob("*"), key=lambda found: found.as_posix())
        if path.is_file()
    }


def skip_unless_posix(reason: str) -> None:
    """Skip the test on Windows, where ``reason`` cannot be set up."""
    if sys.platform == "win32":
        pytest.skip(f"POSIX only: {reason}")


# --- normalization ---------------------------------------------------------


def _variants(path: Path) -> list[str]:
    text = str(path)
    found = {text, os.path.realpath(text), str(Path(text).resolve())}
    found |= {item.replace("\\", "/") for item in list(found)}
    found |= {item.replace("/", "\\") for item in list(found) if os.name == "nt"}
    # A message that quotes a path with repr() doubles each backslash.
    found |= {item.replace("\\", "\\\\") for item in list(found) if "\\" in item}
    return sorted(found, key=len, reverse=True)


def _from_working_folder(path: Path) -> list[str]:
    """Return ``path`` as docutils may give it: from the working folder.

    docutils does so for an included file when the two share their first
    folder (on Windows, their drive). The folder itself (``.``) is left out.
    """
    try:
        relative = os.path.relpath(path)
    except ValueError:  # another drive
        return []
    if relative == os.curdir:
        return []
    return sorted({relative, relative.replace("\\", "/")}, key=len, reverse=True)


def normalize(text: str, places: Iterable[tuple[Path, str]]) -> str:
    """Return ``text`` as a snapshot holds it.

    ``places`` is ``[(path, placeholder), ...]``, such as ``(src, "<src>")``:
    each path (also resolved, with either slash) becomes its placeholder, and
    the rest of the path after it gets ``/``. So does the path from the
    working folder that begins a line, as docutils gives the location of a
    warning in an included file. Line ends become LF and ANSI colours go; the
    package's version becomes ``<version>``.
    """
    places = list(places)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    flags = re.IGNORECASE if os.name == "nt" else 0
    pairs = [(variant, mark) for path, mark in places for variant in _variants(path)]
    # Longest path first, so a folder inside another gets its own mark.
    for variant, mark in sorted(pairs, key=lambda pair: len(pair[0]), reverse=True):
        text = re.sub(re.escape(variant), lambda _, mark=mark: mark, text, flags=flags)
        # file:// addresses of the same folder
        uri = variant.replace("\\", "/")
        uri = uri if uri.startswith("/") else "/" + uri
        text = re.sub(re.escape("file://" + uri), mark, text, flags=flags)
    relative = [
        (variant, mark)
        for path, mark in places
        for variant in _from_working_folder(path)
    ]
    for variant, mark in sorted(relative, key=lambda pair: len(pair[0]), reverse=True):
        start = rf"(?m)^{re.escape(variant)}(?=[/\\])"
        text = re.sub(start, lambda _, mark=mark: mark, text, flags=flags)
    marks = "|".join(re.escape(mark) for mark in {mark for _, mark in places})
    text = re.sub(
        rf"({marks})([^\s\"'<>|:,;()\[\]]*)",
        lambda m: m[1] + m[2].replace("\\\\", "/").replace("\\", "/"),
        text,
    )
    text = text.replace(sphinxcontrib.matlab.__version__, "<version>")
    # On Windows Sphinx makes the whole location of a help warning a path, so
    # the reference after "docstring of" gets backslashes (G4-n).
    text = re.sub(r"docstring of \S+", lambda m: m[0].replace("\\", "/"), text)
    # Sphinx's crash report file, in the system's temporary folder
    text = re.sub(r"\S*sphinx-err-[\w-]+\.log", "<systemtmp>/sphinx-err-<id>.log", text)
    return re.sub(r"Sphinx v\d+\.\d+\.\d+\S*", "Sphinx v<sphinx-version>", text)


# --- runs ------------------------------------------------------------------


@dataclasses.dataclass
class Run:
    """The result of a command line run: exit code and normalized output."""

    exit: int
    stdout: str
    stderr: str

    def files(self) -> dict[str, str]:
        """Return ``exit.txt``, ``stdout.txt`` and ``stderr.txt`` for a snapshot.

        An empty stream is left out.
        """
        streams = (("stdout.txt", self.stdout), ("stderr.txt", self.stderr))
        return {
            "exit.txt": f"{self.exit}\n",
            **{name: _final_newline(text) for name, text in streams if text},
        }


def sphinx_build(
    argv: Sequence[str], cwd: Path, places: Iterable[tuple[Path, str]] = ()
) -> Run:
    """Run ``sphinx-build <argv>`` in process in the folder ``cwd``.

    ``--no-color`` is added. ``cwd`` becomes ``<cwd>`` in the output, after
    ``places`` (see `normalize`). Sphinx's crash report file is written below
    ``cwd``, and the report in ``stderr`` is cut down by `crash_report`.
    """
    stdout, stderr = io.StringIO(), io.StringIO()
    saved, previous = tempfile.tempdir, Path.cwd()
    tempfile.tempdir = str(cwd)
    try:
        os.chdir(cwd)
        with (
            patch_docutils(cwd),
            docutils_namespace(),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = build_main(["--no-color", *argv])
    finally:
        os.chdir(previous)
        tempfile.tempdir = saved
    places = [*places, (cwd, "<cwd>")]
    return Run(
        code,
        normalize(stdout.getvalue(), places),
        crash_report(normalize(stderr.getvalue(), places)),
    )


_TIME = re.compile(r"\d+\.\d\d s\.$", re.MULTILINE)


def run_cli(
    argv: Sequence[str], cwd: Path, places: Iterable[tuple[Path, str]] = ()
) -> Run:
    """Run ``scmd <argv>`` in process in the folder ``cwd``.

    ``cwd`` becomes ``<cwd>`` in the output, after ``places`` (see
    `normalize`). The run time of ``scmd apidoc``'s summary line becomes
    ``<time>``. A usage error, ``-h`` and ``--version`` end in argparse's
    `SystemExit`, whose code is the run's.
    """
    stdout, stderr = io.StringIO(), io.StringIO()
    previous = Path.cwd()
    try:
        os.chdir(cwd)
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                code = scmd_main(list(argv))
            except SystemExit as stop:
                code = int(stop.code or 0)
    finally:
        os.chdir(previous)
    places = [*places, (cwd, "<cwd>")]
    return Run(
        code,
        _TIME.sub("<time> s.", normalize(stdout.getvalue(), places)),
        normalize(stderr.getvalue(), places),
    )


_SECTION = re.compile(r"\n(?=[A-Z][\w ]+\n=+\n)")
_ERROR_LINE = re.compile(r"\s*([\w.]+(Error|Exception|Interrupt|Exit))\b.*")


def crash_report(text: str) -> str:
    """Return ``text`` with Sphinx's crash report, if any, cut down.

    What is left does not depend on the machine or on how the code is
    organized: the bodies of "Versions" and "Loaded Extensions" become
    ``<omitted>``, the "Traceback" keeps only its last exception line (no
    frames), and "Writing evaluated template result" lines (in file system
    order) go.
    """
    if "\nTraceback\n=========" not in text:
        return text
    text = re.sub(r"(?m)^ *Writing evaluated template result to [^\n]*\n", "", text)
    kept = []
    for section in _SECTION.split(text):
        title, _, body = section.partition("\n")
        underline = "=" * len(title)
        if title in ("Versions", "Loaded Extensions"):
            kept.append(f"{title}\n{underline}\n\n<omitted>\n")
        elif title == "Traceback":
            lines = body.split("\n")
            errors = [i for i, line in enumerate(lines) if _ERROR_LINE.fullmatch(line)]
            if not errors:
                kept.append(section)
                continue
            last = errors[-1]
            rest = "\n".join(lines[last + 1 :])
            kept.append(f"{title}\n{underline}\n\n{lines[last].strip()}\n{rest}")
        else:
            kept.append(section)
    return "\n".join(kept)


# --- builds ----------------------------------------------------------------

#: What older Sphinx releases write differently (see `Build.warnings` and
#: `Build.html`).
_NOT_INCLUDED = re.compile(r"(document isn't included in any toctree)$", re.MULTILINE)
_PROPERTY = re.compile(r'<em class="property">(.*?)</em>')


@dataclasses.dataclass
class Build:
    """The result of `build`.

    Its folders, the warning text (raw), the pseudo-XML of the resolved
    doctrees of the pages it was asked for, and the exit code that
    ``sphinx-build`` would give.
    """

    srcdir: Path
    outdir: Path
    doctreedir: Path
    tmp_path: Path
    warning_text: str
    doctrees: dict[str, str]
    exit: int = 0
    read: tuple[str, ...] = ()

    @property
    def places(self) -> list[tuple[Path, str]]:
        """The folders of the build and their placeholders, for `normalize`."""
        return [
            (self.srcdir, "<src>"),
            (self.outdir, "<out>"),
            (self.doctreedir, "<doctrees>"),
            (self.tmp_path, "<tmp>"),
        ]

    def norm(self, text: str) -> str:
        """Return `normalize` of ``text`` with the folders of this build."""
        return normalize(text, self.places)

    def warnings(self, *, sort: bool = False) -> str:
        """Return the normalized warnings, one per line, with a final newline.

        ``sort`` sorts them, for builds whose order differs (``-j``). Sphinx
        8.0 and 8.1 give the warning of a page outside every table of contents
        without its subtype; it gets the subtype of later releases.
        """
        text = self.norm(self.warning_text)
        lines = _NOT_INCLUDED.sub(r"\1 [toc.not_included]", text).splitlines()
        return "".join(f"{line}\n" for line in (sorted(lines) if sort else lines))

    def pages(self) -> dict[str, str]:
        """Return ``{"pages/<docname>.txt": pseudo-XML}`` of the kept doctrees.

        The pseudo-XML is normalized, and so are the attributes that change
        with the Sphinx and docutils releases (see `_VERSION_NOISE`). Lines
        lose their trailing white space, as pre-commit keeps every file.
        """
        return {
            f"pages/{name}.txt": _quiet_versions(self.norm(tree))
            for name, tree in self.doctrees.items()
        }

    def inventory(self) -> str:
        """Return the normalized lines of ``objects.inv``; see `inventory_text`."""
        return self.norm(inventory_text(self.outdir / "objects.inv"))

    def html(self, path: str) -> str:
        """Return the normalized main part of an HTML file; see `html_main`.

        Sphinx before 9.0 writes the annotation of a signature as ``em``; it
        gets the ``span`` of later releases.
        """
        text = html_main(self.outdir / path)
        return self.norm(_PROPERTY.sub(r'<span class="property">\1</span>', text))

    def output_files(self, pattern: str = "**/*") -> str:
        """Return the output files that match ``pattern``, one per line.

        Relative to the output folder, with ``/``, sorted as text; the files
        below ``_static`` and ``.doctrees`` are left out.
        """
        found = []
        for path in self.outdir.glob(pattern):
            relative = path.relative_to(self.outdir)
            if path.is_file() and not {"_static", ".doctrees"} & set(relative.parts):
                found.append(relative.as_posix())
        return "".join(f"{item}\n" for item in sorted(found))


def inventory_text(path: Path) -> str:
    """Return the items of a Sphinx inventory, one per line, sorted.

    Each is ``<domain>:<type> <name> <priority> <address> <shown name>``,
    with the ``$`` of an address written out.
    """
    body = zlib.decompress(path.read_bytes().split(b"\n", 4)[4]).decode("utf-8")
    item = re.compile(r"(.+?)\s+(\S+:\S+)\s+(-?\d+)\s+?(\S*)\s+(.*)")
    entries = []
    for line in body.splitlines():
        match = item.fullmatch(line.rstrip())
        if match is None:  # pragma: no cover - Sphinx writes no other line
            entries.append(f"? {line}")
            continue
        name, kind, priority, uri, shown = match.groups()
        if uri.endswith("$"):
            uri = uri[:-1] + name
        entries.append(f"{kind} {name} {priority} {uri} {shown}")
    return "".join(f"{entry}\n" for entry in sorted(entries))


_VOID = {"area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "wbr"}


class _Main(HTMLParser):
    """Keeps the element with ``role="main"``, as written."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.depth = 0
        self.parts: list[str] = []
        self.done = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.done:
            return
        if self.depth == 0 and dict(attrs).get("role") == "main":
            self.depth = 1
            self.parts.append(self.get_starttag_text() or "")
        elif self.depth:
            self.parts.append(self.get_starttag_text() or "")
            if tag not in _VOID:
                self.depth += 1

    def handle_endtag(self, tag: str) -> None:
        if self.depth and not self.done:
            self.parts.append(f"</{tag}>")
            self.depth -= 1
            self.done = self.depth == 0

    def handle_data(self, data: str) -> None:
        if self.depth and not self.done:
            self.parts.append(data)

    def handle_entityref(self, name: str) -> None:
        self.handle_data(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.handle_data(f"&#{name};")


def html_main(path: Path) -> str:
    """Return the element with ``role="main"`` of an HTML file, or the whole file.

    The page's body without the theme's frame; blank lines are left out and
    lines lose their trailing white space.
    """
    text = path.read_text(encoding="utf-8")
    parser = _Main()
    parser.feed(text)
    body = "".join(parser.parts) if parser.parts else text
    return "".join(f"{line.rstrip()}\n" for line in body.splitlines() if line.strip())


#: Attributes of a document that depend on the Sphinx or docutils release, not
#: on the extension: they are left out of a page's snapshot.
_VERSION_NOISE = re.compile(r' (translation_progress|xmlns:\w+)="[^"]*"')


#: A boolean attribute is written "0" and "1" by docutils 0.22 and later, and
#: "False" and "True" before.
_BOOLEAN = re.compile(r'( [\w-]+=)"(False|True)"')


def _quiet_versions(text: str) -> str:
    text = _VERSION_NOISE.sub("", text)
    text = _BOOLEAN.sub(lambda m: f'{m[1]}"{int(m[2] == "True")}"', text)
    return "".join(f"{line.rstrip()}\n" for line in text.splitlines())


def build(  # noqa: PLR0913 - the options of sphinx-build that scenarios use
    srcdir: Path,
    tmp_path: Path,
    *,
    builder: str = "html",
    conf: Mapping[str, object] | None = None,
    nitpicky: bool = False,
    pages: Sequence[str] = ("index",),
    fresh: bool = True,
    jobs: int = 1,
) -> Build:
    """Build ``srcdir`` in process; return a `Build`.

    The output goes to ``tmp_path/out/<builder>`` and the doctrees to
    ``tmp_path/out/doctrees``. ``conf`` are ``-D`` overrides, ``nitpicky`` is
    ``-n``, ``pages`` are the docnames whose resolved doctree is kept.
    ``fresh=False`` builds again into the same folders, as ``sphinx-build``
    without ``-E`` and ``-a`` does, and ``jobs`` is ``-j``. ``read`` of the
    result names the pages read, in a serial build. An exception from Sphinx
    or the extension fails the test.
    """
    outdir = tmp_path / "out" / builder
    doctreedir = tmp_path / "out" / "doctrees"
    read: list[str] = []
    warning = io.StringIO()
    overrides = {**(conf or {}), **({"nitpicky": True} if nitpicky else {})}
    doctrees: dict[str, str] = {}
    with patch_docutils(srcdir), docutils_namespace():
        app = Sphinx(
            srcdir,
            srcdir,
            outdir,
            doctreedir,
            builder,
            confoverrides=dict(overrides),
            status=io.StringIO(),
            warning=warning,
            freshenv=fresh,
            parallel=jobs if jobs > 1 else 0,
        )
        app.connect("source-read", lambda _app, name, _source: read.append(name))
        app.build(force_all=fresh)
        # Before resolving again below, which repeats the ref.* warnings.
        warning_text = warning.getvalue()
        resolve = app.env.get_and_resolve_doctree
        # Sphinx 8.0 has no tags parameter; from 9.1 on it is asked for.
        tags: dict[str, Any] = (
            {"tags": app.tags}
            if "tags" in inspect.signature(resolve).parameters
            else {}
        )
        for name in pages:
            doctrees[name] = resolve(name, app.builder, **tags).pformat()
    return Build(
        srcdir,
        outdir,
        doctreedir,
        tmp_path,
        warning_text,
        doctrees,
        app.statuscode,
        tuple(sorted(read)),
    )


# --- snapshots -------------------------------------------------------------


def _read_snapshot(folder: Path) -> dict[str, str]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        .decode("utf-8")
        .replace("\r\n", "\n")
        for path in sorted(folder.rglob("*"), key=lambda found: found.as_posix())
        if path.is_file()
    }


def _final_newline(text: str) -> str:
    return text if text == "" or text.endswith("\n") else text + "\n"


def check_snapshot(
    scenario_id: str,
    files: Mapping[str, str],
    *,
    snapshots: Path = SNAPSHOTS,
    update: bool = UPDATE,
) -> None:
    """Compare ``files`` with the snapshot folder of ``scenario_id``.

    ``files`` is ``{relative path: text}``. The folder must hold exactly these
    files. With ``update`` the folder is written instead.
    """
    folder = snapshots / scenario_id
    files = {name: _final_newline(text) for name, text in files.items()}
    if update:
        shutil.rmtree(folder, ignore_errors=True)
        for name, text in files.items():
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
        return
    if not folder.is_dir():
        pytest.fail(f"no snapshot {folder}; run with SNAPSHOT_UPDATE=1")
    stored = _read_snapshot(folder)
    problems = []
    for name in sorted(set(stored) | set(files)):
        if name not in files:
            problems.append(f"{name}: in the snapshot, not produced")
        elif name not in stored:
            problems.append(f"{name}: produced, not in the snapshot")
        elif stored[name] != files[name]:
            diff = difflib.unified_diff(
                stored[name].splitlines(),
                files[name].splitlines(),
                f"snapshot/{name}",
                f"actual/{name}",
                lineterm="",
            )
            problems.append("\n".join(diff))
    if problems:
        pytest.fail(f"{scenario_id} differs from its snapshot:\n" + "\n".join(problems))


# --- the index -------------------------------------------------------------


def all_scenarios() -> dict[str, Scenario]:
    """Import every ``test_ch_*.py`` module and return the scenarios, by ID."""
    for path in sorted(HERE.glob("test_ch_*.py")):
        importlib.import_module(f"characterization.{path.stem}")
    return dict(REGISTRY)


#: The kinds of snapshot file: folders and file names (see the module docstring).
_KIND_FOLDERS = ("pages", "files", "html")
_KIND_FILES = (
    "objects.inv.txt",
    "warnings.txt",
    "exception.txt",
    "exit.txt",
    "stdout.txt",
    "stderr.txt",
    "read.txt",
    "output.txt",
)


def _kind(name: str) -> tuple[str, str]:
    """Return ``(case, kind)`` of the snapshot file ``name``.

    A scenario of several runs keeps each run's files below a case folder
    (``<case>/warnings.txt``, ``<case>/pages/index.txt``).
    """
    parts = name.split("/")
    for index, part in enumerate(parts):
        rest = parts[index + 1 :]
        if (part in _KIND_FOLDERS and rest) or (not rest and part in _KIND_FILES):
            return (parts[0] if index else ""), part.removesuffix(".txt")
    return (parts[0] if len(parts) > 1 else ""), parts[-1].removesuffix(".txt")


def _snapshotted(folder: Path) -> str:
    if not folder.is_dir():
        return "(none)"
    cases: list[str] = []
    kinds: dict[str, int] = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            case, kind = _kind(path.relative_to(folder).as_posix())
            if case and case not in cases:
                cases.append(case)
            kinds[kind] = kinds.get(kind, 0) + 1
    text = ", ".join(
        kind if count == 1 else f"{kind} ({count})" for kind, count in kinds.items()
    )
    if cases:
        text = f"{len(cases)} cases ({', '.join(cases)}): {text}"
    return text


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render_index(scenarios: Iterable[Scenario], snapshots: Path = SNAPSHOTS) -> str:
    """Return the text of ``README.md``.

    A short header and one table row per scenario, in area order, then ID
    order.
    """
    order = {area: number for number, area in enumerate(AREAS)}
    rows = sorted(scenarios, key=lambda item: (order[item.area], item.id))
    lines = [
        "# Characterization suite",
        "",
        "End-to-end snapshots of what a user sees, one row per scenario, taken "
        "on `big-update` (branch `big-update-characterize`) and amended by the "
        "ready issues of each scenario. A snapshot is the folder "
        "`snapshots/<ID>/`: `stdout`/`stderr`, `exit` and others named in the "
        "row. Defects are IDs of `open-items.md` (FT1-R*, E2E-F*, G4-*, LOC-*), "
        "or `CHF-NN`: the issue `.scratch/characterization/issues/NN-*.md`, "
        "whose `Status:` line says whether the snapshot keeps the behaviour or "
        "changed with the issue. "
        "`SNAPSHOT_UPDATE=1 uv run pytest -p no:randomly tests/characterization` "
        "rewrites the snapshots and this file; the harness is `charsnap.py`.",
        "",
        "| ID | Area | Fixture | Intent | Snapshot | Defects | Note |",
        "|---|---|---|---|---|---|---|",
    ]
    for item in rows:
        cells = [
            item.id,
            AREAS[item.area],
            item.fixture,
            item.intent,
            _snapshotted(snapshots / item.id),
            ", ".join(item.defects),
            item.note,
        ]
        lines.append("| " + " | ".join(_cell(cell) for cell in cells) + " |")
    return "\n".join(lines) + "\n"


def check_index(
    scenarios: Mapping[str, Scenario],
    *,
    index: Path = INDEX,
    snapshots: Path = SNAPSHOTS,
    update: bool = UPDATE,
) -> None:
    """Check that ``index`` is the index of ``scenarios`` and their snapshots.

    Every snapshot folder belongs to a scenario, and every scenario has one.
    With ``update`` the index is written instead of compared, and a scenario
    may still lack its snapshot.
    """
    folders = {path.name for path in snapshots.iterdir() if path.is_dir()}
    problems = [
        f"{name}: a snapshot without a scenario"
        for name in sorted(folders - set(scenarios))
    ]
    text = render_index(scenarios.values(), snapshots)
    if update:
        index.write_text(text, encoding="utf-8", newline="\n")
    else:
        problems += [
            f"{name}: a scenario without a snapshot"
            for name in sorted(set(scenarios) - folders)
        ]
        if index.read_text(encoding="utf-8") != text:
            problems.append(
                f"{index.name} is not the index; run with SNAPSHOT_UPDATE=1"
            )
    if problems:
        pytest.fail("\n".join(problems))
