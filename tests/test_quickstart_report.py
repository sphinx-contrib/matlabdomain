"""``quickstart.report``: the report of the quickstart, by its spec ``report.md``.

Each row of the spec's tables is a row of a table here, with a `Report` and an
`Inventory` made by hand; one report reads a real index with the made-up file
type of the test suite, whose words need no change here.
"""

import re
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType

import pytest
from project_folders import whole_project
from test_quickstart_detect import write
from toy_file_type import Toy

from sphinxcontrib.matlab.command import counted
from sphinxcontrib.matlab.file_type_list import file_types
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.index import ProjectIndex, build
from sphinxcontrib.matlab.naming import DEFAULT_VERSION, ROOT, MatlabVersion
from sphinxcontrib.matlab.quickstart import report as report_module
from sphinxcontrib.matlab.quickstart.detect import (
    LARGE_PROJECT_PAGES,
    Facts,
    Headings,
    Install,
    Inventory,
    NamedRelease,
    ProjectPath,
    SearchPath,
    Survey,
)
from sphinxcontrib.matlab.quickstart.report import (
    LIMIT,
    WIDTH,
    Report,
    lines,
    section_lines,
)
from sphinxcontrib.matlab.walk import ProjectSettings

FACTS = Facts(
    releases=(),
    version=DEFAULT_VERSION,
    version_note="",
    uv="",
    pyproject=False,
    submodules=(),
    project_path=None,
    install=Install("version", "sphinxcontrib-matlabdomain==1.0.0"),
    myst=True,
)
INVENTORY = Inventory(
    files=0,
    counts=MappingProxyType({}),
    unreadable=0,
    left_out=0,
    namespaces=0,
    sidecars=0,
    shadowing=(),
    not_callable=(),
    encoding=(),
)
HEADINGS = Headings((), (), (), (), ())
EMPTY_INDEX = ProjectIndex(ProjectSettings(None), {}, {}, {}, {})
REPORT = Report(
    facts=FACTS,
    index=EMPTY_INDEX,
    survey=Survey((), ()),
    headings=HEADINGS,
    search_path=SearchPath((), ""),
    candidates=0,
    matlab_version=str(DEFAULT_VERSION),
    theme="furo",
    markdown=False,
    sidecars=False,
    make="plain",
    api_pages="commit",
    pages=2,
    docs="docs",
    dry_run=False,
    installed=False,
)


def report_lines(
    monkeypatch, report: Report = REPORT, found: Inventory = INVENTORY
) -> tuple[str, ...]:
    """Return the lines of a report whose index has the inventory ``found``."""
    calls: list[ProjectIndex] = []

    def inventory(index: ProjectIndex, types: FileTypes) -> Inventory:
        calls.append(index)
        return found

    monkeypatch.setattr(report_module, "inventory", inventory)
    result = lines(report, file_types())
    assert calls == [report.index]
    return result


def part(found: tuple[str, ...], title: str) -> list[str]:
    """Return the lines of a part, without its title."""
    start = found.index(title) + 1
    end = next(
        (n for n in range(start, len(found)) if not found[n].startswith(" ")),
        len(found),
    )
    return list(found[start:end])


# --- The whole report ------------------------------------------------------------

# The report of CH-QSTART-01, with the requirement of the install written out.
CH_QSTART_01 = """\
Project:
  R2024b is named in .github/workflows/ci.yml (2), README.md (1)
  R2023a is named in .github/workflows/ci.yml (1)
  matlab_version: R2024b
  uv project: no
  matlabdomain is installed as: sphinxcontrib-matlabdomain==1.0.0 (version)
  Git submodules, left out: ext/lib
  Search path: 2 folders, from matlab.toml
  Sidecar docs on: 1 Markdown file next to the code
Inventory:
  16 files indexed: 13 functions, 1 class, 2 scripts; 1 namespace
  1 sidecar doc
Help headings:
  In napoleon_custom_sections: Description (12), Outputs (12), Inputs (10),
    Input (2)
  Napoleon's own sections, no entry needed: Examples (12)
  Napoleon cannot match them (rename them in the code): Name-Value Pairs (3)
  In fewer than 10 files, not used: Remarks (3)
Copyright blocks that run into help (1; a blank line, not %, before such a
  block ends the help there):
  src/legal.m:4
Next steps:
  1. Install the docs dependencies (above).
  2. Write an introduction in docs/index.rst.
  3. Build in docs, with a warning for each link that does not resolve:
       make clean html SPHINXOPTS="-n"
     On Windows, where make.bat runs only its first target, in cmd.exe:
       set SPHINXOPTS=-n
       call .\\make.bat clean
       call .\\make.bat html
       set SPHINXOPTS=
     In PowerShell:
       $env:SPHINXOPTS = "-n"
       .\\make.bat clean
       .\\make.bat html
       Remove-Item Env:SPHINXOPTS
  4. Fix or explain each warning: the Warnings page of the
     sphinxcontrib-matlabdomain docs lists the usual fixes. Then the strict
     build is the CI build:
       make clean html SPHINXOPTS="-n -W"
     On Windows, where make.bat runs only its first target, in cmd.exe:
       set SPHINXOPTS=-n -W
       call .\\make.bat clean
       call .\\make.bat html
       set SPHINXOPTS=
     In PowerShell:
       $env:SPHINXOPTS = "-n -W"
       .\\make.bat clean
       .\\make.bat html
       Remove-Item Env:SPHINXOPTS
  5. Commit the API pages. In CI, this fails when they are out of date:
       make apidoc-check
     On Windows:
       .\\make.bat apidoc-check
  6. The help-text audit; every rule is a warning at first:
       make matlab-api-check
     On Windows:
       .\\make.bat matlab-api-check
"""

R2024B = MatlabVersion(2024, "b")
SRC = Path("/src/matlabdomain")  # a folder in the form of this system
FACTS_01 = replace(
    FACTS,
    releases=(
        NamedRelease("R2024b", ((".github/workflows/ci.yml", 2), ("README.md", 1))),
        NamedRelease("R2023a", ((".github/workflows/ci.yml", 1),)),
    ),
    version=R2024B,
    submodules=("ext/lib",),
    project_path=ProjectPath("matlab.toml", ("", "src")),
)
REPORT_01 = replace(
    REPORT,
    facts=FACTS_01,
    survey=Survey((), ("src/legal.m:4",)),
    headings=Headings(
        (),
        (("Description", 12), ("Outputs", 12), ("Inputs", 10), ("Input", 2)),
        (("Examples", 12),),
        (("Name-Value Pairs", 3),),
        (("Remarks", 3),),
    ),
    search_path=SearchPath((ROOT, ROOT.with_folder("src")), "matlab.toml"),
    candidates=1,
    matlab_version="R2024b",
    markdown=True,
    sidecars=True,
)
INVENTORY_01 = replace(
    INVENTORY,
    files=16,
    counts=MappingProxyType({"class": 1, "function": 13, "script": 2}),
    namespaces=1,
    sidecars=1,
)


def test_the_report_of_ch_qstart_01(monkeypatch):
    found = report_lines(monkeypatch, REPORT_01, INVENTORY_01)
    assert "\n".join(found) + "\n" == CH_QSTART_01


def test_the_dry_run_of_ch_qstart_02_has_seven_steps(monkeypatch):
    found = report_lines(monkeypatch, replace(REPORT_01, dry_run=True), INVENTORY_01)
    steps = part(found, "Next steps:")
    assert steps[0] == "  1. Run again without -n to write the files."
    assert steps[1] == "  2. Install the docs dependencies (above)."
    assert steps_of(found)[-1] == (
        "  7. The help-text audit; every rule is a warning at first:"
    )


def test_a_report_of_a_real_index_with_the_made_up_file_type(tmp_path):
    types = FileTypes([MFileType(), Toy()])
    settings = whole_project(tmp_path, sidecar_suffixes=(".md",))
    write(
        tmp_path,
        {
            "a.m": "function a\nend\n",
            "+ns/B.m": "classdef B\nend\n",
            "g.toy": "gadget\n",
            "h.toy": "gadget\n",
            "x.md": "Notes.\n",
        },
    )
    found = lines(replace(REPORT, index=build(settings, types)), types)
    assert found[found.index("Inventory:") + 1] == (
        "  4 files indexed: 1 function, 1 class, 2 gadgets; 1 namespace"
    )


# --- Project: ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "row"),
    [
        pytest.param(
            {},
            "  No MATLAB release is named in the CI files, matlab.toml or a README.",
            id="no-release",
        ),
        pytest.param(
            {
                "facts": replace(FACTS, version=R2024B, version_note="R2025a is ahead"),
                "matlab_version": "R2024b",
            },
            "  matlab_version: R2024b (R2025a is ahead)",
            id="the-note-of-the-detected-version",
        ),
        pytest.param(
            {
                "facts": replace(FACTS, version=R2024B, version_note="R2025a is ahead"),
                "matlab_version": "R2023a",
            },
            "  matlab_version: R2023a",
            id="no-note-for-another-answer",
        ),
        pytest.param({}, "  uv project: no", id="no-uv"),
        pytest.param(
            {"facts": replace(FACTS, uv="uv.lock")},
            "  uv project: yes, uv.lock",
            id="uv",
        ),
        pytest.param(
            {"facts": replace(FACTS, install=Install("editable", "/src/matlabdomain"))},
            "  matlabdomain is installed as: /src/matlabdomain (editable)",
            id="editable",
        ),
        pytest.param(
            # \src\matlabdomain on Windows.
            {"facts": replace(FACTS, install=Install("editable", str(SRC)))},
            "  matlabdomain is installed as: /src/matlabdomain (editable)",
            id="editable-in-the-system-s-form",
        ),
        pytest.param(
            {"facts": replace(FACTS, submodules=("a", "b"))},
            "  Git submodules, left out: a, b",
            id="submodules",
        ),
        pytest.param(
            {"search_path": SearchPath((ROOT,), "resources/project")},
            "  Search path: 1 folder, from resources/project",
            id="a-project-path",
        ),
        pytest.param(
            {},
            "  Search path: 0 folders in the order of genpath, which is a guess: no "
            "project",
            id="no-project-path",
        ),
        pytest.param(
            {"markdown": True, "candidates": 0},
            "  Sidecar docs off: 0 Markdown files next to the code",
            id="sidecars-off",
        ),
        pytest.param(
            {"markdown": True, "sidecars": True, "candidates": 2},
            "  Sidecar docs on: 2 Markdown files next to the code",
            id="sidecars-on",
        ),
    ],
)
def test_the_rows_of_the_project(monkeypatch, changes, row):
    assert row in part(
        report_lines(monkeypatch, replace(REPORT, **changes)), "Project:"
    )


def test_the_folders_of_the_project_path_that_are_left_out(monkeypatch):
    path = SearchPath((ROOT,), "matlab.toml", ("gone", "+pkg"))
    found = part(
        report_lines(monkeypatch, replace(REPORT, search_path=path)), "Project:"
    )
    assert (
        "  In matlab.toml, and excluded or not a folder MATLAB finds: gone, +pkg"
    ) in found


def test_rows_that_are_left_out(monkeypatch):
    found = report_lines(monkeypatch)
    assert not any(
        text in line
        for line in found
        for text in ("Git submodules", "Sidecar docs", "sidecar doc", "Duplicate")
    )


# --- Inventory: ----------------------------------------------------------------

MANY = tuple(f"f{n}.m" for n in range(LIMIT + 2))


@pytest.mark.parametrize(
    ("found", "rows"),
    [
        pytest.param(INVENTORY, ["  0 files indexed; 0 namespaces"], id="empty"),
        pytest.param(
            replace(
                INVENTORY,
                files=9,
                counts=MappingProxyType(
                    {"application": 3, "class": 2, "function": 1, "script": 1}
                ),
                namespaces=1,
            ),
            ["  9 files indexed: 1 function, 2 classes, 1 script, 3 apps; 1 namespace"],
            id="the-order-and-words-of-the-object-types",
        ),
        pytest.param(
            replace(
                INVENTORY,
                files=10,
                counts=MappingProxyType({"function": 3, "class": 2, "application": 1}),
                unreadable=2,
                left_out=2,
                namespaces=2,
            ),
            [
                "  10 files indexed: 3 functions, 2 classes, 1 app, 2 unreadable, "
                "2 left out; 2",
                "    namespaces",
            ],
            id="unreadable-and-left-out",
        ),
        pytest.param(
            replace(INVENTORY, files=1, left_out=1),
            ["  1 file indexed, 1 left out; 0 namespaces"],
            id="no-classification",
        ),
        pytest.param(
            replace(INVENTORY, sidecars=1),
            ["  0 files indexed; 0 namespaces", "  1 sidecar doc"],
            id="one-sidecar",
        ),
        pytest.param(
            replace(INVENTORY, sidecars=3),
            ["  0 files indexed; 0 namespaces", "  3 sidecar docs"],
            id="sidecars",
        ),
        pytest.param(
            replace(
                INVENTORY,
                shadowing=(("helper", "a/helper.m", ("b/helper.m",)),),
            ),
            [
                "  0 files indexed; 0 namespaces",
                "  Names whose file depends on the order of the search path (1; the "
                "name finds",
                "    the first, which shadows the others, and they are linked by "
                "path):",
                "    helper: a/helper.m, shadows b/helper.m",
            ],
            id="a-shadowing-name",
        ),
        pytest.param(
            replace(INVENTORY, not_callable=("1st.m", "a-b.m")),
            [
                "  0 files indexed; 0 namespaces",
                "  Not callable (2; on no API page, document by path): 1st.m, a-b.m",
            ],
            id="not-callable",
        ),
        pytest.param(
            replace(INVENTORY, encoding=MANY),
            [
                "  0 files indexed; 0 namespaces",
                "  Not UTF-8 (12; they decode with a warning): f0.m, f1.m, f2.m, f3.m, "
                "f4.m,",
                "    f5.m, f6.m, f7.m, f8.m, f9.m, and 2 more",
            ],
            id="a-list-longer-than-the-limit",
        ),
    ],
)
def test_the_rows_of_the_inventory(monkeypatch, found, rows):
    assert part(report_lines(monkeypatch, found=found), "Inventory:") == rows


def test_more_shadowing_names_than_the_limit(monkeypatch):
    shadowing = tuple(
        (f"n{n:02}", f"a/n{n:02}.m", (f"b/n{n:02}.m",)) for n in range(LIMIT + 3)
    )
    found = part(
        report_lines(monkeypatch, found=replace(INVENTORY, shadowing=shadowing)),
        "Inventory:",
    )
    assert found[1].startswith(
        "  Names whose file depends on the order of the search path (13;"
    )
    assert found[3] == "    n00: a/n00.m, shadows b/n00.m"
    assert found[3 + LIMIT - 1] == "    n09: a/n09.m, shadows b/n09.m"
    assert found[-1] == "    and 3 more"


def test_every_shadowed_file_is_shown_and_wrapped(monkeypatch):
    files = tuple(f"folder{n}/helper.m" for n in range(LIMIT + 2))
    shadowing = (("helper", files[0], files[1:]),)
    found = part(
        report_lines(monkeypatch, found=replace(INVENTORY, shadowing=shadowing)),
        "Inventory:",
    )
    rows = found[3:]
    assert all(row.startswith("      ") for row in rows[1:])
    assert " ".join(row.strip() for row in rows) == (
        f"helper: {files[0]}, shadows {', '.join(files[1:])}"
    )


@pytest.mark.parametrize(
    ("theme", "pages", "files", "row"),
    [
        pytest.param(
            "shibuya",
            LARGE_PROJECT_PAGES + 1,
            1,
            "  HTML theme shibuya: suggested for 51 API pages. furo renders the whole "
            "site tree on every page, and its build time grows with the square of "
            "the number of pages.",
            id="shibuya",
        ),
        pytest.param(
            "furo",
            LARGE_PROJECT_PAGES + 1,
            1,
            "  HTML theme furo renders the whole site tree on every page, and its "
            "build time grows with the square of the number of pages: 51 API pages "
            "here. shibuya is suggested for this many pages.",
            id="furo",
        ),
        pytest.param("alabaster", LARGE_PROJECT_PAGES + 1, 1, None, id="another-theme"),
        pytest.param(
            "shibuya", LARGE_PROJECT_PAGES, 1, None, id="shibuya-at-the-limit"
        ),
        pytest.param("furo", LARGE_PROJECT_PAGES, 1, None, id="furo-at-the-limit"),
        # fieldtrip by namespace: the files do not count, the pages do.
        pytest.param("furo", 43, 5332, None, id="furo-many-files-few-pages"),
    ],
)
def test_the_rows_about_the_theme(monkeypatch, theme, pages, files, row):
    found = part(
        report_lines(
            monkeypatch,
            replace(REPORT, theme=theme, pages=pages),
            replace(INVENTORY, files=files),
        ),
        "Inventory:",
    )
    text = " ".join(line.strip() for line in found[1:])
    assert text == ("" if row is None else row.strip())


# --- Help headings: --------------------------------------------------------------


@pytest.mark.parametrize(
    ("headings", "rows"),
    [
        pytest.param(HEADINGS, ["  none"], id="none"),
        pytest.param(
            Headings((), (), (("Examples", 3),), (), ()),
            ["  Napoleon's own sections, no entry needed: Examples (3)"],
            id="builtin",
        ),
        pytest.param(
            Headings((), (), (), (("Name-Value Pairs", 3),), ()),
            [
                "  Napoleon cannot match them (rename them in the code): "
                "Name-Value Pairs (3)"
            ],
            id="unmatchable",
        ),
        pytest.param(
            Headings((), (), (), (), (("Remarks", 2),)),
            ["  In fewer than 10 files, not used: Remarks (2)"],
            id="unused",
        ),
        pytest.param(
            Headings((), tuple((f"H{n}", 10) for n in range(LIMIT + 1)), (), (), ()),
            [
                "  In napoleon_custom_sections: H0 (10), H1 (10), H2 (10), H3 (10), "
                "H4 (10), H5",
                "    (10), H6 (10), H7 (10), H8 (10), H9 (10), and 1 more",
            ],
            id="more-than-the-limit",
        ),
    ],
)
def test_the_rows_of_the_help_headings(monkeypatch, headings, rows):
    found = report_lines(monkeypatch, replace(REPORT, headings=headings))
    assert part(found, "Help headings:") == rows


def test_no_copyright_block_no_paragraph(monkeypatch):
    assert not any("Copyright" in line for line in report_lines(monkeypatch))


def test_a_long_list_of_copyright_blocks(monkeypatch):
    legal = tuple(f"src/f{n}.m:3" for n in range(LIMIT + 1))
    found = report_lines(monkeypatch, replace(REPORT, survey=Survey((), legal)))
    start = found.index(
        "Copyright blocks that run into help (11; a blank line, not %, before such a"
    )
    assert found[start + 1] == "  block ends the help there):"
    assert found[start + 2].startswith("  src/f0.m:3, src/f1.m:3,")
    assert found[start + 3].endswith("and 1 more")


# --- Next steps: ----------------------------------------------------------------


def steps_of(found: tuple[str, ...]) -> list[str]:
    """Return the first line of each step."""
    return [line for line in part(found, "Next steps:") if re.match(r"  \d+\. ", line)]


@pytest.mark.parametrize(
    ("changes", "first", "commands"),
    [
        pytest.param(
            {"make": "uv"},
            "  1. Lock and install the docs dependencies, after the commands above:",
            ["       uv lock", "       uv sync --group docs"],
            id="uv-make-files",
        ),
        pytest.param(
            {"facts": replace(FACTS, uv="[tool.uv]")},
            "  1. Lock and install the docs dependencies, after the commands above:",
            ["       uv lock", "       uv sync --group docs"],
            id="a-uv-project",
        ),
        pytest.param(
            {"make": "uv", "installed": True},
            "  1. Lock and install the docs dependencies:",
            ["       uv lock", "       uv sync --group docs"],
            id="installed",
        ),
        pytest.param(
            {}, "  1. Install the docs dependencies (above).", [], id="without-uv"
        ),
    ],
)
def test_the_step_that_installs(monkeypatch, changes, first, commands):
    found = part(report_lines(monkeypatch, replace(REPORT, **changes)), "Next steps:")
    assert found[0] == first
    assert found[1 : 1 + len(commands)] == commands


def test_generated_api_pages_are_not_committed(monkeypatch):
    found = report_lines(monkeypatch, replace(REPORT, api_pages="generate"))
    assert len(steps_of(found)) == 5
    assert "make apidoc-check" not in "\n".join(found)
    found = report_lines(monkeypatch)
    assert len(steps_of(found)) == 6


def test_the_docs_folder_is_named(monkeypatch):
    found = report_lines(monkeypatch, replace(REPORT, docs="doc/sphinx"))
    assert "  2. Write an introduction in doc/sphinx/index.rst." in found
    assert " ".join(found).count("Build in doc/sphinx, with a warning") == 1


# --- The form of every line ---------------------------------------------------------


def long_report() -> tuple[Report, Inventory]:
    """Return a report and an inventory with every row and long words."""
    word = "x" * (WIDTH + 5)
    facts = replace(
        FACTS_01,
        uv="uv.lock",
        install=Install("editable", "/" + word),
        submodules=tuple(f"ext/{word}{n}" for n in range(3)),
        version_note="a note",
    )
    report = replace(
        REPORT_01,
        facts=facts,
        matlab_version=str(R2024B),
        dry_run=True,
        search_path=SearchPath((ROOT,), "matlab.toml", (word,)),
        headings=Headings((), ((word, 10),), ((word, 10),), ((word, 3),), ((word, 2),)),
        pages=LARGE_PROJECT_PAGES + 1,
        docs=word,
    )
    found = replace(
        INVENTORY_01,
        shadowing=((word, f"a/{word}.m", (f"b/{word}.m",)),),
        not_callable=(word,),
        encoding=(word,),
    )
    return report, found


def test_no_line_is_wider_than_the_width_but_a_long_word(monkeypatch):
    report, found = long_report()
    wide = 0
    for line in report_lines(monkeypatch, report, found):
        assert line == line.rstrip()
        assert "\033" not in line
        if len(line) > WIDTH:
            wide += 1
            words = [word for word in line.split() if not re.fullmatch(r"\d+\.", word)]
            assert len(words) == 1, line
    assert wide > 5


def test_a_word_is_not_broken_at_a_hyphen(monkeypatch):
    headings = Headings(
        (), (("Name-Value-Pairs-And-More-Words-Than-Fit", 10),), (), (), ()
    )
    padded = replace(REPORT, headings=headings)
    found = part(report_lines(monkeypatch, padded), "Help headings:")
    assert "Name-Value-Pairs-And-More-Words-Than-Fit" in " ".join(found)


def test_the_same_report_gives_the_same_lines(monkeypatch):
    first = report_lines(monkeypatch, REPORT_01, INVENTORY_01)
    assert report_lines(monkeypatch, REPORT_01, INVENTORY_01) == first


# --- Counting ---------------------------------------------------------------------


@pytest.mark.parametrize("number", [0, 1, 2])
@pytest.mark.parametrize("noun", ["file", "folder", "Markdown file"])
def test_the_plain_words_are_counted_as_the_commands_count(number, noun):
    assert report_module._plain(number, noun) == counted(number, noun)


# --- Before the question -------------------------------------------------------------


def test_section_lines():
    headings = Headings(
        ("Description", ("Inputs", "params_style"), ("Input", "Inputs")), (), (), (), ()
    )
    assert section_lines(headings) == (
        "Help headings in 10 or more files, and their variants:",
        '  "Description"',
        '  ("Inputs", "params_style")',
        '  ("Input", "Inputs")',
    )


def test_section_lines_are_not_wrapped():
    long = "A" * (WIDTH + 1)
    assert section_lines(Headings((long,), (), (), (), ()))[1] == f'  "{long}"'


# --- What the module names ----------------------------------------------------------


def test_the_module_names_no_object_type_and_prints_nothing():
    source = Path(report_module.__file__).read_text(encoding="utf-8")
    for word in (
        "print(",
        "sys.std",
        '"function"',
        '"class"',
        '"script"',
        '"application"',
        '".m"',
        "filetypes",
        "sphinx.",
        "docutils",
        "open(",
    ):
        assert word not in source
