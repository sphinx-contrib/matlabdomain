"""``class_documenters``: the documenters of a class and its members, by the spec.

Each test builds a small project of classes written in the test, with the
extension as a user loads it, and reads the descriptions of the page: the
text of each signature, and the sections of each class with the references
of their members. The access rows, the read-only rows and the annotations
are tables, one build a row.
"""

import inspect
import re
from html import unescape
from pathlib import Path
from typing import Any

import pytest
from docutils import nodes
from sphinx import addnodes

from sphinxcontrib.matlab import class_documenters, domain
from sphinxcontrib.matlab.class_documenters import (
    AttributeDirective,
    AttributeDocumenter,
    ClassDirective,
    ClassDocumenter,
    EventDocumenter,
    MethodDirective,
    MethodDocumenter,
)
from sphinxcontrib.matlab.documenters import Auto
from sphinxcontrib.matlab.model import ATTRIBUTE, METHOD, STATIC_METHOD

CONF = (
    "extensions = ['sphinxcontrib.matlab']\n"
    "from project_folders import every_folder\n"
    "matlab_src_code_project_root = 'src'\n"
    "matlab_src_search_path = every_folder('src')\n"
    "primary_domain = 'mat'\n"
    "autodoc_member_order = 'bysource'\n"
)


class Page:
    """What a build of one page shows: its warnings and its descriptions."""

    def __init__(self, app: Any) -> None:
        self.app = app
        self.warnings = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
        resolve = app.env.get_and_resolve_doctree
        # Sphinx 8.0 has no tags parameter; from 9.1 on it is asked for.
        tags = (
            {"tags": app.builder.tags}
            if "tags" in inspect.signature(resolve).parameters
            else {}
        )
        self.tree = resolve("index", app.builder, **tags)

    def signatures(self) -> dict[str, str]:
        """Return the text of each signature, by its anchor or its text."""
        found = {}
        for signature in self.tree.findall(addnodes.desc_signature):
            text = " ".join(signature.astext().split())
            ids = signature["ids"]
            found[ids[0] if ids else text] = text
        return found

    def sections(self) -> list[list[tuple[str, list[str]]]]:
        """Return the sections of each class: the titles and their members.

        The members of the inherited list are its lines, as text.
        """
        found = []
        for container in self.tree.findall(nodes.container):
            # Only the class documenter writes a container on these pages.
            assert container["classes"] == ["members"]
            sections = []
            for item in container.findall(nodes.definition_list_item):
                title = item.next_node(nodes.term).astext()
                members = [
                    signature["ids"][0] if signature["ids"] else signature.astext()
                    for signature in item.findall(addnodes.desc_signature)
                ]
                members += [
                    unescape(re.sub(r"<[^>]*>", "", line.astext())).strip()
                    for line in item.findall(nodes.raw)
                ]
                sections.append((title, members))
            found.append(sections)
        return found

    def links(self) -> list[str]:
        """Return the anchor of each link on the page to the page itself."""
        found = []
        for node in self.tree.findall():
            if isinstance(node, nodes.reference):
                found.append(node.get("refid"))
            elif isinstance(node, nodes.raw):
                found += re.findall(r'<a href="#([^"]*)"', unescape(node.astext()))
        return found

    def text(self) -> str:
        """Return the text of the page, its white space joined."""
        return " ".join(self.tree.astext().split())


def build(
    make_app: Any,
    source: Path,
    files: dict[str, str],
    rst: str,
    conf: str = "",
) -> Page:
    """Build ``files`` below ``src/`` and one page of ``rst``; return the page."""
    every = {**{f"src/{p}": t for p, t in files.items()}, "conf.py": CONF + conf}
    every["index.rst"] = "T\n=\n\n" + rst
    for path, content in every.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(content, encoding="utf-8")
    app = make_app("html", srcdir=source)
    app.build()
    return Page(app)


def classdef(body: str, head: str = "classdef C", help: str = "% C A class.") -> str:
    """Return a classdef file of ``body``, indented by four spaces."""
    lines = "".join(f"    {line}\n" if line else "\n" for line in body.splitlines())
    return f"{head}\n    {help}\n{lines}end\n"


# --- The page part ----------------------------------------------------------


def test_the_page_part_and_the_directives():
    assert class_documenters.PAGES.documenters == (
        ClassDocumenter,
        MethodDocumenter,
        AttributeDocumenter,
        EventDocumenter,
    )
    assert class_documenters.PAGES.callbacks == ()
    assert ClassDirective.flags == ("abstract", "sealed")
    assert MethodDirective.flags == ("abstract", "sealed")
    assert AttributeDirective.flags == (
        "abstract",
        "constant",
        "dependent",
        "read-only",
    )
    assert MethodDocumenter.autos == (Auto("automethod", (METHOD, STATIC_METHOD)),)
    assert AttributeDocumenter.autos == (
        Auto("autoattribute", (ATTRIBUTE,)),
        Auto("autoenum", (ATTRIBUTE,)),
    )
    assert EventDocumenter.autos == ()
    orders = [
        d.member_order
        for d in (
            ClassDocumenter,
            MethodDocumenter,
            AttributeDocumenter,
            EventDocumenter,
        )
    ]
    assert orders == [20, 50, 60, 70]
    assert set(AttributeDocumenter.option_spec) == {"no-index", "noindex", "annotation"}


# --- The class --------------------------------------------------------------


@pytest.mark.parametrize(
    ("head", "shown"),
    [
        ("classdef C", "class C"),
        ("classdef (Abstract) C", "abstract class C"),
        ("classdef (Sealed, Abstract = true) C", "abstract sealed class C"),
        ("classdef (Abstract = false, Hidden, HandleCompatible) C", "class C"),
        ("classdef (ConstructOnLoad, AllowedSubclasses = {?D}) C", "class C"),
    ],
)
def test_the_flags_of_a_class(make_app, tmp_path, head, shown):
    page = build(
        make_app, tmp_path, {"C.m": classdef("", head)}, ".. mat:autoclass:: C\n"
    )
    assert page.signatures() == {"mat-/C.m": shown}
    assert page.warnings == ""


BASES = {
    "C.m": classdef("", "classdef C < handle & Base & pkg.Other & Twin"),
    "Base.m": classdef("", "classdef Base", "% BASE"),
    "+pkg/Other.m": classdef("", "classdef Other", "% OTHER"),
    "a/Twin.m": classdef("", "classdef Twin", "% TWIN in a"),
    "b/Twin.m": classdef("", "classdef Twin", "% TWIN in b"),
}


def test_a_base_class_in_a_folder_with_a_backtick(make_app, tmp_path):
    files = {
        "C.m": classdef("", "classdef C < Base"),
        "a`/Base.m": classdef("", "classdef Base", "% BASE"),
    }
    rst = (
        ".. mat:autoclass:: C\n   :show-inheritance:\n\n.. mat:autoclass:: /a`/Base.m\n"
    )
    page = build(make_app, tmp_path, files, rst)
    assert "Bases: Base C A class." in page.text()
    targets = [node.get("refid") for node in page.tree.findall(nodes.reference)]
    assert "mat-/a~60/Base.m" in targets


def test_the_line_of_superclasses(make_app, tmp_path):
    rst = ".. mat:autoclass:: C\n   :show-inheritance:\n"
    page = build(make_app, tmp_path, BASES, rst)
    assert "Bases: handle, Base, pkg.Other, Twin C A class." in page.text()
    targets = [
        reference.get("refid")
        for reference in page.tree.findall(nodes.reference)
        if reference.get("internal")
    ]
    # handle is no class of the project; of two files the first on the search
    # path is Twin, as for a role that a person writes.
    assert page.text().index("Bases:") < page.text().index("C A class.")
    assert targets == []  # the superclasses are not described on the page
    pending = [
        node["reftarget"]
        for node in page.app.env.get_doctree("index").findall(addnodes.pending_xref)
    ]
    assert pending == ["handle", "/Base.m", "/+pkg/Other.m", "/a/Twin.m"]


def test_the_line_of_superclasses_links_a_described_one(make_app, tmp_path):
    rst = (
        ".. mat:autoclass:: C\n   :show-inheritance:\n\n"
        ".. mat:autoclass:: Base\n\n.. mat:autoclass:: pkg.Other\n"
    )
    page = build(make_app, tmp_path, BASES, rst)
    targets = [
        reference.get("refid")
        for reference in page.tree.findall(nodes.reference)
        if reference.get("internal")
    ]
    assert targets == ["mat-/Base.m", "mat-/+pkg/Other.m"]


@pytest.mark.parametrize(
    ("files", "options"),
    [
        (BASES, ""),
        ({"C.m": classdef("")}, "   :show-inheritance:\n"),
    ],
    ids=["without-the-option", "without-superclasses"],
)
def test_no_line_of_superclasses(make_app, tmp_path, files, options):
    page = build(make_app, tmp_path, files, f".. mat:autoclass:: C\n{options}")
    assert "Bases" not in page.text()


CONSTRUCTED = {
    "C.m": classdef(
        "methods\n"
        "    function obj = C(x, y, varargin)\n"
        "        % C Make one.\n"
        "    end\n"
        "end"
    ),
    "Signed.m": classdef(
        "methods\n"
        "    function obj = Signed(x)\n"
        "        % Signed(a, b)\n"
        "        %\n"
        "        % SIGNED Make one.\n"
        "    end\n"
        "end",
        "classdef Signed",
        "% SIGNED A class.",
    ),
    "Named.m": classdef(
        "methods\n"
        "    function obj = Named(x)\n"
        "        % Named\n"
        "        % NAMED Make one.\n"
        "    end\n"
        "end",
        "classdef Named",
        "% NAMED A class.",
    ),
    "Plain.m": classdef("", "classdef Plain", "% PLAIN No constructor."),
    "Zero.m": classdef(
        "methods\n    function obj = Zero()\n        % ZERO Make one.\n    end\nend",
        "classdef Zero",
        "% ZERO A class.",
    ),
}


@pytest.mark.parametrize(
    ("conf", "expected"),
    [
        (
            "",
            {
                "mat-/C.m": "class C",
                "mat-/Signed.m": "class Signed",
                "mat-/Named.m": "class Named",
                "mat-/Plain.m": "class Plain",
                "mat-/Given.m": "class Given(z)",
                "mat-/Zero.m": "class Zero",
            },
        ),
        (
            "matlab_class_signature = True\n",
            {
                "mat-/C.m": "class C(x, y, varargin)",
                "mat-/Signed.m": "class Signed(x)",
                "mat-/Named.m": "class Named(x)",
                "mat-/Plain.m": "class Plain",
                "mat-/Given.m": "class Given(z)",
                "mat-/Zero.m": "class Zero()",
            },
        ),
        (
            "matlab_class_signature = True\nautodoc_docstring_signature = True\n",
            {
                "mat-/C.m": "class C(x, y, varargin)",
                "mat-/Signed.m": "class Signed(x)",
                "mat-/Named.m": "class Named(x)",
                "mat-/Plain.m": "class Plain",
                "mat-/Given.m": "class Given(z)",
                "mat-/Zero.m": "class Zero()",
            },
        ),
    ],
    ids=["off", "on", "on-with-docstring-signature"],
)
def test_the_signature_of_a_class(make_app, tmp_path, conf, expected):
    files = {**CONSTRUCTED, "Given.m": classdef("", "classdef Given", "% GIVEN")}
    rst = "".join(
        f".. mat:autoclass:: {name}\n\n"
        for name in ("C", "Signed", "Named", "Plain", "Zero")
    )
    page = build(make_app, tmp_path, files, rst + ".. mat:autoclass:: Given(z)\n", conf)
    assert page.signatures() == expected
    assert page.warnings == ""


@pytest.mark.parametrize(
    ("conf", "entries"),
    [
        (
            "",
            {
                "mat-/+geom/Circle.m": "Circle",
                "mat-/C.m": "C",
                "mat-/private/Secret.m": "/private/Secret.m",
            },
        ),
        (
            "toc_object_entries_show_parents = 'all'\n",
            {
                "mat-/+geom/Circle.m": "geom.Circle",
                "mat-/C.m": "C",
                "mat-/private/Secret.m": "/private/Secret.m",
            },
        ),
        (
            "matlab_add_namespace_names = False\n"
            "toc_object_entries_show_parents = 'all'\n",
            {
                "mat-/+geom/Circle.m": "Circle",
                "mat-/C.m": "C",
                "mat-/private/Secret.m": "Secret.m",
            },
        ),
        (
            "toc_object_entries = False\n",
            {"mat-/+geom/Circle.m": "", "mat-/C.m": "", "mat-/private/Secret.m": ""},
        ),
    ],
    ids=["domain", "all", "no-namespace-names", "off"],
)
def test_a_class_has_an_entry_in_the_table_of_contents(
    make_app, tmp_path, conf, entries
):
    # A class shown by its path keeps the path whole, dots and all.
    files = {
        "C.m": classdef(""),
        "+geom/Circle.m": classdef("", "classdef Circle"),
        "/private/Secret.m": classdef("", "classdef Secret"),
    }
    rst = (
        ".. mat:autoclass:: C\n\n.. mat:autoclass:: geom.Circle\n\n"
        ".. mat:autoclass:: /private/Secret.m\n\n.. mat:function:: f\n"
    )
    # MATLAB allows no class in a private folder, so this one is not callable.
    conf += "suppress_warnings = ['mat.not_callable']\n"
    page = build(make_app, tmp_path, files, rst, conf)
    found = {
        signature["ids"][0]: signature["_toc_name"]
        for signature in page.tree.findall(addnodes.desc_signature)
    }
    assert found == {**entries, "mat-f": ""}
    assert page.warnings == ""


@pytest.mark.parametrize(
    ("content", "name", "helps", "sections"),
    [
        ("class", "C", ["C A class."], ["Constructor Summary"]),
        ("both", "C", ["C A class.", "C Make one."], []),
        ("init", "C", ["C Make one."], []),
        ("init", "Plain", ["PLAIN No constructor."], []),
        (
            "both",
            "Signed",
            ["SIGNED A class.", "Signed(a, b)", "SIGNED Make one."],
            [],
        ),
        ("init", "Blank", ["BLANK A class."], []),
    ],
)
def test_the_help_by_autoclass_content(
    make_app, tmp_path, content, name, helps, sections
):
    blank = classdef(
        "methods\n    function obj = Blank()\n    end\nend",
        "classdef Blank",
        "% BLANK A class.",
    )
    files = {**CONSTRUCTED, "Blank.m": blank}
    rst = f".. mat:autoclass:: {name}\n   :members:\n   :undoc-members:\n"
    page = build(make_app, tmp_path, files, rst, f"autoclass_content = {content!r}\n")
    paragraphs = [
        paragraph.astext()
        for paragraph in page.tree.findall(nodes.paragraph)
        if paragraph.parent.parent.get("desctype") == "class"
    ]
    assert paragraphs == helps
    assert [title for title, _ in (page.sections() or [[]])[0]] == sections


ZOO = classdef(
    "properties\n"
    "    % P help\n"
    "    P = 1\n"
    "end\n"
    "enumeration\n"
    "    Red\n"
    "end\n"
    "events\n"
    "    % E help\n"
    "    E\n"
    "end\n"
    "methods\n"
    "    function obj = C()\n"
    "        % C Make one.\n"
    "    end\n"
    "    function m(obj)\n"
    "        % M help\n"
    "    end\n"
    "end\n"
    "methods (Static)\n"
    "    function s()\n"
    "        % S help\n"
    "    end\n"
    "end"
)


@pytest.mark.parametrize(
    ("options", "sections"),
    [
        (
            "   :members:\n",
            [
                ("Constructor Summary", ["mat-/C.m.C"]),
                ("Property Summary", ["mat-/C.m.P"]),
                ("Enumeration Values", ["mat-/C.m.Red"]),
                ("Method Summary", ["mat-/C.m.m", "mat-/C.m.s"]),
                ("Event Summary", ["mat-/C.m.E"]),
            ],
        ),
        (
            "   :members:\n   :exclude-members: m, s, P\n",
            [
                ("Constructor Summary", ["mat-/C.m.C"]),
                ("Enumeration Values", ["mat-/C.m.Red"]),
                ("Event Summary", ["mat-/C.m.E"]),
            ],
        ),
        (
            "   :members:\n   :member-order: groupwise\n",
            [
                ("Constructor Summary", ["mat-/C.m.C"]),
                ("Property Summary", ["mat-/C.m.P"]),
                ("Enumeration Values", ["mat-/C.m.Red"]),
                ("Method Summary", ["mat-/C.m.s", "mat-/C.m.m"]),
                ("Event Summary", ["mat-/C.m.E"]),
            ],
        ),
        (
            "   :members: Red, E\n",
            [
                ("Enumeration Values", ["mat-/C.m.Red"]),
                ("Event Summary", ["mat-/C.m.E"]),
            ],
        ),
    ],
    ids=["all", "excluded", "groupwise", "named"],
)
def test_the_sections_of_a_class(make_app, tmp_path, options, sections):
    page = build(make_app, tmp_path, {"C.m": ZOO}, f".. mat:autoclass:: C\n{options}")
    assert page.sections() == [sections]
    assert page.warnings == ""


@pytest.mark.parametrize(
    "options",
    [
        "",
        "   :members:\n   :exclude-members: C, P, Red, E, m, s\n",
        "   :members: \n   :undoc-members:\n   :exclude-members: C, P, Red, E, m, s\n",
    ],
    ids=["no-members", "all-excluded", "undoc-all-excluded"],
)
def test_no_section_title_over_nothing(make_app, tmp_path, options):
    # CHF-39: a section without a member is not written, nor the container.
    page = build(make_app, tmp_path, {"C.m": ZOO}, f".. mat:autoclass:: C\n{options}")
    assert page.sections() == []
    assert "Summary" not in page.text()


def test_a_name_of_members_that_the_class_does_not_have(make_app, tmp_path):
    rst = ".. mat:autoclass:: C\n   :members: m, nothing\n"
    page = build(make_app, tmp_path, {"C.m": ZOO}, rst)
    assert page.sections() == [[("Method Summary", ["mat-/C.m.m"])]]
    assert page.warnings.splitlines() == [
        f"{(tmp_path / 'index.rst').as_posix()}:4: WARNING: "
        "[sphinxcontrib-matlabdomain] missing attribute nothing in object /C.m "
        "[mat.not_found]"
    ]


def test_no_index_is_handed_on_to_the_members(make_app, tmp_path):
    rst = ".. mat:autoclass:: C\n   :members:\n   :no-index:\n"
    page = build(make_app, tmp_path, {"C.m": ZOO}, rst)
    assert all(
        not signature["ids"] for signature in page.tree.findall(addnodes.desc_signature)
    )
    assert domain.of(page.app.env).index is not None


# --- Access ------------------------------------------------------------------

ACCESS = classdef(
    "properties\n"
    "    % Pub help\n"
    "    Pub\n"
    "end\n"
    "properties (GetAccess = private)\n"
    "    % Priv help\n"
    "    Priv\n"
    "end\n"
    "properties (Access = protected)\n"
    "    % Prot help\n"
    "    Prot\n"
    "end\n"
    "properties (Hidden)\n"
    "    % Hid help\n"
    "    Hid\n"
    "end\n"
    "properties (Access = {?A, ?B})\n"
    "    % Listed help\n"
    "    Listed\n"
    "end\n"
    "properties\n"
    "    Undoc\n"
    "end"
)


@pytest.mark.parametrize(
    ("options", "shown"),
    [
        ("", ["Pub"]),
        ("   :private-members:\n", ["Pub", "Priv"]),
        ("   :private-members: Priv\n", ["Pub", "Priv"]),
        ("   :private-members: Other\n", ["Pub"]),
        ("   :protected-members:\n", ["Pub", "Prot"]),
        ("   :protected-members: Prot\n", ["Pub", "Prot"]),
        ("   :hidden-members:\n", ["Pub", "Hid"]),
        ("   :hidden-members: Hid\n", ["Pub", "Hid"]),
        ("   :access-list-members:\n", ["Pub", "Listed"]),
        ("   :access-list-members: A\n", ["Pub", "Listed"]),
        ("   :access-list-members: ?B\n", ["Pub", "Listed"]),
        ("   :access-list-members: Z\n", ["Pub"]),
        ("   :friend-members: B\n", ["Pub", "Listed"]),
        ("   :undoc-members:\n", ["Pub", "Undoc"]),
    ],
    ids=lambda value: value.strip() if isinstance(value, str) else None,
)
def test_the_access_rows(make_app, tmp_path, options, shown):
    rst = f".. mat:autoclass:: C\n   :members:\n{options}"
    page = build(make_app, tmp_path, {"C.m": ACCESS}, rst)
    ((_, members),) = page.sections()[0]
    assert members == [f"mat-/C.m.{name}" for name in shown]


def test_a_member_that_members_names_is_shown_whatever_its_access(make_app, tmp_path):
    rst = ".. mat:autoclass:: C\n   :members: Priv, Prot, Hid, Listed\n"
    page = build(make_app, tmp_path, {"C.m": ACCESS}, rst)
    assert page.sections() == [
        [
            (
                "Property Summary",
                [f"mat-/C.m.{n}" for n in ("Priv", "Prot", "Hid", "Listed")],
            )
        ]
    ]


# --- The members -------------------------------------------------------------

METHODS = classdef(
    "methods\n"
    "    function obj = C(obj, a)\n"
    "        % C Make one.\n"
    "    end\n"
    "    function plain(obj, a, b)\n"
    "        % PLAIN help\n"
    "    end\n"
    "    function [r] = mine(self)\n"
    "        % MINE help\n"
    "    end\n"
    "    function varargout = none()\n"
    "        % NONE help\n"
    "    end\n"
    "    function other(x, obj)\n"
    "        % OTHER help\n"
    "    end\n"
    "    function signed(obj, a)\n"
    "        % z = signed(x, y)\n"
    "        % SIGNED help\n"
    "    end\n"
    "end\n"
    "methods (Static)\n"
    "    function [p, q] = st(obj, a)\n"
    "        % ST help\n"
    "    end\n"
    "end\n"
    "methods (Sealed)\n"
    "    function se(obj)\n"
    "        % SE help\n"
    "    end\n"
    "end\n"
    "methods (Abstract)\n"
    "    % AB help\n"
    "    [t, c] = ab(obj, a)\n"
    "end",
    "classdef (Abstract) C",
)


def test_the_signatures_and_flags_of_methods(make_app, tmp_path):
    page = build(
        make_app, tmp_path, {"C.m": METHODS}, ".. mat:autoclass:: C\n   :members:\n"
    )
    assert page.signatures() == {
        "mat-/C.m": "abstract class C",
        "mat-/C.m.C": "obj = C(obj, a)",
        "mat-/C.m.plain": "plain(a, b)",
        "mat-/C.m.mine": "[r] = mine()",
        "mat-/C.m.none": "varargout = none()",
        "mat-/C.m.other": "other(x, obj)",
        "mat-/C.m.signed": "signed(a)",
        "mat-/C.m.st": "static [p, q] = st(obj, a)",
        "mat-/C.m.se": "sealed se()",
        "mat-/C.m.ab": "abstract [t, c] = ab(a)",
    }


@pytest.mark.parametrize(
    ("directive", "kind", "text"),
    [
        ("automethod:: C.plain", "method", "C.plain(a, b)"),
        ("automethod:: C.st", "staticmethod", "static [p, q] = C.st(obj, a)"),
        ("automethod:: /C.m.ab", "method", "abstract [t, c] = C.ab(a)"),
        # In the content of its class, a member's key alone names it.
        ("autoclass:: C\n\n   .. mat:automethod:: plain", "method", "plain(a, b)"),
        (
            "class:: C\n\n   .. mat:automethod:: st",
            "staticmethod",
            "static [p, q] = st(obj, a)",
        ),
        # The outputs written in the directive.
        (
            "automethod:: [m, n] = C.st(a)",
            "staticmethod",
            "static [m, n] = C.st(a)",
        ),
        # A key that is no member of the class is looked up as anywhere else.
        ("class:: C\n\n   .. mat:automethod:: C.plain", "method", "plain(a, b)"),
        ("class:: Nofile\n\n   .. mat:automethod:: C.se", "method", "sealed se()"),
        # A member shadows a file of its name, which its path gives.
        ("class:: C\n\n   .. mat:autofunction:: /plain.m", "function", "plain(x)"),
    ],
)
def test_the_auto_directive_of_a_method(make_app, tmp_path, directive, kind, text):
    files = {"C.m": METHODS, "plain.m": "function plain(x)\n% PLAIN the file.\nend\n"}
    conf = (
        "def setup(app):\n"
        "    app.seen = seen = []\n"
        "    for name in ('signature', 'docstring'):\n"
        "        app.connect(f'autodoc-process-{name}', "
        "lambda _app, what, *_: seen.append(what))\n"
    )
    page = build(make_app, tmp_path, files, f".. mat:{directive}\n", conf)
    *_, desc = page.tree.findall(addnodes.desc)
    assert desc["desctype"] == kind
    # Sphinx's own name for a static method in the two events.
    expected = "method" if kind == "staticmethod" else kind
    assert page.app.seen[-2:] == [expected] * 2
    assert list(page.signatures().values())[-1] == text
    assert page.warnings == ""


PROPERTIES = classdef(
    "properties\n"
    "    % P help\n"
    "    P (1,:) double {mustBeNumeric, mustBePositive} = [1, 2]\n"
    "    % Q help\n"
    "    Q = {1, ...\n"
    "         2, ...\n"
    "         3}\n"
    "    % R help\n"
    "    R char\n"
    "    % S help\n"
    "    S\n"
    "end\n"
    "properties (Abstract, Dependent)\n"
    "    % AD help\n"
    "    AD\n"
    "end\n"
    "properties (Constant)\n"
    "    % K help\n"
    "    K = 3\n"
    "end\n"
    "properties (SetAccess = private)\n"
    "    % RO help\n"
    "    RO\n"
    "end\n"
    "enumeration\n"
    "    Red (1, 0, 0)\n"
    "    Plain\n"
    "end"
)


@pytest.mark.parametrize(
    ("conf", "expected"),
    [
        (
            "",
            {
                "P": "P (1,:) double {mustBeNumeric,mustBePositive} = [1, 2]",
                "Q": "Q = {1, ... 3}",
                "R": "R char",
                "S": "S",
                "AD": "abstract dependent AD",
                "K": "constant K = 3",
                "RO": "read-only RO",
                "Red": "Red (1, 0, 0)",
                "Plain": "Plain",
            },
        ),
        (
            "matlab_show_property_default_value = False\n",
            {
                "P": "P (1,:) double {mustBeNumeric,mustBePositive}",
                "Q": "Q",
                "R": "R char",
                "S": "S",
                "AD": "abstract dependent AD",
                "K": "constant K",
                "RO": "read-only RO",
                "Red": "Red",
                "Plain": "Plain",
            },
        ),
        (
            "matlab_show_property_specs = False\n",
            {
                "P": "P = [1, 2]",
                "Q": "Q = {1, ... 3}",
                "R": "R",
                "S": "S",
                "AD": "abstract dependent AD",
                "K": "constant K = 3",
                "RO": "read-only RO",
                "Red": "Red (1, 0, 0)",
                "Plain": "Plain",
            },
        ),
        (
            "autodoc_default_options = {'annotation': 'given'}\n",
            {
                "P": "P = given",
                "Q": "Q = given",
                "R": "R = given",
                "S": "S = given",
                "AD": "abstract dependent AD = given",
                "K": "constant K = given",
                "RO": "read-only RO = given",
                "Red": "Red = given",
                "Plain": "Plain = given",
            },
        ),
        (
            "autodoc_default_options = {'annotation': True}\n",
            {
                "P": "P",
                "Q": "Q",
                "R": "R",
                "S": "S",
                "AD": "abstract dependent AD",
                "K": "constant K",
                "RO": "read-only RO",
                "Red": "Red",
                "Plain": "Plain",
            },
        ),
    ],
    ids=["default", "no-default-value", "no-specs", "annotation", "annotation-empty"],
)
def test_the_flags_and_annotations_of_properties(make_app, tmp_path, conf, expected):
    rst = ".. mat:autoclass:: C\n   :members:\n   :undoc-members:\n"
    page = build(make_app, tmp_path, {"C.m": PROPERTIES}, rst, conf)
    found = page.signatures()
    assert {key: found[f"mat-/C.m.{key}"] for key in expected} == expected


@pytest.mark.parametrize(
    ("directive", "text"),
    [
        ("autoattribute:: C.P\n   :annotation: written", "C.P = written"),
        ("autoattribute:: C.P\n   :annotation:", "C.P"),
        ("autoenum:: C.Red\n   :annotation: x", "C.Red = x"),
        ("autoenum:: C.P", "C.P (1,:) double {mustBeNumeric,mustBePositive} = [1, 2]"),
        ("autoattribute:: C.Red", "C.Red (1, 0, 0)"),
        ("autoclass:: C\n\n   .. mat:autoenum:: Red\n      :annotation: x", "Red = x"),
    ],
)
def test_the_auto_directives_of_an_attribute(make_app, tmp_path, directive, text):
    page = build(make_app, tmp_path, {"C.m": PROPERTIES}, f".. mat:{directive}\n")
    *_, desc = page.tree.findall(addnodes.desc)
    assert desc["desctype"] == "attribute"
    assert list(page.signatures().values())[-1] == text
    assert page.warnings == ""


@pytest.mark.parametrize(
    ("attributes", "read_only"),
    [
        ("", False),
        ("SetAccess = private", True),
        ("SetAccess = 'protected'", True),
        ('SetAccess = "private"', True),
        ("SetAccess = public", False),
        ("SetAccess = private, GetAccess = private", False),
        ("Access = private", False),
        ("Access = private, SetAccess = private", False),
        ("Access = protected, SetAccess = private", True),
        ("GetAccess = protected, SetAccess = private", True),
        ("SetAccess = private, Constant", False),
        ("SetAccess = {?A}", True),
        ("SetAccess = {?A}, GetAccess = {?A}", False),
        ("SetAccess = immutable", True),
        # Private in MATLAB: tests/matlab_runs/matlab-checks-8.md, section 1.
        ("SetAccess = {}", True),
        ("SetAccess = {}, GetAccess = private", False),
        ("SetAccess = private, GetAccess = {}", False),
    ],
)
def test_the_read_only_rows(make_app, tmp_path, attributes, read_only):
    head = f"properties ({attributes})" if attributes else "properties"
    files = {"C.m": classdef(f"{head}\n    % P help\n    P\nend")}
    rst = ".. mat:autoattribute:: C.P\n"
    page = build(make_app, tmp_path, files, rst)
    assert ("read-only" in page.signatures()["mat-/C.m.P"]) is read_only


def test_an_event(make_app, tmp_path):
    files = {
        "C.m": classdef(
            "events\n    % E help\n    E\nend\n"
            "events (ListenAccess = private)\n    % F help\n    F\nend"
        )
    }
    rst = ".. mat:autoclass:: C\n   :members:\n\n.. mat:autoevent:: C.F\n"
    page = build(make_app, tmp_path, files, rst)
    assert page.sections() == [[("Event Summary", ["mat-/C.m.E"])]]
    assert [desc["desctype"] for desc in page.tree.findall(addnodes.desc)] == [
        "class",
        "event",
        "event",
    ]
    assert page.signatures()["mat-/C.m.F"] == "C.F"
    assert "F help" in page.text()


@pytest.mark.parametrize(
    "rst",
    [
        ".. mat:automethod:: C.P\n",
        ".. mat:class:: C\n   :no-index:\n\n   .. mat:automethod:: P\n",
    ],
    ids=["by-name", "key-in-its-class"],
)
def test_a_member_directive_given_a_member_of_another_type(make_app, tmp_path, rst):
    page = build(make_app, tmp_path, {"C.m": ZOO}, rst)
    assert [key for key in page.signatures() if key.startswith("mat-")] == []
    assert (
        "mat:automethod cannot document /C.m.P, whose object type is attribute, not "
        "method or static method [mat.directive]"
    ) in page.warnings


def test_a_method_file_has_its_own_lines_after_the_class_file(make_app, tmp_path):
    files = {
        "@C/C.m": (
            "classdef C\n% C help\nmethods (Sealed)\n"
            "    function zeta(obj)\n        % ZETA help\n    end\n"
            "    m1(obj)\nend\nend\n"
        ),
        "@C/m1.m": "function m1(obj, a)\n% M1 help\n%\n% An `unclosed role.\nend\n",
        "@C/a1.m": "function a1(obj)\n% A1 help\nend\n",
    }
    page = build(make_app, tmp_path, files, ".. mat:autoclass:: C\n   :members:\n")
    assert page.signatures()["mat-/@C/C.m.m1"] == "sealed m1(a)"
    # bysource: the members of the class file, then the method files by name,
    # whether the class file declares them or not.
    methods = ["mat-/@C/C.m.zeta", "mat-/@C/C.m.a1", "mat-/@C/C.m.m1"]
    assert page.sections() == [[("Method Summary", methods)]]
    method_file = (tmp_path / "src" / "@C" / "m1.m").as_posix()
    assert f"{method_file}:docstring of /@C/C.m.m1:4:" in page.warnings


# --- A property and a method file of one name --------------------------------

PAIR = {
    "@C/C.m": (
        "classdef C\n% C help\n%\n% C Properties:\n%   area - the size\n%\n"
        "% C Methods:\n%   area - counts it\n"
        "properties\n    area = 1 % PROP help\n    other % OTHER help\nend\nend\n"
    ),
    "@C/area.m": "function n = area(obj, k)\n% AREA help\nend\n",
    "D.m": "classdef D < C\n% D help\nend\n",
}
BOTH = {"mat-/@C/C.m.area": "area = 1", "mat-/@C/area.m": "n = area(k)"}
# Of the two that D inherits, the property has the path.
INHERITED = {"mat-/D.m.area": "area = 1", "n = area(k)": "n = area(k)"}
ROLES = "\n".join(
    f"* :mat:{role}:`C.area`" for role in ("attr", "const", "meth", "obj")
)


@pytest.mark.parametrize(
    ("files", "rst", "shown"),
    [
        (
            PAIR,
            ".. mat:autoclass:: C\n   :members: area\n",
            {"/@C/C.m": "C", "/@C/C.m.area": "C.area", "/@C/area.m": "C.area"},
        ),
        # Without the method on a page the name would find the property in every
        # role of another project, and in this one it does not.
        (
            {**PAIR, "@C/area.m": "function area(obj)\nend\n"},
            ".. mat:autoclass:: C\n   :members: area\n",
            {"/@C/C.m": "C", "/@C/C.m.area": "/@C/C.m.area"},
        ),
        # The name finds the property of the class that is not shadowed.
        (
            {**PAIR, "z/@C/C.m": PAIR["@C/C.m"]},
            ".. mat:automethod:: C.area\n.. mat:autoattribute:: /z/@C/C.m.area\n",
            {"/@C/area.m": "C.area", "/z/@C/C.m.area": "/z/@C/C.m.area"},
        ),
    ],
    ids=["both", "the-property-alone", "of-a-shadowed-class"],
)
def test_the_inventory_names_a_property_beside_its_described_method(
    make_app, tmp_path, files, rst, shown
):
    page = build(make_app, tmp_path, files, rst)
    objects = page.app.env.domains["mat"].get_objects()
    assert {entry[0]: entry[1] for entry in objects} == shown


SETTING = pytest.mark.parametrize(
    "setting",
    ["", "matlab_inherited_members = True\n"],
    ids=["setting-off", "setting-on"],
)
METHOD_OF = ".. mat:automethod:: {}(k)\n"
PROPERTY_OF = ".. mat:autoattribute:: {}(k)\n"


def _only_inherited(auto: str, path: str) -> str:
    return (
        f"is a member that /D.m inherits, and mat:{auto} documents a member by the "
        f"class that declares it; write {path} [mat.directive]"
    )


@SETTING
@pytest.mark.parametrize(
    ("files", "rst", "written", "message"),
    [
        # The path of an inherited member names no class.
        (
            {},
            ".. mat:method:: {}(k)\n",
            "/D.m.area@B",
            "finds nothing: /D.m has no member area@B; to describe a member that the "
            "file does not declare, write area@B in the content of its class "
            "[mat.not_found]",
        ),
        # An auto directive takes a member by the class that declares it.
        ({}, METHOD_OF, "D.area", _only_inherited("automethod", "C.area")),
        # So does the hint for a name that is none.
        (
            {},
            PROPERTY_OF,
            "D.m.other",
            "finds nothing: a MATLAB name holds no / and no file extension, and a path "
            "starts with /, ./ or ../; write C.other [mat.not_found]",
        ),
        # Also in a directive that takes no member.
        (
            {},
            ".. mat:autofunction:: {}(k)\n",
            "D.m.other",
            "finds nothing: a MATLAB name holds no / and no file extension, and a path "
            "starts with /, ./ or ../; write C.other [mat.not_found]",
        ),
        # Of a property and a method, the name in a hint is the one's that the
        # directive takes by it; the other has its path.
        *(
            (
                {},
                rst,
                written,
                "finds nothing: a MATLAB name holds no / and no file extension, and a "
                f"path starts with /, ./ or ../; write {write} [mat.not_found]",
            )
            for rst, written, write in (
                (METHOD_OF, "@C/area.m", "C.area"),
                (METHOD_OF, "@C/C.m.area", "/@C/C.m.area"),
                (METHOD_OF, "D.m.area", "/@C/C.m.area"),
                (PROPERTY_OF, "@C/area.m", "/@C/area.m"),
                (PROPERTY_OF, "@C/C.m.area", "C.area"),
                (PROPERTY_OF, "D.m.area", "C.area"),
            )
        ),
        ({}, PROPERTY_OF, "/D.m.area", _only_inherited("autoattribute", "C.area")),
        ({}, PROPERTY_OF, "D.area", _only_inherited("autoattribute", "C.area")),
        ({}, PROPERTY_OF, "D.other", _only_inherited("autoattribute", "C.other")),
        # The name finds the function of the namespace, so the path is written.
        (
            {"+C/area.m": "function area\nend\n"},
            METHOD_OF,
            "D.area",
            _only_inherited("automethod", "/@C/area.m"),
        ),
        # The class that declares it does not make it a method. Of the two, the
        # property has the path.
        *(
            (
                {},
                METHOD_OF,
                written,
                f"mat:automethod cannot document {path}, whose object type is "
                "attribute, not method or static method [mat.directive]",
            )
            for written, path in (
                ("D.other", "/D.m.other"),
                ("/D.m.area", "/D.m.area"),
            )
        ),
    ],
)
def test_an_inherited_member_that_a_directive_refuses(
    make_app, tmp_path, setting, files, rst, written, message
):
    conf = f"{setting}suppress_warnings = ['mat.property_and_method']\n"
    page = build(make_app, tmp_path, {**PAIR, **files}, rst.format(written), conf)
    refused = f"{written}(k)"
    assert page.signatures() == ({} if "auto" in rst else {refused: refused})
    line = (tmp_path / "index.rst").as_posix() + ":4"
    if not message.startswith("mat:"):
        message = f"'{written}' {message}"
    assert page.warnings == (
        f"{line}: WARNING: [sphinxcontrib-matlabdomain] {message}\n"
    )


@SETTING
@pytest.mark.parametrize(
    ("files", "rst", "signatures", "links"),
    [
        pytest.param(
            {},
            f".. mat:autoclass:: C\n   :members:\n\n{ROLES}\n",
            {"mat-/@C/C.m": "class C", **BOTH, "mat-/@C/C.m.other": "other"},
            [*BOTH, *["mat-/@C/C.m.area"] * 2, *["mat-/@C/area.m"] * 2],
            id="the-class",
        ),
        pytest.param(
            {},
            ".. mat:autoclass:: C\n   :members: area\n",
            {"mat-/@C/C.m": "class C", **BOTH},
            [*BOTH],
            id="both-by-one-name",
        ),
        # A class that inherits both: section 4. The method has no address, so
        # its links go to the class that declares it, when a page describes that.
        *(
            pytest.param(
                {
                    "D.m": "classdef D < C\n% D help\n%\n% D Properties:\n"
                    "%   area - it\n%\n% D Methods:\n%   area - counts it\nend\n"
                },
                ".. mat:autoclass:: D\n   :members: area\n   :inherited-members:\n\n"
                f"{ROLES.replace('C.', 'D.')}\n{more}",
                {"mat-/D.m": "class D", **INHERITED, **described},
                ["mat-/D.m.area", *link, *["mat-/D.m.area"] * 2, *link * 2],
                id=f"inherited{name}",
            )
            for name, more, described, link in (
                ("", "", {}, []),
                (
                    "-and-declared",
                    "\n.. mat:automethod:: C.area\n",
                    {"mat-/@C/area.m": "n = C.area(k)"},
                    ["mat-/@C/area.m"],
                ),
            )
        ),
        # One of the class's own and one that it inherits: section 5.
        pytest.param(
            {"D.m": "classdef D < C\nproperties\n    area = 2 % OWN help\nend\nend\n"},
            ".. mat:autoclass:: D\n   :members: area\n   :inherited-members:\n",
            {
                "mat-/D.m": "class D",
                "mat-/D.m.area": "area = 2",
                "n = area(k)": "n = area(k)",
            },
            [],
            id="own-property",
        ),
        # The method is in the inherited list, and no page describes it.
        *(
            pytest.param(
                {
                    "D.m": "classdef D < C\n% D help\n%\n% See also area, D.area\n"
                    "properties\n    area = 2 % OWN help\nend\nend\n",
                    **more,
                },
                f".. mat:autoclass:: D\n   :members: area\n   :no-inherited-members:\n"
                f"\n{ROLES.replace('C.', 'D.')}\n",
                {"mat-/D.m": "class D", "mat-/D.m.area": "area = 2"},
                ["mat-/D.m.area"] * 2,
                id=f"own-property-alone{name}",
            )
            for name, more in (
                ("", {}),
                ("-beside-a-namespace", {"+D/f.m": "function f\nend\n"}),
            )
        ),
        pytest.param(
            {
                "D.m": "classdef D < C\nmethods\n    function area(obj)\n"
                "    % OWN help\n    end\nend\nend\n"
            },
            ".. mat:autoclass:: D\n   :members: area\n   :inherited-members:\n\n"
            f"{ROLES.replace('C.', 'D.')}\n\n.. mat:autoattribute:: C.area\n",
            {
                "mat-/D.m": "class D",
                "area = 1": "area = 1",
                "mat-/D.m.area": "area()",
                "mat-/@C/C.m.area": "C.area = 1",
            },
            [*["mat-/@C/C.m.area"] * 2, *["mat-/D.m.area"] * 2],
            id="own-method",
        ),
        *(
            pytest.param(
                {},
                f"{rst}\n{ROLES.replace('C.', 'D.')}\n",
                {**signatures, "mat-/D.m.area": attribute, method: method},
                ["mat-/D.m.area"] * 2,
                id=f"inherited-by-hand-{name}",
            )
            for name, rst, signatures, attribute, method in (
                (
                    "in-the-class",
                    ".. mat:class:: D\n\n   .. mat:attribute:: area\n\n"
                    "   .. mat:method:: area(obj)\n",
                    {"mat-/D.m": "class D"},
                    "area",
                    "area(obj)",
                ),
                (
                    "by-name",
                    ".. mat:attribute:: D.area\n\n.. mat:method:: D.area(obj)\n",
                    {},
                    "D.area",
                    "D.area(obj)",
                ),
            )
        ),
        # A directive takes the member of its own type.
        pytest.param(
            {},
            ".. mat:class:: C\n\n   .. mat:attribute:: area\n\n"
            f"   .. mat:method:: area(obj)\n\n{ROLES}\n",
            {
                "mat-/@C/C.m": "class C",
                "mat-/@C/C.m.area": "area",
                "mat-/@C/area.m": "area(obj)",
            },
            [*["mat-/@C/C.m.area"] * 2, *["mat-/@C/area.m"] * 2],
            id="by-hand",
        ),
        pytest.param(
            {},
            ".. mat:class:: C\n\n   .. mat:attribute:: /@C/C.m.area\n\n"
            "   .. mat:method:: /@C/area.m(obj)\n",
            {
                "mat-/@C/C.m": "class C",
                "mat-/@C/C.m.area": "area",
                "mat-/@C/area.m": "area(obj)",
            },
            [],
            id="by-hand-with-paths",
        ),
        pytest.param(
            {},
            ".. mat:autoattribute:: C.area\n\n.. mat:automethod:: C.area\n",
            {
                "mat-/@C/C.m.area": "C.area = 1",
                "mat-/@C/area.m": "n = C.area(k)",
            },
            [],
            id="alone",
        ),
        # The function of the namespace has the name; the paths find the others.
        pytest.param(
            {"+C/area.m": "function area\n% IN the namespace\nend\n"},
            ".. mat:autoclass:: C\n   :members: area\n\n"
            f".. mat:autofunction:: C.area\n\n{ROLES}\n"
            "* :mat:attr:`/@C/C.m.area`\n* :mat:meth:`/@C/area.m`\n",
            {"mat-/@C/C.m": "class C", **BOTH, "mat-/+C/area.m": "C.area()"},
            [*BOTH, *["mat-/+C/area.m"] * 4, *BOTH],
            id="beside-a-namespace-function",
        ),
    ],
)
def test_a_property_and_a_method_file_of_one_name(
    make_app, tmp_path, setting, files, rst, signatures, links
):
    """tests/matlab_runs/matlab-checks-24.md, sections 1, 2, 4 and 5."""
    conf = (
        f"{setting}matlab_auto_link = 'basic'\n"
        "suppress_warnings = ['mat.property_and_method']\n"
    )
    page = build(make_app, tmp_path, {**PAIR, **files}, rst, conf)
    assert page.signatures() == signatures
    assert page.links() == links
    assert page.warnings == ""


# --- Inherited members -------------------------------------------------------

FAMILY = {
    "Sub.m": classdef(
        "methods\n    function own(obj)\n        % OWN help\n    end\nend",
        "classdef Sub < Base",
        "% SUB A class.",
    ),
    "Base.m": classdef(
        "properties\n    % BP help\n    BP\nend\n"
        "methods\n"
        "    function obj = Base()\n        % BASE Make one.\n    end\n"
        "    function from_base(obj)\n"
        "        % FROM_BASE help, see `unclosed.\n"
        "    end\n"
        "end",
        "classdef Base < Top",
        "% BASE A class.",
    ),
    "Top.m": classdef(
        "methods\n    function from_top(obj)\n        % FROM_TOP help\n    end\nend",
        "classdef Top < handle",
        "% TOP A class.",
    ),
}


ON = "matlab_inherited_members = True\n"
OF_SUB = ".. mat:autoclass:: Sub\n   :members:\n\n"
OPTION = "   :inherited-members:"
LISTED = [
    ("Method Summary", ["mat-/Sub.m.own"]),
    (
        "Inherited Members",
        ["From Base: BP, from_base()", "From Top: from_top()"],
    ),
]
FULL = [
    ("Property Summary", ["mat-/Sub.m.BP"]),
    (
        "Method Summary",
        ["mat-/Sub.m.own", "mat-/Sub.m.from_base", "mat-/Sub.m.from_top"],
    ),
]
WITHOUT_TOP = [
    ("Property Summary", ["mat-/Sub.m.BP"]),
    ("Method Summary", ["mat-/Sub.m.own", "mat-/Sub.m.from_base"]),
    ("Inherited Members", ["From Top: from_top()"]),
]


def _default(value: object) -> str:
    return f"autodoc_default_options = {{'inherited-members': {value!r}}}\n"


@pytest.mark.parametrize(
    "directive",
    [
        ".. mat:autoclass:: Sub\n   :members:\n",
        # What is written at a listing holds for its classes, a negation too.
        ".. mat:autofolder:: /\n   :members: Sub\n",
    ],
    ids=["autoclass", "autofolder"],
)
@pytest.mark.parametrize(
    ("conf", "option", "sections"),
    [
        ("", "", LISTED),
        ("", OPTION, FULL),
        ("", f"{OPTION} Top", WITHOUT_TOP),
        # Top is a superclass through Base only.
        ("", f"{OPTION} Base", LISTED),
        ("", "   :no-inherited-members:", LISTED),
        (ON, "", FULL),
        (ON, OPTION, FULL),
        (ON, f"{OPTION} Top", WITHOUT_TOP),
        (ON, "   :no-inherited-members:", LISTED),
        (_default(True), "", FULL),
        (_default("Top"), "", WITHOUT_TOP),
        (_default("Top"), OPTION, FULL),
        (_default(True), "   :no-inherited-members:", LISTED),
        (_default(False), "", LISTED),
        (ON + _default("Top"), "", WITHOUT_TOP),
    ],
)
def test_inherited_members(make_app, tmp_path, directive, conf, option, sections):
    files = {**FAMILY, "Base.m": FAMILY["Base.m"].replace("see `unclosed", "closed")}
    page = build(make_app, tmp_path, files, f"{directive}{option}\n", conf)
    assert page.sections() == [sections]
    assert page.warnings == ""


# --- The inherited list ------------------------------------------------------

DIAMOND = {
    "Dia.m": classdef(
        "methods\n    function over(obj)\n        % OVER of Dia\n    end\nend",
        "classdef Dia < Left & Right & handle & matlab.mixin.Copyable",
        "% DIA",
    ),
    "Left.m": classdef(
        "events\n    LE % LE help\nend\n"
        "methods\n    function lm(obj)\n        % LM help\n    end\nend\n"
        "properties\n    LP % LP help\nend",
        "classdef Left < Top",
        "% LEFT",
    ),
    "Right.m": classdef(
        "methods\n    function both(obj)\n        % BOTH of Right\n    end\nend",
        "classdef Right < Top",
        "% RIGHT",
    ),
    "Top.m": classdef(
        "methods\n"
        "    function obj = Top()\n        % TOP Make one.\n    end\n"
        "    function both(obj)\n        % BOTH of Top\n    end\n"
        "    function over(obj)\n        % OVER of Top\n    end\n"
        "    function tm(obj)\n        % TM help\n    end\n"
        "    function bare(obj)\n    end\n"
        "end\n"
        "methods (Access = protected)\n"
        "    function prot(obj)\n        % PROT help\n    end\nend\n"
        "methods (Access = private)\n"
        "    function priv(obj)\n        % PRIV help\n    end\nend\n"
        "properties (Hidden)\n    hid % HID help\nend\n"
        "enumeration\n    Red % RED help\nend",
        "classdef Top < handle",
        "% TOP",
    ),
}
DIA_LEFT = "From Left: LP, lm(), LE"
DIA_RIGHT = "From Right: both()"


@pytest.mark.parametrize(
    ("options", "lines"),
    [
        # The direct superclasses first, then theirs; a class that MATLAB takes
        # both() from before the one it overrides; over() is Dia's own.
        ("   :members:\n", [DIA_LEFT, DIA_RIGHT, "From Top: tm()"]),
        (
            "   :members:\n   :undoc-members:\n",
            [DIA_LEFT, DIA_RIGHT, "From Top: tm(), bare()"],
        ),
        (
            "   :members:\n   :protected-members:\n   :private-members:\n",
            [DIA_LEFT, DIA_RIGHT, "From Top: tm(), prot()"],
        ),
        (
            "   :members:\n   :hidden-members:\n",
            [DIA_LEFT, DIA_RIGHT, "From Top: hid, tm()"],
        ),
        (
            "   :members:\n   :exclude-members: lm, both\n",
            ["From Left: LP, LE", "From Top: tm()"],
        ),
        ("   :members: prot, LE, over\n", ["From Left: LE", "From Top: prot()"]),
        ("   :members: tm\n", ["From Top: tm()"]),
        ("   :members: over\n", []),
        ("   :undoc-members:\n", []),
    ],
)
def test_the_lines_of_the_inherited_list(make_app, tmp_path, options, lines):
    rst = f".. mat:autoclass:: Dia\n{options}"
    page = build(make_app, tmp_path, DIAMOND, rst)
    found = dict(page.sections()[0]) if page.sections() else {}
    assert found.get("Inherited Members", []) == lines
    # Each name in :members: is a member, and the list has no address.
    assert page.warnings == ""
    assert {key for key in page.signatures() if key.startswith("mat-")} <= {
        "mat-/Dia.m",
        "mat-/Dia.m.over",
    }


@pytest.mark.parametrize(
    ("heir", "conf", "more", "line", "links"),
    [
        # No page describes the superclass: the names are text.
        ("Sub", "", "", "From Base: BP, from_base()", []),
        (
            "Sub",
            "",
            ".. mat:autoclass:: Base\n   :members: BP\n",
            "From Base: BP, from_base()",
            ["mat-/Base.m", "mat-/Base.m.BP"],
        ),
        # The member under the class comes first.
        (
            "Sub",
            "",
            ".. mat:autoclass:: Base\n   :members: BP, from_base\n   "
            ":exclude-members: Base\n\n.. mat:method:: Sub.from_base(obj)\n",
            "From Base: BP, from_base()",
            ["mat-/Base.m", "mat-/Base.m.BP", "mat-/Sub.m.from_base"],
        ),
        (
            "Sub",
            "add_function_parentheses = False\n",
            ".. mat:method:: Sub.from_base(obj)\n",
            "From Base: BP, from_base",
            ["mat-/Sub.m.from_base"],
        ),
        # Of a property and a method, the property has the path under the class.
        (
            "D",
            "",
            ".. mat:attribute:: D.area\n\n.. mat:method:: D.area(k)\n\n"
            ".. mat:automethod:: C.area\n",
            "From C: area, other, area()",
            ["mat-/D.m.area", "mat-/@C/area.m"],
        ),
        # The class's own property has it.
        (
            "Own",
            "",
            ".. mat:attribute:: Own.area\n\n.. mat:autoattribute:: C.area\n",
            "From C: other, area()",
            [],
        ),
    ],
    ids=["text", "declared", "by-hand", "no-parentheses", "pair", "own-property"],
)
def test_what_the_inherited_list_links_to(
    make_app, tmp_path, heir, conf, more, line, links
):
    files = {
        **FAMILY,
        **PAIR,
        "Own.m": "classdef Own < C\nproperties\n    area = 2 % OWN\nend\nend\n",
    }
    conf += "suppress_warnings = ['mat.property_and_method']\n"
    rst = f".. mat:autoclass:: {heir}\n   :members:\n\n{more}"
    page = build(make_app, tmp_path, files, rst, conf)
    (title, lines) = page.sections()[0][-1]
    assert (title, lines[0]) == ("Inherited Members", line)
    assert page.links() == links


def test_a_line_of_the_inherited_list_is_one_node(make_app, tmp_path):
    rst = ".. mat:autoclass:: Dia\n   :members:\n"
    page = build(make_app, tmp_path, DIAMOND, rst)
    tree = page.app.env.get_doctree("index")
    lines = list(tree.findall(class_documenters.inherited_line))
    assert [(line["line"].name, len(line.children)) for line in lines] == [
        ("Left", 0),
        ("Right", 0),
        ("Top", 0),
    ]
    assert list(tree.findall(addnodes.pending_xref)) == []


PAGES = {
    "src/Kid.m": "classdef Kid < Par\n% KID\nend\n",
    "src/Son.m": "classdef Son < Par\n% SON\nend\n",
    "src/a&b/@Par/Par.m": "classdef Par\n% PAR\nend\n",
    "src/a&b/@Par/x.m": "function x(obj)\n% X help\nend\n",
    "src/a&b/@Par/z.m": "function z(obj)\n% Z help\nend\n",
    "index.rst": "T\n=\n\n.. toctree::\n\n   api/kid\n",
    "api/kid.rst": "Kid\n===\n\n.. mat:autoclass:: Kid\n   :members:\n",
    "par.rst": (
        ":orphan:\n\nPar\n===\n\n.. mat:autoclass:: Par\n   :members: x\n\n"
        ".. mat:autoclass:: Son\n   :members:\n"
    ),
}
_PAR = "#mat-/a&amp;b/@Par/Par.m"


def _html(page: str) -> str:
    return (
        f'<p class="mat-inherited">From <a href="{page}{_PAR}"><code>Par</code></a>: '
        f'<a href="{page}{_PAR}.x"><code>x()</code></a>, '
        "<code>z()</code></p>"
    )


@pytest.mark.parametrize(
    ("builder", "lines"),
    [
        ("html", {"api/kid.html": _html("../par.html"), "par.html": _html("")}),
        (
            "dirhtml",
            {"api/kid/index.html": _html("../../par/"), "par/index.html": _html("")},
        ),
        ("text", {"api/kid.txt": 'From "Par": "x()", "z()"'}),
        # The document has no page of Par, so its names are text.
        (
            "latex",
            {
                "t.tex": (
                    "From \\sphinxcode{\\sphinxupquote{Par}}: "
                    "\\sphinxcode{\\sphinxupquote{x()}}, "
                    "\\sphinxcode{\\sphinxupquote{z()}}"
                )
            },
        ),
    ],
)
def test_the_inherited_list_in_each_builder(make_app, tmp_path, builder, lines):
    # Kid and Son have one line, which has other addresses on each page.
    app = _build_pages(make_app, tmp_path, builder)
    assert app.warning.getvalue() == ""
    for path, line in lines.items():
        assert line in (Path(app.outdir) / path).read_text(encoding="utf-8")


def _build_pages(make_app: Any, source: Path, builder: str) -> Any:
    """Build `PAGES` in ``source``."""
    conf = (
        "extensions = ['sphinxcontrib.matlab']\n"
        "matlab_src_code_project_root = 'src'\n"
        "matlab_src_search_path = ['/', '/a&b/']\n"
        "latex_documents = [('index', 't.tex', 'T', 'A', 'manual')]\n"
    )
    for path, content in {**PAGES, "conf.py": conf}.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(content, encoding="utf-8")
    app = make_app(builder, srcdir=source)
    app.build()
    return app


def test_the_inherited_list_follows_the_pages_of_the_superclass(make_app, tmp_path):
    # The page of Kid is written again, and is not read again.
    _build_pages(make_app, tmp_path, "html").cleanup()
    page = tmp_path / "par.rst"
    text = page.read_text(encoding="utf-8").replace(":members: x", ":members: z")
    page.write_text(text, encoding="utf-8")
    app = make_app("html", srcdir=tmp_path)
    found: list[str] = []
    app.connect("env-before-read-docs", lambda _a, _e, names: found.extend(names))
    app.build()
    assert found == ["par"]
    kid = (Path(app.outdir) / "api" / "kid.html").read_text(encoding="utf-8")
    assert f'<code>x()</code>, <a href="../par.html{_PAR}.z">' in kid


def test_the_inherited_list_warns_for_the_names_of_superclasses(make_app, tmp_path):
    # As the help text and the auto directive do for the names they look up.
    files = {
        "Low.m": classdef(
            "", "classdef Low < Twin", "% LOW\n    % See also Twin, Gone"
        ),
        "a/Twin.m": classdef("", "classdef Twin < Gone", "% TWIN in a"),
        "b/Twin.m": classdef("", "classdef Twin", "% TWIN in b"),
        "off/Gone.m": classdef("", "classdef Gone", "% GONE off the path"),
    }
    conf = (
        "matlab_src_search_path = ['/', '/a/', '/b/']\nmatlab_warn_shadowed = True\n"
        "matlab_src_off_path_folders = ['/off/']\n"
        "matlab_auto_link = 'basic'\n"
    )
    rst = ".. mat:autoclass:: Low\n   :members:\n\n.. mat:autoclass:: Twin\n"
    page = build(make_app, tmp_path, files, rst, conf)
    found = [
        re.search(r"([^/]*):(\d+): WARNING: .*?('\w+').*\[(.*)\]", line).groups()  # pyright: ignore[reportOptionalMemberAccess]
        for line in page.warnings.splitlines()
    ]
    assert sorted(found) == [
        ("Low.m", "1", "'Twin'", "mat.shadowed"),
        ("Low.m", "3", "'Gone'", "mat.off_path"),
        ("Low.m", "3", "'Twin'", "mat.shadowed"),
        ("Twin.m", "1", "'Gone'", "mat.off_path"),
        ("index.rst", "7", "'Twin'", "mat.shadowed"),
    ]


@pytest.mark.parametrize(
    ("before", "number"),
    # After a list and, in the content of the class, before it.
    [("", "0"), ("", "x"), (OF_SUB, "0"), (f"{OF_SUB}   Text.\n\n   ", "0")],
)
def test_the_directive_of_the_inherited_list_is_not_for_a_page(
    make_app, tmp_path, before, number
):
    rst = f"{before}.. mat:inheritedlist:: {number}\n"
    page = build(make_app, tmp_path, FAMILY, rst)
    line = 3 + rst.count("\n")
    error = f"index.rst:{line}: ERROR: mat:inheritedlist is not for a page."
    assert error in page.warnings
    assert page.warnings.count("ERROR") == 1
    # The class keeps its list.
    assert page.sections() == ([LISTED] if before else [])


def test_an_inherited_member_is_described_under_the_class(make_app, tmp_path):
    rst = ".. mat:autoclass:: Sub\n   :members: from_base\n   :inherited-members:\n"
    page = build(make_app, tmp_path, FAMILY, rst)
    assert "Inherited from Base. FROM_BASE help" in page.text()
    pending = [
        node["reftarget"]
        for node in page.app.env.get_doctree("index").findall(addnodes.pending_xref)
    ]
    assert pending == ["/Base.m"]
    base_file = (tmp_path / "src" / "Base.m").as_posix()
    # The help text keeps the source and lines of the base class's file.
    assert f"{base_file}:docstring of /Base.m.from_base:" in page.warnings


@pytest.mark.parametrize(
    "option", ["", f"{OPTION}\n"], ids=["inherited-list", "in-full"]
)
@pytest.mark.parametrize(
    ("changed", "read"),
    [
        ("Sub.m", ["index"]),
        ("Base.m", ["index"]),
        ("Top.m", ["index"]),
        ("@Fold/act.m", ["index"]),
        ("Lone.m", []),
    ],
)
def test_the_page_is_read_again_when_a_file_it_shows_changes(
    make_app, tmp_path, option, changed, read
):
    files = {
        **FAMILY,
        "@Fold/Fold.m": classdef("", "classdef Fold", "% FOLD A class folder."),
        "@Fold/act.m": "function act(obj)\n% ACT help\nend\n",
        "Lone.m": classdef("", "classdef Lone", "% LONE is not shown."),
    }
    rst = (
        f".. mat:autoclass:: Sub\n   :members:\n{option}\n"
        ".. mat:autoclass:: Fold\n   :members:\n"
    )
    page = build(make_app, tmp_path, files, rst)
    assert "ACT help" in page.text()
    page.app.cleanup()
    path = tmp_path / "src" / changed
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    again = make_app("html", srcdir=tmp_path)
    found: list[str] = []
    again.connect("env-before-read-docs", lambda _a, _e, names: found.extend(names))
    again.build()
    assert found == read


_NO_MEMBER = (
    "finds nothing: /Sub.m has no member {key}; to describe a member that the file "
    "does not declare, write {key} in the content of its class [mat.not_found]"
)


@SETTING
@pytest.mark.parametrize(
    ("written", "anchors", "warned"),
    [
        ("Sub.from_base(obj)", ["mat-/Sub.m.from_base"], None),
        ("/Sub.m.from_top(obj)", ["mat-/Sub.m.from_top"], None),
        # The short name of the member, in the namespace of the class.
        ("from_base", ["mat-/Sub.m.from_base"], None),
        # A constructor is not inherited.
        ("Sub.Base", [], "Base"),
    ],
    ids=["by-name", "by-path", "short-name", "constructor"],
)
def test_a_page_describes_an_inherited_member_by_hand(
    make_app, tmp_path, setting, written, anchors, warned
):
    files = {**FAMILY, "+Sub/f.m": "function f()\nend\n"}
    rst = ".. mat:namespace:: Sub\n   :no-index:\n\n" if written == "from_base" else ""
    rst += f".. mat:method:: {written}\n"
    page = build(make_app, tmp_path, files, rst, setting)
    signatures = page.app.env.get_doctree("index").findall(addnodes.desc_signature)
    assert [each for node in signatures for each in node["ids"]] == anchors
    name = written.removesuffix("(obj)")
    message = _NO_MEMBER.format(key=warned)
    assert (f"{name!r} {message}" in page.warnings) == (warned is not None)
    assert ("mat.not_found" in page.warnings) == (warned is not None)
    # The page is read again when a superclass changes, as its members decide.
    page.app.cleanup()
    base = tmp_path / "src" / "Base.m"
    base.write_text(base.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    again = make_app("html", srcdir=tmp_path)
    found: list[str] = []
    again.connect("env-before-read-docs", lambda _a, _e, names: found.extend(names))
    again.build()
    assert found == ["index"]


KID = classdef(
    "",
    "classdef Kid < Base",
    "% KID Calls from_top() and own().\n"
    "    %\n"
    "    % See also from_base, Kid.from_top, BP",
)


@SETTING
@pytest.mark.parametrize(
    ("links", "targets"),
    [
        (
            "all",
            ["/Kid.m.from_top", "/Kid.m.from_base", "/Kid.m.from_top", "/Kid.m.BP"],
        ),
        ("basic", ["/Kid.m.from_base", "/Kid.m.from_top", "/Kid.m.BP"]),
    ],
)
def test_help_text_links_an_inherited_member_under_the_class(
    make_app, tmp_path, setting, links, targets
):
    # No member is written, so only the links read the superclasses.
    conf = f"{setting}matlab_auto_link = {links!r}\n"
    page = build(
        make_app, tmp_path, {**FAMILY, "Kid.m": KID}, ".. mat:autoclass:: Kid\n", conf
    )
    pending = [
        node["reftarget"]
        for node in page.app.env.get_doctree("index").findall(addnodes.pending_xref)
        if node["reftarget"].startswith("/Kid.m.")
    ]
    # own is no member of Kid, nor of a superclass: it stays text.
    assert pending == targets
    # Top gives from_top: the page is read again when Top changes.
    page.app.cleanup()
    top = tmp_path / "src" / "Top.m"
    top.write_text(top.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    again = make_app("html", srcdir=tmp_path)
    found: list[str] = []
    again.connect("env-before-read-docs", lambda _a, _e, n: found.extend(n))
    again.build()
    assert found == ["index"]
