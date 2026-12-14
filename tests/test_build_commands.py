"""No build command that the project shows puts the doctrees in the output.

The rule of the spec's "Build commands": every ``sphinx-build`` command in
the docs, in the skills and in the templates the tools write is
``sphinx-build -M``, or names a doctree folder outside the output folder
with ``-d``; ``sphinx-autobuild`` always gets ``-d``. A doctree folder inside
the published folder publishes the pickled doctrees too.
"""

import posixpath
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "sphinxcontrib" / "matlab"

# A command, not a mention of one: not quoted, not part of a longer name, not
# the value of an assignment (set SPHINXBUILD=sphinx-build).
COMMAND = re.compile(
    r"(?<![\w'`=/.-])(sphinx-build|sphinx-autobuild|\$\(SPHINXBUILD\)|%SPHINXBUILD%)"
    r"[ \t]+(.*)$",
    re.MULTILINE,
)
# Options that take a value, of sphinx-build and of sphinx-autobuild.
WITH_VALUE = frozenset(
    {
        "-b",
        "-M",
        "-d",
        "-c",
        "-D",
        "-A",
        "-t",
        "-j",
        "-w",
        "--builder",
        "--doctree-dir",
        "--conf-dir",
        "--define",
        "--html-define",
        "--tag",
        "--jobs",
        "--warning-file",
        "--host",
        "--port",
        "--watch",
        "--ignore",
        "--re-ignore",
        "--delay",
        "--pre-build",
        "--post-build",
    }
)
DOCTREE = frozenset({"-d", "--doctree-dir"})
# Where a shell command ends.
END = re.compile(r"^(?:\d?>|<|\||&&|;|#)")


def text_files() -> list[Path]:
    """Return the docs, the files of the skill folders and the templates."""
    files = [ROOT / "README.rst", ROOT / "DEVELOPMENT.rst"]
    files += (path for path in (ROOT / "docs").rglob("*") if path.is_file())
    files += (path for path in PACKAGE.glob("skills/*/**/*") if path.is_file())
    files += (path for path in PACKAGE.glob("**/templates/**/*") if path.is_file())
    return [path for path in files if "_build" not in path.parts]


def problem(command: str, arguments: str) -> str | None:
    """Return what is wrong with one build command, or ``None``.

    ``arguments`` is the rest of the line after the command.
    """
    options: dict[str, str] = {}
    positional: list[str] = []
    tokens = iter(arguments.split())
    for token in tokens:
        if END.match(token):
            break
        if token in WITH_VALUE:
            options[token] = next(tokens, "").strip("\"'")
        elif not token.startswith("-"):
            positional.append(token.strip("\"'"))
    if command == "sphinx-autobuild":
        need = "sphinx-autobuild needs -d"
    elif "-M" in options:
        return None
    elif len(positional) < 2:
        # Not a build: sphinx-build --version, or the check of make.bat that
        # sphinx-build runs at all.
        return None
    else:
        need = "use sphinx-build -M, or give -d"
    doctrees = next((options[name] for name in DOCTREE if name in options), None)
    if doctrees is None:
        return need
    output = posixpath.normpath(positional[-1]) if positional else None
    doctrees = posixpath.normpath(doctrees)
    if output is not None and (doctrees == output or doctrees.startswith(output + "/")):
        return "the doctree folder is inside the output folder"
    return None


def problems_in(text: str) -> list[str]:
    """Return a line for each build command of ``text`` that breaks the rule."""
    # A command may go on over lines that end with \ (shells) or ^ (cmd.exe).
    text = re.sub(r"[\\^]\n", " ", text)
    found = []
    for match in COMMAND.finditer(text):
        command = match[1].replace("$(SPHINXBUILD)", "sphinx-build")
        command = command.replace("%SPHINXBUILD%", "sphinx-build")
        if (message := problem(command, match[2])) is not None:
            found.append(f"{match[0].strip()}: {message}")
    return found


def test_the_texts_include_the_docs():
    names = {path.relative_to(ROOT).as_posix() for path in text_files()}
    assert {"docs/Makefile", "docs/make.bat", "docs/index.rst"} <= names


def test_no_build_command_puts_the_doctrees_in_the_output():
    found = [
        f"{path.relative_to(ROOT).as_posix()}: {line}"
        for path in text_files()
        for line in problems_in(path.read_text(encoding="utf-8", errors="replace"))
    ]
    assert found == []


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("sphinx-build -M html docs docs/_build", id="make-mode"),
        pytest.param("sphinx-build -b html -d build/doctrees docs build/html", id="d"),
        pytest.param(
            "sphinx-build -b html docs build/html -d build/doctrees", id="d-last"
        ),
        pytest.param("sphinx-build --doctree-dir x docs out", id="long"),
        pytest.param(
            "sphinx-autobuild -d /tmp/doctrees docs build/html", id="autobuild"
        ),
        pytest.param(
            '$(SPHINXBUILD) -M $@ "$(SOURCEDIR)" "$(BUILDDIR)"', id="makefile"
        ),
        pytest.param("%SPHINXBUILD% -M %1 %SOURCEDIR% %BUILDDIR%", id="make.bat"),
        pytest.param("%SPHINXBUILD% >NUL 2>NUL", id="make.bat-check"),
        pytest.param("sphinx-build --version", id="version"),
        pytest.param("set SPHINXBUILD=sphinx-build\n", id="assignment"),
        pytest.param("the `sphinx-build` output", id="inline-literal"),
        pytest.param("The 'sphinx-build' command was not found", id="quoted"),
        pytest.param("sphinx-build -M html \\\n    docs _build", id="continued"),
    ],
)
def test_a_command_that_keeps_the_rule_passes(text):
    assert problems_in(text) == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("sphinx-build -b html docs build/html", "give -d", id="b"),
        pytest.param("sphinx-build docs build", "give -d", id="default-builder"),
        pytest.param("  $ sphinx-build -E docs out # all", "give -d", id="comment"),
        pytest.param("sphinx-autobuild docs build/html", "needs -d", id="autobuild"),
        pytest.param(
            "sphinx-build -b html -d build/html/.doctrees docs build/html",
            "inside the output",
            id="inside",
        ),
        pytest.param(
            "sphinx-autobuild docs out -d out", "inside the output", id="same-folder"
        ),
        pytest.param(
            "sphinx-build -b html \\\n    docs out", "give -d", id="continued"
        ),
        pytest.param("%SPHINXBUILD% -b html src out", "give -d", id="make.bat"),
    ],
)
def test_a_command_that_breaks_the_rule_fails(text, message):
    (found,) = problems_in(text)
    assert message in found
