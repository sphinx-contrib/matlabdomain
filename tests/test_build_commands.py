"""No build command that the project shows puts the doctrees in the output.

The rule of the spec's "Build commands": every ``sphinx-build`` and
``sphinx-autobuild`` command in the docs, in the skills and in the templates
the tools write has ``-M``, or names a doctree folder outside the output
folder with ``-d``. A doctree folder inside the published folder publishes the
pickled doctrees too. ``-M`` is the first argument that goes to Sphinx: after
another one, Sphinx refuses it, and ``sphinx-autobuild`` still serves an empty
folder. Only ``sphinx-autobuild``'s own options may come before it.

Every ``ghp-import`` command publishes the HTML folder that ``make html``
writes, ``_build/html``, with ``-n``: without ``.nojekyll`` GitHub Pages
leaves out ``_static`` and every other folder whose name starts with ``_``.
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
    r"(?<![\w'`=/.-])(sphinx-build|sphinx-autobuild"
    r"|\$\(SPHINX(?:AUTO)?BUILD\)|%SPHINX(?:AUTO)?BUILD%)[ \t]+(.*)$",
    re.MULTILINE,
)
# Options of Sphinx that take a value.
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
    }
)
# sphinx-autobuild's own options, which it takes out before it hands the rest
# to Sphinx, so they may come before -M; the flags take no value.
AUTOBUILD_FLAGS = frozenset({"--no-initial", "--open-browser"})
AUTOBUILD_OPTIONS = AUTOBUILD_FLAGS | {
    "--host",
    "--port",
    "--watch",
    "--ignore",
    "--re-ignore",
    "--delay",
    "--pre-build",
    "--post-build",
}
DOCTREE = frozenset({"-d", "--doctree-dir"})
# Where a shell command ends.
END = re.compile(r"^(?:\d?>|<|\||&&|;|#)")


# ghp-import as a command, followed by its arguments. It may be run by uvx
# (ghp-import@latest), from an environment (.venv/bin/ghp-import, also with
# .exe) or as python -m ghp_import. A mention has no arguments: ``ghp-import``.
# `ghp_import_commands` leaves out a URL and a link, and finds where the
# arguments end.
GHP_IMPORT = re.compile(
    r"(?<![\w=.-])(?:ghp-import(?:\.exe)?(?:@[^\s`'\"]+)?|-m[ \t]+ghp_import)(?=[ \t])"
)
# What starts a quoted command: an inline literal (a run of backticks), or a
# string in quotes.
QUOTE = re.compile(r"`+|'|\"")
# What a quoted command never runs over: a blank line, or the fence of a
# Markdown code block, whose lines are commands of their own. A fence may be
# indented and may follow a list marker (- ```console).
BREAK = re.compile(
    r"\n[ \t]*\n|^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:```|~~~).*$", re.MULTILINE
)
# The options of ghp-import that take a value.
GHP_WITH_VALUE = frozenset(
    {
        "-c",
        "-m",
        "-x",
        "-r",
        "-b",
        "--cname",
        "--message",
        "--prefix",
        "--remote",
        "--branch",
    }
)
HTML_FOLDER = "_build/html"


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
    first = True  # no argument for Sphinx has come yet
    tokens = iter(arguments.split())
    for token in tokens:
        if END.match(token):
            break
        name, equals, _ = token.partition("=")
        if command == "sphinx-autobuild" and name in AUTOBUILD_OPTIONS:
            if not equals and name not in AUTOBUILD_FLAGS:
                next(tokens, None)
            continue
        if token == "-M" and not first:
            return "-M must be the first argument that goes to Sphinx"
        first = False
        if token in WITH_VALUE:
            options[token] = next(tokens, "").strip("\"'")
        elif not token.startswith("-"):
            positional.append(token.strip("\"'"))
    if "-M" in options:
        return None
    if command == "sphinx-build" and len(positional) < 2:
        # Not a build: sphinx-build --version, or the check of make.bat that
        # sphinx-build runs at all.
        return None
    doctrees = next((options[name] for name in DOCTREE if name in options), None)
    if doctrees is None:
        return f"use {command} -M, or give -d"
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
        auto = "auto" in match[1].lower()
        command = "sphinx-autobuild" if auto else "sphinx-build"
        if (message := problem(command, match[2])) is not None:
            found.append(f"{match[0].strip()}: {message}")
    return found


def ghp_import_problem(arguments: str) -> str | None:
    """Return what is wrong with one ``ghp-import`` command, or ``None``.

    ``arguments`` is the rest of the line after the command.
    """
    flags: set[str] = set()
    positional: list[str] = []
    tokens = iter(arguments.split())
    for token in tokens:
        if END.match(token):
            break
        if token in GHP_WITH_VALUE:
            next(tokens, None)
        elif token.startswith("--"):
            flags.add(token)
        elif token.startswith("-"):
            flags.update(f"-{flag}" for flag in token[1:])
        else:
            positional.append(token.strip("\"'"))
    # A Windows path names the same folder: docs\_build\html.
    folder = posixpath.normpath(positional[-1].replace("\\", "/")) if positional else ""
    if f"/{folder}".split("/")[-2:] != HTML_FOLDER.split("/"):
        return f"publish the HTML folder, <docs>/{HTML_FOLDER}"
    if not flags & {"-n", "--no-jekyll"}:
        return "give -n, or GitHub Pages leaves out _static"
    return None


def quote_before(text: str, start: int) -> str:
    """Return the quote that opens the literal or string around ``start``.

    The quotes of the paragraph before ``start`` are paired from its start: a
    pair that closes before ``start`` is passed over (``foo``, ``""``), and of
    the quotes whose pair closes after ``start``, or never, the last one opens
    it. So a quote that opens nothing (``ghp-import``'s) and a string around
    the command's own (``'sh -c "ghp-import ..."'``) are passed over too. A
    paragraph ends at a blank line and at the fence of a code block. A ``'``
    right after a letter, a digit or ``_`` opens nothing (don't); a ``"`` there
    opens a string (``r"..."``). Return ``""`` when no quote is open at
    ``start``.
    """
    at = max((end.end() for end in BREAK.finditer(text, 0, start)), default=0)
    opener = ""
    while (quote := QUOTE.search(text, at, start)) is not None:
        at = quote.end()
        before = text[quote.start() - 1] if quote.start() > 0 else " "
        if quote[0] == "'" and (before.isalnum() or before == "_"):
            continue
        close = text.find(quote[0], at)
        if close == -1 or close >= start:
            opener = quote[0][0]
        else:
            at = close + len(quote[0])
    return opener


def ghp_import_commands(text: str) -> list[tuple[str, str]]:
    """Return each ``ghp-import`` command of ``text`` and its arguments.

    A command on a line of its own ends with the line, or at a backtick, also
    in a code block. A command in an inline literal or in quotes ends where
    they close, also on the next line when the paragraph wraps it, and also
    when words come before it there (``uvx ghp-import ...``). A URL that ends
    in ghp-import, and a link with its target (``ghp-import <https://...>``),
    are no command.
    """
    commands = []
    for match in GHP_IMPORT.finditer(text):
        start = match.start()
        while start > 0 and text[start - 1] not in " \t\n`'\"":
            start -= 1
        if "://" in text[start : match.start()]:
            continue
        opener = quote_before(text, start)
        end = text.find(opener, match.end()) if opener else -1
        line_end = text.find("\n", match.end())
        if line_end == -1:
            line_end = len(text)
        if end == -1 or BREAK.search(text, match.end(), end):
            end = line_end
        arguments = text[match.end() : end].split("`")[0].replace("\n", " ")
        if arguments.lstrip().startswith("<"):
            continue
        commands.append((f"{text[start : match.end()]}{arguments}".strip(), arguments))
    return commands


def ghp_import_problems_in(text: str) -> list[str]:
    """Return a line for each ``ghp-import`` command of ``text`` that is wrong."""
    text = re.sub(r"[\\^]\n", " ", text)
    return [
        f"{command}: {message}"
        for command, arguments in ghp_import_commands(text)
        if (message := ghp_import_problem(arguments)) is not None
    ]


def test_the_texts_include_the_docs():
    names = {path.relative_to(ROOT).as_posix() for path in text_files()}
    assert {
        "docs/Makefile",
        "docs/make.bat",
        "docs/index.rst",
        "docs/user-guide/faq.rst",
        "docs/user-guide/projects-and-versions.rst",
    } <= names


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
        pytest.param(
            '$(SPHINXAUTOBUILD) -M html "$(SOURCEDIR)" "$(BUILDDIR)"', id="live-make"
        ),
        pytest.param("%SPHINXAUTOBUILD% -M html . _build", id="live-make.bat"),
        pytest.param(
            "sphinx-autobuild --port 8001 -M html docs docs/_build", id="own-first"
        ),
        pytest.param(
            "sphinx-autobuild --port=8001 -M html docs docs/_build", id="own-equals"
        ),
        pytest.param(
            "sphinx-autobuild --open-browser -M html docs docs/_build", id="own-flag"
        ),
        pytest.param(
            'sphinx-autobuild -M html docs docs/_build --watch src --ignore "*/.git/*"',
            id="own-after",
        ),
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
        pytest.param("sphinx-autobuild docs build/html", "give -d", id="autobuild"),
        pytest.param("$(SPHINXAUTOBUILD) . _build/html", "give -d", id="live-make"),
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
        pytest.param(
            "sphinx-autobuild -a -M html docs docs/_build",
            "-M must be the first",
            id="option-before-M",
        ),
        pytest.param(
            "sphinx-autobuild docs out -M html",
            "-M must be the first",
            id="folders-before-M",
        ),
        pytest.param(
            "sphinx-autobuild docs docs/_build \\\n    -M html",
            "-M must be the first",
            id="continued-M",
        ),
        pytest.param(
            "sphinx-build -a -M html docs docs/_build",
            "-M must be the first",
            id="build-option-before-M",
        ),
        pytest.param(
            "sphinx-build --watch src -M html docs docs/_build",
            "-M must be the first",
            id="autobuild-option-of-build",
        ),
        pytest.param(
            "   $ sphinx-build -b html docs/alpha docs/_build/alpha/html",
            "give -d",
            id="one-of-several-projects",
        ),
        pytest.param(
            "   $ PROJECT=alpha sphinx-build -b html docs docs/_build/alpha/html",
            "give -d",
            id="multiproject",
        ),
    ],
)
def test_a_command_that_breaks_the_rule_fails(text, message):
    (found,) = problems_in(text)
    assert message in found


def test_every_ghp_import_command_publishes_the_html_folder():
    found = [
        f"{path.relative_to(ROOT).as_posix()}: {line}"
        for path in text_files()
        for line in ghp_import_problems_in(
            path.read_text(encoding="utf-8", errors="replace")
        )
    ]
    assert found == []


def test_the_publishing_page_has_a_ghp_import_command():
    page = ROOT / "docs" / "user-guide" / "publishing.rst"
    assert ghp_import_commands(page.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("$ ghp-import -n -p -f docs/_build/html", id="page"),
        pytest.param("uvx ghp-import -npf docs/_build/html/", id="joined"),
        pytest.param("ghp-import --no-jekyll _build/html", id="long"),
        pytest.param("ghp-import -n -m 'new site' -b pages _build/html", id="values"),
        pytest.param("ghp-import -n \\\n    docs/_build/html", id="continued"),
        pytest.param("ghp-import -n docs/_build/html # publish", id="comment"),
        pytest.param("ghp-import -n -p docs\\_build\\html", id="windows"),
        pytest.param("the `ghp-import` command", id="inline-literal"),
        pytest.param("``ghp-import`` copies the folder", id="mention"),
        pytest.param("`ghp-import`_ publishes it", id="link"),
        pytest.param("https://github.com/c-w/ghp-import\n", id="url"),
        pytest.param(
            "On Windows: ``ghp-import -n -p docs\\_build\\html``.", id="inline-command"
        ),
        pytest.param("uvx ghp-import@latest -n docs/_build/html", id="uvx-version"),
        pytest.param("python -m ghp_import -n docs/_build/html", id="module"),
        pytest.param(
            "See https://github.com/c-w/ghp-import for its options.\n",
            id="url-in-sentence",
        ),
        pytest.param(
            "See `ghp-import <https://github.com/c-w/ghp-import>`_ for its options.",
            id="link-with-target",
        ),
        pytest.param(
            "Run ``ghp-import -n -p -f\ndocs/_build/html`` there.", id="wrapped"
        ),
        pytest.param("run: 'ghp-import -n -p docs/_build/html'", id="quoted-command"),
        pytest.param("ghp-import.exe -n docs\\_build\\html", id="exe"),
        pytest.param(
            "Run ``uvx ghp-import -n -p -f\ndocs/_build/html`` there.",
            id="wrapped-uvx",
        ),
        pytest.param(
            "Run ``uvx ghp-import@latest -n -p -f\ndocs/_build/html`` there.",
            id="wrapped-uvx-version",
        ),
        pytest.param(
            "Run ``python -m ghp_import -n -p -f\ndocs/_build/html`` there.",
            id="wrapped-module",
        ),
        pytest.param(
            "run: 'uvx ghp-import -n -p -f\n  docs/_build/html'\n",
            id="wrapped-quoted-uvx",
        ),
        pytest.param(
            "```console\nghp-import -n -p -f docs/_build/html\n"
            "git log -1 gh-pages\n```",
            id="fence-line-after",
        ),
        pytest.param(
            "```bat\ncall .\\make.bat html\nghp-import -n -p -f docs\\_build\\html\n"
            "set SPHINXOPTS=\n```\n",
            id="fence-bat",
        ),
        pytest.param(
            "Run :code:`ghp-import -n -p -f\ndocs/_build/html` there.", id="code-role"
        ),
        pytest.param('commands = ["ghp-import -n -p docs/_build/html"]', id="list"),
        pytest.param('run(cmd="ghp-import -n -p docs/_build/html")', id="keyword"),
        pytest.param(
            '$env:SPHINXOPTS = ""\nghp-import -n -p docs\\_build\\html\n'
            'Write-Host "done"\n',
            id="empty-string-before",
        ),
        pytest.param(
            "``ghp-import``'s option ``-n``: run ``ghp-import -n -p -f\n"
            "docs/_build/html`` there.",
            id="possessive",
        ),
        pytest.param(
            "run: 'sh -c \"ghp-import -n -p -f docs/_build/html\"; echo done'",
            id="nested",
        ),
        pytest.param(
            'subprocess.run(r"ghp-import -n -p docs\\_build\\html", check=True)',
            id="prefix",
        ),
        pytest.param(
            "- ```console\n  ghp-import -n -p -f docs/_build/html\n"
            "  git log -1 gh-pages\n  ```\n",
            id="fence-list",
        ),
        pytest.param(
            "1. Publish:\n\n   ```console\n   ghp-import -n -p -f docs/_build/html\n"
            "   git log -1 gh-pages\n   ```\n",
            id="fence-indented",
        ),
    ],
)
def test_a_ghp_import_command_that_keeps_the_rule_passes(text):
    assert ghp_import_problems_in(text) == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("ghp-import -n -p docs/_build", "HTML folder", id="build"),
        pytest.param("ghp-import -n docs\\_build", "HTML folder", id="windows"),
        pytest.param(
            "ghp-import -n docs/_build/doctrees", "HTML folder", id="doctrees"
        ),
        pytest.param("ghp-import -n -p", "HTML folder", id="no-folder"),
        pytest.param("ghp-import -n -b _build/html", "HTML folder", id="value"),
        pytest.param("ghp-import -p -f docs/_build/html", "give -n", id="no-n"),
        pytest.param("ghp-import -c x.org docs/_build/html", "give -n", id="cname"),
        pytest.param(
            "On Windows: ``ghp-import -p -f docs\\_build``.",
            "HTML folder",
            id="inline-literal",
        ),
        pytest.param(
            "Run `ghp-import -p -f docs/_build`.", "HTML folder", id="inline-markdown"
        ),
        pytest.param(
            "uvx ghp-import@latest -p -f docs/_build", "HTML folder", id="uvx-version"
        ),
        pytest.param(
            ".venv/bin/ghp-import -p -f docs/_build", "HTML folder", id="environment"
        ),
        pytest.param(
            ".venv\\Scripts\\ghp-import -n docs\\_build", "HTML folder", id="scripts"
        ),
        pytest.param(
            "python -m ghp_import -p -f docs/_build", "HTML folder", id="module"
        ),
        pytest.param("ghp-import.exe -p -f docs\\_build", "HTML folder", id="exe"),
        pytest.param(
            "run: 'ghp-import -p -f docs/_build'", "HTML folder", id="quoted-command"
        ),
        pytest.param(
            "Run ``ghp-import -p -f\ndocs/_build`` there.", "HTML folder", id="wrapped"
        ),
        pytest.param(
            "Run ``ghp-import -n -p\n\ndocs/_build/html``.",
            "HTML folder",
            id="unclosed",
        ),
        pytest.param(
            "Run ``uvx ghp-import -p -f\ndocs/_build`` there.",
            "HTML folder",
            id="wrapped-uvx",
        ),
        pytest.param(
            "The ``foo`` step: ghp-import -n -p\ndocs/_build/html`` x",
            "HTML folder",
            id="closing-quote",
        ),
        pytest.param(
            "Don't run ghp-import -n -p\ndocs/_build/html'.",
            "HTML folder",
            id="apostrophe",
        ),
        pytest.param(
            "```console\n$ ghp-import -n -p -f docs/_build\n$ ls docs/_build/html\n```",
            "HTML folder",
            id="fence",
        ),
        pytest.param(
            "A ``literal\n\nghp-import -n -p\ndocs/_build/html`` here.",
            "HTML folder",
            id="earlier-paragraph",
        ),
        pytest.param(
            "run: 'sh -c \"ghp-import -n -p -f docs/_build\"; ls docs/_build/html'",
            "HTML folder",
            id="nested",
        ),
        pytest.param(
            "A 'step\n~~~console\nghp-import -n -p -f docs/_build\n"
            "ls docs/_build/html'\n~~~",
            "HTML folder",
            id="tilde-fence",
        ),
        pytest.param(
            "Run ``ghp-import -n -p\n  \ndocs/_build/html``.",
            "HTML folder",
            id="unclosed-spaces",
        ),
    ],
)
def test_a_ghp_import_command_that_breaks_the_rule_fails(text, message):
    (found,) = ghp_import_problems_in(text)
    assert message in found
