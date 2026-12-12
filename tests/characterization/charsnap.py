"""Harness of the characterization suite: run a build or a command on a copy
of a fixture project, normalize what a user sees, and compare it with the
snapshot files of the scenario.

Every scenario is one test function, decorated with :func:`scenario`, whose
name starts with its ID (``CH-NAMES-03`` is ``test_ch_names_03_...``). Its
snapshot is the folder ``snapshots/<ID>/``: one plain text file per thing
snapshotted (``pages/<docname>.txt``, ``objects.inv.txt``, ``warnings.txt``,
``files/<path>``, ``stdout.txt``, ``exit.txt``, ...). A scenario of several
runs keeps each run's files in a case folder: ``<case>/warnings.txt``,
``<case>/pages/index.txt``. With
``SNAPSHOT_UPDATE=1`` in the environment, the tests write the snapshots and
``README.md`` instead of comparing them.

The text is normalized so that one snapshot passes on Linux and Windows: the
folders of a run become ``<src>``, ``<out>``, ``<doctrees>`` and ``<tmp>``
(with ``/`` in the rest of such a path, also where a message doubles its
backslashes), line ends become LF, ANSI colours go (and ``NO_COLOR`` is set, see
``conftest.py``), Sphinx's lines about copied static templates are sorted, the
package's version becomes ``<version>``, Sphinx's ``<sphinx-version>`` and
the path of Sphinx's crash report ``<systemtmp>/sphinx-err-<id>.log``.

The snapshots are of the locked dependencies (``uv.lock``): the pseudo-XML of a
doctree and Sphinx's own messages change with docutils and Sphinx releases.
"""

import contextlib
import dataclasses
import difflib
import importlib
import io
import os
import re
import shutil
import sys
import tempfile
import zlib
from collections.abc import Callable, Iterable, Mapping
from html.parser import HTMLParser
from pathlib import Path

import pytest
from sphinx.application import Sphinx
from sphinx.cmd.build import build_main
from sphinx.util.console import nocolor
from sphinx.util.docutils import docutils_namespace, patch_docutils

# Registers every file type (.m, .mlapp) before any test runs (FT1-R1).
import sphinxcontrib.matlab  # noqa: F401
from sphinxcontrib import matlab_cli
from sphinxcontrib.matlab_apidoc import _cli as apidoc_cli

HERE = Path(__file__).parent
TESTS = HERE.parent
REPO = TESTS.parent
PROJECTS = HERE / "projects"
SNAPSHOTS = HERE / "snapshots"
INDEX = HERE / "README.md"
UPDATE = os.environ.get("SNAPSHOT_UPDATE", "") not in ("", "0")

#: Fixture folders outside ``projects/`` that scenarios reuse.
REUSED = {
    "roots": TESTS / "roots",
    "test_data": TESTS / "test_data",
    "_classify_cases": TESTS / "_classify_cases",
    "examples/apidoc": REPO / "examples" / "apidoc",
}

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

nocolor()


# --- scenarios -------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Scenario:
    """One scenario: its ID, the fixture it runs on, its intent in one line,
    the known defects its snapshot shows, and an optional note for the index
    (what the snapshot cannot show, a condition it needs).
    """

    id: str
    fixture: str
    intent: str
    defects: tuple[str, ...] = ()
    note: str = ""

    @property
    def area(self):
        """The feature area: the middle part of the ID."""
        return self.id.split("-")[1]


#: Every scenario of the imported test modules, by ID.
REGISTRY: dict[str, Scenario] = {}


def scenario(id, *, fixture, intent, defects=(), note=""):
    """Mark a test function as the scenario ``id``.

    ``fixture`` is the project it runs on: a folder name below ``projects/``
    or a reused path such as ``roots/test_naming``, ``test_data`` or
    ``examples/apidoc`` (or ``none``). ``defects`` are IDs from
    ``open-items.md`` (FT1-R*, E2E-F*, G4-*, LOC-*), or ``CHF-NN`` for the
    issue ``.scratch/characterization/issues/NN-*.md`` on ``big-update-try-2``
    (found while building this suite), whose behaviour the snapshot records
    as it is.
    """
    match = _ID.fullmatch(id)
    if match is None or match[1] not in AREAS:
        raise ValueError(f"{id!r} is not a scenario ID (CH-<AREA>-NN)")
    for defect in defects:
        if not _DEFECT.fullmatch(defect):
            raise ValueError(f"{id}: {defect!r} is not a defect ID")
    _check_fixture(id, fixture)
    found = Scenario(id, fixture, intent, tuple(defects), note)

    def mark(func):
        prefix = "test_" + id.lower().replace("-", "_")
        if func.__name__ != prefix and not func.__name__.startswith(prefix + "_"):
            raise ValueError(f"{func.__name__} must start with {prefix}")
        if REGISTRY.get(id, found) != found:
            raise ValueError(f"{id} is used twice")
        REGISTRY[id] = found
        func.scenario = found
        return func

    return mark


def _check_fixture(id, fixture):
    for name in fixture.split(", "):
        if name == "none" or (PROJECTS / name).is_dir():
            continue
        head, _, rest = name.partition("/")
        if name in REUSED or (head in REUSED and (REUSED[head] / rest).exists()):
            continue
        raise ValueError(f"{id}: fixture {name!r} does not exist")


def fixture_path(name):
    """Return the folder of the fixture ``name`` (see :func:`scenario`)."""
    if (PROJECTS / name).is_dir():
        return PROJECTS / name
    if name in REUSED:
        return REUSED[name]
    head, _, rest = name.partition("/")
    return REUSED[head] / rest


# --- projects --------------------------------------------------------------


def copy_project(name, tmp_path, dest="src", files=None, remove=()):
    """Copy the fixture ``name`` to ``tmp_path/dest`` and return the copy.

    ``files`` (``{relative path: str or bytes}``) are written over the copy,
    and the relative paths in ``remove`` deleted: a scenario's small change to
    a shared fixture. Builds write only below ``tmp_path``.
    """
    root = tmp_path / dest
    shutil.copytree(
        fixture_path(name),
        root,
        ignore=shutil.ignore_patterns("_build", "__pycache__"),
        symlinks=True,
    )
    write_files(root, files or {})
    for path in remove:
        target = root / path
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
    return root


def write_files(root, files):
    """Write ``{relative path: str or bytes}`` below ``root`` (str as UTF-8,
    LF line ends as given).
    """
    for path, content in files.items():
        target = Path(root) / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8", newline="")


# --- normalization ---------------------------------------------------------


def _variants(path):
    path = str(path)
    found = {path, os.path.realpath(path), str(Path(path).resolve())}
    found |= {item.replace("\\", "/") for item in list(found)}
    found |= {item.replace("/", "\\") for item in list(found) if os.name == "nt"}
    # A message that quotes a path with repr() doubles each backslash.
    found |= {item.replace("\\", "\\\\") for item in list(found) if "\\" in item}
    return sorted(found, key=len, reverse=True)


def _version():
    return apidoc_cli._version()


def normalize(text, places=(), patterns=()):
    """Return ``text`` as a snapshot holds it.

    ``places`` is ``[(path, placeholder), ...]``, such as
    ``(build.srcdir, "<src>")``: each path (also resolved, with either slash)
    becomes its placeholder, and the rest of the path after it gets ``/``.
    ``patterns`` is ``[(regex, replacement), ...]`` applied last, for what is
    special to one scenario. Line ends become LF and ANSI colours go; the
    package's version becomes ``<version>``.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    flags = re.IGNORECASE if os.name == "nt" else 0
    pairs = [(variant, mark) for path, mark in places for variant in _variants(path)]
    # Longest path first, so a folder inside another gets its own mark.
    for variant, mark in sorted(pairs, key=lambda pair: len(pair[0]), reverse=True):
        text = re.sub(re.escape(variant), lambda _, mark=mark: mark, text, flags=flags)
        # file:// addresses of the same folder
        uri = variant.replace("\\", "/")
        if not uri.startswith("/"):
            uri = "/" + uri
        text = re.sub(re.escape("file://" + uri), mark, text, flags=flags)
    marks = "|".join(re.escape(mark) for mark in {mark for _, mark in places})
    if marks:
        text = re.sub(
            rf"({marks})([^\s\"'<>|:,;()\[\]]*)",
            lambda m: m[1] + m[2].replace("\\\\", "/").replace("\\", "/"),
            text,
        )
    text = text.replace(_version(), "<version>")
    # Sphinx copies a theme's static templates in the order the file system
    # lists them (by name on NTFS, not on ext4).
    text = re.sub(
        r"(?:^Writing evaluated template result to .*\n)+",
        lambda m: "".join(sorted(m[0].splitlines(keepends=True))),
        text,
        flags=re.MULTILINE,
    )
    # On Windows Sphinx makes the whole location of a help warning a path, so
    # the reference after "docstring of" gets backslashes (G4-n).
    text = re.sub(r"docstring of \S+", lambda m: m[0].replace("\\", "/"), text)
    # A download's folder (an md5) joined to its name with the system's slash.
    text = re.sub(r"\b([0-9a-f]{32})\\", r"\1/", text)
    # The run time in the summary line of scmd apidoc and scmd quickstart.
    text = re.sub(r"\b\d+\.\d\d s\.", "<time> s.", text)
    # The fallback decoding of a file that is not UTF-8 is the system's.
    text = re.sub(
        r"decoded as (ISO-8859-1|Windows ANSI)", "decoded as <fallback>", text
    )
    # Sphinx's crash report file, in the system's temporary folder
    text = re.sub(r"\S*sphinx-err-[\w-]+\.log", "<systemtmp>/sphinx-err-<id>.log", text)
    text = re.sub(r"Sphinx v\d+\.\d+\.\d+\S*", "Sphinx v<sphinx-version>", text)
    for pattern, replacement in patterns:
        text = re.sub(pattern, replacement, text)
    return text


# --- builds ----------------------------------------------------------------


@dataclasses.dataclass
class Build:
    """The result of :func:`build`: its folders, exit code, warning and
    status text (raw), the exception that stopped it (``"Type: message"``,
    normalized) and the resolved doctrees of the pages it was asked for.

    ``inventory()``, ``html()`` and ``output_files()`` read the output folder
    when they are called: after a later build into the same folder
    (``fresh=False``) they give that build's files, so call them first.
    """

    srcdir: Path
    outdir: Path
    doctreedir: Path
    tmp_path: Path
    exit: int
    warning_text: str
    status_text: str
    exception: str | None
    doctrees: dict[str, str]
    read: list[str]

    @property
    def places(self):
        """The folders of the run and their placeholders, for
        :func:`normalize`.
        """
        return [
            (self.srcdir, "<src>"),
            (self.outdir, "<out>"),
            (self.doctreedir, "<doctrees>"),
            (self.tmp_path, "<tmp>"),
        ]

    def norm(self, text, patterns=()):
        """:func:`normalize` with this build's folders."""
        return normalize(text, self.places, patterns)

    def warnings(self, sort=False, patterns=()):
        """Return the normalized warning text. ``sort=True`` sorts the warnings
        (a line not indented starts a warning), for a parallel build.
        """
        return format_warnings(self.norm(self.warning_text, patterns), sort)

    def pages(self, docnames=None, patterns=()):
        """``{"pages/<docname>.txt": normalized pseudo-XML}`` of the resolved
        doctrees (all that the build was asked for, or ``docnames``).
        """
        names = self.doctrees if docnames is None else docnames
        return {
            f"pages/{name}.txt": self.norm(self.doctrees[name], patterns)
            for name in names
        }

    def inventory(self):
        """Return the normalized ``objects.inv`` lines (see :func:`inventory_text`)."""
        return inventory_text(self.outdir / "objects.inv")

    def html(self, path, patterns=()):
        """Return the normalized main part of the HTML page ``path`` (relative to
        the output folder); see :func:`html_main`.
        """
        return self.norm(html_main(self.outdir / path), patterns)

    def output_files(self, pattern="**/*", skip=("_static", ".doctrees")):
        """Return the sorted relative paths of the output files matching
        ``pattern``, one per line, ``/`` as separator.
        """
        found = []
        for path in self.outdir.glob(pattern):
            relative = path.relative_to(self.outdir)
            if path.is_file() and not set(relative.parts) & set(skip):
                found.append(relative.as_posix())
        # As strings: Path objects compare without case on Windows.
        return "".join(f"{item}\n" for item in sorted(found))


def format_warnings(text, sort=False):
    """Warning text with LF line ends, a final newline (or empty), sorted by
    warning if ``sort``.
    """
    lines = text.replace("\r\n", "\n").splitlines()
    if sort:
        records = []
        for line in lines:
            if records and line[:1].isspace():
                records[-1].append(line)
            else:
                records.append([line])
        lines = [line for record in sorted(records) for line in record]
    return "".join(f"{line}\n" for line in lines)


# The options of sphinx-build that the scenarios use, as keywords.
def build(  # noqa: PLR0913
    srcdir,
    tmp_path,
    *,
    builder="html",
    conf=None,
    jobs=1,
    out="out",
    fresh=True,
    nitpicky=False,
    pages=None,
    on_app: Callable[[Sphinx], None] | None = None,
):
    """Build ``srcdir`` with ``builder`` as ``sphinx-build`` would, in
    process, and return a :class:`Build`.

    The output goes to ``tmp_path/<out>/<builder>`` and the doctrees to
    ``tmp_path/<out>/doctrees``. ``conf`` are ``-D`` overrides, ``jobs``
    is ``-j``, ``fresh=False`` is an incremental build into the same folders,
    ``nitpicky`` is ``-n``. ``pages`` names the docnames whose resolved
    doctree to keep (default: every document; ``()`` for none).
    ``on_app`` is called with the application before it builds.

    An exception from Sphinx or the extension does not fail the test: the
    build gets exit code 2 and ``exception`` (``build_main`` would print
    Sphinx's error or crash report). Use :func:`sphinx_build` to snapshot
    that output.
    """
    srcdir = Path(srcdir)
    outdir = tmp_path / out / builder
    doctreedir = tmp_path / out / "doctrees"
    status, warning = io.StringIO(), io.StringIO()
    overrides = dict(conf or {})
    if nitpicky:
        overrides["nitpicky"] = True
    exception = None
    doctrees = {}
    read = []
    exit_code = 0
    warning_text = ""
    with patch_docutils(srcdir), docutils_namespace():
        try:
            app = Sphinx(
                srcdir,
                srcdir,
                outdir,
                doctreedir,
                builder,
                confoverrides=overrides,
                status=status,
                warning=warning,
                freshenv=fresh,
                parallel=jobs if jobs > 1 else 0,
            )
            app.connect("source-read", lambda _app, name, _src: read.append(name))
            if on_app is not None:
                on_app(app)
            app.build(force_all=fresh)
            exit_code = app.statuscode
            # Before resolving again below, which repeats the ref.* warnings.
            warning_text = warning.getvalue()
            names = sorted(app.env.found_docs) if pages is None else pages
            for name in names:
                tree = app.env.get_and_resolve_doctree(name, app.builder, tags=app.tags)
                doctrees[name] = tree.pformat()
        except Exception as error:  # recorded as the outcome
            exit_code = 2
            exception = f"{type(error).__name__}: {error}"
            warning_text = warning.getvalue()
    result = Build(
        srcdir,
        outdir,
        doctreedir,
        tmp_path,
        exit_code,
        warning_text,
        status.getvalue(),
        None,
        doctrees,
        sorted(read),
    )
    if exception is not None:
        result.exception = result.norm(exception)
    return result


@dataclasses.dataclass
class Run:
    """The result of a command line run: exit code and normalized output."""

    exit: int
    stdout: str
    stderr: str

    def files(self):
        """``{"exit.txt", "stdout.txt", "stderr.txt"}`` for a snapshot (an
        empty stream is left out).
        """
        found = {"exit.txt": f"{self.exit}\n"}
        for name, text in (("stdout.txt", self.stdout), ("stderr.txt", self.stderr)):
            if text:
                found[name] = text if text.endswith("\n") else text + "\n"
        return found


def _run(func, argv, cwd, places, patterns):
    stdout, stderr = io.StringIO(), io.StringIO()
    previous = Path.cwd()
    try:
        os.chdir(cwd)
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                code = func(list(argv))
            except SystemExit as stop:
                code = stop.code if isinstance(stop.code, int) else 1
    finally:
        os.chdir(previous)
    places = [*places, (cwd, "<cwd>")]
    return Run(
        code or 0,
        normalize(stdout.getvalue(), places, patterns),
        normalize(stderr.getvalue(), places, patterns),
    )


def run_cli(argv, cwd, places=(), patterns=()):
    """Run ``scmd <argv>`` in the folder ``cwd`` and return a :class:`Run`.

    ``cwd`` becomes ``<cwd>`` in the output, after ``places`` (see
    :func:`normalize`).
    """
    return _run(matlab_cli.main, argv, cwd, places, patterns)


def sphinx_build(argv, cwd, places=(), patterns=()):
    """Run ``sphinx-build <argv>`` in process in the folder ``cwd`` and return
    a :class:`Run`: for errors and crash reports, which :func:`build` turns
    into an exception. ``--no-color`` is added. Sphinx's crash report file is
    written below ``cwd``, and the report in ``stderr`` is cut down by
    :func:`crash_report`.
    """
    saved = tempfile.tempdir
    tempfile.tempdir = str(cwd)
    try:
        with patch_docutils(cwd), docutils_namespace():
            run = _run(
                lambda args: build_main(["--no-color", *args]),
                argv,
                cwd,
                places,
                patterns,
            )
    finally:
        tempfile.tempdir = saved
    run.stderr = crash_report(run.stderr)
    return run


_SECTION = re.compile(r"\n(?=[A-Z][\w ]+\n=+\n)")
_ERROR_LINE = re.compile(r"\s*([\w.]+(Error|Exception|Interrupt|Exit))\b.*")


def crash_report(text):
    """Return ``text`` with Sphinx's crash report (if any) cut to what does
    not depend on the machine or on how the code is organized: the bodies of
    "Versions" and "Loaded Extensions" become ``<omitted>``, the "Traceback"
    keeps only its last exception line (no frames), and "Writing evaluated
    template result" lines (in file system order) go.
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


# --- output files ----------------------------------------------------------


def inventory_text(path):
    """Return the entries of the Sphinx inventory ``path``, one per line:
    ``<domain>:<role> <name> <priority> <uri> <display name>``, sorted, the
    URI's ``$`` expanded.
    """
    data = Path(path).read_bytes()
    lines = data.split(b"\n", 4)
    body = zlib.decompress(lines[4]).decode("utf-8")
    entries = []
    pattern = re.compile(r"(.+?)\s+(\S+:\S+)\s+(-?\d+)\s+?(\S*)\s+(.*)")
    for line in body.splitlines():
        match = pattern.fullmatch(line.rstrip())
        if match is None:
            entries.append(f"? {line}")
            continue
        name, kind, priority, uri, display = match.groups()
        if uri.endswith("$"):
            uri = uri[:-1] + name
        entries.append(f"{kind} {name} {priority} {uri} {display}")
    return "".join(f"{entry}\n" for entry in sorted(entries))


class _Main(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.depth = 0
        self.parts = []
        self.done = False

    def handle_starttag(self, tag, attrs):
        if self.done:
            return
        if self.depth == 0 and dict(attrs).get("role") == "main":
            self.depth = 1
            self.parts.append(self.get_starttag_text() or "")
            return
        if self.depth:
            self.parts.append(self.get_starttag_text() or "")
            if tag not in _VOID:
                self.depth += 1

    def handle_endtag(self, tag):
        if self.depth and not self.done:
            self.parts.append(f"</{tag}>")
            self.depth -= 1
            if self.depth == 0:
                self.done = True

    def handle_data(self, data):
        if self.depth and not self.done:
            self.parts.append(data)

    def handle_entityref(self, name):
        self.handle_data(f"&{name};")

    def handle_charref(self, name):
        self.handle_data(f"&#{name};")


_VOID = {"area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "wbr"}


def html_main(path):
    """Return the element with ``role="main"`` of the HTML file ``path`` (the page
    body without the theme's frame), with blank lines dropped; the whole file
    if it has none.
    """
    text = Path(path).read_text(encoding="utf-8")
    parser = _Main()
    parser.feed(text)
    body = "".join(parser.parts) if parser.parts else text
    lines = [line.rstrip() for line in body.splitlines() if line.strip()]
    return "".join(f"{line}\n" for line in lines)


def tree_files(folder, prefix="files/", skip=("_build",)):
    """``{prefix + relative path: text}`` of the text files below ``folder``
    (``/`` separators, LF line ends), for generated ``.rst`` and reports.
    """
    found = {}
    folder = Path(folder)
    for path in folder.rglob("*"):
        relative = path.relative_to(folder)
        if path.is_file() and not set(relative.parts) & set(skip):
            text = path.read_bytes().decode("utf-8")
            found[prefix + relative.as_posix()] = text.replace("\r\n", "\n")
    return dict(sorted(found.items()))


# --- snapshots -------------------------------------------------------------


def _read_snapshot(folder):
    found = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
            found[path.relative_to(folder).as_posix()] = text
    return found


def _final_newline(text):
    return text if text == "" or text.endswith("\n") else text + "\n"


def check_snapshot(scenario_id, files: Mapping[str, str]):
    """Compare ``files`` (``{relative path: text}``) with the snapshot folder
    of ``scenario_id``, or write it with ``SNAPSHOT_UPDATE=1``.

    The folder must hold exactly these files. An empty text is kept as an
    empty file (``warnings.txt`` of a build without warnings).
    """
    folder = SNAPSHOTS / scenario_id
    files = {name: _final_newline(text) for name, text in files.items()}
    if UPDATE:
        if folder.exists():
            shutil.rmtree(folder)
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


def all_scenarios():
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


def _kind(name):
    """Return ``(case, kind)`` of the snapshot file ``name``: a scenario of
    several runs keeps each run's files below a case folder
    (``<case>/warnings.txt``, ``<case>/pages/index.txt``).
    """
    parts = name.split("/")
    for index, part in enumerate(parts):
        rest = parts[index + 1 :]
        if (part in _KIND_FOLDERS and rest) or (not rest and part in _KIND_FILES):
            return (parts[0] if index else ""), part.removesuffix(".txt")
    return (parts[0] if len(parts) > 1 else ""), parts[-1].removesuffix(".txt")


def _snapshotted(scenario_id):
    folder = SNAPSHOTS / scenario_id
    if not folder.is_dir():
        return "(none)"
    files = sorted(
        path.relative_to(folder).as_posix()
        for path in folder.rglob("*")
        if path.is_file()
    )
    cases: list[str] = []
    kinds: dict[str, int] = {}
    for name in files:
        case, kind = _kind(name)
        if case and case not in cases:
            cases.append(case)
        kinds[kind] = kinds.get(kind, 0) + 1
    text = ", ".join(
        kind if count == 1 else f"{kind} ({count})" for kind, count in kinds.items()
    )
    if cases:
        text = f"{len(cases)} cases ({', '.join(cases)}): {text}"
    return text


def _cell(text):
    return text.replace("|", "\\|").replace("\n", " ")


def render_index(scenarios: Iterable[Scenario]):
    """Return the text of ``README.md``: a short header and one table row per
    scenario, in area order, then ID order.
    """
    order = {area: number for number, area in enumerate(AREAS)}
    rows = sorted(scenarios, key=lambda item: (order[item.area], item.id))
    lines = [
        "# Characterization suite of big-update",
        "",
        "End-to-end snapshots of what `big-update` does, one row per scenario. "
        "A snapshot is the folder `snapshots/<ID>/`: `pages/` (resolved "
        "doctrees as pseudo-XML), `objects.inv`, `warnings`, `files/` "
        "(generated `.rst` and reports), `stdout`/`stderr`, `exit` and others "
        "named in the row. Defects are IDs of `open-items.md` (FT1-R*, E2E-F*, "
        "G4-*, LOC-*), or `CHF-NN`: the issue "
        "`.scratch/characterization/issues/NN-*.md` on branch `big-update-try-2`, "
        "found while building this suite; its `Status:` line says whether it was "
        "triaged. The snapshot records the behaviour as it is, not the intended "
        "one. "
        "`SNAPSHOT_UPDATE=1 uv run pytest tests/characterization` rewrites the "
        "snapshots and this file.",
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
            _snapshotted(item.id),
            ", ".join(item.defects),
            item.note,
        ]
        lines.append("| " + " | ".join(_cell(cell) for cell in cells) + " |")
    return "\n".join(lines) + "\n"


def skip_unless_posix(reason):
    """Skip the test on Windows, where ``reason`` cannot be set up."""
    if os.name == "nt" or sys.platform == "win32":
        pytest.skip(f"POSIX only: {reason}")
