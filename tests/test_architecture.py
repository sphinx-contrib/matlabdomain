"""The diagram of the architecture page agrees with the import contract.

These are the checks of the architecture page, section "The diagram". Checks 1
to 3 read two text files, ``docs/developer-guide/architecture.md`` and
``pyproject.toml``, and no code. The test checks the diagram; it does not write
it. When the rows disagree with the contract, the message holds the rows the
contract implies, ready to paste into the page. Check 4 compares the imports of
each module, from import-linter's graph, with the Imports line of the spec
beside it.
"""

import json
import re
import tomllib
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

import grimp
import pytest

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = "sphinxcontrib.matlab"
PAGE = ROOT / "docs" / "developer-guide" / "architecture.md"
PYPROJECT = ROOT / "pyproject.toml"
LAYERS_CONTRACT = "Layers: a module imports only from the layers below it"
ENTRY_POINTS = frozenset({"cli", "extension"})

MERMAID = re.compile(r"^```mermaid\n(.*?)^```$", re.MULTILINE | re.DOTALL)
INIT = re.compile(r"%%\{init: (\{.*\})\}%%")
SUBGRAPH = re.compile(r'subgraph (\w+)\["[^"]*"\]')
CALLER = re.compile(r'(\w+)\(\["[^"]*"\]\)')
DASHED = re.compile(r'(\w+) -\. "[^"]*" \.-> (\w+)')
SOLID = re.compile(r"\s*-->\s*")
NAME = re.compile(r"\w+")


@dataclass
class Row:
    """One layer box of the diagram."""

    id: str
    direction: str = ""
    modules: list[str] = field(default_factory=list)


@dataclass
class Diagram:
    """What the checks read from a mermaid flowchart."""

    layout: str = ""
    rows: list[Row] = field(default_factory=list)
    callers: set[str] = field(default_factory=set)
    solid: list[tuple[str, str]] = field(default_factory=list)
    dashed: list[tuple[str, str]] = field(default_factory=list)


def parse_diagram(text: str) -> Diagram:
    """Read the one subset of mermaid that the architecture page uses.

    A line outside that subset raises ``ValueError``, so the checks never pass
    on a diagram they did not understand.
    """
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    diagram = Diagram()
    if lines and (init := INIT.fullmatch(lines[0])):
        diagram.layout = json.loads(init[1]).get("layout", "")
        del lines[0]
    if not lines or lines[0] != "flowchart TB":
        raise ValueError("the diagram does not start with 'flowchart TB'")
    row: Row | None = None
    for line in lines[1:]:
        if subgraph := SUBGRAPH.fullmatch(line):
            if row is not None:
                raise ValueError(f"a row inside row {row.id}: {line!r}")
            row = Row(subgraph[1])
            diagram.rows.append(row)
        elif row is not None and line == "end":
            row = None
        elif row is not None and line.startswith("direction "):
            row.direction = line.removeprefix("direction ")
        elif row is not None and NAME.fullmatch(line):
            row.modules.append(line)
        elif row is not None:
            raise ValueError(f"not a module of row {row.id}: {line!r}")
        elif caller := CALLER.fullmatch(line):
            diagram.callers.add(caller[1])
        elif dashed := DASHED.fullmatch(line):
            diagram.dashed.append((dashed[1], dashed[2]))
        else:
            names = SOLID.split(line)
            if not all(NAME.fullmatch(name) for name in names):
                raise ValueError(f"not understood: {line!r}")
            if len(names) == 1:
                raise ValueError(f"a module outside every row: {line!r}")
            diagram.solid.extend(pairwise(names))
    if row is not None:
        raise ValueError(f"row {row.id} has no 'end'")
    return diagram


def page_diagram(page: str) -> Diagram:
    """Return the diagram of the one mermaid block of a page."""
    blocks = MERMAID.findall(page)
    if len(blocks) != 1:
        raise ValueError(f"the page has {len(blocks)} mermaid blocks, not 1")
    return parse_diagram(blocks[0])


def contract_layers(pyproject: str) -> list[list[str]]:
    """Return the modules of each layer of the layers contract, top first.

    The parentheses of an optional layer are dropped.
    """
    contracts = tomllib.loads(pyproject)["tool"]["importlinter"]["contracts"]
    (contract,) = [c for c in contracts if c["name"] == LAYERS_CONTRACT]
    return [
        [module.strip(" ()") for module in re.split(r"[|:]", layer)]
        for layer in contract["layers"]
    ]


def implied_rows(layers: list[list[str]]) -> str:
    """Return the rows and row arrows the contract implies, as mermaid text."""
    numbers = range(len(layers), 0, -1)
    ids = [f"L{number:02d}" for number in numbers]
    text = []
    for number, row_id, modules in zip(numbers, ids, layers, strict=True):
        text.append(f'    subgraph {row_id}["{number}"]')
        text.append("        direction TB")
        text.extend(f"        {module}" for module in modules)
        text.append("    end")
    text.append("")
    text.append("    " + " --> ".join(ids))
    return "\n".join(text)


def check_rows(diagram: Diagram, layers: list[list[str]]) -> list[str]:
    """Check 1: the rows hold the contract's layers and are drawn as rows.

    The default layout of mermaid 12 ignores `direction TB`; `dagre` does not.
    Two rows with one id are one node to mermaid, and check 2 would read the
    arrow between them as a row arrow to the next row.
    """
    ids = [row.id for row in diagram.rows]
    problems = [
        f"two rows have the id {row_id}"
        for row_id in sorted({row_id for row_id in ids if ids.count(row_id) > 1})
    ]
    problems.extend(
        f"row {row.id} says 'direction {row.direction}', not 'direction TB'"
        for row in diagram.rows
        if row.direction != "TB"
    )
    if diagram.layout != "dagre":
        problems.append(f"the layout is {diagram.layout!r}, not 'dagre'")
    rows = [sorted(row.modules) for row in diagram.rows]
    if rows != [sorted(layer) for layer in layers]:
        problems.append(
            "the rows do not hold the layers of the contract. "
            "The rows the contract implies:\n\n" + implied_rows(layers)
        )
    return problems


def check_row_arrows(diagram: Diagram) -> list[str]:
    """Check 2: the row arrows link each row to the next one and nothing else."""
    ids = [row.id for row in diagram.rows]
    wanted = set(pairwise(ids))
    found = {edge for edge in diagram.solid if set(edge) & set(ids)}
    return [f"a missing row arrow {a} --> {b}" for a, b in sorted(wanted - found)] + [
        f"a row arrow that does not go to the next row: {a} --> {b}"
        for a, b in sorted(found - wanted)
    ]


def check_callers_and_dashed(
    diagram: Diagram, entry_points: frozenset[str] = ENTRY_POINTS
) -> list[str]:
    """Check 3: callers point to an entry point, dashed arrows go down."""
    ids = {row.id for row in diagram.rows}
    row_of = {
        module: number
        for number, row in enumerate(diagram.rows)
        for module in row.modules
    }
    problems = [
        f"{a} --> {b}: only an outside caller points to a module, "
        f"and only to {' or '.join(sorted(entry_points))}"
        for a, b in diagram.solid
        if not {a, b} & ids and (a not in diagram.callers or b not in entry_points)
    ]
    problems.extend(
        f"{a} -.-> {b}: a dashed arrow goes from a higher row to a lower one"
        for a, b in diagram.dashed
        if not row_of.get(a, len(row_of)) < row_of.get(b, -1)
    )
    return problems


CHECKS = [
    pytest.param(lambda d, layers: check_rows(d, layers), id="1-rows"),
    pytest.param(lambda d, _layers: check_row_arrows(d), id="2-row-arrows"),
    pytest.param(lambda d, _layers: check_callers_and_dashed(d), id="3-callers-dashed"),
]


@pytest.mark.parametrize("check", CHECKS)
def test_the_page_agrees_with_the_contract(check):
    diagram = page_diagram(PAGE.read_text(encoding="utf-8"))
    layers = contract_layers(PYPROJECT.read_text(encoding="utf-8"))
    problems = check(diagram, layers)
    assert not problems, "\n".join(problems)


# A small diagram that passes every check; each row of BROKEN changes one line.
GOOD = """
%%{init: {"layout": "dagre"}}%%
flowchart TB
    tool(["tool"])
    subgraph L02["2"]
        direction TB
        top
    end
    subgraph L01["1"]
        direction TB
        low
        base
    end
    L02 --> L01
    tool --> top
    top -. "call" .-> low
"""
GOOD_LAYERS = [["top"], ["base", "low"]]

BROKEN = [
    # (id, line of GOOD, its replacement, check, expected text of the problem)
    (
        "direction",
        "direction TB\n        low",
        "direction LR\n        low",
        1,
        "L01 says 'direction LR'",
    ),
    ("layout", '"dagre"', '"elk"', 1, "the layout is 'elk'"),
    (
        "duplicate-row-id",
        'subgraph L02["2"]',
        'subgraph L01["2"]',
        1,
        "two rows have the id L01",
    ),
    (
        "module-in-wrong-row",
        "        top\n",
        "        top\n        base\n",
        1,
        "subgraph L02",
    ),
    (
        "missing-row-arrow",
        "L02 --> L01",
        "L02 --> L02",
        2,
        "a missing row arrow L02 --> L01",
    ),
    ("caller-to-low-module", "tool --> top", "tool --> low", 3, "tool --> low"),
    ("module-to-module", "tool --> top", "top --> low", 3, "top --> low"),
    ("dashed-upward", '"call" .-> low', '"call" .-> top', 3, "top -.-> top"),
    (
        "dashed-to-unknown",
        '"call" .-> low',
        '"call" .-> nowhere',
        3,
        "top -.-> nowhere",
    ),
]
CHECK_FUNCTIONS = {
    1: lambda d: check_rows(d, GOOD_LAYERS),
    2: check_row_arrows,
    3: lambda d: check_callers_and_dashed(d, frozenset({"top"})),
}


def test_a_good_diagram_passes_every_check():
    diagram = parse_diagram(GOOD)
    assert [check(diagram) for check in CHECK_FUNCTIONS.values()] == [[], [], []]


@pytest.mark.parametrize(
    ("old", "new", "check", "problem"),
    [pytest.param(*row[1:], id=row[0]) for row in BROKEN],
)
def test_a_broken_diagram_fails_its_check(old, new, check, problem):
    assert GOOD.count(old) == 1
    diagram = parse_diagram(GOOD.replace(old, new))
    problems = CHECK_FUNCTIONS[check](diagram)
    assert any(problem in text for text in problems), problems


def test_a_row_arrow_to_a_far_row_fails_check_2():
    diagram = parse_diagram(GOOD.replace("L02 --> L01", "L02 --> L01 --> L02"))
    assert check_row_arrows(diagram) == [
        "a row arrow that does not go to the next row: L01 --> L02"
    ]


def test_the_layers_drop_the_parentheses_of_optional_layers():
    pyproject = f"""
[[tool.importlinter.contracts]]
name = "Another contract"
layers = ["x"]

[[tool.importlinter.contracts]]
name = "{LAYERS_CONTRACT}"
layers = ["top | (low)", "(base)", "a : b"]
"""
    assert contract_layers(pyproject) == [["top", "low"], ["base"], ["a", "b"]]


def test_the_rows_the_contract_implies_are_ready_to_paste():
    implied = implied_rows(contract_layers(PYPROJECT.read_text(encoding="utf-8")))
    diagram = parse_diagram("flowchart TB\n" + implied)
    diagram.layout = "dagre"
    layers = contract_layers(PYPROJECT.read_text(encoding="utf-8"))
    assert check_rows(diagram, layers) == []
    assert check_row_arrows(diagram) == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("", "does not start with 'flowchart TB'", id="empty"),
        pytest.param("graph LR\n", "does not start with 'flowchart TB'", id="kind"),
        pytest.param(
            'flowchart TB\nsubgraph A["a"]\nsubgraph B["b"]\nend\nend\n',
            "a row inside row A",
            id="nested-row",
        ),
        pytest.param(
            'flowchart TB\nsubgraph A["a"]\na --> b\nend\n',
            "not a module of row A",
            id="arrow-in-row",
        ),
        pytest.param("flowchart TB\nlonely\n", "a module outside", id="module"),
        pytest.param("flowchart TB\na ==> b\n", "not understood", id="unknown"),
        pytest.param('flowchart TB\nsubgraph A["a"]\n', "A has no 'end'", id="end"),
    ],
)
def test_a_diagram_outside_the_subset_is_refused(text, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        parse_diagram(text)


@pytest.mark.parametrize("blocks", [0, 2])
def test_the_page_has_one_mermaid_block(blocks):
    page = "```mermaid\nflowchart TB\n```\n" * blocks
    with pytest.raises(ValueError, match=f"has {blocks} mermaid blocks"):
        page_diagram(page)


def spec_imports(spec: str) -> set[str]:
    """Return the package modules that the Imports line of a spec lists.

    They are the names in backticks before the first ``;``, which starts what
    the module imports from outside the package. ``none`` lists nothing.
    """
    for line in spec.splitlines():
        if line.startswith("- Imports:"):
            listed = line.removeprefix("- Imports:").split(";")[0]
            return set(re.findall(r"`([\w.]+)`", listed))
    raise ValueError("the spec has no line '- Imports: ...'")


def package_imports() -> dict[str, set[str]]:
    """Return each module of the package with the package modules it imports.

    Names are relative to the package: ``naming``, ``filetypes.m.parser``. A
    package (a folder with ``__init__.py``) has no spec and is left out.
    """
    graph = grimp.build_graph(PACKAGE)
    prefix = f"{PACKAGE}."
    folder = ROOT.joinpath(*PACKAGE.split("."))
    return {
        module.removeprefix(prefix): {
            imported.removeprefix(prefix)
            for imported in graph.find_modules_directly_imported_by(module)
            if imported.startswith(prefix)
        }
        for module in graph.modules
        if module.startswith(prefix)
        and not folder.joinpath(*module.removeprefix(prefix).split(".")).is_dir()
    }


def check_spec_imports(
    imports: dict[str, set[str]], specs: dict[str, str]
) -> list[str]:
    """Check 4: each module imports only what the Imports line of its spec lists."""
    problems = []
    for module, imported in sorted(imports.items()):
        if module not in specs:
            path = module.replace(".", "/")
            problems.append(f"{module} has no spec beside it ({path}.md)")
            continue
        if extra := imported - spec_imports(specs[module]):
            problems.append(
                f"{module} imports {', '.join(sorted(extra))}, which the "
                "Imports line of its spec does not list"
            )
    return problems


def test_each_module_imports_only_what_its_spec_lists():
    imports = package_imports()
    assert "package_version" in imports
    folder = ROOT.joinpath(*PACKAGE.split("."))
    specs = {
        module: spec.read_text(encoding="utf-8")
        for module in imports
        if (spec := folder.joinpath(*module.split(".")).with_suffix(".md")).is_file()
    }
    assert check_spec_imports(imports, specs) == []


@pytest.mark.parametrize(
    ("line", "modules"),
    [
        pytest.param("- Imports: none.", set(), id="none"),
        pytest.param(
            "- Imports: none; also the standard library (`codecs`).",
            set(),
            id="none-also",
        ),
        pytest.param("- Imports: `command`.", {"command"}, id="one"),
        pytest.param(
            "- Imports: `quickstart.detect`, `owned_files`; also `sphinx.util`",
            {"quickstart.detect", "owned_files"},
            id="dotted-and-also",
        ),
    ],
)
def test_the_imports_line_of_a_spec_is_read(line, modules):
    assert spec_imports(f"# `x`\n\n## Layer and imports\n\n{line}\n") == modules


def test_a_spec_without_an_imports_line_is_refused():
    with pytest.raises(ValueError, match="no line '- Imports"):
        spec_imports("# `x`\n")


def test_check_4_finds_an_import_the_spec_does_not_list_and_a_missing_spec():
    imports = {"walk": {"naming", "model", "index"}, "naming": set(), "stray": set()}
    specs = {
        "walk": "- Imports: `filetype`, `model`, `naming`; also `os`.",
        "naming": "- Imports: none.",
    }
    assert check_spec_imports(imports, specs) == [
        "stray has no spec beside it (stray.md)",
        "walk imports index, which the Imports line of its spec does not list",
    ]
