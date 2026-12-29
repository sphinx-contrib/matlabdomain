"""``quickstart.write``: what the quickstart writes and runs, by its spec.

The docs folder is rendered from contexts made by hand; one of a uv project is
compared with the files stored in ``tests/quickstart_write/uv``, and one is
built with ``-n``. The programs run in a temporary git repository, and as
made-up ``git`` and ``uv`` programs on ``PATH`` that record their arguments.
"""

import ast
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest
from test_api_check_builder import (
    comma_project,
    guide_commands,
    selection_of,
    shell_env,
)
from test_build_commands import problems_in
from test_quickstart_detect import GITMODULES

from sphinxcontrib.matlab import config
from sphinxcontrib.matlab.api_check.rules import RULES
from sphinxcontrib.matlab.apidoc.command import main as apidoc
from sphinxcontrib.matlab.command import read_conf
from sphinxcontrib.matlab.file_type_list import file_types
from sphinxcontrib.matlab.naming import MatlabVersion
from sphinxcontrib.matlab.quickstart import write
from sphinxcontrib.matlab.quickstart.detect import (
    DEFAULT_THEME,
    LARGE_PROJECT_THEME,
    Install,
)
from sphinxcontrib.matlab.quickstart.write import (
    ANSWERS,
    API_DIR,
    BUILTIN_THEMES,
    DOCS_FILES,
    GITATTRIBUTES_LINE,
    OUTSIDE_FILES,
    THEME_OPTIONS,
    Context,
    GitState,
    Ran,
    Written,
    append_lines,
    batch_file,
    git_state,
    install_lines,
    missing_lines,
    pip_lines,
    printable,
    remove_lines,
    render,
    requirements,
    run_uv,
    shell,
    uv_commands,
    uv_path,
    write_files,
)
from sphinxcontrib.matlab.walk import DEFAULT_EXCLUDE

HERE = Path(__file__).resolve().parent
STORED = HERE / "quickstart_write"
GIT = shutil.which("git")
NEEDS_GIT = pytest.mark.skipif(GIT is None, reason="needs git")
TABLE = config.table(file_types())
EXTERNAL_NAMES = tuple(cast("list[str]", TABLE.row("matlab_external_names").default))
PAGE_SIZE = cast("int", TABLE.row("matlab_apidoc_page_size").default)
VERSION = Install("version", "sphinxcontrib-matlabdomain==1.0.0")
EDITABLE = Install("editable", "/src/matlabdomain")

# A project with submodules, Markdown, sidecar docs, a project path and sections,
# without uv: the context of CH-QSTART-01.
CONTEXT = Context(
    project="Quickstart test",
    author="Test Author",
    copyright="2026, Test Author",
    theme=DEFAULT_THEME,
    root="..",
    docs="docs",
    matlab_version="R2024b",
    group="namespace",
    page_size=PAGE_SIZE,
    default_exclude=DEFAULT_EXCLUDE,
    exclude=(),
    search_path=("/", "/src/"),
    off_path_folders=("/data/",),
    path_source="matlab.toml",
    export=tuple(config.EXPORT.splitlines()),
    submodules=True,
    markdown=True,
    sidecars=True,
    uv=False,
    generate=False,
    guide=True,
    sections=(
        "Description",
        ("Outputs", "params_style"),
        ("Inputs", "params_style"),
        ("Input", "Inputs"),
    ),
    api_check_rules=RULES,
    external_names=tuple(EXTERNAL_NAMES),
    install=install_lines(requirements(DEFAULT_THEME, True, VERSION), VERSION, False),
)
# A uv project whose API pages are generated, with the large-project theme.
UV_CONTEXT = replace(
    CONTEXT,
    project="Demo: a *toolbox*",
    author="A. Person",
    copyright="2026, A. Person",
    theme=LARGE_PROJECT_THEME,
    matlab_version="R2025a",
    group="folder",
    exclude=("build",),
    search_path=("/",),
    off_path_folders=(),
    path_source="",
    submodules=False,
    markdown=False,
    sidecars=False,
    uv=True,
    generate=True,
    sections=(),
    install=(),
)


def text(files: Mapping[str, str | bytes], name: str) -> str:
    content = files[name]
    return content.decode() if isinstance(content, bytes) else content


def put(folder: Path, files: Mapping[str, str | bytes]) -> Path:
    """Write the files below ``folder`` as `render` gives them."""
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
    return folder


# --- render ---------------------------------------------------------------------


def test_the_files_their_order_and_line_ends():
    files = render(CONTEXT)
    assert tuple(files) == DOCS_FILES
    for name, content in files.items():
        if name == "make.bat":
            assert isinstance(content, bytes)
            assert content.endswith(b"%EXITCODE%\r\n")
            assert b"\n" not in content.replace(b"\r\n", b"")
        elif name == "_static/.gitkeep":
            assert content == b""
        else:
            assert isinstance(content, str)
            assert content.endswith("\n") and not content.endswith("\n\n")
            assert "\r" not in content


def test_the_guide_is_left_out_on_request():
    assert tuple(render(replace(CONTEXT, guide=False))) == DOCS_FILES[:-1]


def test_the_same_context_gives_the_same_texts():
    assert dict(render(CONTEXT)) == dict(render(CONTEXT))


def test_each_file_says_who_wrote_it_and_may_be_edited():
    files = render(CONTEXT)
    for name in DOCS_FILES:
        if name != "_static/.gitkeep":
            assert "scmd quickstart" in text(files, name)
    assert "edit freely" in text(files, "conf.py")
    assert "Generated by scmd apidoc" not in "".join(
        text(files, name) for name in DOCS_FILES
    )


def test_the_uv_project_is_as_stored():
    """Run with STORE=1 to write the files again after a deliberate change."""
    files = render(UV_CONTEXT)
    if os.environ.get("STORE") == "1":  # pragma: no cover - by hand
        put(STORED / "uv", files)
    for name, content in files.items():
        stored = (STORED / "uv" / name).read_bytes()
        assert (content if isinstance(content, bytes) else content.encode()) == stored


# --- conf.py ------------------------------------------------------------------


def conf_of(context: Context) -> str:
    return text(render(context), "conf.py")


def values_of(context: Context, folder: Path) -> dict[str, object]:
    """Run the ``conf.py`` of a context and return its names."""
    put(folder, render(context))
    names: dict[str, object] = {"__file__": str(folder / "conf.py")}
    exec(compile(conf_of(context), "conf.py", "exec"), names)
    return names


@pytest.mark.parametrize(
    "context",
    [
        pytest.param(CONTEXT, id="markdown-submodules-sections"),
        pytest.param(UV_CONTEXT, id="uv-generate"),
        pytest.param(
            replace(CONTEXT, project='A "quoted" \\ project: ü', theme="alabaster"),
            id="quotes-and-backslashes",
        ),
    ],
)
def test_conf_py_is_read_as_the_commands_read_it(tmp_path, context):
    (tmp_path / ".gitmodules").write_text(
        '[submodule "lib"]\n\tpath = ext/lib\n\turl = x\n', encoding="utf-8"
    )
    docs = put(tmp_path / "docs", render(context))
    conf = read_conf(docs, file_types())
    settings = config.project_settings(conf, docs, file_types())
    assert settings.root == tmp_path.resolve()
    assert conf.project == context.project
    expected = [*context.default_exclude, *context.exclude]
    if context.submodules:
        expected.append("ext/lib")
    assert list(settings.exclude) == expected
    assert settings.version == MatlabVersion.parse(context.matlab_version)
    assert settings.sidecar_suffixes == ((".md",) if context.sidecars else ())


# A value that goes on to the next line, which git joins and configparser
# cannot.
CONTINUED = '[submodule "e"]\n    path = "vendor/100%\\\n ready"\n    url = x\n'
# Where git reads a file of detection's table otherwise: it lists only the
# path of a submodule section, and joins a line that ends in a backslash.
GIT_READS = {"no-section-of-defaults": (), "goes-on-to-the-next-line": ("a\tb",)}
AS_GIT_READS = [
    *(
        pytest.param(
            row.values[0], GIT_READS.get(str(row.id), row.values[1]), id=row.id
        )
        for row in GITMODULES
    ),
    pytest.param(CONTINUED, ("vendor/100% ready",), id="continued"),
    pytest.param(
        '[submodule "a"]\n\tpath = one\n\tpath = two\n', ("two",), id="the-last-path"
    ),
    pytest.param(
        '[submodule]\n\tpath = x\n[submodule ""]\n\tpath = y\n',
        ("y",),
        id="a-section-without-a-name",
    ),
    pytest.param(
        '[submodule "a"]\n\tpath = ok\n[submodule "b"]\n\tpath = "open\n',
        (),
        id="refused-after-a-good-section",
    ),
    pytest.param('[submodule "a"]\n\tpath\n', (), id="a-path-without-a-value"),
]


@NEEDS_GIT
@pytest.mark.parametrize(("text", "submodules"), AS_GIT_READS)
def test_the_submodules_are_read_at_each_build_as_git_reads_them(
    tmp_path, git_env, text, submodules
):
    if text is not None:
        data = text if isinstance(text, bytes) else text.encode("utf-8")
        (tmp_path / ".gitmodules").write_bytes(data)
    names = values_of(CONTEXT, tmp_path / "docs")
    assert names["matlab_src_exclude_patterns"] == [*DEFAULT_EXCLUDE, *submodules]
    assert git_state(tmp_path).submodules == submodules


@pytest.mark.parametrize(
    ("text", "paths"),
    [
        pytest.param(None, [], id="none"),
        pytest.param(
            '[submodule "p"]\n\tpath = vendor/100% ready\n',
            ["vendor/100% ready"],
            id="a-percent-sign",
        ),
        pytest.param(
            '[DEFAULT]\n\tpath = d\n[submodule "e"]\n\turl = x\n[submodule "f"]\n',
            ["d"],
            id="a-section-named-default",
        ),
        pytest.param('[submodule "a"]\n[submodule "a"]\n', [], id="refused"),
        pytest.param(b'[submodule "a"]\n\tpath = \xff\n', [], id="not-utf-8"),
    ],
)
def test_without_git_conf_py_reads_the_file_itself(tmp_path, monkeypatch, text, paths):
    if text is not None:
        data = text if isinstance(text, bytes) else text.encode("utf-8")
        (tmp_path / ".gitmodules").write_bytes(data)
    monkeypatch.setenv("PATH", str(tmp_path / "no-bin"))
    names = values_of(CONTEXT, tmp_path / "docs")
    assert names["matlab_src_exclude_patterns"] == [*DEFAULT_EXCLUDE, *paths]


def test_a_git_that_cannot_be_started_reads_the_file_itself(tmp_path, monkeypatch):
    (tmp_path / ".gitmodules").write_text(
        '[submodule "a"]\n\tpath = ext/a\n', encoding="utf-8"
    )
    monkeypatch.setattr(shutil, "which", lambda _name: str(tmp_path / "no-git"))
    names = values_of(CONTEXT, tmp_path / "docs")
    assert names["matlab_src_exclude_patterns"] == [*DEFAULT_EXCLUDE, "ext/a"]


@pytest.mark.parametrize(
    ("changes", "present", "absent"),
    [
        pytest.param(
            {},
            [
                "import configparser\nimport os\n",
                '"myst_parser",  # Markdown pages and sidecar docs',
                '".md": "markdown",',
                'matlab_src_sidecar_suffixes = [".md"]',
                'myst_enable_extensions = ["colon_fence", "deflist", "dollarmath"]',
                '    ("Input", "Inputs"),\n]',
                "# The project's own help headings, used in 10 or more files.",
                'matlab_src_search_path = [\n    "/",\n    "/src/",\n]\n',
                'matlab_src_off_path_folders = [\n    "/data/",\n]\n',
                "\n# Read from matlab.toml; start-up code may add folders",
                '    "**/node_modules",\n',
            ],
            ["html_theme_options", "# Not documented.", "genpath"],
            id="markdown",
        ),
        pytest.param(
            {"markdown": False, "sidecars": False, "submodules": False},
            [],
            ["import configparser", "myst", "source_suffix", "sidecar_suffixes"],
            id="no-markdown",
        ),
        pytest.param(
            {"sections": (), "exclude": ("build", "tests")},
            ['    # Not documented.\n    "build",\n    "tests",\n'],
            ["napoleon_custom_sections"],
            id="excluded",
        ),
        pytest.param(
            {"path_source": "", "off_path_folders": ()},
            [
                "# This order is a guess, the one of genpath. To print the real list,",
                "".join(f"#     {line}\n" for line in config.EXPORT.splitlines()),
                "matlab_src_off_path_folders = []\n",
            ],
            ["# Read from"],
            id="a-guess",
        ),
        pytest.param(
            {"path_source": ANSWERS},
            ["matlab_src_search_path = ["],
            ["# Read from", "genpath", "folders below"],
            id="from-the-answers",
        ),
        pytest.param(
            {"theme": LARGE_PROJECT_THEME},
            [
                'html_theme = "shibuya"',
                'html_theme_options = {\n    "toctree_collapse": True,\n'
                '    "toctree_maxdepth": 8,\n}',
            ],
            [],
            id="shibuya",
        ),
    ],
)
def test_what_conf_py_holds(changes, present, absent):
    conf = conf_of(replace(CONTEXT, **changes))
    for line in present:
        assert line in conf
    for line in absent:
        assert line not in conf


def test_the_values_of_conf_py(tmp_path):
    names = values_of(replace(CONTEXT, page_size=7), tmp_path / "docs")
    assert names["matlab_apidoc_output_dir"] == API_DIR
    assert names["matlab_apidoc_page_size"] == 7
    assert names["matlab_apidoc_group"] == "namespace"
    assert names["matlab_api_check_rules"] == dict.fromkeys(RULES, "warning")
    assert names["napoleon_custom_sections"] == [
        "Description",
        ("Outputs", "params_style"),
        ("Inputs", "params_style"),
        ("Input", "Inputs"),
    ]
    assert names["html_theme"] == DEFAULT_THEME
    assert names["matlab_version"] == "R2024b"


def test_the_large_project_theme_has_options():
    assert LARGE_PROJECT_THEME in THEME_OPTIONS


def test_the_commented_external_names_are_the_defaults():
    conf = conf_of(CONTEXT)
    start = conf.index("# matlab_external_names = [")
    end = conf.index("# ]", start)
    lines = [line.removeprefix("#") for line in conf[start:end].splitlines()]
    value = ast.literal_eval(
        "\n".join([*lines, "]"]).replace(" matlab_external_names =", "")
    )
    assert value[:-1] == list(EXTERNAL_NAMES)
    assert "import" not in conf[start - 200 : end]


@pytest.mark.parametrize(
    ("name", "literal"),
    [
        (r"handle|dynamicprops", r'r"handle|dynamicprops"'),
        ('a"b', '"a\\"b"'),
        ("ends\\", '"ends\\\\"'),
    ],
)
def test_an_external_name_is_a_raw_text_when_it_can_be(name, literal):
    conf = conf_of(replace(CONTEXT, external_names=(name,)))
    assert f"#     {literal},\n" in conf


# --- index.rst, the make files and the guide -----------------------------------------


def test_the_index_page():
    files = render(UV_CONTEXT)
    assert text(files, "index.rst").startswith(
        "Demo\\: a \\*toolbox\\*\n====================\n"
    )
    assert "   :caption: API reference\n\n   API/index\n" in text(files, "index.rst")
    assert "Contributing" not in text(files, "index.rst")
    index = text(render(CONTEXT), "index.rst")
    assert "   :caption: Contributing\n\n   BUILDING_DOCS\n" in index
    index = text(render(replace(CONTEXT, guide=False)), "index.rst")
    assert "Contributing" not in index


def test_a_line_break_in_a_text_is_a_space_in_comments_and_titles():
    context = replace(CONTEXT, project="Two\nlines", path_source="a\nb", docs="d\ne")
    files = render(context)
    compile(text(files, "conf.py"), "conf.py", "exec")
    assert "# Sphinx configuration of the Two lines documentation." in text(
        files, "conf.py"
    )
    assert text(files, "index.rst").startswith("Two lines\n=========\n")
    assert "   introduction to Two lines.\n" in text(files, "index.rst")


def test_the_root_is_escaped_for_each_make_file():
    files = render(replace(CONTEXT, root="../100%$x"))
    assert '--watch "../100%%$x"' in text(files, "make.bat")
    assert '--watch "../100%$$x"' in text(files, "Makefile")


@pytest.mark.parametrize("uv", [False, True])
@pytest.mark.parametrize("generate", [False, True])
def test_make_bat_runs_no_target_inside_a_block(uv, generate):
    """A ``)`` in ``SPHINXOPTS`` would end a ``( )`` block of ``cmd.exe``."""
    content = text(render(replace(CONTEXT, uv=uv, generate=generate)), "make.bat")
    for line in content.splitlines():
        if "%SPHINXOPTS%" in line or "%APIDOC%" in line:
            assert not line.startswith((" ", "\t")), line


@pytest.mark.parametrize("uv", [False, True])
@pytest.mark.parametrize("generate", [False, True])
@pytest.mark.parametrize("name", ["Makefile", "make.bat"])
def test_no_target_puts_the_doctrees_in_the_html_folder(uv, generate, name):
    content = text(render(replace(CONTEXT, uv=uv, generate=generate)), name)
    assert problems_in(content.replace("\r\n", "\n")) == []
    assert "-M" in content
    assert "-d " in content


@pytest.mark.parametrize("name", ["Makefile", "make.bat"])
def test_the_make_files_of_uv_and_of_generated_pages(name):
    plain = text(render(CONTEXT), name)
    uv = text(render(replace(CONTEXT, uv=True, generate=True)), name)
    assert "uv run --frozen --group docs" not in plain
    assert "uv run --frozen --group docs" in uv
    assert "--conf-dir . --quiet" in plain  # livehtml's pre-build
    assert uv.count("--quiet") == plain.count("--quiet") + 1
    assert '--watch ".."' in plain
    # uv run sets UV to the path of uv, so UV cannot hold the prefix.
    assert "%UV%" not in uv and "$(UV)" not in uv


@pytest.mark.skipif(
    sys.platform == "win32" or shutil.which("make") is None, reason="make"
)
def test_the_makefile_of_uv_runs_inside_uv_run(tmp_path):
    """A ``make`` that ``uv run`` starts has ``UV`` set to the path of uv."""
    bin_, log, docs = tmp_path / "bin", tmp_path / "log.txt", tmp_path / "docs"
    program(bin_, "uv", RECORDER.format(log=str(log), status=0))
    put(docs, render(replace(CONTEXT, uv=True)))
    path = f"{bin_}{os.pathsep}{os.environ['PATH']}"
    env = {**os.environ, "PATH": path, "UV": str(bin_ / "uv")}
    done = subprocess.run(
        ["make", "apidoc-check"],
        cwd=docs,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    run = ["run", "--frozen", "--group", "docs"]
    assert recorded(log) == [
        [[*run, "scmd", "apidoc", "--conf-dir", ".", "--check"], str(docs)]
    ]


def test_make_bat_checks_its_program():
    plain = text(render(CONTEXT), "make.bat")
    uv = text(render(replace(CONTEXT, uv=True)), "make.bat")
    assert "%SPHINXBUILD% --version" in plain
    assert "The 'sphinx-build' command was not found." in plain
    # where, not uv --version: run without call, a batch file uv never returns.
    assert "where uv >NUL 2>NUL\nif errorlevel 1 (" in uv.replace("\r\n", "\n")
    assert "uv --version" not in uv
    assert "The 'uv' command was not found" in uv
    assert "exit /b 1" in plain and "exit /b 1" in uv
    assert "call " not in plain
    # call only where a command follows: it would expand a % of SPHINXOPTS again.
    assert "call %" not in uv
    generate = text(render(replace(CONTEXT, uv=True, generate=True)), "make.bat")
    assert generate.count("call %") == 1
    assert "call %APIDOC% --conf-dir %SOURCEDIR% --quiet" in generate


@pytest.mark.skipif(sys.platform != "win32", reason="make.bat")
@pytest.mark.parametrize("found", [True, False], ids=["batch-uv", "no-uv"])
def test_make_bat_of_uv_runs_a_uv_that_is_a_batch_file(tmp_path, found):
    """A batch file gives control back only to ``call``; ``program`` writes one.

    With the API pages written first, both commands run, and the batch file
    that called make.bat goes on after it, with its exit code. A ``%`` and a
    ``^`` in quotes of ``SPHINXOPTS`` reach Sphinx as they are: a ``call`` on
    the build would read them a second time.
    """
    bin_, log, docs = tmp_path / "bin", tmp_path / "log.txt", tmp_path / "docs"
    if found:
        program(bin_, "uv", RECORDER.format(log=str(log), status=0))
    else:
        bin_.mkdir()
    put(docs, render(replace(CONTEXT, uv=True, generate=True)))
    (tmp_path / "run.bat").write_text(
        f'@call "{docs}\\make.bat" html\n@echo rc=%ERRORLEVEL%\n', encoding="ascii"
    )
    system = os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32")
    options = '-D "html_title=x^2 tools 100% MATLAB" -D html_last_updated_fmt=%Y-%m-%d'
    env = {
        **shell_env(),
        "PATH": f"{bin_}{os.pathsep}{system}",
        "SPHINXOPTS": options,
    }
    done = subprocess.run(
        ["cmd", "/d", "/c", ".\\run.bat"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.stdout.splitlines()[-1] == ("rc=0" if found else "rc=1"), (
        done.stdout + done.stderr
    )
    if not found:
        assert "The 'uv' command was not found" in done.stdout
        return
    run = ["run", "--frozen", "--group", "docs"]
    assert recorded(log) == [
        [[*run, "scmd", "apidoc", "--conf-dir", ".", "--quiet"], str(docs)],
        [
            [
                *run,
                *("sphinx-build", "-M", "html", ".", "_build"),
                *("-D", "html_title=x^2 tools 100% MATLAB"),
                *("-D", "html_last_updated_fmt=%Y-%m-%d"),
            ],
            str(docs),
        ],
    ]


@pytest.mark.parametrize(
    ("changes", "present", "absent"),
    [
        pytest.param(
            {},
            [
                'pip install "sphinx>=8.0" sphinxcontrib-matlabdomain==1.0.0',
                "The git submodules do not need to be checked out",
                "the project's own headings work: `Description:`, `Outputs:`,",
                "a `.md` file next to the MATLAB code",
                "run `make apidoc` and commit",
                "Generated API pages (committed)",
                "[MyST Markdown]",
            ],
            ["uv sync", "Generated API pages (not committed)"],
            id="plain",
        ),
        pytest.param(
            {"uv": True, "generate": True, "submodules": False, "sections": ()},
            [
                "uv sync --group docs",
                "nothing to do",
                "Generated API pages (not committed)",
                "[uv]",
                "add it to `matlab_src_search_path` in `docs/conf.py`",
            ],
            ["pip install", "submodules", "own headings"],
            id="uv",
        ),
    ],
)
def test_the_guide(changes, present, absent):
    guide = text(render(replace(CONTEXT, **changes)), "BUILDING_DOCS.md")
    for line in present:
        assert line in guide
    for line in absent:
        assert line not in guide


def test_render_adds_no_path_of_this_machine():
    files = render(CONTEXT)
    for name in DOCS_FILES:
        content = text(files, name)
        assert str(Path.home()) not in content
        assert str(HERE) not in content
        # The guide writes .\\make.bat, the form PowerShell runs.
        shown = content.replace(".\\make.bat", "")
        assert "\\" not in shown.replace("\\.", "").replace("\\*", "") or name in (
            "make.bat",
            "conf.py",
        )


PROJECT = {
    "data/plot_it.m": "function plot_it()\n% Plot.\nend\n",
    "src/+pkg/tool.m": "function tool(x)\n% Do a thing.\n%\n% Args:\n"
    "%   x: The input.\nend\n",
    "src/helper.m": "function helper()\n% Help.\nend\n",
    "src/helper.md": "# Helper notes\n\nText.\n",
}
"""A project that the folder of `CONTEXT` documents."""


@pytest.mark.parametrize(
    "context",
    [
        pytest.param(CONTEXT, id="markdown-submodules"),
        # shibuya is no dependency of the tests: a theme of Sphinx stands in.
        pytest.param(replace(UV_CONTEXT, theme="alabaster"), id="uv-generate"),
    ],
)
def test_a_rendered_folder_builds_without_a_warning(tmp_path, context):
    """CH-QSTART-05 as a unit: the API pages, then a nitpicky build."""
    project = dict(PROJECT)
    if context.submodules:
        # A submodule's file that does not parse: conf.py leaves it out.
        project[".gitmodules"] = '[submodule "lib"]\n\tpath = ext/lib\n'
        project["ext/lib/skip.m"] = "function skip(\n"
    put(tmp_path, project)
    docs = put(tmp_path / "docs", render(context))
    assert apidoc(["--conf-dir", str(docs), "--quiet"], file_types()) == 0
    warnings = tmp_path / "warnings.txt"
    # A process of its own: a build of this one may have registered MyST's
    # parser for good, which would read BUILDING_DOCS.md of a folder without it.
    built = subprocess.run(
        [
            *(sys.executable, "-m", "sphinx", "-b", "html", "-n", "-q"),
            *("-w", str(warnings), "-d", str(tmp_path / "doctrees")),
            *(str(docs), str(tmp_path / "html")),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert built.returncode == 0, built.stdout + built.stderr
    assert warnings.read_text(encoding="utf-8") == ""
    page = (tmp_path / "html" / "index.html").read_text(encoding="utf-8")
    assert "API reference" in page
    assert ("Contributing" in page) == (context.guide and context.markdown)


@pytest.mark.skipif(
    sys.platform == "win32" or shutil.which("make") is None,
    reason="GNU Make; Windows has make.bat, with a test of its own",
)
def test_the_plain_makefile_runs_with_gnu_make_and_no_uv(tmp_path):
    """F8: the commands of the report run through the rendered Makefile."""
    put(tmp_path, PROJECT)
    docs = put(tmp_path / "docs", render(replace(CONTEXT, submodules=False)))
    # A PATH of this Python's sphinx-build and scmd and of make, and no uv.
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    scripts = Path(sys.executable).parent
    for name, found in (
        ("sphinx-build", scripts / "sphinx-build"),
        ("scmd", scripts / "scmd"),
        ("make", Path(shutil.which("make") or "make")),
        # Sphinx of a git checkout, as in the job of Sphinx dev, asks git.
        *((("git", Path(git)),) if (git := shutil.which("git")) else ()),
    ):
        (bin_ / name).symlink_to(found)
    path = str(bin_)
    assert shutil.which("uv", path=path) is None
    env = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("COV_CORE", "COVERAGE", "SPHINXOPTS"))
    }
    env["PATH"] = path
    for command in (
        ["make", "apidoc"],
        ["make", "clean", "html", "SPHINXOPTS=-n -W"],
        ["make", "apidoc-check"],
        ["make", "matlab-api-check"],
    ):
        done = subprocess.run(
            command, cwd=docs, env=env, capture_output=True, text=True, check=False
        )
        assert done.returncode == 0, (command, done.stdout + done.stderr)
    assert (docs / "_build" / "html" / "API" / "index.html").exists()
    assert (docs / "_build" / "matlab-api-check" / "api-check.txt").exists()


@pytest.mark.skipif(sys.platform != "win32", reason="make.bat")
@pytest.mark.parametrize(
    "folder",
    [
        "project",
        # As a OneDrive folder named after an organization: cmd.exe reads an &
        # outside quotes as the start of another command.
        "OneDrive - A & B & C",
    ],
)
def test_make_bat_passes_sphinxopts_with_an_option_in_quotes(tmp_path, folder):
    """The ``SPHINXOPTS`` form of the API check guide, through this make.bat.

    It is called from another folder, and changes to its own first.
    """
    docs = comma_project(tmp_path / folder)
    context = replace(
        CONTEXT,
        root="../src",
        search_path=("/", "/utils/"),
        off_path_folders=(),
        submodules=False,
        markdown=False,
        sidecars=False,
    )
    put(docs, render(context))
    set_options = guide_commands("make.bat, from cmd.exe")[0]
    assert set_options.startswith("set SPHINXOPTS=")
    (tmp_path / "run.bat").write_text(
        f'@{set_options}\n@call "{docs}\\make.bat" matlab-api-check\n',
        encoding="ascii",
    )
    env = {**shell_env(), "NoDefaultCurrentDirectoryInExePath": "1"}
    done = subprocess.run(
        ["cmd", "/d", "/c", ".\\run.bat"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert selection_of(docs)["entries"] == ["x?y.m", "utils/"]


# --- write_files -----------------------------------------------------------------


def test_write_files(tmp_path):
    docs = tmp_path / "docs"
    files = render(CONTEXT)
    assert write_files(docs, files, dry_run=True) == Written(created=DOCS_FILES)
    assert not docs.exists()
    assert write_files(docs, files) == Written(created=DOCS_FILES)
    assert (docs / "make.bat").read_bytes() == files["make.bat"]
    stamps = {name: (docs / name).stat().st_mtime_ns for name in DOCS_FILES}
    assert write_files(docs, files) == Written(unchanged=DOCS_FILES)
    assert {name: (docs / name).stat().st_mtime_ns for name in DOCS_FILES} == stamps
    (docs / "index.rst").write_text("My own page.\n", encoding="utf-8")
    (docs / "usage.rst").write_text("Usage.\n", encoding="utf-8")
    expected = Written(
        updated=("index.rst",),
        unchanged=tuple(name for name in DOCS_FILES if name != "index.rst"),
    )
    assert write_files(docs, files, dry_run=True) == expected
    assert (docs / "index.rst").read_text(encoding="utf-8") == "My own page.\n"
    assert write_files(docs, files) == expected
    assert (docs / "index.rst").read_text(encoding="utf-8") == files["index.rst"]
    assert (docs / "usage.rst").read_text(encoding="utf-8") == "Usage.\n"


def test_write_files_passes_an_oserror_through(tmp_path):
    (tmp_path / "docs").write_text("a file, not a folder", encoding="utf-8")
    with pytest.raises(OSError):
        write_files(tmp_path / "docs", {"conf.py": "x = 1\n"})


# --- Lines outside the docs folder ----------------------------------------------


@pytest.mark.parametrize(
    ("name", "before", "lines", "missing", "after"),
    [
        pytest.param(
            ".gitignore", None, ["a", "b"], ("a", "b"), b"a\nb\n", id="no-file"
        ),
        pytest.param(".gitignore", b"", ["a"], ("a",), b"a\n", id="empty"),
        pytest.param(".gitignore", b"x\n", ["a"], ("a",), b"x\na\n", id="lf"),
        pytest.param(
            ".gitignore", b"x\r\ny\r\n", ["a"], ("a",), b"x\r\ny\r\na\r\n", id="crlf"
        ),
        pytest.param(
            ".gitignore", b"x", ["a"], ("a",), b"x\na\n", id="no-last-line-end"
        ),
        pytest.param(
            ".gitignore", b"x\r\ny", ["a"], ("a",), b"x\r\ny\r\na\r\n", id="crlf-no-end"
        ),
        pytest.param(
            ".gitignore",
            b"a  \n",
            ["a", "b"],
            ("b",),
            b"a  \nb\n",
            id="spaces-at-the-end",
        ),
        pytest.param(
            ".gitignore", b" a\n", ["a"], ("a",), b" a\na\n", id="a-space-before"
        ),
        pytest.param(
            ".gitignore", b"a/b\n", ["a"], ("a",), b"a/b\na\n", id="only-whole-lines"
        ),
        pytest.param(
            ".gitignore",
            b"\xff\nb\n",
            ["b", "c"],
            ("c",),
            b"\xff\nb\nc\n",
            id="not-utf-8",
        ),
        pytest.param(
            ".gitignore", b"\xef\xbb\xbfa\n", ["a"], (), b"\xef\xbb\xbfa\n", id="bom"
        ),
        # Git drops white space at both ends of a line of .gitattributes.
        pytest.param(
            ".gitattributes", b" a\n", ["a"], (), b" a\n", id="attributes-space-before"
        ),
        pytest.param(
            ".gitattributes", b"\ta\t\n", ["a"], (), b"\ta\t\n", id="attributes-tabs"
        ),
        pytest.param(
            ".gitattributes",
            b"a   b\tc\n",
            ["a b c"],
            (),
            b"a   b\tc\n",
            id="attributes-aligned",
        ),
        # Git parts a line at spaces, tabs and CRs alone, and ends one at LF.
        pytest.param(
            ".gitattributes", b"\va\n", ["a"], ("a",), b"\va\na\n", id="attributes-vt"
        ),
        pytest.param(
            ".gitattributes",
            "\u00a0a\n".encode(),
            ["a"],
            ("a",),
            "\u00a0a\na\n".encode(),
            id="attributes-no-break-space",
        ),
        pytest.param(
            ".gitattributes",
            b"x\ra\n",
            ["a"],
            ("a",),
            b"x\ra\na\n",
            id="attributes-lone-cr",
        ),
        pytest.param(".gitignore", b"a\r\n", ["a"], (), b"a\r\n", id="ignore-crlf"),
        pytest.param(
            ".gitignore", b"x\ra\n", ["a"], ("a",), b"x\ra\na\n", id="ignore-lone-cr"
        ),
    ],
)
def test_missing_and_appended_lines(tmp_path, name, before, lines, missing, after):
    path = tmp_path / name
    if before is not None:
        path.write_bytes(before)
    assert missing_lines(path, lines) == missing
    append_lines(path, missing)
    assert path.read_bytes() == after
    assert missing_lines(path, lines) == ()


@pytest.mark.parametrize(
    ("name", "before", "lines", "removed", "after"),
    [
        pytest.param(".gitignore", None, ["a"], (), None, id="no-file"),
        pytest.param(".gitignore", b"x\n", ["a"], (), b"x\n", id="not-there"),
        pytest.param(".gitignore", b"x\na\ny\n", ["a"], ("a",), b"x\ny\n", id="lf"),
        pytest.param(
            ".gitignore", b"x\r\na\r\ny\r\n", ["a"], ("a",), b"x\r\ny\r\n", id="crlf"
        ),
        pytest.param(".gitignore", b"x\na", ["a"], ("a",), b"x\n", id="no-last-end"),
        # Each copy goes; a line that is only the same as git reads it too.
        pytest.param(
            ".gitignore", b"a\nx\na  \n", ["a", "b"], ("a",), b"x\n", id="twice"
        ),
        # A space before a pattern is part of it.
        pytest.param(".gitignore", b" a\n", ["a"], (), b" a\n", id="space-before"),
        pytest.param(
            ".gitignore",
            b"\xef\xbb\xbfa\nx\n",
            ["a"],
            ("a",),
            b"\xef\xbb\xbfx\n",
            id="bom",
        ),
        # Git ends a line at LF alone.
        pytest.param(".gitignore", b"x\ra\n", ["a"], (), b"x\ra\n", id="lone-cr"),
        pytest.param(
            ".gitattributes", b"a   b\nx\n", ["a b"], ("a b",), b"x\n", id="attributes"
        ),
    ],
)
def test_removed_lines(tmp_path, name, before, lines, removed, after):
    path = tmp_path / name
    if before is not None:
        path.write_bytes(before)
    assert remove_lines(path, lines) == removed
    assert (path.read_bytes() if path.exists() else None) == after


def test_a_file_that_cannot_be_read_or_written_raises_oserror(tmp_path):
    with pytest.raises(OSError):
        missing_lines(tmp_path, ["a"])
    with pytest.raises(OSError):
        append_lines(tmp_path, ["a"])
    with pytest.raises(OSError):
        remove_lines(tmp_path, ["a"])


def test_the_files_outside_and_the_line_of_gitattributes():
    assert OUTSIDE_FILES == ("pyproject.toml",)
    # It covers the make.bat beside it alone: a .bat file of the project, and
    # a make.bat below the docs folder, stay as they are.
    assert GITATTRIBUTES_LINE == "/make.bat text eol=crlf"


# --- The docs dependencies ----------------------------------------------------------


@pytest.mark.parametrize(
    ("theme", "markdown", "install", "expected"),
    [
        (
            "furo",
            True,
            VERSION,
            (
                "sphinx>=8.0",
                "sphinxcontrib-matlabdomain==1.0.0",
                "myst-parser>=4,<6",
                "furo",
                "sphinx-autobuild",
            ),
        ),
        ("alabaster", False, EDITABLE, ("sphinx>=8.0", "sphinx-autobuild")),
        (
            "sphinx_rtd_theme",
            False,
            VERSION,
            (
                "sphinx>=8.0",
                "sphinxcontrib-matlabdomain==1.0.0",
                "sphinx-rtd-theme",
                "sphinx-autobuild",
            ),
        ),
    ],
)
def test_requirements(theme, markdown, install, expected):
    assert requirements(theme, markdown, install) == expected


def test_the_builtin_themes_are_sphinx_s():
    themes = Path(__import__("sphinx").__file__).parent / "themes"
    assert {path.name for path in themes.iterdir() if path.is_dir()} <= BUILTIN_THEMES
    assert DEFAULT_THEME not in BUILTIN_THEMES


@pytest.mark.parametrize(
    ("command", "line"),
    [
        (["pip", "install", "furo"], "pip install furo"),
        (["a b", "x<1", "y>2", "c;d", "e@f"], '"a b" "x<1" "y>2" "c;d" "e@f"'),
        (
            ["pip", "install", "-e", "C:/A&B/(x)", "a|b", "^%$'"],
            'pip install -e "C:/A&B/(x)" "a|b" "^%$\'"',
        ),
        # What a POSIX shell expands or parts unquoted: braces, globs, a tab,
        # a comment, a backslash; and an empty part.
        (
            [
                "pip",
                "install",
                "-e",
                "/a{x,y}",
                "a*b",
                "a?[b]",
                "a\tb",
                "#c",
                "a\\b",
                "",
            ],
            'pip install -e "/a{x,y}" "a*b" "a?[b]" "a\tb" "#c" "a\\b" ""',
        ),
        (["uv", "add", "C:/x/y_z-1.0+é=2:3"], "uv add C:/x/y_z-1.0+é=2:3"),
    ],
)
def test_shell(command, line):
    assert shell(command) == line


def test_the_install_lines():
    reqs = requirements("furo", False, VERSION)
    assert pip_lines(reqs, VERSION) == (
        'pip install "sphinx>=8.0" sphinxcontrib-matlabdomain==1.0.0 furo '
        "sphinx-autobuild",
    )
    reqs = requirements("furo", False, EDITABLE)
    assert pip_lines(reqs, EDITABLE) == (
        'pip install "sphinx>=8.0" furo sphinx-autobuild',
        "pip install -e /src/matlabdomain",
    )
    assert install_lines(reqs, EDITABLE, False) == pip_lines(reqs, EDITABLE)
    assert install_lines(reqs, EDITABLE, True) == (
        "Add to pyproject.toml (pip install --group docs needs pip 25.1 or later):",
        "  [dependency-groups]",
        "  docs = [",
        '      "sphinx>=8.0",',
        '      "furo",',
        '      "sphinx-autobuild",',
        "  ]",
        "or install them directly:",
        '  pip install "sphinx>=8.0" furo sphinx-autobuild',
        "  pip install -e /src/matlabdomain",
    )


def test_the_uv_commands():
    assert uv_commands(("sphinx>=8.0", "furo"), VERSION) == (
        ("uv", "add", "--frozen", "--group", "docs", "sphinx>=8.0", "furo"),
    )
    assert uv_commands(("furo",), EDITABLE) == (
        ("uv", "add", "--frozen", "--group", "docs", "furo"),
        ("uv", "add", "--frozen", "--group", "docs", "--editable", "/src/matlabdomain"),
    )


@pytest.mark.parametrize(
    ("folder", "printed"),
    [
        pytest.param(str(Path("/src/matlabdomain")), True, id="the-system-s-form"),
        pytest.param("/src/a b/(x)&y", True, id="quoted"),
        *(
            pytest.param(f"/src/a{char}b", False, id=f"refused-{name}")
            for char, name in (
                ("$", "dollar"),
                ("%", "percent"),
                ("`", "backtick"),
                ('"', "quote"),
                ("!", "bang"),
                ("\n", "line-break"),
                ("\r", "carriage-return"),
            )
        ),
        # A folder of Windows has \ as its separator, printed as /; elsewhere a
        # \ is part of a name, which a POSIX shell reads as an escape.
        pytest.param("/src/a\\b", sys.platform == "win32", id="a-backslash"),
    ],
)
def test_an_editable_folder_that_a_shell_would_change(folder, printed):
    install = Install("editable", folder)
    reqs = requirements("furo", False, install)
    posix = Path(folder).as_posix()
    assert printable(install) is printed
    assert len(pip_lines(reqs, install)) == (2 if printed else 1)
    assert uv_commands(reqs, install)[1][-1] == posix
    if printed:
        assert pip_lines(reqs, install)[1] == shell(["pip", "install", "-e", posix])


@pytest.mark.parametrize(
    ("install", "printed"),
    [
        pytest.param(VERSION, True, id="a-version"),
        pytest.param(
            Install("url", "sphinxcontrib-matlabdomain @ file:///C:/my_code/m"),
            True,
            id="an-address",
        ),
        pytest.param(
            Install(
                "vcs",
                "sphinxcontrib-matlabdomain @ git+https://github.com/o/r@0123abc",
            ),
            True,
            id="a-vcs-address",
        ),
        *(
            pytest.param(
                Install("url", f"sphinxcontrib-matlabdomain @ file:///C:/a{char}b"),
                False,
                id=f"refused-{name}",
            )
            for char, name in (
                ("$", "dollar"),
                # cmd.exe reads %20a% of %20a%20b as a variable.
                ("%20", "percent"),
                ("`", "backtick"),
                ("!", "bang"),
            )
        ),
        pytest.param(
            Install("vcs", "sphinxcontrib-matlabdomain @ git+file:///C:/$x@0123abc"),
            False,
            id="refused-vcs",
        ),
    ],
)
def test_a_requirement_that_a_shell_would_change(install, printed):
    reqs = requirements("furo", False, install)
    assert printable(install) is printed
    (pip,) = pip_lines(reqs, install)
    others = tuple(req for req in reqs if req != install.requirement)
    if printed:
        assert pip == shell(["pip", "install", *reqs])
        assert uv_commands(reqs, install) == (
            ("uv", "add", "--frozen", "--group", "docs", *reqs),
        )
    else:
        assert pip == shell(["pip", "install", *others])
        assert uv_commands(reqs, install) == (
            ("uv", "add", "--frozen", "--group", "docs", *others),
            ("uv", "add", "--frozen", "--group", "docs", install.requirement),
        )


# --- Running programs: made-up programs ----------------------------------------


@pytest.fixture(autouse=True)
def no_coverage_of_programs(monkeypatch):
    """Keep pytest-cov out of the made-up programs, which run this Python.

    pytest-cov 5 would measure them without the branch setting, and that data
    file cannot be combined with the suite's.
    """
    for name in list(os.environ):
        if name.startswith(("COV_CORE", "COVERAGE")):
            monkeypatch.delenv(name)


def program(folder: Path, name: str, code: str) -> None:
    """Write a made-up program that runs ``code`` with this Python."""
    folder.mkdir(parents=True, exist_ok=True)
    script = folder / f"{name}.py"
    script.write_text(code, encoding="utf-8")
    if sys.platform == "win32":
        (folder / f"{name}.bat").write_text(
            f'@"{sys.executable}" "{script}" %*\n', encoding="utf-8"
        )
    else:
        path = folder / name
        path.write_text(f"#!{sys.executable}\n{code}", encoding="utf-8")
        path.chmod(0o755)


RECORDER = """\
import json, os, sys
with open({log!r}, "a", encoding="utf-8") as log:
    log.write(json.dumps([sys.argv[1:], os.getcwd()]) + "\\n")
# UTF-8 whatever the code page: the parent decodes UTF-8.
sys.stdout.buffer.write("out é\\n".encode("utf-8"))
sys.stderr.write("err \\n\\n")
sys.exit({status})
"""


def recorded(log: Path) -> list[list[object]]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("status", [0, 2])
def test_run_uv_runs_the_command_in_the_root(tmp_path, monkeypatch, status):
    bin_ = tmp_path / "bin"
    log = tmp_path / "log.txt"
    program(bin_, "uv", RECORDER.format(log=str(log), status=status))
    monkeypatch.setenv("PATH", str(bin_))
    # A child's text in the code page of Windows does not change its bytes.
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    root = tmp_path / "project"
    root.mkdir()
    assert uv_path() is not None
    ran = run_uv(("uv", "add", "--frozen", "--group", "docs", "furo"), root)
    assert ran == Ran(status, "out é\nerr")
    assert recorded(log) == [
        [["add", "--frozen", "--group", "docs", "furo"], str(root.resolve())]
    ]


def test_uv_that_is_not_found(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    assert uv_path() is None
    ran = run_uv(("uv", "add"), tmp_path)
    assert ran.status == 127
    assert ran.output


@pytest.mark.parametrize(
    ("program_path", "batch"),
    [
        ("C:/bin/uv.exe", False),
        ("C:/bin/uv.bat", True),
        ("C:/bin/uv.CMD", True),
        ("/usr/bin/uv", False),
        ("/opt/uv.cmd/uv", False),
        ("C:/bin/uv.bat.exe", False),
    ],
)
def test_a_batch_file(program_path, batch):
    assert batch_file(program_path) is batch


@pytest.mark.skipif(sys.platform != "win32", reason="cmd.exe runs batch files")
def test_what_cmd_exe_does_to_a_requirement(tmp_path, monkeypatch):
    """Why a batch-file uv is not run (F6): the requirement does not arrive.

    subprocess starts a batch file through cmd.exe, which reads ``>`` as a
    redirection: the program gets ``sphinx``, and a file of ``8.0`` is made in
    the working folder.
    """
    bin_ = tmp_path / "bin"
    log = tmp_path / "log.txt"
    program(bin_, "uv", RECORDER.format(log=str(log), status=0))
    monkeypatch.setenv("PATH", str(bin_))
    root = tmp_path / "project"
    root.mkdir()
    found = uv_path()
    assert found is not None
    assert batch_file(found)
    run_uv(("uv", "add", "sphinx>=8.0"), root)
    arguments = recorded(log)[0][0]
    assert arguments != ["add", "sphinx>=8.0"]
    assert arguments == ["add", "sphinx"]
    # cmd.exe takes = as a delimiter too: the file may be 8.0 or =8.0.
    made = [path.name for path in root.iterdir()]
    assert len(made) == 1, made
    assert made[0].endswith("8.0"), made


def git_program(state: dict[str, tuple[int, str]]) -> str:
    """Return a made-up git that answers each subcommand as ``state`` says.

    ``core.ignorecase`` is unset and ``.gitmodules`` missing unless ``state``
    names them, and the answer of ``--icase-pathspecs`` is the ``status`` of
    a git that got that option.
    """
    words = ("core.ignorecase", "--list", "--icase-pathspecs")
    return f"""\
import sys
answers = {{"core.ignorecase": (1, ""), "--list": (1, ""), **{state!r}}}
sys.stderr.write("warning: unable to access 'x': Permission denied\\n")
for word in ({", ".join(map(repr, words))}, "config", "rev-parse", "status"):
    if word in sys.argv:
        status, output = answers[word]
        sys.stdout.write(output)
        sys.exit(status)
"""


@pytest.mark.parametrize(
    ("answers", "state"),
    [
        pytest.param(
            {"config": (1, ""), "rev-parse": (128, "fatal"), "status": (0, "")},
            GitState(submodules=()),
            id="no-repository",
        ),
        pytest.param(
            {
                "config": (0, "A. Person\n"),
                "rev-parse": (0, "false\n"),
                "status": (0, ""),
            },
            GitState(author="A. Person", submodules=()),
            id="inside-the-git-folder",
        ),
        pytest.param(
            {
                "config": (0, "A. Person\n"),
                "rev-parse": (0, "true\n"),
                "--list": (0, "submodule.b.path\next/b\0submodule.a.path\nx y\0"),
                "status": (
                    0,
                    " M sub/pyproject.toml\0?? .gitignore\0"
                    "R  .gitattributes\0old name\0 M .gitignore\0",
                ),
            },
            GitState(
                work_tree=True,
                author="A. Person",
                dirty=(
                    ".gitattributes",
                    ".gitignore",
                    "old name",
                    "sub/pyproject.toml",
                ),
                # A path both changed and untracked is in both lists, as git
                # lists it twice.
                untracked=(".gitignore",),
                submodules=("ext/b", "x y"),
            ),
            id="dirty-and-submodules",
        ),
        pytest.param(
            {
                "config": (1, ""),
                "rev-parse": (0, "true\n"),
                "status": (128, "fatal: x"),
            },
            GitState(work_tree=True, submodules=()),
            id="status-fails",
        ),
        pytest.param(
            {
                "config": (1, ""),
                "--list": (128, "fatal: bad config line 2"),
                "rev-parse": (0, "false\n"),
            },
            GitState(submodules=()),
            id="a-gitmodules-that-git-refuses",
        ),
        pytest.param(
            {
                "config": (1, ""),
                "rev-parse": (0, "true\n"),
                "core.ignorecase": (0, "true\n"),
                "--icase-pathspecs": (0, "AM PYPROJECT.toml\0"),
                "status": (0, ""),
            },
            GitState(work_tree=True, dirty=("PYPROJECT.toml",), submodules=()),
            id="a-file-system-that-folds-case",
        ),
        pytest.param(
            {
                "config": (1, ""),
                "rev-parse": (0, "true\n"),
                "core.ignorecase": (0, "false\n"),
                "--icase-pathspecs": (0, "AM PYPROJECT.toml\0"),
                "status": (0, ""),
            },
            GitState(work_tree=True, submodules=()),
            id="a-file-system-that-keeps-case",
        ),
    ],
)
def test_git_state_reads_git_s_answers(tmp_path, monkeypatch, answers, state):
    bin_ = tmp_path / "bin"
    program(bin_, "git", git_program(answers))
    monkeypatch.setenv("PATH", str(bin_))
    assert git_state(tmp_path) == state


def test_no_git_is_no_repository(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    assert git_state(tmp_path) == GitState()


def test_a_git_that_cannot_be_started_is_no_repository(tmp_path, monkeypatch):
    monkeypatch.setattr(write.shutil, "which", lambda _name: str(tmp_path / "no-git"))
    assert git_state(tmp_path) == GitState()


# --- Running programs: a real git ----------------------------------------------


def git(root: Path, *arguments: str) -> None:
    subprocess.run(
        [str(GIT), *arguments], cwd=root, check=True, capture_output=True, text=True
    )


@pytest.fixture
def git_env(tmp_path, monkeypatch):
    """Give git its own global config, outside any repository of the system."""
    config_file = tmp_path / "gitconfig"
    config_file.write_text(
        "[user]\n\tname = Test Author\n\temail = author@example.com\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config_file))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    return config_file


@NEEDS_GIT
def test_outside_a_work_tree(tmp_path, git_env):
    root = tmp_path / "project"
    root.mkdir()
    assert git_state(root) == GitState(author="Test Author", submodules=())
    git_env.write_text("", encoding="utf-8")
    assert git_state(root) == GitState(submodules=())
    # Git reads .gitmodules outside a work tree too, a value that goes on to
    # the next line as well.
    (root / ".gitmodules").write_text(CONTINUED, encoding="utf-8")
    assert git_state(root) == GitState(submodules=("vendor/100% ready",))


@NEEDS_GIT
def test_a_work_tree_and_its_uncommitted_files(tmp_path, git_env):
    repository = tmp_path / "repo"
    root = repository / "données"
    root.mkdir(parents=True)
    git(repository, "init", "-q")
    for name in (".gitignore", "code.m"):
        (root / name).write_text("x\n", encoding="utf-8")
    git(repository, "add", ".")
    git(repository, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "start")
    assert git_state(root) == GitState(
        work_tree=True, author="Test Author", submodules=()
    )
    # An untracked pyproject.toml is listed apart, whatever git shows of such
    # files. The root's git files are no file of a run.
    git(repository, "config", "status.showUntrackedFiles", "no")
    (root / "pyproject.toml").write_text("y\n", encoding="utf-8")
    (root / ".gitattributes").write_text("y\n", encoding="utf-8")
    (root / ".gitignore").write_text("y\n", encoding="utf-8")
    (root / "code.m").write_text("y\n", encoding="utf-8")
    index = repository / ".git" / "index"
    os.utime(root / ".gitignore", ns=(10**18, 10**18))
    stamp = index.stat().st_mtime_ns
    assert git_state(root) == GitState(
        work_tree=True,
        author="Test Author",
        untracked=("données/pyproject.toml",),
        submodules=(),
    )
    assert index.stat().st_mtime_ns == stamp
    # Once committed, a change of it is a change.
    git(repository, "add", "données/pyproject.toml")
    git(repository, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "uv")
    (root / "pyproject.toml").write_text("z\n", encoding="utf-8")
    assert git_state(root).dirty == ("données/pyproject.toml",)
    assert git_state(repository / ".git") == GitState(
        author="Test Author", submodules=()
    )
    # Where the file system folds case, git sets core.ignorecase and the file
    # PYPROJECT.toml is the pyproject.toml that uv add changes.
    folding = tmp_path / "folding"
    folding.mkdir()
    git(folding, "init", "-q")
    git(folding, "config", "core.ignorecase", "true")
    (folding / "PYPROJECT.toml").write_text("x\n", encoding="utf-8")
    git(folding, "add", ".")
    assert git_state(folding).dirty == ("PYPROJECT.toml",)


def test_the_module_prints_nothing():
    source = Path(write.__file__).read_text(encoding="utf-8")
    for word in ("print(", "sys.std", "logging", "shell=True"):
        assert word not in source
