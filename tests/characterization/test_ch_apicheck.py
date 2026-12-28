"""CH-APICHECK: the ``matlab-api-check`` builder.

What ``sphinx-build -b matlab-api-check`` writes and logs: the two reports
in the output folder (``api-check.txt`` with absolute paths, which become
``<src>`` or ``<tmp>``, and ``api-check.json``), the ``mat.api_check``
records and the exit status. The scenarios run on a copy of the worked
example (``apidoc-example``, whose pages ``scmd apidoc`` writes first), of
the test root ``roots/test_api_check`` (the rules, the ignore patterns, the
selection of files and the section labels, as ``-D`` overrides or small
files added to the copy) and of two small projects:
``projects/apicheck-unparsed`` (files the check cannot check; the malformed
apps and the unreadable file are made at run time) and
``projects/apicheck-exit`` (one file that passes, one with a
warning-severity finding, one with error-severity findings). The rules are
in ``docs/user-guide/api-check.rst``.
"""

import io
import os
import re
import sys
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
import sphinx

from characterization.charsnap import (
    Build,
    build,
    copy_project,
    normalize,
    run_cli,
    scenario,
    skip_unless_posix,
    sphinx_build,
    tree_files,
    write_files,
)

BUILDER = "matlab-api-check"


def _reports(result: Build, case: str = "", *, json: bool = True) -> dict[str, str]:
    """Return the exit status, records and reports of an API check build.

    The files are below ``case/`` when it is given.
    """
    prefix = f"{case}/" if case else ""
    reports = tree_files(result.outdir)
    files = {
        f"{prefix}exit.txt": f"{result.exit}\n",
        f"{prefix}warnings.txt": result.warnings(),
        f"{prefix}files/api-check.txt": result.norm(reports["files/api-check.txt"]),
    }
    if json:
        files[f"{prefix}files/api-check.json"] = result.norm(
            reports["files/api-check.json"]
        )
    return files


def _copy(
    name: str,
    folder: Path,
    files: Mapping[str, str | bytes] | None = None,
    remove: Sequence[str] = (),
) -> Path:
    """Copy the fixture ``name`` to ``folder/src``; add ``files``, delete ``remove``."""
    src = copy_project(name, folder, files=files)
    for path in remove:
        (src / path).unlink()
    return src


def _check(
    tmp_path: Path,
    name: str,
    case: str = "",
    conf: Mapping[str, object] | None = None,
    files: Mapping[str, str | bytes] | None = None,
    *,
    json: bool = True,
) -> dict[str, str]:
    """Build a copy of the fixture ``name`` with the API check; see `_reports`."""
    folder = tmp_path / case if case else tmp_path
    src = _copy(name, folder, files)
    result = build(src, folder, builder=BUILDER, conf=conf, pages=())
    return _reports(result, case, json=json)


_WRITING = re.compile(r"^writing output\.\.\. \[ *\d+%\] .*\n(?:\n)?", re.MULTILINE)


def _sphinx_build(  # noqa: PLR0913 - the parts of one case
    tmp_path: Path,
    name: str,
    case: str,
    argv: Sequence[str] = (),
    *,
    files: Mapping[str, str | bytes] | None = None,
    remove: Sequence[str] = (),
    cwd_files: Mapping[str, str] | None = None,
    reports: bool = True,
) -> dict[str, str]:
    """Run ``sphinx-build -b matlab-api-check <argv> src out`` on a copy.

    The copy of the fixture ``name`` is in ``tmp_path/case``, the working
    folder, which gets ``cwd_files``. The exit status and output are below
    ``case/``, with the two reports if ``reports``, else the list of files in
    ``out``.
    """
    folder = tmp_path / case
    src = _copy(name, folder, files, remove)
    write_files(folder, cwd_files or {})
    out = folder / "out"
    places = [(src, "<src>"), (out, "<out>"), (folder, "<tmp>")]
    run = sphinx_build(["-b", BUILDER, *argv, "src", "out"], folder, places)
    # Sphinx ends some status lines with a space, which pre-commit removes.
    # Sphinx 8.0 has no write_documents: it calls write_doc for each page and
    # prints a progress line for each, which later versions do not.
    found = {
        f"{case}/{key}": _WRITING.sub(
            "", "".join(f"{line.rstrip()}\n" for line in text.splitlines())
        )
        for key, text in run.files().items()
    }
    if not reports:
        names = sorted(
            path.relative_to(out).as_posix()
            for path in out.rglob("*")
            if path.is_file() and ".doctrees" not in path.relative_to(out).parts
        )
        found[f"{case}/output.txt"] = "".join(f"{item}\n" for item in names)
        return found
    for report in ("api-check.txt", "api-check.json"):
        text = (out / report).read_text(encoding="utf-8")
        found[f"{case}/files/{report}"] = normalize(text, places)
    return found


def _zip(members: Mapping[str, str]) -> bytes:
    """Return the bytes of a zip file of ``{member name: text}``."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, text in members.items():
            archive.writestr(name, text)
    return data.getvalue()


_EXAMPLE_INDEX = """\
scmd apidoc example
===================

The pages below ``api/`` are generated from ``../src`` with the
templates in ``../templates``; see ``README.rst``.

.. toctree::
   :maxdepth: 2

   api/index
"""


@scenario(
    "CH-APICHECK-01",
    fixture="apidoc-example",
    intent="the worked example: api-check.txt (absolute paths, findings in "
    "path-reference order, then the summary counts per kind, per reason not "
    "checked and per rule), api-check.json, one mat.api_check ERROR or "
    "WARNING per finding at the declaration's line, exit 1",
    note="the fixture is the example of big-update without its generated "
    "docs/api/, which scmd apidoc writes first; <src> is its docs/ folder",
)
def test_ch_apicheck_01_worked_example(tmp_path, snapshot):
    """``scmd apidoc -c docs`` on a copy of the example, then the API check.

    ``docs/`` is the Sphinx project; the code is in ``../src``.
    """
    example = copy_project("apidoc-example", tmp_path, dest="example")
    write_files(example / "docs", {"index.rst": _EXAMPLE_INDEX})
    assert run_cli(["apidoc", "-c", "docs"], example).exit == 0
    result = build(example / "docs", tmp_path, builder=BUILDER, pages=())
    snapshot(_reports(result))


@scenario(
    "CH-APICHECK-02",
    fixture="roots/test_api_check",
    intent="matlab_api_check_rules and matlab_api_check_ignore_patterns: "
    "the test root as configured (two ignore patterns), with rules turned "
    "off or set to warning (no error left: exit 0), and with other ignore "
    "patterns replacing the conf.py list (an ignored class's members are not "
    "counted as ignored); the reports' findings, rule severities and counts",
)
def test_ch_apicheck_02_rules_and_ignore_patterns(tmp_path, snapshot):
    """The test root built three times.

    As it is (``ignored/**`` and ``+pkg/Widget.m.skipMe`` ignored in its
    ``conf.py``); with ``example``, ``method-example`` and ``name-value``
    ignored and the other error rules set to ``warning``
    (``property-description`` to ``error``); and with
    ``matlab_api_check_ignore_patterns`` set to ``+pkg/**``, ``@Shape/*.m`` and
    ``*Help.m``.
    """
    rules = {
        "example": "ignore",
        "method-example": "ignore",
        "name-value": "ignore",
        "description": "warning",
        "method-description": "warning",
        "inputs": "warning",
        "outputs": "warning",
        "property-description": "error",
    }
    patterns = ["+pkg/**", "@Shape/*.m", "*Help.m"]
    root = "roots/test_api_check"
    snapshot(
        {
            **_check(tmp_path, root, "default", json=False),
            **_check(
                tmp_path, root, "rules", {"matlab_api_check_rules": rules}, json=False
            ),
            **_check(
                tmp_path,
                root,
                "ignore-patterns",
                {"matlab_api_check_ignore_patterns": patterns},
                json=False,
            ),
        }
    )


_GERMAN = """\
function y = german(x)
%GERMAN Help with German section headings.
%
% Eingaben:
%   x - the data
%
% Ergebnis:
%   y - the result
%
% Beispiel:
%   y = german(1)
y = x;
end
"""


@scenario(
    "CH-APICHECK-03",
    fixture="roots/test_api_check",
    intent="selecting files: matlab_api_check_files (a class folder, a glob, "
    "an ignored file, Contents.m, unmatched entries with their reasons: a "
    "missing file, a .txt, a folder, a path with src/; exit 1), "
    "matlab_api_check_files_from with "
    "matlab_api_check_ignore_unmatched on the command line (unmatched listed "
    "as ignored, exit 0), an empty selection, and "
    "matlab_api_check_section_labels replacing or extending the built-in "
    "labels on a selection",
    defects=("CHF-42",),
)
def test_ch_apicheck_03_selection_and_labels(tmp_path, snapshot):
    """The test root with ``src/notes.txt`` and ``src/german.m`` added.

    ``german.m`` has help headed ``Eingaben:``, ``Ergebnis:`` and
    ``Beispiel:``. ``files``: a list of entries in ``conf``; ``files-from``:
    ``sphinx-build -D matlab_api_check_files_from=changed.txt -D
    matlab_api_check_ignore_unmatched=1`` with ``changed.txt`` in the working
    folder; ``empty``: ``[]``; ``labels-default`` and ``labels``: four files,
    with the built-in labels and with labels for each section.
    """
    root = "roots/test_api_check"
    added = {"src/notes.txt": "Not MATLAB code.\n", "src/german.m": _GERMAN}
    entries = [
        "@Shape/",
        "v*.m",
        "ignored/skipped.m",
        "Contents.m",
        "gone.m",
        "notes.txt",
        "+nothere/",
        "src/good.m",
    ]
    listing = "  good.m  \n\nscriptWithHelp.m\nnoHelp.m,blankH1.m\ngone.m\n"
    picked = ["good.m", "numpyStyle.m", "nvMissing.m", "german.m"]
    labels = {
        "inputs": ["Inputs"],
        "outputs": ["<built-in>", "Ergebnis"],
        "name-value": [],
        "example": ["Beispiel"],
    }
    snapshot(
        {
            **_check(
                tmp_path, root, "files", {"matlab_api_check_files": entries}, added
            ),
            **_sphinx_build(
                tmp_path,
                root,
                "files-from",
                [
                    "-D",
                    "matlab_api_check_files_from=changed.txt",
                    "-D",
                    "matlab_api_check_ignore_unmatched=1",
                ],
                files=added,
                cwd_files={"changed.txt": listing},
            ),
            **_check(
                tmp_path, root, "empty", {"matlab_api_check_files": []}, json=False
            ),
            **_check(
                tmp_path,
                root,
                "labels-default",
                {"matlab_api_check_files": picked},
                added,
                json=False,
            ),
            **_check(
                tmp_path,
                root,
                "labels",
                {
                    "matlab_api_check_files": picked,
                    "matlab_api_check_section_labels": labels,
                },
                added,
                json=False,
            ),
        }
    )


@scenario(
    "CH-APICHECK-04",
    fixture="apicheck-unparsed",
    intent="files the check cannot parse: an .mlapp that is not a zip and "
    "one with invalid XML are counted as not parsed (with their "
    "mat.parse_error warnings at the file), named in api-check.txt and "
    "logged as mat.api_check errors, and fail the check (exit 1), while an "
    "invalid classdef .m is checked as a script "
    "without help (mat.invalid_matlab); a passing file for comparison; "
    "ignored: the same with an ignore pattern for the apps, exit 0",
    defects=("CHF-22", "CHF-24", "CHF-45"),
)
def test_ch_apicheck_04_not_parsed(tmp_path, snapshot):
    """``ok.m`` passes; ``broken.m`` never closes its ``methods`` block.

    ``NotZip.mlapp`` holds text and ``BadXml.mlapp`` is a zip whose
    ``metadata/appMetadata.xml`` is cut off (both written at run time). The
    two apps fail the check; ``ignored``: the same with an ignore pattern for
    them, which passes.
    """
    apps = {
        "src/NotZip.mlapp": b"not a zip file",
        "src/BadXml.mlapp": _zip(
            {
                "metadata/appMetadata.xml": "<metadata",
                "metadata/coreProperties.xml": "<cp:coreProperties/>",
            }
        ),
    }
    snapshot(
        {
            **_check(tmp_path, "apicheck-unparsed", files=apps),
            **_check(
                tmp_path,
                "apicheck-unparsed",
                "ignored",
                {"matlab_api_check_ignore_patterns": ["*.mlapp"]},
                apps,
            ),
        }
    )


def _skip_if_root() -> None:
    if sys.platform != "win32" and os.geteuid() == 0:  # pragma: no cover - as root
        pytest.skip("root reads files whatever their permissions")


#: Sphinx 8.0 stops at the first warning under -W without --keep-going; from
#: 8.1 on -W keeps going. The builder tests check that the reports are
#: written on 8.0 too.
KEEPS_GOING = pytest.mark.skipif(
    tuple(map(int, sphinx.version_info[:2])) < (8, 1),
    reason="the snapshot is of -W keeping going, as from Sphinx 8.1 on",
)


@KEEPS_GOING
@scenario(
    "CH-APICHECK-05",
    fixture="apicheck-exit",
    intent="exit status and Sphinx's last lines: error findings exit 1 "
    "('build finished with problems', ERRORs counted as warnings, no 'check "
    "passed' line); warning findings only exit 0 ('build succeeded, 1 "
    "warning' and 'The MATLAB API check passed; see out/api-check.txt'); no "
    "finding exits 0; with -W both exit 1 '(with warnings treated as "
    "errors)' and the reports are still written; with -W and suppress_warnings "
    "= mat.api_check warning findings only exit 0 and log nothing",
    defects=("CHF-43",),
)
def test_ch_apicheck_05_exit_status(tmp_path, snapshot):
    """``sphinx-build -b matlab-api-check`` on ``apicheck-exit``.

    ``clean.m`` passes, ``warned.m`` has no example, ``failing.m`` no help:
    all three files (``errors``), without ``failing.m`` (``warnings``), only
    ``clean.m`` (``clean``), the first two again with ``-W``, and ``warnings``
    with ``-W`` and ``mat.api_check`` suppressed; the files in the output
    folder are listed.
    """

    def run(
        case: str, argv: Sequence[str] = (), remove: Sequence[str] = ()
    ) -> dict[str, str]:
        return _sphinx_build(
            tmp_path, "apicheck-exit", case, argv, remove=remove, reports=False
        )

    fail = ["src/failing.m"]
    both = ["src/failing.m", "src/warned.m"]
    snapshot(
        {
            **run("errors"),
            **run("warnings", remove=fail),
            **run("clean", remove=both),
            **run("errors-w", ["-W"]),
            **run("warnings-w", ["-W"], fail),
            **run(
                "warnings-w-suppressed",
                ["-W", "-D", "suppress_warnings=mat.api_check"],
                fail,
            ),
        }
    )


@scenario(
    "CH-APICHECK-06",
    fixture="apicheck-unparsed",
    intent="an unreadable file (chmod 000) is counted as unreadable, with "
    "its mat.parse_error warning; an unreadable folder is counted as "
    "unreadable too; both are named in api-check.txt and logged as "
    "mat.api_check errors, and the check fails; "
    "ignored: only the file cannot be read, and an ignore pattern names it, "
    "exit 0",
    defects=("CHF-44",),
    note="POSIX only; skipped as root",
)
def test_ch_apicheck_06_unreadable(tmp_path, snapshot):
    """``ok.m``, ``locked.m`` and ``closed/inner.m``.

    ``locked.m`` and the folder ``closed/`` get no permissions, restored after
    the build. ``ignored``: only ``locked.m`` cannot be read, and an ignore
    pattern names it, so the check passes.
    """
    skip_unless_posix("chmod 000")
    _skip_if_root()
    body = "function {0}()\n%{0} Never read.\n%\n% Example:\n%   {0}()\nend\n"
    files = {
        "src/locked.m": body.format("locked"),
        "src/closed/inner.m": body.format("inner"),
    }
    conf = {"matlab_src_search_path": ["/", "/closed/"]}
    ignored = {**conf, "matlab_api_check_ignore_patterns": ["/locked.m"]}
    reports: dict[str, str] = {}
    for case, settings, closed in (("", conf, True), ("ignored", ignored, False)):
        folder = tmp_path / case if case else tmp_path
        src = _copy("apicheck-unparsed", folder, files, ["src/broken.m"])
        locked = [src / "src" / "locked.m"]
        if closed:
            locked.append(src / "src" / "closed")
        try:
            for path in locked:
                path.chmod(0)
            result = build(src, folder, builder=BUILDER, conf=settings, pages=())
        finally:
            for path in locked:
                path.chmod(0o755 if path.is_dir() else 0o644)
        reports |= _reports(result, case, json=not case)
    snapshot(reports)
