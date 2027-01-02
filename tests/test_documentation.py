"""The documentation in ``docs/`` builds without a warning (decision 31)."""

import json
import re
import shutil
import textwrap
from pathlib import Path

import pytest

from sphinxcontrib.matlab import config, file_type_list

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("parallel", [0, 2])
def test_the_docs_build_without_warnings(make_app, tmp_path, parallel):
    # A copy, so the build writes nothing into the checkout.
    shutil.copytree(
        ROOT / "docs", tmp_path / "docs", ignore=shutil.ignore_patterns("_build")
    )
    app = make_app(srcdir=tmp_path / "docs", freshenv=True, parallel=parallel)
    app.build(force_all=True)
    assert app.config.nitpicky
    assert app.warning.getvalue() == ""
    assert (app.outdir / "developer-guide" / "architecture.html").is_file()
    # The hover tips: one for each term of the glossary page, which a page
    # loads and a link of the page finds by its target.
    glossary = (app.outdir / "reference" / "glossary.html").read_text("utf-8")
    tips = glossary_tips(app.outdir)
    assert len(tips) == glossary.count('<dt id="term-') > 30
    target = "reference/glossary.html#term-signature"
    assert tips[target].startswith('<p class="glossary-tip-term">signature</p>')
    primer = (app.outdir / "getting-started" / "sphinx-primer.html").read_text("utf-8")
    assert f'href="../{target}"' in primer
    assert 'src="../_static/glossary-tips.js?' in primer
    assert 'href="../_static/glossary-tips.css?' in primer
    # A term's own link, which the script gives no tip, by its class.
    assert (
        '<dt id="term-signature">signature<a class="headerlink" href="#term-signature"'
    ) in glossary
    assert 'querySelectorAll("a[href]:not(.headerlink)")' in tips_script(app.outdir)
    # A live example: the MATLAB code, the snippet's source, then the sample
    # project's classes that it describes.
    page = (app.outdir / "user-guide" / "auto-directives.html").read_text("utf-8")
    code = re.search(
        r'<span class="caption-text">docs/src/\+shapes/Circle\.m</span>'
        r'(?:(?!</pre>).)*<span class="n">Tag</span>'
        r'(?:(?!</pre>).)*<span class="nf">check</span>',
        page,
        re.DOTALL,
    )
    assert code
    source = re.search(
        r'<div class="highlight-rst[^"]*"><div class="highlight"><pre>'
        r"(?:(?!</pre>).)*shapes\.Circle",
        page,
        re.DOTALL,
    )
    assert source
    assert code.end() < source.start()
    assert source.end() < page.index('id="mat-/+shapes/Shape.m"')
    assert page.index('id="mat-/+shapes/Shape.m"') < page.index(
        'id="mat-/+shapes/Circle.m"'
    )


def tips_script(outdir):
    """Return ``glossary-tips.js`` of a build."""
    return (outdir / "_static" / "glossary-tips.js").read_text("utf-8")


def glossary_tips(outdir):
    """Return the tips that ``glossary-tips.js`` of a build hands its script."""
    call = re.search(r"\nglossaryTips\((.*)\);\n\Z", tips_script(outdir))
    assert call
    return json.loads(call[1])


def test_the_hover_tips_find_their_terms_in_dirhtml(make_app, tmp_path):
    # dirhtml gives each page a folder, and the tips its target URIs.
    shutil.copytree(
        ROOT / "docs", tmp_path / "docs", ignore=shutil.ignore_patterns("_build")
    )
    app = make_app("dirhtml", srcdir=tmp_path / "docs", freshenv=True)
    app.build(force_all=True)
    assert app.warning.getvalue() == ""
    target = "reference/glossary/#term-signature"
    assert target in glossary_tips(app.outdir)
    primer = app.outdir / "getting-started" / "sphinx-primer" / "index.html"
    assert f'href="../../{target}"' in primer.read_text("utf-8")


def tips_project(srcdir, definition):
    """Write a project with the tips extension: a glossary and a page."""
    srcdir.mkdir()
    (srcdir / "conf.py").write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(ROOT / 'docs' / '_ext')!r})\n"
        'extensions = ["glossary_tips"]\n'
        "nitpicky = True\n",
        encoding="utf-8",
    )
    (srcdir / "index.rst").write_text(
        "Title\n=====\n\n.. toctree::\n\n   glossary\n   other\n\nSee :term:`first`.\n",
        encoding="utf-8",
    )
    # In no toctree of its own, so a build writes it only when it must.
    (srcdir / "other.rst").write_text(
        "Other\n=====\n\nSee :term:`first`.\n", encoding="utf-8"
    )
    (srcdir / "glossary.rst").write_text(
        "Glossary\n========\n\n.. glossary::\n\n"
        f"   first\n      {definition}\n\n"
        "   second\n"
        "      Like :term:`first`, :index:`an entry <pair: a; b>` and"
        " `a link <https://www.sphinx-doc.org>`_.\n\n"
        "      .. _a-label:\n\n"
        "      The last line.\n",
        encoding="utf-8",
    )


def loaded_script(page):
    """Return the ``?v=`` of the tips script that a page loads, or None."""
    found = re.search(r'glossary-tips\.js\?v=(\w+)"', page.read_text("utf-8"))
    return found and found[1]


@pytest.mark.parametrize(
    ("builder", "page", "target"),
    [
        ("html", "index.html", "glossary.html#term-second"),
        ("dirhtml", "index.html", "glossary/#term-second"),
        # Its target URIs are anchors of one page: no tips.
        ("singlehtml", "index.html", None),
        ("text", "index.txt", None),
    ],
)
def test_the_hover_tips_are_text_for_html_and_dirhtml(
    make_app, tmp_path, builder, page, target
):
    tips_project(tmp_path / "src", "The first term.")
    app = make_app(builder, srcdir=tmp_path / "src", freshenv=True)
    app.build(force_all=True)
    assert app.warning.getvalue() == ""
    if target is None:
        assert not (app.outdir / "_static" / "glossary-tips.js").exists()
        assert "glossary-tips" not in (app.outdir / page).read_text("utf-8")
        return
    assert loaded_script(app.outdir / page)
    tip = glossary_tips(app.outdir)[target]
    # The links are text, the index entry and the targets are gone.
    assert tip == (
        '<p class="glossary-tip-term">second</p>\n'
        '<p>Like <span><span class="xref std std-term">first</span></span>,'
        " an entry and <span>a link</span>.</p>\n"
        "<p>The last line.</p>\n"
    )


def test_the_pages_load_the_tips_of_the_last_build(make_app, tmp_path):
    # A changed definition changes the script, so every page that loads it
    # is written again, with the script's new checksum: a page written before
    # keeps the old one, and a browser the old script that it cached.
    tips_project(tmp_path / "src", "The first term.")
    app = make_app(srcdir=tmp_path / "src", freshenv=True)
    app.build()
    page = app.outdir / "other.html"
    page.write_text("written before", encoding="utf-8")
    glossary = tmp_path / "src" / "glossary.rst"
    text = glossary.read_text("utf-8")
    glossary.write_text(text.replace("The first", "NEW"), "utf-8")
    app = make_app(srcdir=tmp_path / "src")
    app.build()
    assert "NEW term." in glossary_tips(app.outdir)["glossary.html#term-first"]
    assert loaded_script(page)
    # With the tips unchanged, the build writes no page.
    page.write_text("written before", encoding="utf-8")
    app = make_app(srcdir=tmp_path / "src")
    app.build()
    assert "no targets are out of date" in app.status.getvalue()
    assert page.read_text("utf-8") == "written before"


def test_a_broken_link_of_a_definition_warns_once(make_app, tmp_path):
    # The tips resolve a copy of the glossary page, and keep quiet about it.
    tips_project(tmp_path / "src", "See :term:`no such term`.")
    app = make_app(srcdir=tmp_path / "src", freshenv=True)
    app.build(force_all=True)
    assert app.warning.getvalue().count("term not in glossary") == 1


def test_the_configuration_page_documents_every_value_of_the_core():
    # The page and the config table list the same values, in one order, with
    # the same defaults; the removed names are in its table of removed values.
    page = (ROOT / "docs" / "reference" / "configuration.rst").read_text(
        encoding="utf-8"
    )
    documented = re.findall(r"^\.\. confval:: (\S+)$", page, re.MULTILINE)
    rows = config.table(file_type_list.file_types())
    assert documented == list(rows.names())
    # Each directive's block: its line and the blank or indented lines after.
    blocks = dict(
        re.findall(r"^\.\. confval:: (\S+)\n((?:(?:   .*)?\n)*)", page, re.MULTILINE)
    )
    for row in rows.rows:
        block = blocks[row.name]
        if row.name == "matlab_external_names":
            # Too long for the line; the block shows it in a code block.
            assert isinstance(row.default, list)
            for expression in row.default:
                assert f'r"{expression}"' in block, row.name
        else:
            default = repr(row.default).replace("'", '"')
            assert f"   :default: ``{default}``" in block, row.name
    for name in config.REMOVED:
        assert f"   * - ``{name}``" in page, name


def test_the_export_of_the_docs_is_the_one_that_was_run():
    # matlab-checks-21.md records what MATLAB printed for this code.
    record = (ROOT / "tests/matlab_runs/matlab-checks-21.md").read_text("utf-8")
    assert f"```matlab\n{config.EXPORT}```\n" in record
    page = (ROOT / "docs/user-guide/search-path.rst").read_text("utf-8")
    assert textwrap.indent(config.EXPORT, "   ") in page


def test_the_docs_write_uv_run_with_the_group_of_the_package():
    # quickstart puts the package into the group docs, which a bare uv run
    # does not install: after the next uv sync or in a clone, it is gone.
    bare = []
    for page in sorted((ROOT / "docs").rglob("*.rst")):
        text = page.read_text(encoding="utf-8")
        for match in re.finditer(
            r"uv\s+run(?!\s+--(?:group\s+docs|no-project)\b)", text
        ):
            line = text.count("\n", 0, match.start()) + 1
            bare.append(f"{page.relative_to(ROOT).as_posix()}:{line}")
    # The FAQ names the command before it says what to write.
    assert bare == ["docs/user-guide/faq.rst:37"]


@pytest.mark.parametrize(
    "encoding",
    [
        "utf-8",
        # As Out-File -Encoding utf8 of Windows PowerShell 5.1 writes it.
        pytest.param("utf-8-sig", id="byte-order-mark"),
    ],
)
def test_the_docs_read_a_long_list_from_a_file(tmp_path, encoding):
    page = (ROOT / "docs/user-guide/search-path.rst").read_text("utf-8")
    code = textwrap.dedent(page.rpartition(".. code-block:: python\n")[2])
    printed = '    "/",\n    "/a, b/",\n\n    "/caf\u00e9/",\n'
    (tmp_path / "search_path.txt").write_text(printed, encoding)
    values = {"__file__": str(tmp_path / "conf.py")}
    exec(code, values)
    assert values["matlab_src_search_path"] == ["/", "/a, b/", "/caf\u00e9/"]


# The id of an issue file's feature, where it is not the feature's name.
ISSUE_IDS = {"characterization": "chf"}


def issue_id(path):
    """Return the id of ``.scratch/<feature>/issues/NN-*.md``: ``chf-NN``."""
    feature = path.parent.parent.name
    number = re.findall(r"^\d*", path.name)[0]
    return f"{ISSUE_IDS.get(feature, feature)}-{number}"


def is_open_known_issue(path):
    """Whether the header says ``Known issue: yes`` and not ``Status: done``."""
    header = path.read_text(encoding="utf-8").split("\n## ", 1)[0]
    marked = re.search(r"^Known issue: yes$", header, re.MULTILINE)
    return bool(marked) and not re.search(r"^Status: done$", header, re.MULTILINE)


def test_the_known_issues_page_has_an_entry_for_each_open_known_issue():
    page = (ROOT / "docs" / "reference" / "known-issues.rst").read_text(
        encoding="utf-8"
    )
    entries = re.findall(r"^\.\. _known-issue-(\S+):$", page, re.MULTILINE)
    issues = {path: issue_id(path) for path in ROOT.glob(".scratch/*/issues/*.md")}
    known = {each for path, each in issues.items() if is_open_known_issue(path)}
    assert set(entries) == known


# The two glossaries: GLOSSARY.md for the people who work on the package, the
# glossary page of the docs for users. For a word that both define,
# GLOSSARY.md is the authority, and the page never says otherwise.
GLOSSARY = ROOT / "GLOSSARY.md"
GLOSSARY_PAGE = ROOT / "docs" / "reference" / "glossary.rst"

# The words that both define. A word added to both fails the test below until
# it is added here, which is the moment to read the two definitions side by
# side.
IN_BOTH = (
    "API page",
    "configuration directory",
    "help text",
    "MATLAB name",
    "object",
    "path reference",
    "project root",
    "search path",
    "sidecar doc",
    "signature",
    "Sphinx source directory",
)

# The words of an _Avoid_ list of GLOSSARY.md that the glossary page uses, as
# the text around them, each with its reason. Every other page is left out:
# words such as "entry", "module" and "kind" are common there in other senses.
AVOID_EXCEPTIONS = {
    # The defined word holds Sphinx's word, with "Sphinx" in front.
    "Sphinx source directory": "the word that GLOSSARY.md defines",
    "which Sphinx calls the source directory": (
        "Sphinx's own name for the Sphinx source directory"
    ),
    # GLOSSARY.md avoids "extension" for a file type; the page uses Sphinx's
    # word, for a package that adds to Sphinx.
    "this extension": "the package itself, an extension in Sphinx's sense",
    "Sphinx extension": "an extension in Sphinx's sense",
    "``extensions``": "the setting of conf.py",
    # Sphinx loads an extension as a module, and many are one module only,
    # such as sphinx.ext.githubpages; GLOSSARY.md avoids "module" for a plain
    # folder and a namespace.
    "extension A Python package or module that adds to what Sphinx does": (
        "the page's own word for an extension in Sphinx's sense, a module of Python"
    ),
    "Python package": (
        "a package of Python; GLOSSARY.md avoids the word for a namespace"
    ),
    # GLOSSARY.md avoids "option" for a name-value argument; the page uses it
    # for an option of a command line and of a directive.
    "its ``--conf-dir`` option": "an option of sphinx-build's command line",
    "can take options and content": "the options of a directive, in Sphinx's sense",
    "version's copy": (
        "the folder that sphinx-multiversion builds a version in, as the page on "
        "projects and versions calls it; GLOSSARY.md avoids the word for a full "
        "description"
    ),
}


def glossary_terms(text):
    """Return the terms of GLOSSARY.md: its ``**Term**:`` lines."""
    return re.findall(r"^\*\*(.+?)\*\*:$", text, re.MULTILINE)


def glossary_page_terms(text):
    """Return the terms of the ``glossary`` directive, aliases included."""
    body = text.split(".. glossary::\n", 1)[1]
    terms = []
    for line in body.splitlines():
        if line and not line.startswith(" "):
            break  # The directive's block ends.
        if re.match(r"   \S", line) and not line.startswith("   :"):
            terms.append(line.strip())
    return terms


def overlap_faults(glossary, page, listed):
    """Return what keeps the words in both from being exactly ``listed``."""
    in_both = {term.casefold() for term in glossary_terms(glossary)} & {
        term.casefold() for term in glossary_page_terms(page)
    }
    expected = {term.casefold() for term in listed}
    return [f"in both, not listed: {term}" for term in sorted(in_both - expected)] + [
        f"listed, not in both: {term}" for term in sorted(expected - in_both)
    ]


def avoid_words(glossary):
    """Return the words of the _Avoid_ lists, without their notes in ()."""
    words = set()
    for line in re.findall(r"^_Avoid_: (.*)$", glossary, re.MULTILINE):
        # A comma inside a note in parentheses separates no words.
        for item in re.split(r",(?![^()]*\))", line):
            words.add(re.sub(r"\(.*\)", "", item).strip().strip("`"))
    return words


def phrase(text):
    """Return a pattern of ``text`` as whole words, over line breaks too.

    The last word may be plural: "entries" is "entry", "modules" "module",
    "classes" "class" and "displays" "display".
    """
    words = [re.escape(word) for word in text.split()]
    # A "y" after a consonant becomes "ies"; after a vowel it takes "s".
    if re.search(r"[^\W_aeiou]y$", words[-1], re.IGNORECASE):
        words[-1] = words[-1][:-1] + "(?:y|ies)"
    else:
        words[-1] += "(?:e?s)?"
    pattern = r"\s+".join(words)
    return re.compile(rf"(?<![\w-]){pattern}(?![\w-])", re.IGNORECASE)


def avoided_words_on(page, glossary, exceptions):
    """Return the _Avoid_ words that ``page`` uses outside its exceptions."""
    for text in exceptions:
        page = phrase(text).sub(" ", page)
    return sorted(
        (word for word in avoid_words(glossary) if phrase(word).search(page)),
        key=str.casefold,
    )


def test_the_glossaries_define_the_listed_words_in_both():
    glossary = GLOSSARY.read_text(encoding="utf-8")
    page = GLOSSARY_PAGE.read_text(encoding="utf-8")
    assert overlap_faults(glossary, page, IN_BOTH) == []


GLOSSARY_TEXT = "**Signature**:\nThe outputs.\n\n**Lookup**:\nFinding.\n"
GLOSSARY_PAGE_TEXT = """\
.. glossary::
   :sorted:

   reStructuredText
   reST
      The format.

   signature
      The outputs.

Text after the directive.

   lookup
"""


@pytest.mark.parametrize(
    ("glossary", "page", "faults"),
    [
        pytest.param(GLOSSARY_TEXT, GLOSSARY_PAGE_TEXT, [], id="as-listed"),
        pytest.param(
            GLOSSARY_TEXT + "\n**Role**:\nMarkup.\n",
            GLOSSARY_PAGE_TEXT.replace("   signature\n", "   role\n   signature\n"),
            ["in both, not listed: role"],
            id="a-word-added-to-both",
        ),
        pytest.param(
            GLOSSARY_TEXT + "\n**reST**:\nThe format.\n",
            GLOSSARY_PAGE_TEXT,
            ["in both, not listed: rest"],
            id="an-alias-of-the-page",
        ),
        pytest.param(
            GLOSSARY_TEXT.replace("**Signature**:", "**Signatures**:"),
            GLOSSARY_PAGE_TEXT,
            ["listed, not in both: signature"],
            id="a-listed-word-leaves-glossary-md",
        ),
        pytest.param(
            GLOSSARY_TEXT,
            GLOSSARY_PAGE_TEXT.replace("   signature\n", ""),
            ["listed, not in both: signature"],
            id="a-listed-word-leaves-the-page",
        ),
    ],
)
def test_the_overlap_of_the_glossaries_is_held(glossary, page, faults):
    assert overlap_faults(glossary, page, ["Signature"]) == faults


def test_the_terms_of_the_page_are_those_of_its_directive():
    # Not its option, and not "lookup" after the end of the directive.
    terms = glossary_page_terms(GLOSSARY_PAGE_TEXT)
    assert terms == ["reStructuredText", "reST", "signature"]


def test_the_glossary_page_uses_no_word_that_glossary_md_avoids():
    glossary = GLOSSARY.read_text(encoding="utf-8")
    page = GLOSSARY_PAGE.read_text(encoding="utf-8")
    assert avoided_words_on(page, glossary, AVOID_EXCEPTIONS) == []
    for text in AVOID_EXCEPTIONS:
        # An exception that the page no longer uses goes.
        assert phrase(text).search(page), text
    # The exceptions pass the word only in the sense that they name.
    other_sense = "A file of another extension, such as .mlx."
    assert avoided_words_on(other_sense, glossary, AVOID_EXCEPTIONS) == ["extension"]


@pytest.mark.parametrize(
    "text", [pytest.param(text, id=reason) for text, reason in AVOID_EXCEPTIONS.items()]
)
def test_an_exception_passes_an_avoided_word(text):
    glossary = GLOSSARY.read_text(encoding="utf-8")
    page = f"Text {text} text."
    assert avoided_words_on(page, glossary, {}) != []
    assert avoided_words_on(page, glossary, AVOID_EXCEPTIONS) == []


AVOIDING = """\
**Plain folder**:
A folder.
_Avoid_: module, source directory

**Attribute**:
A value.
_Avoid_: modifier, flag (what a page shows of one)

**Object**:
Anything.
_Avoid_: entity, entry

**Documenter**:
What writes.
_Avoid_: autodocumenter (Sphinx's registry, which the package does not use)

**Project root**:
The folder.
_Avoid_: `matlab_src_dir`

**Superclass**:
A class.
_Avoid_: parent class, display, QUERY
"""


@pytest.mark.parametrize(
    ("page", "found"),
    [
        pytest.param("A module of Python.", ["module"], id="a-word"),
        pytest.param("Two modules.", ["module"], id="a-plural"),
        pytest.param("Two entries.", ["entry"], id="a-plural-in-ies"),
        pytest.param("Two parent classes.", ["parent class"], id="a-plural-in-es"),
        pytest.param("Two displays.", ["display"], id="a-plural-of-a-vowel-and-y"),
        pytest.param("Two queries.", ["QUERY"], id="a-plural-in-ies-of-capitals"),
        pytest.param("The Source\n   Directory.", ["source directory"], id="case"),
        pytest.param("A flag.", ["flag"], id="a-word-with-a-note"),
        pytest.param("An autodocumenter.", ["autodocumenter"], id="a-comma-in-a-note"),
        pytest.param("Set ``matlab_src_dir``.", ["matlab_src_dir"], id="code"),
        pytest.param(
            "A submodule, a modifier-free flagship of the entryway.",
            [],
            id="inside-other-words",
        ),
        pytest.param("which the package does not use", [], id="not-a-note"),
        pytest.param("A non-module file.", [], id="after-a-hyphen"),
    ],
)
def test_an_avoided_word_is_found_on_the_page(page, found):
    assert avoided_words_on(page, AVOIDING, {}) == found
