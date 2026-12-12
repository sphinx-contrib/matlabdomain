"""CH-APICHECK: the ``matlab-api-check`` builder.

What ``sphinx-build -b matlab-api-check`` writes and logs: the two reports
in the output folder (``api-check.txt`` with absolute paths, which become
``<src>`` or ``<tmp>``, and ``api-check.json``), the ``mat.api_check``
warnings and the exit status. The scenarios run on a copy of the worked
example (``examples/apidoc``), of the test root ``roots/test_api_check``
(the rules, the ignore patterns, the selection of files and the section
labels, as ``-D`` overrides or small files added to the copy) and of two
small projects: ``projects/apicheck-unparsed`` (files the check cannot
check; the malformed apps and the unreadable file are made at run time)
and ``projects/apicheck-exit`` (one file that passes, one with a
warning-severity finding, one with error-severity findings). The rules are
in ``docs/user-guide/api-check.rst`` and the report formats in
``docs/reference/api-check-report.rst``.
"""

import io
import os
import zipfile

import pytest

from characterization.charsnap import (
    build,
    copy_project,
    normalize,
    scenario,
    skip_unless_posix,
    sphinx_build,
    tree_files,
    write_files,
)

BUILDER = "matlab-api-check"


def _reports(result, case="", json=True):
    """Return the exit code, warnings and reports of the api-check build
    ``result`` for a snapshot, below ``case/`` if given.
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


def _check(tmp_path, name, case="", conf=None, files=None, remove=(), json=True):
    """Copy the fixture ``name`` to ``tmp_path/case``, build it with
    ``matlab-api-check`` and ``conf`` overrides, and return its files for a
    snapshot (see :func:`_reports`).
    """
    folder = tmp_path / case if case else tmp_path
    src = copy_project(name, folder, files=files, remove=remove)
    result = build(src, folder, builder=BUILDER, conf=conf, pages=())
    assert result.exception is None
    return _reports(result, case, json)


# Sphinx prints the epilog's output folder as given ("out"), joined to the
# report's name with the system's separator.
_EPILOG = [(r"\bout\\api-check\.txt", "out/api-check.txt")]


def _sphinx_build(  # noqa: PLR0913
    tmp_path,
    name,
    case,
    argv=(),
    *,
    files=None,
    remove=(),
    cwd_files=None,
    reports=True,
):
    """Run ``sphinx-build -b matlab-api-check <argv> src out`` on a copy of
    the fixture ``name`` in ``tmp_path/case`` (the current folder, which gets
    ``cwd_files``); return its exit code and output below ``case/``, with the
    two reports if ``reports``, else the list of files in ``out``.
    """
    folder = tmp_path / case
    src = copy_project(name, folder, files=files, remove=remove)
    write_files(folder, cwd_files or {})
    out = folder / "out"
    places = [(src, "<src>"), (out, "<out>"), (folder, "<tmp>")]
    run = sphinx_build(["-b", BUILDER, *argv, "src", "out"], folder, places, _EPILOG)
    found = {f"{case}/{key}": text for key, text in run.files().items()}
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


def _zip(members):
    """Return the bytes of a zip file of ``{member name: text}``."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name, text in members.items():
            z.writestr(name, text)
    return data.getvalue()


@scenario(
    "CH-APICHECK-01",
    fixture="examples/apidoc",
    intent="the worked example: api-check.txt (absolute paths, findings in "
    "path-reference order, then the summary counts per kind, per reason not "
    "checked and per rule), api-check.json, one mat.api_check ERROR or "
    "WARNING per finding at the declaration's line, exit 1",
)
def test_ch_apicheck_01_worked_example(tmp_path, snapshot):
    """A copy of ``examples/apidoc`` (``docs/`` is the Sphinx project, the
    code is in ``../src``), built with ``matlab-api-check``.
    """
    src = copy_project("examples/apidoc", tmp_path, dest="example")
    result = build(src / "docs", tmp_path, builder=BUILDER, pages=())
    assert result.exception is None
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
    """The test root (``ignored/**`` and ``+pkg/Widget.m.skipMe`` ignored in
    its ``conf.py``) built three times: as it is; with ``example``,
    ``method-example`` and ``name-value`` ignored and the other error rules
    set to ``warning`` (``property-description`` to ``error``); and with
    ``matlab_api_check_ignore_patterns`` set to ``+pkg/**``, ``@Shape/*.m``
    and ``*Help.m``.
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
                tmp_path,
                root,
                "rules",
                conf={"matlab_api_check_rules": rules},
                json=False,
            ),
            **_check(
                tmp_path,
                root,
                "ignore-patterns",
                conf={"matlab_api_check_ignore_patterns": patterns},
                json=False,
            ),
        }
    )


_GERMAN = (
    "function y = german(x)\n"
    "%GERMAN Help with German section headings.\n"
    "%\n"
    "% Eingaben:\n"
    "%   x - the data\n"
    "%\n"
    "% Ergebnis:\n"
    "%   y - the result\n"
    "%\n"
    "% Beispiel:\n"
    "%   y = german(1)\n"
    "y = x;\n"
    "end\n"
)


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
    """The test root with ``src/notes.txt`` and ``src/german.m`` (help
    headed ``Eingaben:``, ``Ergebnis:`` and ``Beispiel:``) added. ``files``:
    a list of entries in ``conf``; ``files-from``: ``sphinx-build -D
    matlab_api_check_files_from=changed.txt -D
    matlab_api_check_ignore_unmatched=1`` with ``changed.txt`` in the
    current folder; ``empty``: ``[]``; ``labels-default`` and ``labels``:
    four files, with the built-in labels and with labels for each section.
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
                tmp_path,
                root,
                "files",
                conf={"matlab_api_check_files": entries},
                files=added,
            ),
            **_sphinx_build(
                tmp_path,
                root,
                "files-from",
                argv=[
                    "-D",
                    "matlab_api_check_files_from=changed.txt",
                    "-D",
                    "matlab_api_check_ignore_unmatched=1",
                ],
                files=added,
                cwd_files={"changed.txt": listing},
            ),
            **_check(
                tmp_path,
                root,
                "empty",
                conf={"matlab_api_check_files": []},
                json=False,
            ),
            **_check(
                tmp_path,
                root,
                "labels-default",
                conf={"matlab_api_check_files": picked},
                files=added,
                json=False,
            ),
            **_check(
                tmp_path,
                root,
                "labels",
                conf={
                    "matlab_api_check_files": picked,
                    "matlab_api_check_section_labels": labels,
                },
                files=added,
                json=False,
            ),
        }
    )


@scenario(
    "CH-APICHECK-04",
    fixture="apicheck-unparsed",
    intent="files the check cannot parse: an .mlapp that is not a zip and "
    "one with invalid XML are counted as not parsed (with their "
    "mat.parse_error warnings, no location), while an invalid classdef .m "
    "is checked as a script without help (mat.invalid_matlab); a passing "
    "file for comparison",
    defects=(
        "CHF-22",
        "CHF-24",
    ),
)
def test_ch_apicheck_04_not_parsed(tmp_path, snapshot):
    """``ok.m`` passes; ``broken.m`` starts with ``classdef`` but never
    closes its ``methods`` block; ``NotZip.mlapp`` holds text and
    ``BadXml.mlapp`` is a zip whose ``metadata/appMetadata.xml`` is cut off
    (both written at run time).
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
    snapshot(_check(tmp_path, "apicheck-unparsed", files=apps))


def _skip_if_root():
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("root reads files whatever their permissions")


@scenario(
    "CH-APICHECK-05",
    fixture="apicheck-exit",
    intent="exit status and Sphinx's last lines: error findings exit 1 "
    "('build finished with problems', ERRORs counted as warnings, no 'check "
    "passed' line); warning findings only exit 0 ('build succeeded, 1 "
    "warning' and 'The MATLAB API check passed; see out/api-check.txt'); no "
    "finding exits 0; with -W both exit 1 '(with warnings treated as "
    "errors)' and the reports are still written",
    defects=("CHF-43",),
)
def test_ch_apicheck_05_exit_status(tmp_path, snapshot):
    """``sphinx-build -b matlab-api-check`` on ``apicheck-exit`` (``clean.m``
    passes, ``warned.m`` has no example, ``failing.m`` no help): all three
    files (``errors``), without ``failing.m`` (``warnings``), only
    ``clean.m`` (``clean``), and the first two again with ``-W``; the files
    in the output folder are listed.
    """

    def run(case, argv=(), remove=()):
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
            **run("errors-w", argv=["-W"]),
            **run("warnings-w", argv=["-W"], remove=fail),
        }
    )


@scenario(
    "CH-APICHECK-06",
    fixture="apicheck-unparsed",
    intent="an unreadable file (chmod 000) is counted as unreadable, with "
    "its mat.parse_error warning; the files of an unreadable folder are not "
    "counted at all",
    defects=("CHF-44",),
    note="POSIX only; skipped as root",
)
def test_ch_apicheck_06_unreadable(tmp_path, snapshot):
    """``ok.m``, ``locked.m`` and ``closed/inner.m``; ``locked.m`` and the
    folder ``closed/`` get no permissions, restored after the build.
    """
    skip_unless_posix("chmod 000")
    _skip_if_root()
    body = "function {0}()\n%{0} Never read.\n%\n% Example:\n%   {0}()\nend\n"
    files = {
        "src/locked.m": body.format("locked"),
        "src/closed/inner.m": body.format("inner"),
    }
    src = copy_project(
        "apicheck-unparsed", tmp_path, files=files, remove=["src/broken.m"]
    )
    locked = [src / "src" / "locked.m", src / "src" / "closed"]
    try:
        for path in locked:
            os.chmod(path, 0)
        result = build(src, tmp_path, builder=BUILDER, pages=())
    finally:
        for path in locked:
            os.chmod(path, 0o755 if path.is_dir() else 0o644)
    assert result.exception is None
    snapshot(_reports(result))
