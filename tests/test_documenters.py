"""``documenters``: the auto directives of files, by the spec.

The builds use a ``conf.py`` whose own ``setup`` calls ``extension.setup_with``
with ``.m``, the made-up file type of the test suite (``toy_file_type``) and
its page part (``toy_pages``), so the toy's documenter is run as a file type's
would be. The tables call ``read_options``, ``split_argument``,
``select_members`` and ``auto_directives`` on their own.
"""

import inspect
import re
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Any, cast

import pytest
import toy_pages
from docutils.statemachine import StringList
from sphinx import addnodes
from sphinx.ext.autodoc import ALL, EMPTY, Options
from toy_file_type import GADGET, PART, Gadget, Part, Toy

from sphinxcontrib.matlab import class_documenters, documenters, extension
from sphinxcontrib.matlab.documenters import (
    BASE_OPTIONS,
    MEMBER_OPTIONS,
    Auto,
    FileDocumenter,
    FunctionDocumenter,
    MatDocumenter,
    ScriptDocumenter,
    Subject,
    auto_directives,
    parse_result,
    read_options,
    select_members,
    split_argument,
)
from sphinxcontrib.matlab.domain import SplitSignature
from sphinxcontrib.matlab.embedded import Origin
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.index import FileRecord, Stamp
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    DATA,
    FUNCTION,
    METHOD,
    SCRIPT,
    Attributes,
    FileObject,
    FunctionObject,
    Method,
    Object,
    ObjectType,
    Property,
    ScriptObject,
)
from sphinxcontrib.matlab.naming import ROOT

TESTS = str(Path(__file__).resolve().parent)

ROOT_SET = """\
matlab_src_code_project_root = 'code'
matlab_src_search_path = every_folder('code')
"""

CONF = """\
import sys
sys.path.insert(0, {tests!r})
from project_folders import every_folder
from sphinxcontrib.matlab import extension
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
import toy_pages
import test_documenters
{root}
FILE_TYPES = FileTypes(
    [MFileType(), test_documenters.{toy}(), test_documenters.Notes()]
)
{extra}
def setup(app):
    test_documenters.probe(app)
    return extension.setup_with(
        app,
        FILE_TYPES,
        (*extension.pages(), toy_pages.PAGES, test_documenters.SPARE_PAGES),
    )
"""

PROJECT = {
    "greet.m": (
        "function out = greet(name, times)\n"
        "% GREET Say hello.\n"
        "%\n"
        "%   It says hello *times* times.\n"
        "out = name;\n"
        "end\n"
    ),
    "plain.m": "function plain\n% PLAIN Has no inputs.\nend\n",
    "signed.m": (
        "function signed(a)\n"
        "% [z] = signed(x, y)\n"
        "%\n"
        "%\n"
        "% SIGNED Its first line is a signature.\n"
        "end\n"
    ),
    "over.m": "function z = over(varargin)\n% over (overloaded)\nend\n",
    "both.m": "function [total, count] = both(x, y)\n% BOTH.\nend\n",
    "commas.m": (
        "function out = commas(d)\n"
        """% commas(d=",", x={1,2}, y='a[1]'[, z])\n"""
        "% COMMAS.\nend\n"
    ),
    "one.m": "function [r] = one(x)\n% ONE.\nend\n",
    "every.m": "function varargout = every(varargin)\n% EVERY.\nend\n",
    "source.m": "function r = source\n% source\n% SOURCE.\nend\n",
    "empty.m": "function [] = empty(x)\n% EMPTY.\nend\n",
    "broken.m": (
        "function broken\n% BROKEN Its help has a problem.\n%\n"
        "%   An `unclosed role.\nend\n"
    ),
    "runme.m": "% RUNME A script.\nx = 1;\n",
    "napo.m": (
        "function napo(x, y)\n"
        "% NAPO Two arguments and two errors.\n"
        "%\n"
        "% Args:\n"
        "%     x: see ta_.\n"
        "%     y: see tb_.\n"
        "%\n"
        "% Raises:\n"
        "%     ErrA: see tc_.\n"
        "%     ErrB: see td_.\n"
        "end\n"
    ),
    "alpha/twin.m": "function twin\n% TWIN in alpha.\nend\n",
    "beta/twin.m": "function twin\n% TWIN in beta.\nend\n",
    "box.toy": (
        "gadget\nA box, see :mat:func:`greet`.\n\nSee also Lid, greet.\n"
        "- Lid\n- Hinge\n+ Spare\n"
    ),
    "blue.toy": "gadget\nA blue box.\n- Lid\n",
    "notes.toy": "not a gadget\n",
    "readme.note": "note\nA note.\n",
    "empty.note": "note\n",
    " lead/f.m": "function f\n% F in a folder with a space before its name.\nend\n",
}


# --- A file type with two member types of one object class -----------------

SPARE = ObjectType(
    "spare", Part, "spare", "spare", "", "spare", "spares", "%s (%s)", member=True
)


class SpareToy(Toy):
    """`Toy`, whose lines that start with ``+`` are spares: a second member type."""

    object_types = (GADGET, PART, SPARE, FUNCTION)

    def parse(self, file, classified, settings):
        """Parse as `Toy` does, then make the ``+`` lines spares."""
        parsed = super().parse(file, classified, settings)
        gadget = cast(Gadget, parsed.object)
        lines = file.path.read_text(encoding="utf-8").splitlines()
        spares = tuple(
            Part(object_type=SPARE, key=line[1:].strip(), line=number)
            for number, line in enumerate(lines, 1)
            if line.startswith("+")
        )
        return type(parsed)(
            Gadget(
                object_type=GADGET,
                help_text=gadget.help_text,
                help_line=gadget.help_line,
                line=gadget.line,
                members=(*gadget.members, *spares),
                colour=gadget.colour,
            )
        )


class SpareDocumenter(MatDocumenter):
    """A documenter of a type that is a member type of `Part` too: none of its own."""

    object_class = Part
    autos = (Auto("autospare", (SPARE,)),)


SPARE_PAGES = documenters.Pages(())


# --- A file type whose object class is FileObject ---------------------------

NOTE = ObjectType(
    "note", FileObject, "note", "note", "Notes", "note", "notes", "%s (note in %s)"
)


class Notes(Toy):
    """``.note`` files: help text only, documented by `FileDocumenter`."""

    extensions = (".note",)
    object_types = (NOTE,)
    member_separator = "/"
    settings = ()

    def classify(self, file, settings):
        """Return `NOTE`."""
        from sphinxcontrib.matlab.filetype import Classified

        return Classified(NOTE)

    def parse(self, file, classified, settings):
        """Return a note whose help text is the lines after the first."""
        from sphinxcontrib.matlab.filetype import ParsedFile

        lines = file.path.read_text(encoding="utf-8").splitlines()[1:]
        return ParsedFile(
            FileObject(
                object_type=NOTE,
                help_text="\n".join(lines),
                help_line=2 if lines else None,
                line=1,
            )
        )


# --- A probe: a documenter without a subject --------------------------------

SEEN: dict[str, Any] = {}


def probe(app) -> None:
    """Register ``probe-bare``: a documenter without a subject writes one line."""
    from docutils.parsers.rst import directives as rst_directives
    from sphinx.ext.autodoc.directive import DocumenterBridge
    from sphinx.util.docutils import SphinxDirective

    class Bare(SphinxDirective):
        has_content = False

        def run(self):
            bridge = DocumenterBridge(
                self.env,
                self.state.document.reporter,
                Options(),
                self.lineno,
                self.state,
            )
            documenter = MatDocumenter(bridge, None, None, place=self.get_source_info())
            documenter.write("A line of a documenter without a subject.")
            documenter.warn("directive", "a warning of a documenter")
            SEEN["bare"] = list(
                zip(bridge.result.data, bridge.result.items, strict=True)
            )
            SEEN["empty"] = parse_result(self, StringList(), Origin(Path("x")))
            return []

    del rst_directives
    app.add_directive("probe-bare", Bare)


def write(
    source: Path,
    page: str,
    *,
    extra: str = "",
    root: bool = True,
    toy: str = "SpareToy",
) -> None:
    """Write the project in ``source/code``, a conf.py and ``index.rst``."""
    for name, text in PROJECT.items():
        target = source / "code" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (source / "index.rst").write_text(f"Title\n=====\n\n{page}", encoding="utf-8")
    (source / "conf.py").write_text(
        CONF.format(
            tests=TESTS,
            root=ROOT_SET if root else "",
            toy=toy,
            extra=extra,
        ),
        encoding="utf-8",
    )


def build(make_app, source: Path, page: str, **kwargs):
    """Build ``page`` and return the application."""
    builder = kwargs.pop("builder", "html")
    write(source, page, **kwargs)
    app = make_app(builder, srcdir=source)
    app.build()
    return app


INDEX_STAGE = ("[mat.toy]",)
"""The warnings of the index stage that `PROJECT` always gives."""


def warnings_of(app, source: Path) -> list[str]:
    """Return the warning lines but the index stage's, with the folder as ``<src>``."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
    text = text.replace(source.as_posix(), "<src>").replace(str(source), "<src>")
    return [line for line in text.splitlines() if not line.endswith(INDEX_STAGE)]


def resolved(app, page: str):
    """Return the doctree of a page with its references resolved."""
    resolve = app.env.get_and_resolve_doctree
    tags = (
        {"tags": app.builder.tags}
        if "tags" in inspect.signature(resolve).parameters
        else {}
    )
    return resolve(page, app.builder, **tags)


def doctree(app) -> str:
    """Return the pseudo-XML of the page ``index`` as read."""
    return app.env.get_doctree("index").pformat()


# --- Writing one object -----------------------------------------------------


def test_a_function_is_written_with_its_signature_help_and_content(make_app, tmp_path):
    page = ".. mat:autofunction:: greet\n\n   The content of the directive.\n"
    app = build(make_app, tmp_path, page)
    tree = doctree(app)
    assert warnings_of(app, tmp_path) == []
    assert re.search(r"desc_name[^\n]*\n\s+greet", tree)
    assert [
        p.strip() for p in re.findall(r"desc_parameter [^\n]*\n(\s+\S+)", tree)
    ] == ["name", "times"]
    assert "GREET Say hello." in tree
    assert "times" in tree
    assert "The content of the directive." in tree
    assert tree.index("GREET Say hello.") < tree.index("The content of the directive.")


def test_each_help_line_has_the_source_and_line_of_its_file(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. mat:autofunction:: broken\n")
    code = "<src>/code"
    assert warnings_of(app, tmp_path) == [
        f"{code}/broken.m:docstring of /broken.m:4: WARNING: Inline interpreted text "
        "or phrase reference start-string without end-string. [docutils]"
    ]


def test_a_function_without_inputs_has_no_arguments_but_its_parentheses(
    make_app, tmp_path
):
    app = build(make_app, tmp_path, ".. mat:autofunction:: plain\n")
    tree = doctree(app)
    assert "desc_parameterlist" in tree
    assert "desc_parameter " not in tree


@pytest.mark.parametrize(
    ("page", "extra", "shown", "help"),
    [
        # From the code, as MATLAB's help shows the function line
        # (tests/matlab_runs/matlab-checks-4.md, section 3, and
        # matlab-checks-24.md, section 6).
        (".. mat:autofunction:: both\n", "", "[total, count] = both(x, y)", "BOTH."),
        (".. mat:autofunction:: one\n", "", "[r] = one(x)", "ONE."),
        (
            ".. mat:autofunction:: every\n",
            "",
            "varargout = every(varargin)",
            "EVERY.",
        ),
        (".. mat:autofunction:: plain\n", "", "plain()", "PLAIN"),
        (".. mat:autofunction:: empty\n", "", "empty(x)", "EMPTY."),
        # A signature with arguments is shown as written, with no outputs of the
        # code; outputs alone keep the code's arguments.
        (".. mat:autofunction:: both(x)\n", "", "both(x)", "BOTH."),
        (".. mat:autofunction:: [t, c] = both(x)\n", "", "[t, c] = both(x)", "BOTH."),
        (".. mat:autofunction:: [t c]=both\n", "", "[t, c] = both(x, y)", "BOTH."),
        (".. mat:autofunction:: [] = both\n", "", "both(x, y)", "BOTH."),
        # A help text gives no signature and is shown whole, with or without
        # Sphinx's switch, whatever its first line looks like.
        (".. mat:autofunction:: source\n", "", "r = source()", "source SOURCE."),
        (".. mat:autofunction:: signed\n", "", "signed(a)", "[z] = signed(x, y)"),
        (
            ".. mat:autofunction:: signed\n",
            "autodoc_docstring_signature = True",
            "signed(a)",
            "[z] = signed(x, y)",
        ),
        (".. mat:autofunction:: over\n", "", "z = over(varargin)", "over (overloaded)"),
        (".. mat:autofunction:: commas\n", "", "out = commas(d)", "x={1,2}, y="),
    ],
)
def test_the_signature_comes_from_the_directive_or_the_code(
    make_app, tmp_path, page, extra, shown, help
):
    app = build(make_app, tmp_path, page, extra=extra)
    tree = app.env.get_doctree("index")
    (signature,) = tree.findall(addnodes.desc_signature)
    assert signature.astext() == shown
    assert help in " ".join(tree.astext().split())
    assert warnings_of(app, tmp_path) == []


@pytest.mark.parametrize(
    ("argument", "shown", "message"),
    [
        (
            "autofunction:: both(x) -> t, c",
            "both(x)",
            "'both(x) -> t, c' has a '->', which is no MATLAB; the text after it is "
            "left out. Write the outputs as the function line has them: "
            "[t, c] = both(x)",
        ),
        (
            "autoscript:: runme -> r",
            "runme",
            "'runme -> r' has a '->', which is no MATLAB; the text after it is left "
            "out.",
        ),
        # What follows the = is no name, also when an object has it.
        *(
            (
                f"{auto}:: {written}",
                None,
                f"'{written}': only a function or a method has outputs; write the "
                f"name alone{value}",
            )
            for auto, written, value in (
                ("autoscript", "r = runme", ""),
                ("autoscript", "[] = runme", ""),
                ("autoscript", "runme = 1", ""),
                ("autodata", "runme = 1", ""),
                ("autoclass", "C = 1", ""),
                ("autoattribute", "p = 1", ", and a value with :annotation:"),
            )
        ),
    ],
)
def test_a_signature_that_matlab_does_not_have_warns(
    make_app, tmp_path, argument, shown, message
):
    app = build(make_app, tmp_path, f".. mat:{argument}\n")
    signatures = app.env.get_doctree("index").findall(addnodes.desc_signature)
    assert [s.astext() for s in signatures] == ([] if shown is None else [shown])
    assert warnings_of(app, tmp_path) == [
        f"<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] {message} "
        "[mat.directive]"
    ]


def test_each_entry_napoleon_rewrote_keeps_its_line(make_app, tmp_path):
    # CHF-29 and LOC-4: an unknown target in each entry is at its own line.
    extra = "extensions = ['sphinx.ext.napoleon']"
    app = build(make_app, tmp_path, ".. mat:autofunction:: napo\n", extra=extra)
    found = sorted(
        line for line in warnings_of(app, tmp_path) if "Unknown target" in line
    )
    assert found == sorted(
        f"<src>/code/napo.m:docstring of /napo.m:{line}: ERROR: Unknown target "
        f'name: "{name}". [docutils]'
        for line, name in ((5, "ta"), (6, "tb"), (9, "tc"), (10, "td"))
    )


@pytest.mark.parametrize(
    ("what", "page", "returned", "shown", "warned"),
    [
        ("function", "autofunction:: both", "'out'", "out = both(x)", False),
        ("function", "autofunction:: both", "'a, b'", "[a, b] = both(x)", False),
        ("function", "autofunction:: both", "None", "both(x)", False),
        ("function", "autofunction:: both", "'a cell array'", "both(x)", True),
        # `[]` is no outputs: the handler is given None.
        (
            "function",
            "autofunction:: [] = both",
            "str(rest[-1])",
            "None = both(x)",
            False,
        ),
        ("script", "autoscript:: runme", "'out'", "runme(x)", True),
    ],
)
def test_the_outputs_that_a_handler_returns(
    make_app, tmp_path, what, page, returned, shown, warned
):
    extra = (
        "def _signature(app, what, *rest):\n"
        f"    return ('(x)', {returned}) if what == {what!r} else None\n"
        "_old = setup\n"
        "def setup(app):\n"
        "    metadata = _old(app)\n"
        "    app.connect('autodoc-process-signature', _signature)\n"
        "    return metadata\n"
    )
    write(tmp_path, f".. mat:{page}\n")
    conf = tmp_path / "conf.py"
    conf.write_text(conf.read_text(encoding="utf-8") + extra, encoding="utf-8")
    app = make_app("html", srcdir=tmp_path)
    app.build()
    (signature,) = app.env.get_doctree("index").findall(addnodes.desc_signature)
    assert signature.astext() == shown
    name = page.partition(":: ")[2]
    assert (
        warnings_of(app, tmp_path)
        == [
            f"<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] a handler of "
            f"autodoc-process-signature returned {returned} as the outputs of "
            f"/{name}.m; "
            "only a function or a method has outputs, such as [a, b]. It is left out "
            "[mat.directive]"
        ]
        * warned
    )


def test_the_two_events_may_change_the_signature_and_the_lines(make_app, tmp_path):
    extra = (
        "def _signature(app, what, name, obj, options, args, retann):\n"
        "    return ('(changed)', 'out') if what == 'function' else None\n"
        "def _docstring(app, what, name, obj, options, lines):\n"
        "    lines[:] = ['Replaced.', '', '`unclosed' ]\n"
        "_old = setup\n"
        "def setup(app):\n"
        "    metadata = _old(app)\n"
        "    app.connect('autodoc-process-signature', _signature)\n"
        "    app.connect('autodoc-process-docstring', _docstring)\n"
        "    return metadata\n"
    )
    source = tmp_path
    write(source, ".. mat:autofunction:: greet\n")
    conf = source / "conf.py"
    conf.write_text(conf.read_text(encoding="utf-8") + extra, encoding="utf-8")
    app = make_app("html", srcdir=source)
    app.build()
    tree = doctree(app)
    assert "changed" in tree
    assert "Replaced." in tree
    assert "GREET" not in tree
    code = "<src>/code"
    # The rewritten lines take the lines of the old ones.
    assert warnings_of(app, tmp_path) == [
        f"{code}/greet.m:docstring of /greet.m:4: WARNING: Inline interpreted text "
        "or phrase reference start-string without end-string. [docutils]"
    ]


def test_a_blank_help_text_emits_the_event_with_no_lines(make_app, tmp_path):
    extra = (
        "SEEN = []\n"
        "_old = setup\n"
        "def setup(app):\n"
        "    metadata = _old(app)\n"
        "    app.connect(\n"
        "        'autodoc-process-docstring', lambda *a: SEEN.append(list(a[-1]))\n"
        "    )\n"
        "    return metadata\n"
    )
    write(tmp_path, ".. mat:autonote:: /empty.note\n")
    conf = tmp_path / "conf.py"
    conf.write_text(conf.read_text(encoding="utf-8") + extra, encoding="utf-8")
    app = make_app("html", srcdir=tmp_path)
    app.build()
    assert app.config._raw_config["SEEN"] == [[]]


def test_a_script_is_written_as_a_script_and_as_data(make_app, tmp_path):
    page = ".. mat:autoscript:: runme\n\n.. mat:autodata:: runme\n   :no-index:\n"
    app = build(make_app, tmp_path, page)
    tree = doctree(app)
    assert warnings_of(app, tmp_path) == []
    assert 'desctype="script"' in tree
    assert 'desctype="data"' in tree
    assert tree.count("RUNME A script.") == 2


def test_a_plain_file_is_documented_by_its_own_type(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. mat:autonote:: /readme.note\n")
    tree = doctree(app)
    assert 'desctype="note"' in tree
    assert "A note." in tree


def test_a_path_with_white_space_documents_its_file_and_reads_back(make_app, tmp_path):
    # Finding 5 of the agent review of #380: written as it is, without quotes.
    page = ".. mat:autofunction:: / lead/f.m\n\nSee :mat:func:`/ lead/f.m`.\n"
    app = build(make_app, tmp_path, page)
    assert warnings_of(app, tmp_path) == []
    tree = resolved(app, "index").pformat()
    assert "F in a folder with a space" in tree
    assert 'refid="mat-' in tree


# --- The page part of a file type -------------------------------------------


def test_a_file_types_documenter_writes_its_object_and_its_members(make_app, tmp_path):
    toy_pages.GadgetDocumenter.missing.clear()
    page = (
        ".. mat:autogadget:: /blue.toy\n\n"
        ".. mat:autogadget:: /box.toy\n"
        "   :members: Lid, Hinge, Wheel\n"
        "   :undoc-members:\n"
    )
    app = build(make_app, tmp_path, page, extra="matlab_toy_colour = 'blue'")
    tree = doctree(app)
    assert warnings_of(app, tmp_path) == []
    # The flag of the toy's own directive, the annotation and the lead line.
    assert tree.count("painted ") == 2
    assert tree.count(" blue") >= 2
    assert "*A gadget.*" not in tree
    assert re.search(r"<emphasis>\s+A gadget\.", tree)
    assert 'desctype="part"' in tree
    assert tree.count('desctype="part"') == 2
    assert toy_pages.GadgetDocumenter.missing == ["Wheel"]
    assert toy_pages.SEEN
    # The help of a file type's object links like any.
    assert "greet" in tree


def test_names_in_help_text_link_and_the_page_notes_the_lookup(make_app, tmp_path):
    page = ".. mat:autogadget:: /box.toy\n   :members: Lid\n"
    app = build(make_app, tmp_path, page, extra="matlab_auto_link = 'basic'")
    assert warnings_of(app, tmp_path) == []
    tree = doctree(app)
    assert 'reftarget="/box.toy/Lid"' in tree
    assert 'reftarget="/greet.m"' in tree


def test_a_member_is_found_by_its_reference(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. mat:autopart:: /box.toy/Lid\n")
    assert warnings_of(app, tmp_path) == []
    assert 'desctype="part"' in doctree(app)


def test_no_documenter_is_in_sphinxs_registry(make_app, tmp_path):
    app = build(make_app, tmp_path, "")
    assert not [
        documenter
        for documenter in app.registry.documenters.values()
        if issubclass(documenter, MatDocumenter)
    ]


def test_a_documenter_without_a_subject_writes_at_its_directive(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. probe-bare::\n")
    [(line, (source, offset))] = SEEN["bare"]
    assert line == "A line of a documenter without a subject."
    # Compared as paths: the source is written with the system's separator.
    assert (Path(source), offset) == (tmp_path / "index.rst", 3)
    assert SEEN["empty"] == []
    assert warnings_of(app, tmp_path) == [
        "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] a warning of a "
        "documenter [mat.directive]"
    ]


# --- What find_object warns -------------------------------------------------

NOT_FOUND = (
    "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] don't know which object "
    "to document for {name!r} (use a path reference, a MATLAB name, or a "
    '"mat:currentfolder" directive) [mat.not_found]'
)
NO_PATH = (
    "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] {name!r} names no "
    "object of the project and cannot be the path of one; write a MATLAB name or a "
    "path such as /tools/f.m [mat.directive]"
)


@pytest.mark.parametrize(
    ("page", "message"),
    [
        (".. mat:autofunction:: nothing", NOT_FOUND.format(name="nothing")),
        (".. mat:autopart:: /box.toy/Nope", NOT_FOUND.format(name="/box.toy/Nope")),
        (".. mat:autopart:: /notes.toy", NOT_FOUND.format(name="/notes.toy")),
        (
            ".. mat:autofunction:: runme",
            "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] mat:autofunction "
            "cannot document /runme.m, whose object type is script, not function "
            "[mat.directive]",
        ),
        (
            ".. mat:autoscript:: greet",
            "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] mat:autoscript "
            "cannot document /greet.m, whose object type is function, not script "
            "[mat.directive]",
        ),
        (
            ".. mat:autogadget:: /box.toy/Lid",
            "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] mat:autogadget "
            "cannot document /box.toy/Lid, whose object type is part, not gadget "
            "[mat.directive]",
        ),
        (
            ".. mat:autopart:: /box.toy/Spare",
            "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] mat:autopart "
            "cannot document /box.toy/Spare, whose object type is spare, not part "
            "[mat.directive]",
        ),
        (".. mat:autofunction:: /a//b", NOT_FOUND.format(name="/a//b")),
        # A name and signature that cannot be read is the directive's fault.
        (".. mat:autofunction:: greet(x", NO_PATH.format(name="greet(x")),
        (".. mat:autofunction:: /a.m (x", NO_PATH.format(name="/a.m (x")),
        *(
            (
                f".. mat:autofunction:: {outputs}greet(x)",
                NO_PATH.format(name=f"{outputs}greet").replace(
                    "f.m", "f.m, with outputs as in r = f(x) or [a, b] = f(x)"
                ),
            )
            for outputs in ("[a, b] ", "a, b = ", "~ = ")
        ),
        (
            ".. mat:autoattribute:: C.p = 1",
            NO_PATH.format(name="C.p = 1").replace(
                "f.m", "f.m, and a value with :annotation:"
            ),
        ),
        (".. mat:autoevent:: C.e = 1", NO_PATH.format(name="C.e = 1")),
        # A quotation mark is no part of the notation.
        ('.. mat:autofunction:: "/a.m"', NOT_FOUND.format(name='"/a.m"')),
        # f.m reads as the member m of f too: the path is the hint.
        (
            ".. mat:autofunction:: greet.m",
            "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] 'greet.m' finds "
            "nothing: a MATLAB name holds no / and no file extension, and a path "
            "starts with /, ./ or ../; write /greet.m [mat.not_found]",
        ),
        # The name of a namespace is right, and the directive is not.
        (
            ".. mat:autofunction:: pack",
            "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] mat:autofunction "
            "cannot document /+pack, whose object type is namespace, not function "
            "[mat.directive]",
        ),
        (
            ".. mat:autofunction:: greet\n   :noindex: false",
            "<src>/index.rst:4: ERROR: [sphinxcontrib-matlabdomain] An option to "
            "mat:autofunction is either unknown or has an invalid value: no argument "
            'is allowed; "false" supplied [mat.directive]',
        ),
        (
            ".. mat:autofunction:: greet\n   :bogus:",
            "<src>/index.rst:4: ERROR: [sphinxcontrib-matlabdomain] An option to "
            "mat:autofunction is either unknown or has an invalid value: unknown "
            "option 'bogus' [mat.directive]",
        ),
    ],
)
def test_a_name_that_is_not_one_object_of_the_directives_types_is_a_warning(
    make_app, tmp_path, page, message
):
    for folder in ("+pack", "pack"):
        (tmp_path / "code" / folder).mkdir(parents=True)
        (tmp_path / "code" / folder / "inside.m").write_text("function inside\nend\n")
    app = build(make_app, tmp_path, page + "\n")
    lines = [line for line in warnings_of(app, tmp_path) if "index.rst" in line]
    assert lines == [message]


def test_without_a_project_root_the_warning_names_the_setting(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. mat:autofunction:: greet\n", root=False)
    assert [line for line in warnings_of(app, tmp_path) if "index.rst" in line] == [
        "<src>/index.rst:4: WARNING: [sphinxcontrib-matlabdomain] don't know which "
        "object to document for 'greet': matlab_src_code_project_root is not set, so "
        "the project has no files [mat.not_found]"
    ]


def test_a_file_without_a_classification_is_documented_without_content(
    make_app, tmp_path
):
    app = build(make_app, tmp_path, ".. mat:autogadget:: /notes.toy\n")
    tree = doctree(app)
    assert 'desctype="gadget"' in tree
    assert "not a gadget" not in tree


def test_a_member_of_a_file_without_a_classification_is_not_found(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. mat:autopart:: /notes.toy/Lid\n")
    assert [line for line in warnings_of(app, tmp_path) if "index.rst" in line] == [
        NOT_FOUND.format(name="/notes.toy/Lid")
    ]


def test_the_files_a_page_shows_are_noted_and_one_lookup_each(make_app, tmp_path):
    app = build(make_app, tmp_path, ".. mat:autofunction:: greet\n")
    from sphinxcontrib.matlab import domain

    records = domain.of(app.env).records
    assert [str(reference) for reference in records.rendered["index"]] == ["/greet.m"]
    assert "index" in records.lookups


# --- Options ----------------------------------------------------------------


def config(defaults=None, inherited=False):
    """Return what `read_options` reads of Sphinx's config."""
    return cast(
        Any,
        SimpleNamespace(
            autodoc_default_options=defaults or {}, matlab_inherited_members=inherited
        ),
    )


class Members(MatDocumenter):
    option_spec = MEMBER_OPTIONS  # pyright: ignore[reportAssignmentType] - a mapping


_IM = "inherited-members"


@pytest.mark.parametrize(
    ("defaults", "written", "handed_on", "inherited", "expected"),
    [
        # Defaults: only the documenter's own names, none of False.
        (
            {"members": True, "undoc-members": False, "special-members": True},
            {},
            None,
            False,
            {"members": ALL},
        ),
        ({"exclude-members": "a, b"}, {}, None, False, {"exclude-members": {"a", "b"}}),
        # :no-<option>: removes a default.
        ({"members": True}, {"no-members": None}, None, False, {}),
        # A written value replaces the default; + adds to it.
        ({"members": "a"}, {"members": "b"}, None, False, {"members": ["b"]}),
        ({"members": "a"}, {"members": "+b, a"}, None, False, {"members": ["a", "b"]}),
        (
            {"exclude-members": "a"},
            {"exclude-members": "+b"},
            None,
            False,
            {"exclude-members": {"a", "b"}},
        ),
        ({}, {"members": "+b"}, None, False, {"members": ["b"]}),
        ({"members": True}, {"members": "+b"}, None, False, {"members": ["b"]}),
        ({}, {"exclude-members": None}, None, False, {"exclude-members": EMPTY}),
        # A written value replaces a default that its converter refuses.
        (
            {"member-order": "random"},
            {"member-order": "alphabetical"},
            None,
            False,
            {"member-order": "alphabetical"},
        ),
        (
            {},
            {"member-order": "groupwise", "undoc-members": None},
            None,
            False,
            {"member-order": "groupwise", "undoc-members": True},
        ),
        # The old name of access-list-members.
        ({}, {"friend-members": "A"}, None, False, {"access-list-members": ["A"]}),
        (
            {},
            {"friend-members": "A", "access-list-members": "B"},
            None,
            False,
            {"access-list-members": ["B"]},
        ),
        (
            {"access-list-members": "B"},
            {"friend-members": "A"},
            None,
            False,
            {"access-list-members": ["A"]},
        ),
        # inherited-members is as any other option; matlab_inherited_members gives
        # it to a documenter that is given neither it nor its negation.
        *(
            (defaults, written, handed_on, setting, {_IM: names})
            for defaults, written, handed_on, setting, names in (
                ({}, {_IM: None}, None, False, set()),
                ({}, {_IM: "Base, Root"}, None, False, {"Base", "Root"}),
                ({}, {_IM: "Base"}, None, True, {"Base"}),
                ({}, {}, None, True, set()),
                ({_IM: "Base"}, {}, None, True, {"Base"}),
                ({}, {}, {_IM: {"Base"}}, True, {"Base"}),
            )
        ),
        ({}, {f"no-{_IM}": None}, None, True, {}),
        ({_IM: False}, {}, None, True, {}),
        # What an outer documenter hands on wins; a name outside the spec is not taken.
        (
            {"members": True},
            {},
            {"members": ["x"], "colour": "red"},
            False,
            {"members": ["x"]},
        ),
        (
            {},
            {"no-index": None, "noindex": None},
            None,
            False,
            {"no-index": True, "noindex": True},
        ),
    ],
)
def test_read_options(defaults, written, handed_on, inherited, expected):
    found = read_options(Members, config(defaults, inherited), written, handed_on)
    assert dict(found) == expected
    assert isinstance(found, Options)


@pytest.mark.parametrize(
    ("defaults", "written", "message"),
    [
        ({}, {"bogus": None}, "unknown option 'bogus'"),
        ({}, {"no-bogus": None}, "unknown option 'no-bogus'"),
        (
            {},
            {"member-order": "random"},
            "invalid value for member-order option: random",
        ),
        # A + adds names; an option without names reads it as written.
        (
            {},
            {"member-order": "+alphabetical"},
            "invalid value for member-order option: +alphabetical",
        ),
        (
            {},
            {"member-order": "+random"},
            "invalid value for member-order option: +random",
        ),
        ({}, {"undoc-members": "+"}, 'no argument is allowed; "+" supplied'),
        # A flag takes no value, as on a description written by hand.
        ({}, {"no-index": "false"}, 'no argument is allowed; "false" supplied'),
        ({}, {"noindex": "True"}, 'no argument is allowed; "True" supplied'),
        ({}, {"show-inheritance": "no"}, 'no argument is allowed; "no" supplied'),
        # A default is converted when it is used.
        (
            {"member-order": "random"},
            {},
            "invalid value for member-order option: random",
        ),
    ],
)
def test_read_options_refuses(defaults, written, message):
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        read_options(Members, config(defaults), written)


def _colours(value: str) -> list[str]:
    """Convert colours as a file type might: refuse a name it does not know."""
    words = [word.strip() for word in value.split(",")]
    if any(word not in {"blue", "red"} for word in words):
        raise ValueError("colour is blue or red")
    return words


class Colours(MatDocumenter):
    option_spec = MappingProxyType({**BASE_OPTIONS, "colour": _colours})


@pytest.mark.parametrize(
    ("defaults", "written", "expected"),
    [
        # The converter reads the names after the +, never the + itself.
        ({"colour": "blue"}, {"colour": "+red"}, {"colour": ["blue", "red"]}),
        ({}, {"colour": "+red"}, {"colour": ["red"]}),
        ({"colour": "blue"}, {"colour": "red"}, {"colour": ["red"]}),
    ],
)
def test_a_file_types_converter_reads_the_names_a_plus_adds(
    defaults, written, expected
):
    assert dict(read_options(Colours, config(defaults), written)) == expected


def test_a_file_types_converter_refuses_a_plus_with_names_it_does_not_know():
    with pytest.raises(ValueError, match=r"^colour is blue or red$"):
        read_options(Colours, config({"colour": "blue"}), {"colour": "+green"})


def test_a_documenter_with_base_options_takes_no_member_option():
    assert dict(read_options(FunctionDocumenter, config({"members": True}), {})) == {}
    assert FunctionDocumenter.option_spec is BASE_OPTIONS


@pytest.mark.parametrize(
    ("argument", "expected"),
    [
        ("greet", ("greet",)),
        ("  greet  ", ("greet",)),
        ("greet(a, b)", ("greet", "a, b")),
        ("greet (a) -> out", ("greet", "a", None, "out")),
        ("greet -> out", ("greet", None, None, "out")),
        ("/lead/f.m()", ("/lead/f.m", "")),
        # White space in a path is part of a name; parentheses too.
        ("/ lead/f.m", ("/ lead/f.m",)),
        ("/ lead/(f).m(x)", ("/ lead/(f).m", "x")),
        ("/two  spaces/f.m (x) -> y", ("/two  spaces/f.m", "x", None, "y")),
        ("./f.m -> y", ("./f.m", None, None, "y")),
        ("/C.m.area(x)", ("/C.m.area", "x")),
        ("/a.m (x", ("/a.m (x",)),
        # Parentheses inside the arguments pair up; the text after -> may hold some.
        ("f(a(b))", ("f", "a(b)")),
        ("f(A(:)) -> g(y)", ("f", "A(:)", None, "g(y)")),
        ("f(a(b)", ("f(a(b)",)),
        ("f(a))", ("f(a))",)),
        ("data (1).txt", ("data (1).txt",)),
        ("(a)", ("(a)",)),
        # A parenthesis inside a MATLAB text is part of it; ' after a name, a
        # bracket or a text is the transpose.
        ('f(delimiter="(")', ("f", 'delimiter="("')),
        ('f(s = "a"")(") -> g', ("f", 's = "a"")("', None, "g")),
        ("f(c = ')', x')", ("f", "c = ')', x'")),
        ("f(c = 'it''s (')", ("f", "c = 'it''s ('")),
        ("f(A(1)', b.', c'')", ("f", "A(1)', b.', c''")),
        ('f(s = "x"\')', ("f", 's = "x"\'')),
        ("f(\"a\"', ')')", ("f", "\"a\"', ')'")),
        ('f(s = ")', ('f(s = ")',)),
        # The outputs, as a function line has them before the name. Commas or
        # spaces stand between them, and [] is none.
        ("r = f(x)", ("f", "x", "r")),
        ("[r]=f", ("f", None, "[r]")),
        ("[a b,  c] = f(x)", ("f", "x", "[a, b, c]")),
        ("[~, ...] = f(x)", ("f", "x", "[~, ...]")),
        ("[] = f(x)", ("f", "x", "")),
        # ~ is an output only between brackets.
        ("~ = f(x)", ("~ = f", "x")),
        ("... = f(x)", ("... = f", "x")),
        ("[a, b] = /x = 1/f.m(x)", ("/x = 1/f.m", "x", "[a, b]")),
        ("/x = 1/f.m(x)", ("/x = 1/f.m", "x")),
        ("f(x = 1)", ("f", "x = 1")),
        ("[a, 1] = f(x)", ("[a, 1] = f(x)",)),
        ("r = f(x", ("r = f(x",)),
        ("r = f(x) -> y", ("f", "x", "r", "y")),
    ],
)
def test_split_argument(argument, expected):
    syntax = FileTypes([MFileType()]).syntax()
    assert split_argument(argument, syntax) == SplitSignature(*expected)


# --- select_members -----------------------------------------------------------

RECORD = FileRecord(ROOT.with_file("Thing.m"), Path("/p/Thing.m"), Stamp(0, 0))


def subject(
    key: str, *, help: str = "Help.", access: str | None = None, hidden: bool = False
) -> Subject:
    """Return a member subject with these attributes."""
    items: list[tuple[str, Any]] = []
    if access is not None:
        items.append(("Access", tuple(access.split(",")) if "," in access else access))
    if hidden:
        items.append(("Hidden", True))
    member: Object = Method(
        object_type=METHOD, key=key, help_text=help, attributes=Attributes(tuple(items))
    )
    reference = RECORD.reference.with_member(key, ".")
    return Subject(reference, member, RECORD, owner=RECORD.reference)


def outer(
    options: dict[str, Any], *, skip=None, order: str = "alphabetical"
) -> MatDocumenter:
    """Return a stand-in of an outer documenter: options, events and config."""
    calls: list[tuple] = []

    def emit_firstresult(*args: Any) -> Any:
        calls.append(args)
        return None if skip is None else skip(*args)

    stand_in = SimpleNamespace(
        options=Options(options),
        env=SimpleNamespace(events=SimpleNamespace(emit_firstresult=emit_firstresult)),
        objtype="class",
        config=SimpleNamespace(autodoc_member_order=order),
        calls=calls,
    )
    return cast(MatDocumenter, stand_in)


CANDIDATES = (
    subject("zeta"),
    subject("Alpha"),
    subject("quiet", help="  "),
    subject("secret", access="private"),
    subject("guarded", access="protected"),
    subject("hush", hidden=True),
    subject("friendly", access="?Pal"),
    subject("both", access="private", hidden=True),
)


def keys(selected) -> list[str]:
    return [member.reference.member for member in selected.members]


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({}, []),
        ({"members": ALL}, ["Alpha", "zeta"]),
        ({"members": ALL, "undoc-members": True}, ["Alpha", "quiet", "zeta"]),
        ({"members": ALL, "exclude-members": {"zeta"}}, ["Alpha"]),
        ({"members": ALL, "private-members": ALL}, ["Alpha", "both", "secret", "zeta"]),
        ({"members": ALL, "private-members": ["secret"]}, ["Alpha", "secret", "zeta"]),
        ({"members": ALL, "protected-members": ALL}, ["Alpha", "guarded", "zeta"]),
        ({"members": ALL, "hidden-members": ALL}, ["Alpha", "hush", "zeta"]),
        ({"members": ALL, "access-list-members": ALL}, ["Alpha", "friendly", "zeta"]),
        (
            {"members": ALL, "access-list-members": ["?Pal"]},
            ["Alpha", "friendly", "zeta"],
        ),
        ({"members": ALL, "access-list-members": ["Other"]}, ["Alpha", "zeta"]),
        # Named members pass whatever their access; without help, only with
        # undoc-members.
        ({"members": ["secret", "quiet"]}, ["secret"]),
        ({"members": ["secret", "quiet"], "undoc-members": True}, ["quiet", "secret"]),
        ({"members": ALL, "member-order": "bysource"}, ["zeta", "Alpha"]),
    ],
)
def test_select_members(options, expected):
    assert keys(select_members(outer(options), CANDIDATES)) == expected


def test_select_members_reports_names_no_candidate_has():
    selected = select_members(outer({"members": ["zeta", "gone"]}), CANDIDATES)
    assert keys(selected) == ["zeta"]
    assert selected.missing == ("gone",)


def test_select_members_groupwise_and_documented():
    found = select_members(
        outer({"members": ALL, "member-order": "groupwise", "undoc-members": True}),
        CANDIDATES[:3],
        group=lambda member: 0 if member.reference.member == "zeta" else 1,
    )
    assert keys(found) == ["zeta", "Alpha", "quiet"]
    found = select_members(
        outer({"members": ALL}),
        CANDIDATES[:3],
        documented=lambda member: member.reference.member == "quiet",
    )
    assert keys(found) == ["quiet"]
    found = select_members(
        outer({"members": ALL, "member-order": "groupwise"}), CANDIDATES[:2]
    )
    assert keys(found) == ["Alpha", "zeta"]


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (True, []),
        (False, ["Alpha", "quiet", "secret", "zeta"]),
        (None, ["Alpha", "zeta"]),
    ],
)
def test_autodoc_skip_member_decides(answer, expected):
    stand_in = outer({"members": ALL}, skip=lambda *_: answer)
    assert keys(select_members(stand_in, CANDIDATES[:4])) == expected
    event, objtype, name, _, skip, options = cast(Any, stand_in).calls[0]
    assert (event, objtype, name, skip) == (
        "autodoc-skip-member",
        "class",
        "zeta",
        False,
    )
    assert options is stand_in.options


def test_the_names_of_a_file_and_of_a_member():
    record = FileRecord(ROOT.with_file("greet.m"), Path("/p/greet.m"), Stamp(0, 0))
    assert Subject(
        record.reference, FunctionObject(object_type=FUNCTION), record
    ).names == ("greet", "greet.m")
    assert subject("zeta").names == ("zeta",)


def test_the_object_that_is_no_class_member_is_public():
    member = Subject(
        ROOT.with_file("p.m").with_member("x", "."),
        Property(object_type=ATTRIBUTE, key="x"),
        RECORD,
    )
    assert keys(select_members(outer({"members": ALL}), [member])) == []


# --- auto_directives ----------------------------------------------------------


def test_the_default_auto_directives_are_derived_from_the_object_types():
    found = auto_directives(FileDocumenter, [NOTE, FUNCTION, SCRIPT])
    assert list(found) == ["autonote"]
    directive = found["autonote"]
    assert directive.documenter is FileDocumenter
    assert directive.auto == Auto("autonote", (NOTE,))
    assert list(auto_directives(ScriptDocumenter, [SCRIPT, DATA])) == [
        "autoscript",
        "autodata",
    ]
    assert list(auto_directives(FunctionDocumenter, [FUNCTION])) == ["autofunction"]


class NoClass(MatDocumenter):
    pass


class Undeclared(MatDocumenter):
    object_class = ScriptObject
    autos = (Auto("autodata", (SCRIPT,), DATA),)


class Twice(MatDocumenter):
    object_class = ScriptObject
    autos = (Auto("autoscript", (SCRIPT,)), Auto("autoscript", (SCRIPT,), DATA))


class Stranger(MatDocumenter):
    object_class = ScriptObject
    autos = (Auto("autoscript", (SCRIPT, FUNCTION)),)


@pytest.mark.parametrize(
    ("documenter", "message"),
    [
        (NoClass, "NoClass has no object class."),
        (Undeclared, "Undeclared must declare the auto directive 'autoscript'."),
        (Twice, "Twice declares the auto directive 'autoscript' twice."),
        (
            Stranger,
            "Stranger: 'autoscript' accepts the object type 'function', which has "
            "another object class.",
        ),
    ],
)
def test_auto_directives_refuses(documenter, message):
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        auto_directives(documenter, [SCRIPT, FUNCTION])


def test_a_member_type_needs_no_auto_directive_of_its_own():
    assert list(auto_directives(SpareDocumenter, [PART, SPARE])) == ["autospare"]


@pytest.mark.parametrize(
    ("documenter", "object_type", "expected"),
    [
        (FunctionDocumenter, FUNCTION, Auto("autofunction", (FUNCTION,))),
        (FunctionDocumenter, SCRIPT, None),
        (ScriptDocumenter, SCRIPT, Auto("autoscript", (SCRIPT,))),
        (ScriptDocumenter, FUNCTION, None),
        (NoClass, FUNCTION, None),
    ],
)
def test_auto_for(documenter, object_type, expected):
    assert documenter.auto_for(object_type) == expected


def test_the_page_part_of_the_core():
    assert documenters.PAGES.documenters == (
        FunctionDocumenter,
        ScriptDocumenter,
        FileDocumenter,
    )
    assert documenters.PAGES.callbacks == ()
    assert extension.pages() == (documenters.PAGES, class_documenters.PAGES)
    assert extension.pages() is not extension.pages()
