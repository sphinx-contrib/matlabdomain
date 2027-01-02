"""``domain``: the directives, roles and callbacks of the domain ``mat``.

Every test builds a small project with Sphinx's test application. The pages
use hand-written directives only; the auto directives arrive with the
documenters. ``domain_probe`` stands in for the modules above ``domain``.
The project has ``.m`` files and gadget files of the made-up file type of the
test suite, whose member separator is ``/``.
"""

import inspect
import io
import os
import re
import sys
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest
from docutils import nodes
from sphinx import addnodes
from sphinx.builders.html import StandaloneHTMLBuilder
from sphinx.util.parallel import parallel_available
from test_index import NEEDS_DENY
from toy_file_type import Toy

from sphinxcontrib.matlab import domain
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.naming import ROOT
from sphinxcontrib.matlab.page_records import Described, PageRecords

FUNCTION = "function {name}\nend\n"

PROJECT = {
    "tools/scale.m": "function y = scale(x)\n% SCALE Scale it.\ny = x;\nend\n",
    "tools/bad-class.m": "classdef Thing\nmethods\nfunction run(obj)\nend\nend\nend\n",
    "+geom/Circle.m": (
        "classdef Circle\n% CIRCLE A circle.\nproperties\nr = 1\nend\n"
        "methods\nfunction a = area(obj)\na = obj.r;\nend\nend\nend\n"
    ),
    "+geom/+sub/inner.m": FUNCTION.format(name="inner"),
    "alpha/f.m": FUNCTION.format(name="f"),
    "alpha/sub/deep.m": FUNCTION.format(name="deep"),
    "beta/f.m": FUNCTION.format(name="f"),
    "c/g.m": FUNCTION.format(name="g"),
    "c/private/g.m": FUNCTION.format(name="g"),
    "d/g.m": FUNCTION.format(name="g"),
    "bad-name.m": FUNCTION.format(name="bad"),
    "x/+multi/a.m": FUNCTION.format(name="a"),
    "y/+multi/b.m": FUNCTION.format(name="b"),
    "@Box/Box.m": "classdef Box\nend\n",
    "@Box/open.m": FUNCTION.format(name="open"),
    "broken.toy": "not a gadget\n",
    "two  sp/g2.m": FUNCTION.format(name="g2"),
    "two sp/g2.m": FUNCTION.format(name="g2"),
    "two\u00a0sp/g2.m": FUNCTION.format(name="g2"),
    " lead/f.m": FUNCTION.format(name="f"),
    "lead/f.m": FUNCTION.format(name="f"),
    "excluded/hidden.m": FUNCTION.format(name="hidden"),
    "gizmo.toy": "gadget\nA gizmo.\n- Lid\n- Group/Gain\n",
    "thing.m": FUNCTION.format(name="thing"),
    "thing.toy": "gadget\n",
}

CONF = """\
import sys
sys.path.insert(0, {tests!r})
from sphinxcontrib.matlab import extension
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from toy_file_type import Toy
import toy_pages
import domain_probe
from project_folders import every_folder
matlab_src_code_project_root = 'code'
matlab_src_search_path = every_folder('code')
matlab_src_exclude_patterns = ['excluded/*']
FILE_TYPES = FileTypes([MFileType(), Toy()])
AFTER = []
{extra}
def setup(app):
    domain_probe.setup(app)
    metadata = extension.setup_with(
        app, FILE_TYPES, (*extension.pages(), toy_pages.PAGES)
    )
    for step in AFTER:
        step(app)
    return metadata
"""

TESTS = str(Path(__file__).resolve().parent)


def write(source: Path, pages: dict[str, str], conf: str = "", files=None) -> None:
    """Write a project, its pages and a conf.py that sets it up."""
    for name, text in (PROJECT if files is None else files).items():
        target = source / "code" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            target.write_bytes(text)
        else:
            target.write_text(text, encoding="utf-8")
    for name, text in pages.items():
        (source / f"{name}.rst").write_text(text, encoding="utf-8")
    (source / "conf.py").write_text(
        CONF.format(tests=TESTS, extra=conf), encoding="utf-8"
    )


def build(make_app, source: Path, pages, conf="", buildername="html", **kwargs):
    """Write the project and build it; return the application."""
    write(source, pages if isinstance(pages, dict) else {"index": pages}, conf)
    app = make_app(buildername, srcdir=source, **kwargs)
    app.build()
    return app


def warnings_of(app) -> list[str]:
    """Return the warnings of an application, with ``SRC`` for its source directory."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
    text = text.replace(Path(app.srcdir).as_posix(), "SRC")
    text = text.replace(str(Path(app.srcdir)), "SRC")
    lines = [line for line in text.splitlines() if line.strip()]
    # Sphinx words the location of its own warnings with the system's
    # separator; the package's use / on every system.
    return [location.replace("\\", "/") + rest for location, rest in map(_split, lines)]


def _split(line: str) -> tuple[str, str]:
    """Split a warning line into its location and the rest."""
    location, found, rest = line.partition(": WARNING")
    return (location, found + rest) if found else ("", line)


def signatures(app, page="index") -> list[str]:
    """Return ``<anchor or -> <text>`` of each signature of a page, in order."""
    doctree = app.env.get_doctree(page)
    return [shown_signature(node) for node in doctree.findall(addnodes.desc_signature)]


def shown_signature(node: addnodes.desc_signature) -> str:
    """Return ``<anchor or -> <text>`` of one signature."""
    return f"{node['ids'][0] if node['ids'] else '-'} {node.astext()}"


def entries(app, page="index") -> list[str]:
    """Return the general index entries of a page."""
    doctree = app.env.get_doctree(page)
    return [
        f"{entry[1]} -> {entry[2]}"
        for node in doctree.findall(addnodes.index)
        for entry in node["entries"]
    ]


def resolved(app, page: str) -> nodes.document:
    """Return the doctree of a page with its references resolved."""
    resolve = app.env.get_and_resolve_doctree
    tags = (
        {"tags": app.builder.tags}
        if "tags" in inspect.signature(resolve).parameters
        else {}
    )
    return resolve(page, app.builder, **tags)


def items(app, page="index") -> list[str]:
    """Return what each item of the page's bullet list became.

    ``<text> -> <target> | <title>``, ``<text> -> -`` when it is no link.
    """
    doctree = resolved(app, page)
    result = []
    for item in doctree.findall(nodes.list_item):
        found = next(iter(item.findall(nodes.reference)), None)
        if found is None:
            result.append(f"{item.astext()} -> -")
            continue
        target = found.get("refuri") or f"#{found.get('refid')}"
        title = found.get("reftitle", "")
        result.append(f"{found.astext()} -> {target} | {title}")
    return result


def bullets(*roles: str) -> str:
    """Return a bullet list with one role in each item."""
    return "".join(f"* {role}\n" for role in roles)


# --- The domain class -------------------------------------------------------


def test_the_domain_class_has_a_directive_and_a_role_for_every_object_type():
    made = domain.domain_class(FileTypes([MFileType(), Toy()]))
    assert (made.name, made.label, made.data_version) == ("mat", "MATLAB", 46)
    assert sorted(made.directives) == [
        "attribute",
        "class",
        "currentfolder",
        "data",
        "event",
        "folder",
        "function",
        "gadget",
        "method",
        "namespace",
        "part",
        "script",
        "staticmethod",
    ]
    assert sorted(made.roles) == [
        "attr",
        "class",
        "const",
        "data",
        "enum",
        "event",
        "folder",
        "func",
        "gadget",
        "meth",
        "namespace",
        "obj",
        "part",
        "scpt",
        "sidecar",
    ]
    assert made.object_types["gadget"].roles == ("gadget", "obj")
    assert list(made.object_types)[-3:] == ["folder", "namespace", "sidecar"]
    assert made.initial_data == {
        "index": None,
        "members": {},
        "records": PageRecords(),
    }


def test_two_domain_classes_share_nothing():
    first = domain.domain_class(FileTypes([MFileType()]))
    second = domain.domain_class(FileTypes([MFileType(), Toy()]))
    assert first is not second
    assert first.initial_data["records"] is not second.initial_data["records"]
    assert first.roles["func"] is not second.roles["func"]
    assert "gadget" not in first.directives
    assert "gadget" in second.directives


def test_of_is_valid_from_the_index_stage_on(make_app, tmp_path):
    app = build(make_app, tmp_path / "docs", "Title\n=====\n")
    project = domain.of(app.env)
    assert project.index is app.env.domaindata["mat"]["index"]
    assert project.records is app.env.domaindata["mat"]["records"]
    assert project.settings == project.index.settings
    app.env.domains["mat"].stage = None
    message = (
        "The MATLAB project is not indexed yet; domain.of(env) is valid from "
        "builder-inited on."
    )
    with pytest.raises(RuntimeError, match=f"^{re.escape(message)}$"):
        domain.of(app.env)


# --- Signatures -------------------------------------------------------------

_NO_NAME = (
    "a MATLAB name holds no / and no file extension, and a path starts with /, ./ or "
    "../"
)
NO_FILE = (
    "finds nothing: it is a path, and the project has no such file; write the path "
    "of a file of the project, or a MATLAB name for an object without a file "
    "[mat.not_found]"
)

# Each block of a page, with the signatures it shows: "<anchor> <text>", or
# "- <text>" for a signature that describes nothing.
SIGNATURES = [
    (".. mat:function:: scale(x, [y])", ["mat-/tools/scale.m scale(x, [y])"]),
    (
        ".. mat:class:: geom.Circle\n\n   .. mat:method:: area(obj)\n"
        "   .. mat:attribute:: geom.Circle.r",
        [
            "mat-/+geom/Circle.m class geom.Circle",
            "mat-/+geom/Circle.m.area area(obj)",
            "mat-/+geom/Circle.m.r r",
        ],
    ),
    # A member outside its owner: the owner's MATLAB name before its key.
    (".. mat:method:: geom.Circle.area", ["- geom.Circle.area()"]),
    # CHF-08: the whole file name of a file MATLAB cannot call.
    (".. mat:function:: /bad-name.m", ["mat-/bad-name.m /bad-name.m()"]),
    # A hand-written signature that finds nothing (finding 6 of #380).
    (".. mat:function:: Manual", ["mat-Manual Manual()"]),
    (
        ".. mat:function:: nmpkg.sub.written",
        ["mat-nmpkg.sub.written nmpkg.sub.written()"],
    ),
    (".. mat:function:: /tools/written", ["- /tools/written"]),
    (".. mat:function:: /a//b", ["- /a//b"]),
    # White space in a path is kept as it is (finding 5 of #380).
    (".. mat:function:: /two  sp/g2.m", ["mat-/two~20~20sp/g2.m g2()"]),
    (".. mat:function:: / lead/f.m", ["mat-/~20lead/f.m f()"]),
    (".. mat:function:: /lead/f.m", ["mat-/lead/f.m f()"]),
    (".. mat:function:: /two sp/g2.m", ["mat-/two~20sp/g2.m g2()"]),
    (".. mat:function:: /two\u00a0sp/g2.m", ["mat-/two\u00a0sp/g2.m g2()"]),
    # Several files of one name: the first on the search path, which another
    # directive describes above.
    (".. mat:function:: f", ["- f()"]),
    # The made-up file type: its members follow "/".
    (
        ".. mat:gadget:: gizmo\n\n   .. mat:part:: Lid\n"
        "   .. mat:part:: gizmo/Group/Gain\n   .. mat:part:: /gizmo.toy/Lid",
        [
            "mat-/gizmo.toy gizmo",
            "mat-/gizmo.toy/Lid Lid",
            "mat-/gizmo.toy/Group/Gain Group/Gain",
            "- Lid",
        ],
    ),
    (".. mat:part:: /gizmo.toy/Lid", ["- gizmo/Lid"]),
    # An owner without a file: its members follow ".".
    (
        ".. mat:class:: Manual2\n\n   .. mat:method:: run",
        ["mat-Manual2 class Manual2", "mat-Manual2.run run()"],
    ),
    # :reference: gives the object; the signature gives the MATLAB name.
    (".. mat:script:: shown\n   :reference: /thing.m", ["mat-/thing.m shown"]),
    (
        ".. mat:data:: /thing.toy\n   :reference: /thing.toy",
        ["mat-/thing.toy /thing.toy"],
    ),
    (
        ".. mat:function:: odd\n   :reference: / lead/f.m",
        ["- odd()"],
    ),
    (".. mat:function:: gone\n   :reference: /a//b", ["- gone"]),
    (
        ".. mat:function:: inner\n   :reference: /+geom/+sub/inner.m\n"
        "   :annotation: = 1",
        ["mat-/+geom/+sub/inner.m inner() = 1"],
    ),
    (".. mat:function:: y = /alpha/f.m", ["mat-/alpha/f.m y = f()"]),
    (".. mat:function:: /beta/f.m\n   :no-index:", ["- f()"]),
    ('.. mat:function:: "unclosed', ['mat-~22unclosed "unclosed()']),
    (".. mat:function:: /c/g.m(]", ["- /c/g.m(]"]),
    (".. mat:function:: (x)", ["- (x)"]),
    (".. mat:function:: /c/g.m([a, b], c])", ["mat-/c/g.m g([a, b], c)"]),
    (
        ".. mat:function:: /c/private/g.m(a[, b[, c]])",
        ["mat-/c/private/g.m g(a, [b, [c]])"],
    ),
    (
        ".. mat:function:: /thing.m(a], [b)\n   :no-index:\n\n"
        "   :param a: The value.\n   :type a: double",
        ["- thing(a, [b])"],
    ),
    # An owner without a MATLAB name; a member key that is none.
    (
        ".. mat:class:: /tools/bad-class.m\n\n   .. mat:method:: run\n"
        "   .. mat:method:: bad/",
        [
            "mat-/tools/bad-class.m class /tools/bad-class.m",
            "mat-/tools/bad-class.m.run run()",
            "- bad/",
        ],
    ),
    # A member is no owner: in its content, a member directive looks its name up.
    (
        ".. mat:gadget:: gizmo/Group/Gain\n   :no-index:\n"
        "   :reference: /gizmo.toy/Group/Gain\n\n   .. mat:part:: Lid",
        ["- gizmo/Group/Gain", "mat-Lid Lid"],
    ),
    # Quotation marks are no part of the notation.
    ('.. mat:function:: "Quoted"', ['mat-~22Quoted~22 "Quoted"()']),
    # From a current folder, ./ and ../ are read from it.
    (
        ".. mat:currentfolder:: /alpha/\n.. mat:function:: ./sub/deep.m\n"
        ".. mat:function:: ../d/g.m\n.. mat:function:: ../../x\n"
        ".. mat:function:: ./no-name.m",
        [
            "mat-/alpha/sub/deep.m deep()",
            "mat-/d/g.m g()",
            "- ../../x",
            "- ./no-name.m",
        ],
    ),
    # A :reference: with text after it, and one in quotation marks.
    (".. mat:function:: alpha\n   :reference: /alpha.m (x)", ["- alpha"]),
    ('.. mat:function:: quoted\n   :reference: "/quoted.m"', ["- quoted"]),
    # Parentheses inside the arguments pair up, as on 0.x, also
    # after outputs.
    (".. mat:function:: Manual3(A(:))", ["mat-Manual3 Manual3(A(:))"]),
    (".. mat:function:: g = Manual4(x(1))", ["mat-Manual4 g = Manual4(x(1))"]),
    (".. mat:function:: Manual5(x", ["- Manual5(x"]),
    # A parenthesis inside a MATLAB text is part of the text, as on 0.x; a text
    # that does not close leaves the ( open.
    (
        '.. mat:function:: Manual6(delimiter="(")',
        ['mat-Manual6 Manual6(delimiter="(")'],
    ),
    (
        """.. mat:function:: Manual7(c = ')', x', s = "x"')""",
        ["""mat-Manual7 Manual7(c = ')', x', s = "x"')"""],
    ),
    ('.. mat:function:: Manual8(s = ")', ['- Manual8(s = ")']),
    # A folder takes no arguments: its parentheses belong to its name.
    (".. mat:function:: /tools (old)/", ["- /tools (old)/"]),
    # A signature that only starts with the text of its :reference:.
    (
        ".. mat:function:: /tools/scale.mm\n   :reference: /tools/scale.m\n"
        "   :no-index:",
        ["- /tools/scale.m()"],
    ),
    # A member key with white space inside: no page could write its reference.
    (
        ".. mat:class:: /tools/bad-class.m\n   :no-index:\n\n"
        "   .. mat:method:: two words",
        ["- class /tools/bad-class.m", "- two words"],
    ),
    # In a class's content a path names a member of that class, and no other object.
    (
        ".. mat:class:: /+geom/Circle.m\n   :no-index:\n\n"
        "   .. mat:method:: /+geom/Circle.m.area(p)\n      :no-index:\n\n"
        "   .. mat:method:: /tools/scale.m\n\n"
        "   .. mat:method:: /tools/bad-class.m.run\n",
        [
            "- class geom.Circle",
            "- area(p)",
            "- /tools/scale.m",
            "- /tools/bad-class.m.run",
        ],
    ),
    # The member has the name that its class has on the page.
    (
        ".. mat:class:: Fancy\n   :reference: /+geom/Circle.m\n   :no-index:\n\n"
        "   .. mat:method:: /+geom/Circle.m.other",
        ["- class Fancy", "mat-/+geom/Circle.m.other other()"],
    ),
    # In a namespace, an object without a file has the namespace's name.
    (
        ".. mat:namespace:: geom\n   :no-index:\n\n.. mat:function:: other\n\n"
        ".. mat:currentfolder:: None",
        ["- namespace geom", "mat-geom.other geom.other()"],
    ),
    # A name that no MATLAB name could be, of no file: a command-line tool.
    (".. mat:function:: my-tool", ["mat-my-tool my-tool()"]),
    # A name with a / or an extension of a file that is not there.
    (".. mat:function:: nowhere/x.m", ["- nowhere/x.m"]),
    # A member that its file does not have, by its path and by its MATLAB name.
    # MATLAB does have members that no .m file declares, such as a method in a
    # MEX file (tests/matlab_runs/matlab-checks-3.md, sixth run): a page
    # describes one in the content of its class.
    (".. mat:method:: /+geom/Circle.m.extra", ["- /+geom/Circle.m.extra"]),
    (".. mat:method:: geom.Circle.extra", ["- geom.Circle.extra"]),
    (
        ".. mat:class:: geom.Circle\n   :no-index:\n\n   .. mat:method:: extra",
        ["- class geom.Circle", "mat-/+geom/Circle.m.extra extra()"],
    ),
    # A file that is no class has no members, and a method file names its method.
    (".. mat:function:: scale.m", ["- scale.m"]),
    (".. mat:method:: /tools/scale.m.extra", ["- /tools/scale.m.extra"]),
    (".. mat:method:: /@Box/open.m", ["mat-/@Box/Box.m.open Box.open()"]),
    # A file whose object type is not known is described by what the page says.
    (".. mat:function:: /broken.toy", ["mat-/broken.toy /broken.toy()"]),
    # Nobody knows its members either.
    (
        ".. mat:part:: /broken.toy/Lid\n   :no-index:",
        ["- /broken.toy/Lid"],
    ),
    # The patterns leave the file out.
    (".. mat:function:: /excluded/hidden.m", ["- /excluded/hidden.m"]),
    # In the content of a refused class a member names nothing, and only the
    # class has a warning; an object an auto directive finds is described.
    (
        ".. mat:class:: /nowhere.m\n\n   .. mat:method:: run\n"
        "   .. mat:function:: inner\n      :reference: /+geom/+sub/inner.m\n"
        "      :no-index:\n",
        ["- /nowhere.m", "- run", "- inner()"],
    ),
    # A member of a class without a MATLAB name has none either.
    (
        ".. mat:method:: /tools/bad-class.m.run\n   :no-index:",
        ["- /tools/bad-class.m.run()"],
    ),
    (".. mat:function:: .leading", ["- .leading"]),
    (
        ".. mat:class:: geom.Circle\n   :no-index:\n\n"
        "   .. mat:method:: ../../../above.m",
        ["- class geom.Circle", "- ../../../above.m"],
    ),
    # The outputs stand before the name, as MATLAB's help shows them
    # (tests/matlab_runs/matlab-checks-4.md, section 3, and matlab-checks-24.md,
    # section 6), and are written there. The object is Out0, not the whole line.
    (".. mat:function:: [r] = Out0(x)", ["mat-Out0 [r] = Out0(x)"]),
    (
        ".. mat:function:: [total count]=Out1(x, y)",
        ["mat-Out1 [total, count] = Out1(x, y)"],
    ),
    # Without a file, r = Out2 has no other reading; [] is no output.
    (".. mat:function:: r = Out2", ["mat-Out2 r = Out2()"]),
    (
        ".. mat:function:: varargout = Out3(varargin)",
        ["mat-Out3 varargout = Out3(varargin)"],
    ),
    (".. mat:function:: [] = Out4(x)", ["mat-Out4 Out4(x)"]),
    (
        ".. mat:class:: Out5(x)\n\n   .. mat:method:: [a, b] = two(k)\n"
        "      :sealed:\n\n   .. mat:staticmethod:: r = st(k)\n",
        [
            "mat-Out5 class Out5(x)",
            "mat-Out5.two sealed [a, b] = two(k)",
            "mat-Out5.st static r = st(k)",
        ],
    ),
    # A comma or a bracket in a text or in a value is part of the argument.
    (
        """.. mat:function:: Args0(delimiter=",", x={1,2}, y='a[1]')""",
        [
            """mat-Args0 Args0(delimiter=",", x={1,2}, y='a[1]')""",
            'delimiter=","',
            "x={1,2}",
            "y='a[1]'",
        ],
    ),
    (
        ".. mat:function:: Args1(x=[1,2], y=cat(1,[3,4],{5,6})[, z=-[7,8]])",
        [
            "mat-Args1 Args1(x=[1,2], y=cat(1,[3,4],{5,6}), [z=-[7,8]])",
            "x=[1,2]",
            "y=cat(1,[3,4],{5,6})",
            "z=-[7,8]",
        ],
    ),
    (
        ".. mat:function:: Args2(f=@(a,b)[a,b], t=x'[, ~[, u=~[1,2]]])",
        [
            "mat-Args2 Args2(f=@(a,b)[a,b], t=x', [~, [u=~[1,2]]])",
            "f=@(a,b)[a,b]",
            "t=x'",
            "~",
            "u=~[1,2]",
        ],
    ),
    (
        ".. mat:function:: Args3(x={1,2, y)",
        ["mat-Args3 Args3(x={1,2, y)", "x={1,2, y"],
    ),
]


NO_PATH_TEXT = (
    "names no object of the project and cannot be the path of one; write a MATLAB "
    "name or a path such as /tools/f.m"
)
OUTPUTS_TEXT = ", with outputs as in r = f(x) or [a, b] = f(x)"


@pytest.mark.parametrize(
    ("argument", "shown", "message"),
    [
        (
            "function:: f(x) -> total, count",
            "f(x)",
            "'f(x) -> total, count' has a '->', which is no MATLAB; the text after it "
            "is left out. Write the outputs as the function line has them: "
            "[total, count] = f(x)",
        ),
        (
            "function:: f -> a cell array",
            "f()",
            "'f -> a cell array' has a '->', which is no MATLAB; the text after it is "
            "left out.",
        ),
        (
            "class:: C(x) -> obj",
            "class C(x)",
            "'C(x) -> obj' has a '->', which is no MATLAB; the text after it is left "
            "out.",
        ),
        (
            "function:: a = f(x) -> b",
            "a = f(x)",
            "'a = f(x) -> b' has a '->', which is no MATLAB; the text after it is left "
            "out.",
        ),
        (
            "function:: [a, b] f(x)",
            "[a, b] f(x)",
            f"'[a, b] f' {NO_PATH_TEXT}{OUTPUTS_TEXT}",
        ),
        (
            "function:: obj.x = f",
            "obj.x = f",
            f"'obj.x = f' {NO_PATH_TEXT}{OUTPUTS_TEXT}",
        ),
        (
            "function:: ~ = f(x)",
            "~ = f(x)",
            f"'~ = f' {NO_PATH_TEXT}{OUTPUTS_TEXT}",
        ),
        (
            "class:: C\n   :no-index:\n\n   .. mat:method:: [a, b] two(k)",
            "[a, b] two(k)",
            "'[a, b] two' is no member of C, in whose content it stands; write one of "
            "its members",
        ),
        (
            "attribute:: level = 1",
            "level = 1",
            "'level = 1': only a function or a method has outputs; write the name "
            "alone, and a value with :annotation:",
        ),
        (
            "attribute:: x = level -> y",
            "x = level -> y",
            "'x = level -> y': only a function or a method has outputs; write the name "
            "alone, and a value with :annotation:",
        ),
        (
            "class:: [] = C",
            "[] = C",
            "'[] = C': only a function or a method has outputs; write the name alone",
        ),
    ],
)
def test_a_signature_that_matlab_does_not_have_warns(
    make_app, tmp_path, argument, shown, message
):
    app = build(make_app, tmp_path / "docs", f".. mat:{argument}\n")
    *_, signature = app.env.get_doctree("index").findall(addnodes.desc_signature)
    assert shown_signature(signature).partition(" ")[2] == shown
    prefix = "WARNING: [sphinxcontrib-matlabdomain]"
    line = 1 + argument.count("\n")
    assert [each for each in warnings_of(app) if "index.rst" in each] == [
        f"SRC/index.rst:{line}: {prefix} {message} [mat.directive]"
    ]


def test_a_signature_shows_its_object(make_app, tmp_path):
    page = "Title\n=====\n\n" + "\n\n".join(block for block, _ in SIGNATURES)
    app = build(make_app, tmp_path / "docs", page)
    shown = []
    for signature in app.env.get_doctree("index").findall(addnodes.desc_signature):
        shown.append(shown_signature(signature))
        if signature.astext().startswith("Args"):
            parameters = signature.findall(addnodes.desc_parameter)
            shown += [parameter.astext() for parameter in parameters]
    assert shown == [line for _, lines in SIGNATURES for line in lines]
    no_path = f"{NO_PATH_TEXT} [mat.directive]"
    duplicate = "duplicate object description of"
    prefix = "WARNING: [sphinxcontrib-matlabdomain]"
    assert [line for line in warnings_of(app) if "index.rst" in line] == [
        f"SRC/index.rst:19: {prefix} '/tools/written' {NO_FILE}",
        f"SRC/index.rst:21: {prefix} '/a//b' {NO_FILE}",
        f"SRC/index.rst:56: {prefix} '/a//b' {no_path}",
        f"SRC/index.rst:70: {prefix} '/c/g.m(]' {no_path}",
        f"SRC/index.rst:72: {prefix} '(x)' {no_path}",
        f"SRC/index.rst:87: {prefix} 'bad/' is no member of /tools/bad-class.m, in "
        "whose content it stands; write one of its members [mat.directive]",
        f"SRC/index.rst:100: {prefix} '../../x' {NO_FILE}",
        f"SRC/index.rst:101: {prefix} './no-name.m' {NO_FILE}",
        f"SRC/index.rst:103: {prefix} '/alpha.m (x)' {no_path}",
        f"SRC/index.rst:106: {prefix} '\"/quoted.m\"' {no_path}",
        f"SRC/index.rst:113: {prefix} 'Manual5(x' {no_path}",
        f"SRC/index.rst:119: {prefix} 'Manual8(s = \")' {no_path}",
        f"SRC/index.rst:121: {prefix} '/tools (old)/' {NO_FILE}",
        f"SRC/index.rst:130: {prefix} 'two words' is no member of "
        "/tools/bad-class.m, in whose content it stands; write one of its members "
        "[mat.directive]",
        *(
            f"SRC/index.rst:{line}: {prefix} '{path}' is no member of "
            "/+geom/Circle.m, in whose content it stands; write one of its "
            f"members, or write {instead} outside the content [mat.directive]"
            for line, path, instead in (
                (138, "/tools/scale.m", "scale"),
                (140, "/tools/bad-class.m.run", "/tools/bad-class.m.run"),
            )
        ),
        f"SRC/index.rst:158: {prefix} 'nowhere/x.m' finds nothing: {_NO_NAME} "
        "[mat.not_found]",
        *(
            f"SRC/index.rst:{line}: {prefix} '{name}' finds nothing: "
            "/+geom/Circle.m has no member extra; to describe a member that the file "
            "does not declare, write extra in the content of its class [mat.not_found]"
            for line, name in (
                (160, "/+geom/Circle.m.extra"),
                (162, "geom.Circle.extra"),
            )
        ),
        f"SRC/index.rst:169: {prefix} 'scale.m' finds nothing: {_NO_NAME}; write "
        "scale [mat.not_found]",
        f"SRC/index.rst:171: {prefix} '/tools/scale.m.extra' finds nothing: "
        "/tools/scale.m has no member extra [mat.not_found]",
        f"SRC/index.rst:180: {prefix} '/excluded/hidden.m' names /excluded/hidden.m, "
        "which matlab_src_exclude_patterns leaves out of the project "
        "[mat.not_found]",
        f"SRC/index.rst:182: {prefix} '/nowhere.m' {NO_FILE}",
        f"SRC/index.rst:193: {prefix} '.leading' {no_path}",
        f"SRC/index.rst:198: {prefix} '../../../above.m' is no member of "
        "/+geom/Circle.m, in whose content it stands; write one of its members "
        "[mat.directive]",
        f"SRC/index.rst:11: {prefix} {duplicate} /+geom/Circle.m.area, other instance "
        "in SRC/index.rst:8, use :no-index: for one of them [mat.duplicate]",
        f"SRC/index.rst:33: {prefix} {duplicate} / lead/f.m, other instance in "
        "SRC/index.rst:25, use :no-index: for one of them [mat.duplicate]",
        f"SRC/index.rst:39: {prefix} {duplicate} /gizmo.toy/Lid, other instance in "
        "SRC/index.rst:37, use :no-index: for one of them [mat.duplicate]",
        f"SRC/index.rst:41: {prefix} {duplicate} /gizmo.toy/Lid, other instance in "
        "SRC/index.rst:37, use :no-index: for one of them [mat.duplicate]",
        f"SRC/index.rst:53: {prefix} {duplicate} / lead/f.m, other instance in "
        "SRC/index.rst:25, use :no-index: for one of them [mat.duplicate]",
    ]
    names = {
        str(chosen.reference): chosen.matlab_name
        for chosen in app.env.domaindata["mat"]["records"].described_objects()
    }
    assert [names[text] for text in ("/thing.m", "/thing.toy", "Manual")] == [
        "shown",
        None,
        "Manual",
    ]
    # The name and the owner: a member's key and its owner's MATLAB name.
    assert entries(app) == [
        "scale() (function in /tools/) -> mat-/tools/scale.m",
        "geom.Circle (class in /+geom/) -> mat-/+geom/Circle.m",
        "area() (geom.Circle method) -> mat-/+geom/Circle.m.area",
        "r (geom.Circle attribute) -> mat-/+geom/Circle.m.r",
        "/bad-name.m() (function in /) -> mat-/bad-name.m",
        "Manual() (function) -> mat-Manual",
        "nmpkg.sub.written() (function) -> mat-nmpkg.sub.written",
        "g2() (function in /two  sp/) -> mat-/two~20~20sp/g2.m",
        "f() (function in / lead/) -> mat-/~20lead/f.m",
        "f() (function in /lead/) -> mat-/lead/f.m",
        "g2() (function in /two sp/) -> mat-/two~20sp/g2.m",
        "g2() (function in /two\u00a0sp/) -> mat-/two\u00a0sp/g2.m",
        "gizmo (gadget in /) -> mat-/gizmo.toy",
        "Lid (gizmo part) -> mat-/gizmo.toy/Lid",
        "Group/Gain (gizmo part) -> mat-/gizmo.toy/Group/Gain",
        "Manual2 (class) -> mat-Manual2",
        "run() (Manual2 method) -> mat-Manual2.run",
        "/thing.toy (data in /) -> mat-/thing.toy",
        "inner() (function in /+geom/+sub/) -> mat-/+geom/+sub/inner.m",
        "f() (function in /alpha/) -> mat-/alpha/f.m",
        '"unclosed() (function) -> mat-~22unclosed',
        "g() (function in /c/) -> mat-/c/g.m",
        "g() (function in /c/private/) -> mat-/c/private/g.m",
        "/tools/bad-class.m (class in /tools/) -> mat-/tools/bad-class.m",
        "run() (/tools/bad-class.m method) -> mat-/tools/bad-class.m.run",
        "Lid (part) -> mat-Lid",
        '"Quoted"() (function) -> mat-~22Quoted~22',
        "deep() (function in /alpha/sub/) -> mat-/alpha/sub/deep.m",
        "g() (function in /d/) -> mat-/d/g.m",
        "Manual3() (function) -> mat-Manual3",
        "Manual4() (function) -> mat-Manual4",
        "Manual6() (function) -> mat-Manual6",
        "Manual7() (function) -> mat-Manual7",
        "other() (Fancy method) -> mat-/+geom/Circle.m.other",
        "geom.other() (function) -> mat-geom.other",
        "my-tool() (function) -> mat-my-tool",
        "extra() (geom.Circle method) -> mat-/+geom/Circle.m.extra",
        "open() (Box method) -> mat-/@Box/Box.m.open",
        "/broken.toy() (function in /) -> mat-/broken.toy",
        "Out0() (function) -> mat-Out0",
        "Out1() (function) -> mat-Out1",
        "Out2() (function) -> mat-Out2",
        "Out3() (function) -> mat-Out3",
        "Out4() (function) -> mat-Out4",
        "Out5 (class) -> mat-Out5",
        "two() (Out5 method) -> mat-Out5.two",
        "st() (Out5 static method) -> mat-Out5.st",
        "Args0() (function) -> mat-Args0",
        "Args1() (function) -> mat-Args1",
        "Args2() (function) -> mat-Args2",
        "Args3() (function) -> mat-Args3",
    ]


def test_a_page_with_a_member_by_hand_shows_its_file(make_app, tmp_path):
    """E3: read again when the file changes; a page with the file alone is not."""
    block = ".. mat:class:: geom.Circle\n   :no-index:\n"
    pages = {
        "index": f"Title\n=====\n\n{block}",
        "inside": f"Title\n=====\n\n{block}\n   .. mat:method:: extra\n",
        "outside": "Title\n=====\n\n.. mat:method:: geom.Circle.nothing\n",
        # The hint of a refused member of another class.
        "another": (
            "Title\n=====\n\n.. mat:class:: Manual\n   :reference: Manual\n\n"
            "   .. mat:method:: /+geom/Circle.m.area\n   .. mat:method:: g.m\n"
        ),
    }
    app = build(make_app, tmp_path / "docs", pages)
    rendered = domain.of(app.env).records.rendered
    shown = {page: [str(file) for file in files] for page, files in rendered.items()}
    assert shown == {
        # The advice to write /c/g.m follows its members.
        "another": ["/+geom/Circle.m", "/c/g.m"],
        "inside": ["/+geom/Circle.m"],
        "outside": ["/+geom/Circle.m"],
    }
    # The class of "another" looks nothing up, and its refused member does.
    assert "another" in domain.of(app.env).records.lookups


@pytest.mark.parametrize("shown", [False, True])
def test_a_page_that_only_links_gives_no_warning_of_the_files(
    make_app, tmp_path, shown
):
    """It is read again when they change, and the warnings are of who shows them."""
    page = "* :mat:meth:`Boiler.drain`\n"
    page += "\n.. mat:autoclass:: Boiler\n   :members:\n" if shown else ""
    both = "classdef {}\nproperties\n{}\nend\nend\n"
    code = {
        "@Tank/Tank.m": both.format("Tank", "drain"),
        "@Tank/drain.m": FUNCTION.format(name="drain"),
        "@Boiler/Boiler.m": both.format("Boiler < Tank", "fill"),
        "@Boiler/fill.m": FUNCTION.format(name="fill"),
    }
    source = tmp_path / "docs"
    write(source, {"index": f"Title\n=====\n\n{page}"}, files=code)
    app = make_app("html", srcdir=source)
    app.build()
    [rendered] = domain.of(app.env).records.rendered.values()
    assert {"/@Boiler/Boiler.m", "/@Tank/Tank.m"} <= {str(file) for file in rendered}
    warned = [line for line in warnings_of(app) if "mat.property_and_method" in line]
    assert len(warned) == (2 if shown else 0)


# --- Roles ------------------------------------------------------------------

DESCRIBED = """\
Title
=====

.. mat:function:: /tools/scale.m
.. mat:class:: geom.Circle

   .. mat:method:: area(obj)
   .. mat:attribute:: r

   * :mat:meth:`area`
   * :mat:attr:`r`
   * :mat:meth:`geom.Circle.area`

   .. mat:method:: grow

      * :mat:attr:`r`

.. mat:function:: /alpha/f.m

   * :mat:func:`./f.m`
.. mat:function:: /beta/f.m
.. mat:function:: /alpha/sub/deep.m
.. mat:function:: /two  sp/g2.m
.. mat:function:: /two sp/g2.m
.. mat:function:: / lead/f.m
.. mat:function:: /lead/f.m
.. mat:function:: /two\u00a0sp/g2.m
.. mat:function:: /bad-name.m
.. mat:folder:: /tools/
   :synopsis: Tools.
   :platform: Linux
   :deprecated:
.. mat:folder:: /alpha/
.. mat:gadget:: gizmo

   .. mat:part:: Lid
.. mat:function:: /c/g.m
.. mat:function:: /c/private/g.m
.. mat:folder:: /x/+multi/
.. mat:folder:: /y/+multi/
.. mat:function:: /thing.m
.. mat:gadget:: /thing.toy

.. mat:currentfolder:: None

"""

# Each role, alone in an item, from the root: what it shows, where it goes
# and the title of the link.
ROLES = [
    # The text table of the spec: a MATLAB name as written, for a path the
    # shown name of its object.
    (":mat:func:`scale`", "scale() -> #mat-/tools/scale.m | scale"),
    (":mat:func:`/tools/scale.m`", "scale() -> #mat-/tools/scale.m | scale"),
    (
        ":mat:folder:`/tools/`",
        "/tools/ -> #mat-/tools/ | /tools/: Tools. (deprecated) (Linux)",
    ),
    # A plain folder has no MATLAB name.
    (":mat:folder:`tools`", "tools -> -"),
    (":mat:folder:`/alpha/`", "/alpha/ -> #mat-/alpha/ | /alpha/"),
    (
        ":mat:meth:`geom.Circle.area`",
        "geom.Circle.area() -> #mat-/+geom/Circle.m.area | geom.Circle.area",
    ),
    (":mat:func:`./alpha/f.m`", "f() -> #mat-/alpha/f.m | f"),
    # ~ shows the last part.
    (":mat:func:`~/tools/scale.m`", "scale() -> #mat-/tools/scale.m | scale"),
    (
        ":mat:meth:`~/+geom/Circle.m.area`",
        "area() -> #mat-/+geom/Circle.m.area | geom.Circle.area",
    ),
    (
        ":mat:folder:`~/tools/`",
        "tools -> #mat-/tools/ | /tools/: Tools. (deprecated) (Linux)",
    ),
    (
        ":mat:meth:`~geom.Circle.area`",
        "area() -> #mat-/+geom/Circle.m.area | geom.Circle.area",
    ),
    (":mat:part:`~/gizmo.toy/Lid`", "Lid -> #mat-/gizmo.toy/Lid | gizmo/Lid"),
    (":mat:meth:`~/h.m.nope()`", "nope() -> -"),
    (":mat:func:`~./`", "./() -> -"),
    (":mat:folder:`~../`", "../ -> -"),
    (":mat:folder:`~/`", "/ -> -"),
    (":mat:folder:`~..`", ".. -> -"),
    # CHF-12: () follow the target; obj and :any: add none.
    (":mat:func:`geom.Circle`", "geom.Circle -> #mat-/+geom/Circle.m | geom.Circle"),
    (":mat:class:`scale`", "scale() -> #mat-/tools/scale.m | scale"),
    (":mat:obj:`scale`", "scale -> #mat-/tools/scale.m | scale"),
    (":any:`scale`", "scale -> #mat-/tools/scale.m | scale"),
    (":mat:const:`scale`", "scale() -> #mat-/tools/scale.m | scale"),
    (":mat:enum:`geom.Circle`", "geom.Circle -> #mat-/+geom/Circle.m | geom.Circle"),
    (":mat:func:`Text <scale>`", "Text -> #mat-/tools/scale.m | scale"),
    (":mat:func:`scale()`", "scale() -> #mat-/tools/scale.m | scale"),
    # White space in a path is kept as it is (finding 5 of #380).
    (":mat:func:`/two  sp/g2.m`", "g2() -> #mat-/two~20~20sp/g2.m | g2"),
    (":mat:func:`/ lead/f.m`", "f() -> #mat-/~20lead/f.m | f"),
    (":mat:func:`~/two  sp/g2.m`", "g2() -> #mat-/two~20~20sp/g2.m | g2"),
    (":mat:func:`x </two  sp/g2.m>`", "x -> #mat-/two~20~20sp/g2.m | g2"),
    (":mat:func:`/two sp/g2.m`", "g2() -> #mat-/two~20sp/g2.m | g2"),
    (":mat:func:`/lead/f.m`", "f() -> #mat-/lead/f.m | f"),
    (
        ":mat:func:`/two\u00a0sp/g2.m`",
        "g2() -> #mat-/two\u00a0sp/g2.m | g2",
    ),
    (':mat:func:`"unclosed`', '"unclosed() -> -'),
    # CHF-71: a leading dot is an error.
    (":mat:func:`.area`", ".area() -> -"),
    (":any:`.area`", ".area -> -"),
    # Several: the first on the search path, whatever the type of the role.
    (":mat:func:`f`", "f() -> #mat-/~20lead/f.m | f"),
    (":mat:obj:`thing`", "thing -> #mat-/thing.m | thing"),
    (":any:`f`", "f -> #mat-/~20lead/f.m | f"),
    (":mat:func:`thing`", "thing() -> #mat-/thing.m | thing"),
    (":mat:gadget:`thing`", "thing() -> #mat-/thing.m | thing"),
    # A namespace that no page describes, but its two folders: text.
    (":mat:folder:`multi`", "multi -> -"),
    (":mat:namespace:`multi`", "multi -> -"),
    # Nothing: text, silent without -n.
    (":mat:func:`nothing`", "nothing() -> -"),
    # ! makes no link.
    (":mat:func:`!scale`", "scale() -> -"),
    (":mat:func:`!~/tools/scale.m`", "scale.m() -> -"),
    (":mat:func:`!~lib:/tools/scale.m`", "scale.m() -> -"),
    (":mat:func:`!~/tools/written`", "written() -> -"),
    (":mat:class:`!scale`", "scale -> -"),
    (":mat:func:`!x <scale>`", "x <scale> -> -"),
    (":mat:func:`/bad-name.m`", "/bad-name.m() -> #mat-/bad-name.m | /bad-name.m"),
    (":mat:gadget:`gizmo`", "gizmo -> #mat-/gizmo.toy | gizmo"),
    (":mat:part:`gizmo/Lid`", "gizmo/Lid -> #mat-/gizmo.toy/Lid | gizmo/Lid"),
    # A member that its file does not have, described in the class's content.
    (
        ":mat:meth:`/+geom/Circle.m.grow`",
        "geom.Circle.grow() -> #mat-/+geom/Circle.m.grow | geom.Circle.grow",
    ),
    (
        ":mat:meth:`geom.Circle.grow`",
        "geom.Circle.grow() -> #mat-/+geom/Circle.m.grow | geom.Circle.grow",
    ),
]

# Roles after a directive that sets where the text stands.
WHERE = [
    (".. mat:currentfolder:: /alpha/", ":mat:func:`f`", "f() -> #mat-/alpha/f.m | f"),
    (
        ".. mat:currentfolder:: /alpha/",
        ":mat:func:`./f.m`",
        "f() -> #mat-/alpha/f.m | f",
    ),
    (
        ".. mat:currentfolder:: /alpha/",
        ":mat:func:`../beta/f.m`",
        "f() -> #mat-/beta/f.m | f",
    ),
    (
        ".. mat:currentfolder:: /alpha/",
        ":mat:func:`~../beta/f.m`",
        "f() -> #mat-/beta/f.m | f",
    ),
    (
        ".. mat:currentfolder:: /alpha/",
        ":mat:func:`./sub/deep.m`",
        "deep() -> #mat-/alpha/sub/deep.m | deep",
    ),
    # CHF-20: :any: gets the current folder too.
    (".. mat:currentfolder:: /alpha/", ":any:`f`", "f -> #mat-/alpha/f.m | f"),
    # The private folder comes before the current one.
    (
        ".. mat:currentfolder:: /c/",
        ":mat:func:`g`",
        "g() -> #mat-/c/private/g.m | g",
    ),
    (
        ".. mat:namespace:: geom",
        ":mat:class:`Circle`",
        "Circle -> #mat-/+geom/Circle.m | geom.Circle",
    ),
    (
        ".. mat:namespace:: geom\n   :no-index:",
        ":any:`Circle`",
        "Circle -> #mat-/+geom/Circle.m | geom.Circle",
    ),
    (".. mat:currentfolder:: None", ":mat:class:`Circle`", "Circle -> -"),
    (
        ".. mat:folder:: /alpha/\n   :no-index:",
        ":mat:func:`f`",
        "f() -> #mat-/alpha/f.m | f",
    ),
]

# Content: a namespace object's stands in the namespace; an object's in its
# folder, where the current namespace does not count, one set there neither.
CONTENT = """\
.. mat:namespace:: geom
   :no-index:

   * :mat:class:`Circle`

.. mat:function:: /alpha/f.m
   :no-index:

   * :mat:class:`Circle`

   .. mat:namespace:: geom
      :no-index:

   * :mat:class:`Circle`

.. mat:currentfolder:: /alpha/sub/

* :mat:folder:`../`

.. mat:currentfolder:: None

.. mat:class:: Manual

   .. mat:method:: run

   * :mat:meth:`run`
   * :any:`run`
"""

WHERE_PAGE = (
    "".join(f"{directive}\n\n* {role}\n\n" for directive, role, _ in WHERE) + CONTENT
)


def test_a_role_shows_its_text_and_links_its_object(make_app, tmp_path):
    page = DESCRIBED + bullets(*(role for role, _ in ROLES)) + "\n" + WHERE_PAGE
    app = build(make_app, tmp_path / "docs", page)
    warnings = [line for line in warnings_of(app) if "index.rst" in line]
    assert items(app) == [
        "area() -> #mat-/+geom/Circle.m.area | geom.Circle.area",
        "r -> #mat-/+geom/Circle.m.r | geom.Circle.r",
        "geom.Circle.area() -> #mat-/+geom/Circle.m.area | geom.Circle.area",
        # A method's content stands in its class; a function's in its folder.
        "r -> #mat-/+geom/Circle.m.r | geom.Circle.r",
        "f() -> #mat-/alpha/f.m | f",
        *(shown for _, shown in ROLES),
        *(shown for _, _, shown in WHERE),
        "Circle -> #mat-/+geom/Circle.m | geom.Circle",
        "Circle -> -",
        "Circle -> -",
        "/alpha/ -> #mat-/alpha/ | /alpha/",
        # A class without a file: its members follow ".".
        "run() -> #mat-Manual.run | Manual.run",
        "run -> #mat-Manual.run | Manual.run",
    ]
    no_reference = (
        "is no reference: a leading dot is not supported; write the MATLAB name, or "
        "a path from the current folder that starts with ./ [mat.not_found]"
    )
    prefix = "WARNING: [sphinxcontrib-matlabdomain]"
    assert warnings == [
        f"SRC/index.rst:62: {prefix} '..' {no_reference}",
        f"SRC/index.rst:79: {prefix} '.area' {no_reference}",
        "SRC/index.rst:80: WARNING: 'any' reference target not found: .area [ref.any]",
    ]


# --- Near misses ------------------------------------------------------------

NEAR_FILES = {
    "tools/f.m": FUNCTION.format(name="f"),
    "tools/caf\u00e9.m": FUNCTION.format(name="cafe"),
    "other/caf\u00e9.m": FUNCTION.format(name="cafe"),
    "tools/private/hid.m": FUNCTION.format(name="hid"),
    "@C/C.m": "classdef C\nmethods\nfunction a(obj)\nend\nend\nend\n",
    "@C/b.m": FUNCTION.format(name="b"),
    "+a/+b/g.m": FUNCTION.format(name="g"),
    # A file with the name of a namespace that a page describes.
    "both.m": FUNCTION.format(name="both"),
    "+both/i.m": FUNCTION.format(name="i"),
    "startup.m": "disp(1)\n",
    "tools/Contents.m": "% TOOLS The tools.\n",
}
NEAR_DESCRIBED = "Title\n=====\n\n" + "\n".join(
    [
        *(
            f".. mat:{'script' if text.startswith(('disp', '%')) else 'function'}:: "
            f"/{name}"
            for name, text in NEAR_FILES.items()
            if not name.startswith("@C")
        ),
        ".. mat:folder:: /tools/",
        ".. mat:namespace:: a.b",
        ".. mat:namespace:: both",
        ".. mat:currentfolder:: None",
        ".. mat:class:: /@C/C.m\n\n   .. mat:method:: a\n   .. mat:method:: b\n",
    ]
)
_NOT_BY_NAME = "MATLAB does not find such a file by its name from here"
_FOLDER = "a folder is written as a path that ends in /"
# The current folder or namespace, what is written, why it finds nothing, what to
# write.
NEAR = [
    ("/", "tools/f.m", _NO_NAME, ["f"]),
    ("/tools/", "f.m", _NO_NAME, ["f"]),
    ("/", "f.m", _NO_NAME, ["f"]),
    ("/", "tools/f", _NO_NAME, ["f"]),
    ("/", "tools", _FOLDER, ["/tools/"]),
    ("/", "/tools", _FOLDER, ["/tools/"]),
    ("/", "./tools", _FOLDER, ["/tools/"]),
    ("/", "/@C/", "a class folder is documented through its class", ["C"]),
    ("/", "/@C", "a class folder is documented through its class", ["C"]),
    ("/", "/+a/+b", "a namespace is written by its MATLAB name", ["a.b"]),
    ("/", "both.m", _NO_NAME, ["both"]),
    # A function has no members, so both.f names none, and f is the file.
    ("both", "tools/f.m", _NO_NAME, ["f"]),
    ("/", "/tools/f.m/", "only the path of a folder ends in /", ["f"]),
    (
        "/",
        "caf\u00e9",
        _NOT_BY_NAME,
        ["/other/caf\u00e9.m", "/tools/caf\u00e9.m"],
    ),
    ("/", "hid", _NOT_BY_NAME, ["/tools/private/hid.m"]),
    ("/", "startup", _NOT_BY_NAME, ["/startup.m"]),
    ("/", "Contents", _NOT_BY_NAME, ["/tools/Contents.m"]),
]


def test_a_near_miss_is_told_what_to_write(make_app, tmp_path):
    """Written by hand, in an auto directive and in a role; the hint finds it."""
    # A hint is pasted into a directive that takes its object type.
    directive_of = {
        "/tools/": "folder",
        "a.b": "namespace",
        "C": "class",
        "/startup.m": "script",
        "/tools/Contents.m": "script",
    }
    written = pasted = "Title\n=====\n\n"
    for current, text, _, hints in NEAR:
        where = f".. mat:currentfolder:: {current}\n\n"
        if not current.startswith("/"):
            where = f".. mat:namespace:: {current}\n   :no-index:\n"
        written += (
            f"{where}.. mat:function:: {text}\n"
            f".. mat:autofunction:: {text}\n\n* :mat:obj:`{text}`\n\n"
        )
        for hint in hints:
            made = directive_of.get(hint, "function")
            pasted += (
                f"{where}\n* :mat:obj:`{hint}`\n\n"
                f".. mat:{made}:: {hint}\n   :no-index:\n\n"
            )
    source = tmp_path / "docs"
    pages = {"index": written, "described": NEAR_DESCRIBED, "pasted": pasted}
    write(source, pages, files=NEAR_FILES)
    app = make_app("html", srcdir=source, confoverrides={"nitpicky": True})
    app.build()
    shown = [line for line in warnings_of(app) if "index.rst" in line]
    # Line 4 of the page is the first current folder; a row has seven lines.
    assert sorted(shown, key=lambda line: int(line.split(":")[1])) == [
        f"SRC/index.rst:{4 + 7 * row + line}: WARNING: [sphinxcontrib-matlabdomain] "
        f"{text!r} finds nothing: {reason}; write {' or '.join(hints)} [mat.not_found]"
        for row, (_, text, reason, hints) in enumerate(NEAR)
        for line in (2, 3, 5)
    ]
    # A refused description leaves no anchor, no address and no entry.
    assert all(line.startswith("- ") for line in signatures(app))
    assert entries(app) == []
    assert [
        each for each in warnings_of(app) if re.search(r"pasted\.rst:\d", each)
    ] == []
    assert [each for each in items(app, "pasted") if each.endswith("-> -")] == []


def _app() -> bytes:
    """Return the bytes of an App Designer app: a zip container."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("metadata/appMetadata.xml", "<metadata/>")
    return data.getvalue()


TWINS = {
    # A file and a namespace of one name.
    "geom.m": FUNCTION.format(name="geom"),
    "+geom/g.m": FUNCTION.format(name="g"),
    "+geom/Cls.m": "classdef Cls\nend\n",
    # Cls has a member of each object type; its namespace has a function c.
    "Cls.m": "classdef Cls\nproperties (Constant)\nc = 1\nend\nevents\nEv\nend\n"
    "methods\nfunction obj = Cls()\nend\nfunction run(obj)\nend\nend\n"
    "methods (Static)\nfunction s()\nend\nend\nend\n",
    "+Cls/c.m": FUNCTION.format(name="c"),
    "tools/setup_path.m": "% SETUP_PATH Set the path.\nx = 1;\n",
    "Viewer.mlapp": _app(),
    "broken.toy": "not a gadget\n",
    "+Cls/Sub.m": "classdef Sub\nmethods\nfunction run(obj)\nend\nend\nend\n",
    "@C/C.m": "classdef C\nmethods\nfunction a(obj)\nend\nend\nend\n",
    "@C/b.m": FUNCTION.format(name="b"),
    "kit.toy": "gadget\nA kit.\n- part.m\n",
    "tools/A.m": "classdef A\nend\n",
    "tools/f.m": FUNCTION.format(name="f"),
    "tools/bad-name.m": FUNCTION.format(name="bad"),
    "+Cls/+sub/k.m": FUNCTION.format(name="k"),
    # A namespace with a class of its own name, and one whose class is no class.
    "Own.m": "classdef Own\nmethods\nfunction obj = Own()\nend\n"
    "function run(obj)\nend\nend\nend\n",
    "+Own/Own.m": "classdef Own\nmethods\nfunction run(obj)\nend\n"
    "function j(obj)\nend\nend\nend\n",
    "+Own/j.m": FUNCTION.format(name="j"),
    "+Lone/Lone.m": "classdef Lone\nmethods\nfunction run(obj)\nend\nend\nend\n",
    "+Mute/Mute.m": "function = 1;\n",
    "+Bare/i.m": FUNCTION.format(name="i"),
    "+geom/+deep/k.m": FUNCTION.format(name="k"),
    "Bad.m": "function = 1;\n",
    "+Bad/j.m": FUNCTION.format(name="j"),
    # Boiler has the property, and inherits the method and drain.
    "Tank.m": "classdef Tank\nmethods\nfunction level(t)\nend\n"
    "function drain(t)\nend\nfunction vent(t)\nend\nend\nend\n",
    "Boiler.m": "classdef Boiler < Tank\nproperties\nlevel\nvent\nend\nend\n",
    "+Boiler/vent.m": FUNCTION.format(name="vent"),
    # In the namespace Boiler, Tank.vent names this class, which has no vent.
    "+Boiler/Tank.m": "classdef Tank\nend\n",
    # Pot has a property level and inherits the method level; its namespace
    # has a function level.
    "Pot.m": "classdef Pot < Tank\nproperties\nlevel\nend\nend\n",
    "+Pot/level.m": FUNCTION.format(name="level"),
    # Two files of one class, beside its namespace.
    "v1/Two.m": "classdef Two\nend\n",
    "v2/Two.m": "classdef Two\nend\n",
    "+Two/h.m": FUNCTION.format(name="h"),
    # Two files whose paths end in one text, and one has the member.
    "v1/in/Pair.m": "classdef Pair\nend\n",
    "v2/in/Pair.m": "classdef Pair\nmethods\nfunction run(obj)\nend\nend\nend\n",
}
_WRITE_IT = "; to describe a member that the file does not declare, write"
_IN_C = "is no member of /@C/C.m, in whose content it stands; write one of its members"
# The page, its signatures, and its warnings without what each has in common.
PLACES = [
    # What a namespace has no file for, also when a file has the namespace's name.
    (
        ".. mat:namespace:: geom\n   :no-index:\n\n.. mat:function:: mex\n"
        ".. mat:function:: geom.mex2\n",
        ["- namespace geom", "mat-geom.mex geom.mex()", "mat-geom.mex2 geom.mex2()"],
        [],
    ),
    (".. mat:function:: geom.mex", ["mat-geom.mex geom.mex()"], []),
    (
        ".. mat:namespace:: Cls\n   :no-index:\n\n.. mat:function:: mex\n"
        ".. mat:function:: Cls.mex2\n",
        ["- namespace Cls", "mat-Cls.mex Cls.mex()", "mat-Cls.mex2 Cls.mex2()"],
        [],
    ),
    (
        ".. mat:namespace:: Cls.sub\n   :no-index:\n\n.. mat:function:: mex\n"
        ".. mat:function:: Cls.sub.mex2\n.. mat:function:: Cls.mex3\n",
        [
            "- namespace Cls.sub",
            "mat-Cls.sub.mex Cls.sub.mex()",
            "mat-Cls.sub.mex2 Cls.sub.mex2()",
            "- Cls.mex3",
        ],
        [
            f"'Cls.mex3' finds nothing: /Cls.m has no member mex3{_WRITE_IT} mex3 in "
            "the content of its class [mat.not_found]"
        ],
    ),
    (
        ".. mat:method:: Boiler.drain\n.. mat:attribute:: Boiler.level\n",
        ["mat-/Boiler.m.drain Boiler.drain()", "mat-/Boiler.m.level Boiler.level"],
        [],
    ),
    # Of a property and a method the inherited one has no address.
    (
        ".. mat:class:: Boiler\n\n   .. mat:method:: level\n"
        "   .. mat:attribute:: level\n   .. mat:method:: drain\n\n"
        ".. mat:method:: Boiler.level\n",
        [
            "mat-/Boiler.m class Boiler",
            "- level()",
            "mat-/Boiler.m.level level",
            "mat-/Boiler.m.drain drain()",
            "- Boiler.level()",
        ],
        [],
    ),
    # No path names the class that declares a member.
    (
        ".. mat:method:: /Boiler.m.level@Tank\n",
        ["- /Boiler.m.level@Tank"],
        [
            "'/Boiler.m.level@Tank' finds nothing: /Boiler.m has no member level@Tank"
            f"{_WRITE_IT} level@Tank in the content of its class [mat.not_found]"
        ],
    ),
    # In the namespace of a class, or one below it, a name means what it means in
    # MATLAB code there: tests/matlab_runs/matlab-checks-20.md, section 1.
    (
        ".. mat:namespace:: Cls\n   :no-index:\n\n.. mat:class:: Cls\n"
        ".. mat:automethod:: Cls.run\n.. mat:class:: Cls.Sub\n"
        ".. mat:function:: Cls.sub.k\n.. mat:function:: geom.g\n"
        ".. mat:function:: f\n",
        [
            "- namespace Cls",
            "mat-/Cls.m class Cls",
            "mat-/Cls.m.run Cls.run()",
            "mat-/+Cls/Sub.m class Cls.Sub",
            "mat-/+Cls/+sub/k.m Cls.sub.k()",
            "mat-/+geom/g.m geom.g()",
            "mat-/tools/f.m f()",
        ],
        [],
    ),
    (
        ".. mat:namespace:: Cls.sub\n   :no-index:\n\n.. mat:class:: Cls\n"
        ".. mat:automethod:: Cls.run\n.. mat:class:: Cls.Sub\n"
        ".. mat:function:: Cls.sub.k\n",
        [
            "- namespace Cls.sub",
            "mat-/Cls.m class Cls",
            "mat-/Cls.m.run Cls.run()",
            "mat-/+Cls/Sub.m class Cls.Sub",
            "mat-/+Cls/+sub/k.m Cls.sub.k()",
        ],
        [],
    ),
    # Also when the namespace has a class of its own name.
    (
        ".. mat:namespace:: Own\n   :no-index:\n\n.. mat:class:: Own\n"
        ".. mat:automethod:: Own.run\n.. mat:function:: Own.j\n"
        ".. mat:class:: Own.Own\n",
        [
            "- namespace Own",
            "mat-/Own.m class Own",
            "mat-/Own.m.run Own.run()",
            "mat-/+Own/j.m Own.j()",
            "mat-/+Own/Own.m class Own.Own",
        ],
        [],
    ),
    # The whole name of a file is no short name of a member, whatever the
    # directive takes.
    (
        ".. mat:namespace:: Own\n   :no-index:\n\n.. mat:automethod:: Own.j\n"
        ".. mat:automethod:: Own\n",
        ["- namespace Own"],
        [
            f"mat:automethod cannot document {file}, whose object type is {kind}, "
            "not method or static method [mat.directive]"
            for file, kind in (("/+Own/j.m", "function"), ("/Own.m", "class"))
        ],
    ),
    # Nor is one of an object without a file, when the namespace has a class of
    # its own name; its members have the short name of the class in front.
    (
        ".. mat:namespace:: Lone\n   :no-index:\n\n.. mat:function:: Lone.mex\n"
        ".. mat:class:: Lone\n.. mat:method:: Lone.run\n",
        [
            "- namespace Lone",
            "mat-Lone.mex Lone.mex()",
            "mat-/+Lone/Lone.m class Lone.Lone",
            "mat-/+Lone/Lone.m.run Lone.Lone.run()",
        ],
        [],
    ),
    (
        ".. mat:namespace:: Mute\n   :no-index:\n\n.. mat:function:: Mute.mex\n",
        ["- namespace Mute", "mat-Mute.mex Mute.mex()"],
        [],
    ),
    # The name of the namespace alone may be a short name in it.
    (
        ".. mat:namespace:: Bare\n   :no-index:\n\n.. mat:function:: Bare\n",
        ["- namespace Bare", "mat-Bare.Bare Bare.Bare()"],
        [],
    ),
    (
        ".. mat:namespace:: geom.deep\n   :no-index:\n\n.. mat:function:: geom.mex\n"
        ".. mat:function:: mex\n",
        [
            "- namespace geom.deep",
            "mat-geom.mex geom.mex()",
            "mat-geom.deep.mex geom.deep.mex()",
        ],
        [],
    ),
    # The members of a file that cannot be parsed are not known.
    (
        ".. mat:namespace:: Bad\n   :no-index:\n\n.. mat:class:: Bad\n"
        ".. mat:function:: Bad.j\n.. mat:method:: run\n.. mat:method:: Bad.stop\n",
        [
            "- namespace Bad",
            "mat-/Bad.m class Bad",
            "mat-/+Bad/j.m Bad.j()",
            "mat-/Bad.m.run Bad.run()",
            "mat-/Bad.m.stop Bad.stop()",
        ],
        [],
    ),
    # The short name of a member of the class is no MATLAB code, and finds it.
    (
        ".. mat:namespace:: Cls\n   :no-index:\n\n.. mat:method:: run\n",
        ["- namespace Cls", "mat-/Cls.m.run Cls.run()"],
        [],
    ),
    (
        ".. mat:namespace:: geom\n   :no-index:\n\n.. mat:function:: geom\n"
        ".. mat:function:: geom.g\n",
        ["- namespace geom", "mat-/geom.m geom()", "mat-/+geom/g.m geom.g()"],
        [],
    ),
    # A class in the current namespace still comes before one outside.
    (
        ".. mat:namespace:: geom\n   :no-index:\n\n.. mat:method:: Cls.run\n",
        ["- namespace geom", "- Cls.run"],
        [
            f"'Cls.run' finds nothing: /+geom/Cls.m has no member run{_WRITE_IT} run "
            "in the content of its class [mat.not_found]"
        ],
    ),
    (
        ".. mat:namespace:: Cls\n   :no-index:\n\n.. mat:autofunction:: Cls.run\n",
        ["- namespace Cls"],
        [
            "mat:autofunction cannot document /Cls.m.run, whose object type is "
            "method, not function [mat.directive]"
        ],
    ),
    (
        ".. mat:namespace:: Cls\n   :no-index:\n\n.. mat:autofunction:: A\n",
        ["- namespace Cls"],
        [
            "mat:autofunction cannot document /tools/A.m, whose object type is "
            "class, not function [mat.directive]"
        ],
    ),
    (
        ".. mat:namespace:: Two\n   :no-index:\n\n.. mat:function:: Two.h\n"
        ".. mat:autoclass:: Two\n.. mat:function:: f\n.. mat:class:: Two\n",
        [
            "- namespace Two",
            "mat-/+Two/h.m Two.h()",
            "mat-/v1/Two.m class Two",
            "mat-/tools/f.m f()",
            "- class Two",
        ],
        [
            "duplicate object description of /v1/Two.m, other instance in "
            "SRC/index.rst:8, use :no-index: for one of them [mat.duplicate]"
        ],
    ),
    # A near miss is one there too, and a text that is no name is none.
    (
        ".. mat:function:: geom.m\n\n.. mat:namespace:: geom\n   :no-index:\n\n"
        ".. mat:function:: f.m\n.. mat:function:: tools\n"
        ".. mat:function:: bad-name\n.. mat:function:: .tool\n",
        ["- geom.m", "- namespace geom", "- f.m", "- tools", "- bad-name", "- .tool"],
        [
            f"'geom.m' finds nothing: {_NO_NAME}; write geom [mat.not_found]",
            f"'f.m' finds nothing: {_NO_NAME}; write f [mat.not_found]",
            f"'tools' finds nothing: {_FOLDER}; write /tools/ [mat.not_found]",
            f"'bad-name' finds nothing: {_NOT_BY_NAME}; write /tools/bad-name.m "
            "[mat.not_found]",
            "'.tool' names no object of the project and cannot be the path of one; "
            "write a MATLAB name or a path such as /tools/f.m [mat.directive]",
        ],
    ),
    # Without the current namespace, the name is that of a member of the class.
    (
        ".. mat:function:: Cls.mex",
        ["- Cls.mex"],
        [
            f"'Cls.mex' finds nothing: /Cls.m has no member mex{_WRITE_IT} mex in the "
            "content of its class [mat.not_found]"
        ],
    ),
    # A member by its class's name in the current namespace.
    (
        ".. mat:namespace:: Cls\n   :no-index:\n\n.. mat:class:: Sub\n\n"
        "   .. mat:method:: Sub.run",
        [
            "- namespace Cls",
            "mat-/+Cls/Sub.m class Cls.Sub",
            "mat-/+Cls/Sub.m.run run()",
        ],
        [],
    ),
    # In the content of a class: the path of a member, and that of anything else.
    (
        ".. mat:class:: C\n\n   .. mat:method:: C.m.a\n   .. mat:method:: b.m\n"
        "   .. mat:method:: g.m\n   .. mat:method:: /+geom/g.m\n"
        "   .. mat:method:: /Cls.m.no\n   .. mat:method:: /@C/\n",
        [
            "mat-/@C/C.m class C",
            "- C.m.a",
            "- b.m",
            "- g.m",
            "- /+geom/g.m",
            "- /Cls.m.no",
            "- /@C/",
        ],
        [
            f"'C.m.a' {_IN_C}, such as C.a [mat.directive]",
            f"'b.m' {_IN_C}, such as C.b [mat.directive]",
            f"'g.m' {_IN_C}, or write geom.g outside the content [mat.directive]",
            f"'/+geom/g.m' {_IN_C}, or write geom.g outside the content "
            "[mat.directive]",
            f"'/Cls.m.no' {_IN_C} [mat.directive]",
            f"'/@C/' {_IN_C}, or write C outside the content [mat.directive]",
        ],
    ),
    # A member that its file does not have is nothing to write, but in the content
    # of its class; one that it has is, and one that nobody knows.
    (
        ".. mat:method:: /Cls.m.no/\n.. mat:method:: Cls.m.no\n"
        ".. mat:automethod:: /Cls.m.no/\n.. mat:function:: /tools/f.m.no/\n"
        ".. mat:method:: /Cls.m.run/\n.. mat:method:: /@C/b.m/\n"
        ".. mat:method:: /Bad.m.no/\n.. mat:method:: in/Pair.m.run\n",
        [
            "- /Cls.m.no/",
            "- Cls.m.no",
            "- /tools/f.m.no/",
            "- /Cls.m.run/",
            "- /@C/b.m/",
            "- /Bad.m.no/",
            "- in/Pair.m.run",
        ],
        [
            f"'{text}' finds nothing: /Cls.m has no member no{_WRITE_IT} no in the "
            "content of its class [mat.not_found]"
            for text in ("/Cls.m.no/", "Cls.m.no", "/Cls.m.no/")
        ]
        + [
            "'/tools/f.m.no/' finds nothing: /tools/f.m has no member no "
            "[mat.not_found]"
        ]
        + [
            f"'{path}/' finds nothing: only the path of a folder ends in /; write "
            f"{instead} [mat.not_found]"
            for path, instead in (
                ("/Cls.m.run", "Cls.run"),
                ("/@C/b.m", "C.b"),
                ("/Bad.m.no", "Bad.no"),
            )
        ]
        + [
            f"'in/Pair.m.run' finds nothing: {_NO_NAME}; write /v2/in/Pair.m.run "
            "[mat.not_found]"
        ],
    ),
    (
        ".. mat:class:: C\n\n   .. mat:method:: /@C/C.m.no/\n"
        "   .. mat:method:: /Cls.m.no/\n   .. mat:method:: /Cls.m.run/\n",
        ["mat-/@C/C.m class C", "- /@C/C.m.no/", "- /Cls.m.no/", "- /Cls.m.run/"],
        [
            f"'/@C/C.m.no/' {_IN_C}, such as /@C/C.m.no [mat.directive]",
            f"'/Cls.m.no/' {_IN_C} [mat.directive]",
            f"'/Cls.m.run/' {_IN_C}, or write Cls.run outside the content "
            "[mat.directive]",
        ],
    ),
    # What to write outside the content does not start at the class's folder.
    (
        ".. mat:class:: A\n\n   .. mat:method:: f.m",
        ["mat-/tools/A.m class A", "- f.m"],
        [
            "'f.m' is no member of /tools/A.m, in whose content it stands; write one "
            "of its members, or write f outside the content [mat.directive]"
        ],
    ),
    # There the current namespace or folder of the page around it holds, in which
    # the MATLAB name finds another file.
    (
        ".. mat:namespace:: geom\n   :no-index:\n\n.. mat:class:: /tools/A.m\n\n"
        "   .. mat:method:: /Cls.m\n\n.. mat:currentfolder:: /v2/\n\n"
        ".. mat:class:: C\n\n   .. mat:method:: /v1/Two.m\n",
        [
            "- namespace geom",
            "mat-/tools/A.m class A",
            "- /Cls.m",
            "mat-/@C/C.m class C",
            "- /v1/Two.m",
        ],
        [
            "'/Cls.m' is no member of /tools/A.m, in whose content it stands; write "
            "one of its members, or write /Cls.m outside the content [mat.directive]",
            f"'/v1/Two.m' {_IN_C}, or write /v1/Two.m outside the content "
            "[mat.directive]",
        ],
    ),
    # A current folder that the content of a description sets ends with it.
    (
        ".. mat:currentfolder:: /tools/\n\n.. mat:function:: f\n\n"
        "   .. mat:currentfolder:: /+geom/\n\n.. mat:function:: ./bad-name.m\n",
        ["mat-/tools/f.m f()", "mat-/tools/bad-name.m /tools/bad-name.m()"],
        [],
    ),
    # A class without a file.
    (
        ".. mat:class:: Manual\n\n   .. mat:method:: run.m\n   .. mat:method:: run",
        ["mat-Manual class Manual", "- run.m", "mat-Manual.run run()"],
        [
            "'run.m' is no member of Manual, in whose content it stands; write one of "
            "its members [mat.directive]"
        ],
    ),
    # A key that the file has may look like the name of a file.
    (
        ".. mat:gadget:: kit\n\n   .. mat:part:: part.m",
        ["mat-/kit.toy kit", "mat-/kit.toy/part.m part.m"],
        [],
    ),
    # In a refused class nothing stands in the class around it, and an auto
    # directive describes what it finds.
    (
        ".. mat:class:: C\n\n   .. mat:method:: a\n\n   .. mat:class:: /no.m\n\n"
        "      * :mat:obj:`a`\n\n      .. mat:automethod:: /Cls.m.run\n",
        [
            "mat-/@C/C.m class C",
            "mat-/@C/C.m.a a()",
            "- /no.m",
            "mat-/Cls.m.run Cls.run()",
        ],
        [f"'/no.m' {_IN_C} [mat.directive]"],
    ),
    # Nor is a member of a refused class described with :reference:, whether a
    # file has it or not.
    (
        ".. mat:class:: /Missing.m\n\n"
        "   .. mat:method:: Missing.phantom(x)\n"
        "      :reference: /Missing.m.phantom\n\n"
        "   .. mat:method:: Missing.ghost\n      :reference: Missing.ghost\n\n"
        "   .. mat:method:: Cls.run\n      :reference: /Cls.m.run\n",
        ["- /Missing.m", "- Missing.phantom(x)", "- Missing.ghost", "- Cls.run"],
        [f"'/Missing.m' {NO_FILE}"],
    ),
    # A function has no members. What it returns may have fields, which are
    # described as objects without a file.
    (
        ".. mat:function:: f.parse(p)\n\n"
        ".. mat:function:: f.parse(p)\n   :reference: f.parse\n\n"
        ".. mat:namespace:: geom\n   :no-index:\n\n.. mat:function:: g.parse\n",
        [
            "- f.parse(p)",
            "mat-f.parse f.parse(p)",
            "- namespace geom",
            "- g.parse",
        ],
        [
            f"'{name}' finds nothing: {file} has no member parse; to describe it as "
            f"an object without a file, give the directive :reference: {whole} "
            "[mat.not_found]"
            for name, file, whole in (
                ("f.parse", "/tools/f.m", "f.parse"),
                ("g.parse", "/+geom/g.m", "geom.g.parse"),
            )
        ],
    ),
    # A namespace is written by its MATLAB name, never by a path.
    (
        ".. mat:namespace:: /+Cls/+sub\n.. mat:namespace:: /+Cls/+sub/\n"
        ".. mat:namespace:: /tools\n.. mat:autonamespace:: /+Cls/+sub\n",
        ["- /+Cls/+sub", "- /+Cls/+sub/", "- /tools"],
        [
            f"'/+Cls/+sub{end}' finds nothing: a namespace is written by its MATLAB "
            "name; write Cls.sub [mat.not_found]"
            for end in ("", "/")
        ]
        + [
            "'/tools' is not a namespace of the project; write the MATLAB name of a "
            "namespace (a.b for /+a/+b/) [mat.not_found]",
            "'/+Cls/+sub' finds nothing: a namespace is written by its MATLAB name; "
            "write Cls.sub [mat.not_found]",
        ],
    ),
]


# A hand-written directive that finds an object of another object type describes
# nothing and warns, as an auto directive does (E80): each of the nine, by name,
# by path and in the content of Cls. The directive, the object types it takes,
# then the name, what it finds and its type, then the key in Cls, its member and
# its type.
NAMED_SCRIPT = ("setup_path", "/tools/setup_path.m", "script")
NAMED_F = ("f", "/tools/f.m", "function")
NAMED_RUN = ("Cls.run", "/Cls.m.run", "method")
MEMBER_C = ("c", "/Cls.m.c", "attribute")
OTHER_TYPES = [
    ("function", "function", NAMED_SCRIPT, ("run", "/Cls.m.run", "method")),
    ("class", "class", NAMED_F, ("run", "/Cls.m.run", "method")),
    ("script", "script or data", NAMED_F, ("run", "/Cls.m.run", "method")),
    ("data", "data or script", NAMED_F, ("Ev", "/Cls.m.Ev", "event")),
    ("application", "application", NAMED_F, ("s", "/Cls.m.s", "static method")),
    ("method", "method or static method", NAMED_SCRIPT, MEMBER_C),
    (
        "staticmethod",
        "static method or method",
        ("Cls.c", "/+Cls/c.m", "function"),
        ("Ev", "/Cls.m.Ev", "event"),
    ),
    ("attribute", "attribute", NAMED_RUN, ("run", "/Cls.m.run", "method")),
    ("event", "event", NAMED_RUN, MEMBER_C),
]


def _cannot(directive: str, found: str, label: str, labels: str) -> str:
    return (
        f"mat:{directive} cannot document {found}, whose object type is {label}, "
        f"not {labels} [mat.directive]"
    )


PLACES += [
    row
    for directive, labels, (name, found, label), _member in OTHER_TYPES
    for row in (
        (
            f".. mat:{directive}:: {text}\n",
            [f"- {text}"],
            [_cannot(directive, found, label, labels)],
        )
        for text in (name, found)
    )
] + [
    (
        f".. mat:class:: Cls\n\n   .. mat:{directive}:: {key}\n",
        ["mat-/Cls.m class Cls", f"- {key}"],
        [_cannot(directive, member, of_member, labels)],
    )
    for directive, labels, _named, (key, member, of_member) in OTHER_TYPES
]
PLACES += [
    (
        ".. mat:class:: Viewer\n",
        ["- Viewer"],
        [_cannot("class", "/Viewer.mlapp", "application", "class")],
    ),
    # What stands before the last dot is no class, so there is no member to name.
    (
        ".. mat:class:: geom.g\n",
        ["- geom.g"],
        [_cannot("class", "/+geom/g.m", "function", "class")],
    ),
    # The message says what to write for the member of the class, and that
    # describes it. ZqT.fc runs the function of the namespace, not the constant:
    # tests/matlab_runs/matlab-checks-20.md, section 1.
    (
        ".. mat:attribute:: Cls.c\n.. mat:attribute:: /Cls.m.c\n",
        ["- Cls.c", "mat-/Cls.m.c Cls.c"],
        [
            _cannot("attribute", "/+Cls/c.m", "function", "attribute").replace(
                " [", "; for the member c of Cls, write /Cls.m.c ["
            )
        ],
    ),
    # A name without a dot stands for the current namespace, then the name.
    (
        ".. mat:namespace:: Cls\n.. mat:attribute:: c\n",
        ["mat-/+Cls namespace Cls", "- c"],
        [
            _cannot("attribute", "/+Cls/c.m", "function", "attribute").replace(
                " [", "; for the member c of Cls, write /Cls.m.c ["
            )
        ],
    ),
    # An inherited member whose path under the class is that of a property is
    # named by the class that declares it.
    (
        ".. mat:method:: Boiler.vent\n.. mat:method:: Tank.vent\n",
        ["- Boiler.vent", "mat-/Tank.m.vent Tank.vent()"],
        [
            _cannot(
                "method", "/+Boiler/vent.m", "function", "method or static method"
            ).replace(" [", "; for the member vent of Boiler, write Tank.vent [")
        ],
    ),
    # The name by the class that declares it is read in the current namespace,
    # where Tank is /+Boiler/Tank.m, so the advice is the path.
    (
        ".. mat:namespace:: Boiler\n.. mat:method:: vent\n"
        ".. mat:method:: /Tank.m.vent\n",
        ["mat-/+Boiler namespace Boiler", "- vent", "mat-/Tank.m.vent Tank.vent()"],
        [
            _cannot(
                "method", "/+Boiler/vent.m", "function", "method or static method"
            ).replace(" [", "; for the member vent of Boiler, write /Tank.m.vent [")
        ],
    ),
    # Of a property and an inherited method of one name, mat:attribute names
    # the property.
    (
        ".. mat:attribute:: Pot.level\n",
        ["- Pot.level"],
        [
            _cannot("attribute", "/+Pot/level.m", "function", "attribute").replace(
                " [", "; for the member level of Pot, write /Pot.m.level ["
            )
        ],
    ),
    # A path names the object outright, so the message gives no advice.
    (
        ".. mat:method:: /Pot.m.level\n",
        ["- /Pot.m.level"],
        [_cannot("method", "/Pot.m.level", "attribute", "method or static method")],
    ),
    # A class without a member of the key: no member to name.
    (
        ".. mat:method:: Cls.Sub\n",
        ["- Cls.Sub"],
        [_cannot("method", "/+Cls/Sub.m", "class", "method or static method")],
    ),
    # A path in the content of the class is compared too.
    (
        ".. mat:class:: Cls\n\n   .. mat:attribute:: /Cls.m.run\n",
        ["mat-/Cls.m class Cls", "- /Cls.m.run"],
        [_cannot("attribute", "/Cls.m.run", "method", "attribute")],
    ),
    # A directive takes a method and a static method, a script and data, for one
    # another.
    (
        ".. mat:method:: Cls.s\n.. mat:staticmethod:: Cls.run\n",
        ["mat-/Cls.m.s Cls.s()", "mat-/Cls.m.run static Cls.run()"],
        [],
    ),
    (
        ".. mat:class:: Cls\n\n   .. mat:method:: s\n   .. mat:staticmethod:: run\n",
        ["mat-/Cls.m class Cls", "mat-/Cls.m.s s()", "mat-/Cls.m.run static run()"],
        [],
    ),
    (".. mat:script:: setup_path\n", ["mat-/tools/setup_path.m setup_path"], []),
    (".. mat:data:: /tools/setup_path.m\n", ["mat-/tools/setup_path.m setup_path"], []),
    # Any directive takes an object without a file, a member that the file does
    # not declare, and a file whose object type is not known.
    (
        ".. mat:function:: Manual\n.. mat:attribute:: /broken.toy\n"
        ".. mat:class:: Cls\n\n   .. mat:event:: nosuch\n",
        [
            "mat-Manual Manual()",
            "mat-/broken.toy /broken.toy",
            "mat-/Cls.m class Cls",
            "mat-/Cls.m.nosuch nosuch",
        ],
        [],
    ),
    # The content of a refused class describes nothing, and warns no more.
    (
        ".. mat:class:: f\n\n   .. mat:method:: run\n",
        ["- f", "- run"],
        [_cannot("class", "/tools/f.m", "function", "class")],
    ),
]

WITH_APPS = (
    "from sphinxcontrib.matlab.filetypes.mlapp import MlappFileType\n"
    "FILE_TYPES = FileTypes([MFileType(), Toy(), MlappFileType()])\n"
)


@pytest.mark.parametrize(("page", "shown", "warned"), PLACES)
def test_where_a_directive_stands_decides_what_is_refused(
    make_app, tmp_path, page, shown, warned
):
    source = tmp_path / "docs"
    write(source, {"index": f"Title\n=====\n\n{page}"}, WITH_APPS, files=TWINS)
    app = make_app("html", srcdir=source)
    app.build()
    assert signatures(app) == shown
    # The role in the refused class does not find a member of the class around it.
    assert all(each.endswith("-> -") for each in items(app, "index"))
    assert [
        line.partition("[sphinxcontrib-matlabdomain] ")[2]
        for line in warnings_of(app)
        if "index.rst" in line
    ] == warned


# --- Folders and namespaces -------------------------------------------------

# Each directive, then what the text after it stands in, as the probe shows
# it: "<folder> <namespace>".
FOLDERS = [
    (".. mat:folder:: /", ["mat-/ folder /"], "/ None"),
    (".. mat:folder:: /tools/", ["mat-/tools/ folder /tools/"], "/tools/ None"),
    # The only folder of a namespace is shown as the namespace.
    (".. mat:folder:: /+geom/", ["mat-/+geom/ namespace geom"], "/+geom/ None"),
    # A folder argument is a path, also for a folder of a namespace.
    (".. mat:folder:: geom\n   :no-index:", ["- geom"], "/+geom/ None"),
    (".. mat:namespace:: geom", ["mat-/+geom namespace geom"], "None geom"),
    # What names no folder of the project describes and changes nothing.
    (".. mat:folder:: multi", ["- multi"], "None geom"),
    (".. mat:folder:: @Box", ["- @Box"], "None geom"),
    (".. mat:folder:: /@Box/", ["- /@Box/"], "None geom"),
    (".. mat:folder:: /nowhere/", ["- /nowhere/"], "None geom"),
    (".. mat:folder:: nowhere", ["- nowhere"], "None geom"),
    (
        ".. mat:folder:: /two  sp/",
        ["mat-/two~20~20sp/ folder /two  sp/"],
        "/two  sp/ None",
    ),
    (".. mat:folder:: /two  sp", ["- /two  sp"], "/two  sp/ None"),
    ('.. mat:folder:: "/tools/"', ['- "/tools/"'], "/two  sp/ None"),
    (".. mat:folder:: ../x", ["- ../x"], "/two  sp/ None"),
    # Above the root.
    (".. mat:folder:: ../../", ["- ../../"], "/two  sp/ None"),
    (".. mat:namespace:: nope", ["- nope"], "None None"),
    (".. mat:currentfolder:: /alpha/", [], "/alpha/ None"),
    # C5: a folder the project does not have, one left out included.
    (".. mat:currentfolder:: /multi/", [], "/alpha/ None"),
    (".. mat:currentfolder:: /excluded/", [], "/alpha/ None"),
    (".. mat:currentfolder:: multi", [], "/alpha/ None"),
    # The folder without its /, from the current folder and from the root.
    (".. mat:currentfolder:: sub", [], "/alpha/ None"),
    (".. mat:currentfolder:: ./sub", [], "/alpha/ None"),
    (".. mat:currentfolder:: tools", [], "/alpha/ None"),
    (".. mat:currentfolder:: alpha/sub", [], "/alpha/ None"),
    (".. mat:currentfolder:: .", [], "/alpha/ None"),
    (".. mat:currentfolder:: /@Box", [], "/alpha/ None"),
    (".. mat:currentfolder:: /@Box/", [], "/@Box/ None"),
    (".. mat:currentfolder:: None", [], "None None"),
    (
        ".. mat:namespace:: multi\n   :synopsis: Two.",
        ["mat-/+multi namespace multi"],
        "None multi",
    ),
    ('.. mat:currentfolder:: "bad', [], "None multi"),
    (".. mat:currentfolder:: ./", [], "/ None"),
    (".. mat:folder:: /a/./b", ["- /a/./b"], "/ None"),
    # A text that names an object of another kind and no folder is no folder.
    (".. mat:folder:: /tools/scale.m", ["- /tools/scale.m"], "/ None"),
    (".. mat:currentfolder:: scale", [], "/ None"),
    (
        ".. mat:folder:: /x/+multi/",
        ["mat-/x/+multi/ folder /x/+multi/"],
        "/x/+multi/ None",
    ),
]


def test_a_folder_directive_describes_a_folder_and_sets_where_text_stands(
    make_app, tmp_path
):
    page = "Title\n=====\n\n" + "".join(
        f"{directive}\n\n.. probe::\n\n" for directive, _, _ in FOLDERS
    )
    app = build(make_app, tmp_path / "docs", page)
    doctree = app.env.get_doctree("index")
    shown = [
        re.sub(
            r"pid=\d+ same=True folder=(.*) namespace=(.*) class=None", r"\1 \2", text
        )
        for node in doctree.findall(nodes.paragraph)
        if (text := node.astext()).startswith("pid=")
    ]
    assert signatures(app) == [line for _, lines, _ in FOLDERS for line in lines]
    assert shown == [where for _, _, where in FOLDERS]
    # CHF-37: a namespace and its only folder have entries of their own.
    assert entries(app) == [
        "/ (folder) -> mat-/",
        "/tools/ (folder) -> mat-/tools/",
        "/+geom/ (folder) -> mat-/+geom/",
        "geom (namespace) -> mat-/+geom",
        "/two  sp/ (folder) -> mat-/two~20~20sp/",
        "multi (namespace) -> mat-/+multi",
        "/x/+multi/ (folder) -> mat-/x/+multi/",
    ]
    path = "a folder is written as a path that ends in /"
    in_class = "a class folder is documented through its class; write Box"
    missing = (
        "the project has no folder of this path with a file or a sidecar doc in or "
        "below it"
    )
    excluded = (
        "names /excluded/, which matlab_src_exclude_patterns leaves out of the project"
    )
    prefix = "WARNING: [sphinxcontrib-matlabdomain]"
    assert [
        line.replace(f": {prefix}", "")
        .replace("finds nothing: ", "")
        .removesuffix(" [mat.not_found]")
        for line in warnings_of(app)
        if "index.rst" in line and "'nope' is not a namespace" not in line
    ] == [
        f"SRC/index.rst:{line} {written!r} {reason}"
        for line, written, reason in (
            (16, "geom", f"{path}; write /+geom/"),
            (25, "multi", f"{path}; write /x/+multi/ or /y/+multi/"),
            (29, "@Box", in_class),
            (33, "/@Box/", in_class),
            (37, "/nowhere/", missing),
            (41, "nowhere", path),
            (49, "/two  sp", f"{path}; write /two  sp/"),
            (53, '"/tools/"', path),
            (57, "../x", f"{path}; write /x/"),
            (61, "../../", missing),
            (73, "/multi/", missing),
            (77, "/excluded/", excluded),
            (81, "multi", f"{path}; write /x/+multi/ or /y/+multi/"),
            (85, "sub", f"{path}; write /alpha/sub/"),
            (89, "./sub", f"{path}; write /alpha/sub/"),
            (93, "tools", f"{path}; write /tools/"),
            (97, "alpha/sub", f"{path}; write /alpha/sub/"),
            (101, ".", f"{path}; write ./"),
            (105, "/@Box", f"{path}; write /@Box/"),
            (122, '"bad', path),
            (130, "/a/./b", path),
            (134, "/tools/scale.m", path),
            (138, "scale", path),
        )
    ]


# What a directive names, and the folder that its warning says to list.
UNLISTED = {
    ".. mat:function:: /alpha/sub/deep.m": "/alpha/sub/",
    ".. mat:function:: /+geom/+sub/inner.m": "/",
    ".. mat:class:: /@Box/Box.m": "/",
    ".. mat:function:: /c/private/g.m": "/c/",
    ".. mat:function:: /x/+multi/a.m": "/x/",
    ".. mat:folder:: /beta/": "/beta/",
}
# The path of a folder whose files cannot be in the project gives no advice.
UNLISTABLE = {
    ".hidden/f.m": ".. mat:function:: /.hidden/f.m",
    "odd.m/f.m": ".. mat:function:: /odd.m/f.m",
    "resources/f.m": ".. mat:function:: /resources/f.m",
    "bare/note.txt": ".. mat:folder:: /bare/",
}


def test_the_advice_for_a_path_that_no_listed_folder_brings(make_app, tmp_path):
    blocks = [*UNLISTED, *UNLISTABLE.values()]
    pages = {"index": "Title\n=====\n\n" + "\n\n".join(blocks)}
    files = {**PROJECT, **dict.fromkeys(UNLISTABLE, "x = 1;\n")}

    def warnings(name, folders):
        source = tmp_path / name
        source.mkdir()
        write(source, pages, f"matlab_src_search_path = {folders}", files)
        app = make_app(srcdir=source)
        app.build()
        found = [line for line in warnings_of(app) if "index.rst" in line]
        return [line.partition("domain] ")[2] for line in found]

    none = [block.split(":: ")[1] for block in UNLISTABLE.values()]
    first = warnings("first", ["/tools/"])
    assert first[: len(UNLISTED)] == [
        f"{path!r} names {path}, which no listed folder brings; add '{folder}' to "
        "matlab_src_search_path or matlab_src_off_path_folders [mat.not_found]"
        for path, folder in (
            (block.split(":: ")[1], folder) for block, folder in UNLISTED.items()
        )
    ]
    rest = first[len(UNLISTED) :]
    assert [line.split("'")[1] for line in rest] == none
    assert all("finds nothing: " in line for line in rest)
    # After the advice only those are left.
    assert warnings("second", sorted(set(UNLISTED.values()))) == rest


@NEEDS_DENY
def test_a_folder_that_cannot_be_read_gives_no_advice(make_app, tmp_path):
    source = tmp_path / "docs"
    locked = source / "code" / "locked"
    locked.mkdir(parents=True)
    page = "Title\n=====\n\n.. mat:folder:: /locked/\n"
    write(source, {"index": page}, "matlab_src_search_path = ['/tools/']")
    locked.chmod(0)
    try:
        app = make_app(srcdir=source)
        app.build()
    finally:
        locked.chmod(0o755)
    assert [line for line in warnings_of(app) if "listed folder" in line] == []
    assert "'/locked/' finds nothing" in app.warning.getvalue()


@NEEDS_DENY
@pytest.mark.parametrize("locked", ["/f.m", "/@K/run.m"])
def test_a_file_that_is_locked_for_a_while_comes_back(make_app, tmp_path, locked):
    """Its stamp stays, so only the note to read the page again brings it back."""
    source = tmp_path / "docs"
    page = (
        "Title\n=====\n\n.. mat:autofunction:: /f.m\n\n"
        ".. mat:autoclass:: K\n   :members:\n"
    )
    code = {
        "f.m": "function f\n% F Help of f.\nend\n",
        "@K/K.m": "classdef K\n% K Help of K.\nend\n",
        "@K/run.m": "function run(k)\n% RUN Help of run.\nend\n",
    }
    write(source, {"index": page}, "matlab_src_search_path = ['/']", code)

    def shown() -> tuple[int, int]:
        app = make_app(srcdir=source)
        app.build()
        html = (Path(app.outdir) / "index.html").read_text(encoding="utf-8")
        return html.count("Help of"), app.warning.getvalue().count("cannot be read")

    assert shown() == (3, 0)
    path = source / "code" / locked.removeprefix("/")
    path.chmod(0)
    try:
        (source / "index.rst").write_text(f"{page}\nMore.\n", encoding="utf-8")
        for _ in range(2):
            assert shown() == (2, 1)
    finally:
        path.chmod(0o644)
    assert shown() == (3, 0)


def test_a_signature_without_namespace_names_and_with_flags(make_app, tmp_path):
    conf = (
        "matlab_add_namespace_names = False\n"
        "from sphinxcontrib.matlab import domain as d\n"
        "class Flagged(d.ObjectDirective):\n"
        "    flags = ('abstract', 'sealed')\n"
        "AFTER.append(lambda app: app.add_directive_to_domain("
        "'mat', 'class', Flagged, override=True))\n"
    )
    page = (
        "Title\n=====\n\n.. mat:class:: geom.Circle\n   :sealed:\n   :abstract:\n\n"
        ".. mat:method:: geom.Circle.area\n.. mat:class:: /tools/bad-class.m\n"
    )
    app = build(make_app, tmp_path / "docs", page, conf)
    assert signatures(app) == [
        "mat-/+geom/Circle.m abstract sealed class Circle",
        "mat-/+geom/Circle.m.area area()",
        "mat-/tools/bad-class.m class bad-class.m",
    ]


# --- Help text, and where a description is written --------------------------


def test_a_role_in_help_text_stands_in_the_folder_of_its_file(make_app, tmp_path):
    page = (
        "Title\n=====\n\n.. mat:function:: /alpha/f.m\n.. mat:function:: /beta/f.m\n\n"
        ".. probe-help:: /alpha/f.m\n\n   * :mat:func:`./f.m`\n   * :any:`./f.m`\n"
        "   * :mat:func:`.f`\n\n   .. mat:function:: inhelp\n\n"
        ".. probe-help:: /c/private/g.m\n\n   * :mat:func:`f`\n"
    )
    app = build(make_app, tmp_path / "docs", page)
    # CHF-22: a warning in help text names the file and the line in it.
    assert [line for line in warnings_of(app) if ".f" in line] == [
        "SRC/code/alpha/f.m:3: WARNING: [sphinxcontrib-matlabdomain] '.f' is no "
        "reference: a leading dot is not supported; write the MATLAB name, or a "
        "path from the current folder that starts with ./ [mat.not_found]"
    ]
    assert signatures(app)[2:] == ["mat-inhelp inhelp()"]
    assert items(app) == [
        "f() -> #mat-/alpha/f.m | f",
        "./f.m -> #mat-/alpha/f.m | f",
        ".f() -> -",
        "f() -> -",
    ]


def test_a_description_is_written_where_written_at_says(make_app, tmp_path):
    files = {**PROJECT, "notes.md": "# Notes\n"}
    source = tmp_path / "docs"
    write(source, {}, files=files)
    page = (
        "Title\n=====\n\n.. mat:function:: /tools/scale.m\n\n"
        ".. probe-written:: page\n\n   .. mat:function:: /tools/scale.m\n\n"
        "   .. probe-written:: other.rst\n\n"
        "      .. mat:function:: /tools/scale.m\n\n"
        "   .. probe-written:: code/notes.md\n\n"
        "      .. mat:function:: /tools/scale.m\n"
    )
    conf = "extensions = ['myst_parser']\nmatlab_src_sidecar_suffixes = ['.md']"
    app = build(make_app, source, page, conf)
    duplicates = [line for line in warnings_of(app) if "duplicate" in line]
    assert [line.partition(": WARNING")[0] for line in duplicates] == [
        "SRC/code/notes.md:7",
        "SRC/index.rst:7",
        "SRC/index.rst:7",
    ]


def test_an_included_file_is_named_where_docutils_gives_a_relative_path(
    make_app, tmp_path, monkeypatch
):
    """Docutils names an included file by its path from the working folder."""
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "docs"
    source.mkdir()
    (source / "part.txt").write_text(
        ".. mat:function:: /tools/scale.m\n\n.. mat:function:: /a//b\n\n"
        "See :mat:func:`.f`.\n",
        encoding="utf-8",
    )
    page = "Title\n=====\n\n.. include:: part.txt\n\n.. mat:function:: /tools/scale.m\n"
    app = build(make_app, source, page)
    (described,) = domain.of(app.env).records.described_objects()
    assert (described.path, described.line) == (source / "part.txt", 1)
    prefix = "WARNING: [sphinxcontrib-matlabdomain]"
    assert [line for line in warnings_of(app) if "SRC/code" not in line] == [
        f"SRC/part.txt:3: {prefix} '/a//b' {NO_FILE}",
        f"SRC/index.rst:6: {prefix} duplicate object description of /tools/scale.m, "
        "other instance in SRC/part.txt:1, use :no-index: for one of them "
        "[mat.duplicate]",
        f"SRC/part.txt:5: {prefix} '.f' is no reference: a leading dot is not "
        "supported; write the MATLAB name, or a path from the current folder that "
        "starts with ./ [mat.not_found]",
    ]


def test_source_file_and_warning_at():
    path = Path.cwd().resolve() / "alpha" / "f.m"
    reference = ROOT.with_folder("alpha").with_file("f.m")
    source = domain.help_source(path, reference)
    assert source == f"{path.as_posix()}:docstring of /alpha/f.m"
    assert domain.source_file(source) == path
    assert domain.source_file(str(path)) == path
    assert domain.source_file("relative/f.m") is None
    assert domain.source_file(None) is None
    assert domain.source_file("") is None
    assert domain.warning_at("x", "text", source, 3) == domain.ProjectWarning(
        "x", "text", path, 3
    )
    assert domain.warning_at("x", "text", None, None).path is None


# --- Stable addresses and chooser pages ---------------------------------------

BUILDERS = [
    ("html", "", True),
    ("dirhtml", "", True),
    ("singlehtml", "", False),
    ("htmlhelp", "", False),
    ("qthelp", "", False),
    ("applehelp", "applehelp_bundle_id = 'x'", False),
    ("devhelp", "", False),
    ("epub", "", False),
    ("latex", "", False),
    ("html", "matlab_stable_urls = False", False),
    ("html", "html_file_suffix = '.htm'", True),
    ("html", f"html_file_suffix = '.{'a' * 19}'", True),
    ("html", f"html_file_suffix = '.{'a' * 20}'", False),
    ("html", "html_file_suffix = '.x/html'", False),
    ("html", "html_file_suffix = '.x:html'", False),
    ("html", "html_file_suffix = '.html.'", False),
    ("html", "html_link_suffix = '.x/y:z.'", True),
]


@pytest.mark.parametrize(("builder", "conf", "writes"), BUILDERS)
def test_only_html_and_dirhtml_write_stable_addresses(
    make_app, tmp_path, builder, conf, writes
):
    write(tmp_path / "docs", {"index": "Title\n=====\n"}, conf)
    app = make_app(builder, srcdir=tmp_path / "docs")
    assert domain.writes_stable_addresses(app.builder) is writes


class _MyHtml(StandaloneHTMLBuilder):
    name = "myhtml"


def test_a_subclass_of_the_html_builder_writes_no_stable_addresses(make_app, tmp_path):
    write(tmp_path / "docs", {"index": "Title\n=====\n"})
    app = make_app("html", srcdir=tmp_path / "docs")
    assert domain.writes_stable_addresses(app.builder)
    assert not domain.writes_stable_addresses(_MyHtml(app, app.env))


SHARED = """\
Title
=====

.. mat:function:: / lead/f.m
.. mat:function:: /beta/f.m
.. mat:function:: /c/g.m
.. mat:function:: /c/private/g.m

* :mat:func:`f`
* :any:`f`
* :mat:func:`g`
"""


@pytest.mark.parametrize("builder", ["html", "dirhtml", "singlehtml"])
def test_a_shared_name_links_the_file_that_matlab_runs(make_app, tmp_path, builder):
    pages = {"index": SHARED, "sub/page": ":orphan:\n\n* :mat:func:`f`\n"}
    (tmp_path / "docs" / "sub").mkdir(parents=True)
    app = build(make_app, tmp_path / "docs", pages, buildername=builder)
    found = [
        "f() -> #mat-/~20lead/f.m | f",
        "f -> #mat-/~20lead/f.m | f",
        "g() -> #mat-/c/g.m | g",
    ]
    if builder == "singlehtml":
        found = [each.replace("#", "#document-index#") for each in found]
    assert [each.replace("#document-index", "") for each in items(app)] == [
        each.replace("#document-index", "") for each in found
    ]
    assert [line for line in warnings_of(app) if ".rst:" in line] == []


def described(text: str, name: str | None, object_type: str = "function") -> Described:
    """Return a description of a reference text on the page ``index``."""
    *folders, name_of_file = text.split("/")
    reference = ROOT
    for folder in filter(None, folders):
        reference = reference.with_folder(folder)
    reference = reference.with_file(name_of_file)
    return Described(reference, name, object_type, "index", "a", Path("/i.rst"))


def test_name_objects_gives_the_object_that_the_search_path_finds(make_app, tmp_path):
    page = (
        "Title\n=====\n\n"
        ".. mat:function:: /beta/f.m\n"
        ".. mat:function:: / lead/f.m\n"
        ".. mat:function:: /c/private/g.m\n"
        ".. mat:function:: /c/g.m\n"
        ".. mat:folder:: /x/+multi/\n"
        ".. mat:folder:: /y/+multi/\n"
        ".. mat:folder:: /+geom/\n"
        ".. mat:function:: written\n"
        ".. mat:namespace:: geom\n"
    )
    app = build(make_app, tmp_path / "docs", page)
    found = {
        name: str(chosen.reference)
        for name, chosen in domain.name_objects(app.env).items()
    }
    assert found == {
        "f": "/ lead/f.m",
        "g": "/c/g.m",
        "geom": "/+geom",
        "written": "written",
    }
    # And the chosen description at each path, made once for all pages.
    paths = domain.descriptions(app.env)
    assert paths is domain.descriptions(app.env)
    assert {paths[path].matlab_name for path in ("/+geom", "/+geom/")} == {"geom"}


# --- Under -n ---------------------------------------------------------------


def test_a_role_to_a_file_the_patterns_leave_out_says_so(make_app, tmp_path):
    page = (
        "Title\n=====\n\n.. mat:function:: /thing.m\n\n"
        "   :param a: A.\n   :type a: double\n   :rtype: double\n\n"
        ".. mat:function:: /tools/scale.m\n\n   :rtype: /thing.m\n\n"
        + bullets(
            ":mat:func:`/excluded/hidden.m`",
            ":mat:func:`/excluded/hidden.m`",
            ":mat:func:`/excluded/nothere.m`",
            ":mat:meth:`/excluded/hidden.m.x`",
            ":mat:func:`../hidden.m`",
            ":mat:func:`nothing`",
        )
    )
    app = build(make_app, tmp_path / "docs", page, confoverrides={"nitpicky": True})
    prefix = "WARNING: [sphinxcontrib-matlabdomain]"
    left_out = (
        "names /excluded/hidden.m, which matlab_src_exclude_patterns leaves out of "
        "the project [mat.not_found]"
    )
    assert [line for line in warnings_of(app) if "index.rst" in line] == [
        f"SRC/index.rst:14: {prefix} '/excluded/hidden.m' {left_out}",
        f"SRC/index.rst:15: {prefix} '/excluded/hidden.m' {left_out}",
        "SRC/index.rst:16: WARNING: mat:func reference target not found: "
        "/excluded/nothere.m [ref.func]",
        "SRC/index.rst:17: WARNING: mat:meth reference target not found: "
        "/excluded/hidden.m.x [ref.meth]",
        "SRC/index.rst:18: WARNING: mat:func reference target not found: "
        "../hidden.m [ref.func]",
        "SRC/index.rst:19: WARNING: mat:func reference target not found: nothing "
        "[ref.func]",
    ]
    # A type in a field is a quiet lookup: the return type too.
    links = [
        f"{node.astext()} -> {node.get('refid')}"
        for field in resolved(app, "index").findall(nodes.field)
        for node in field.findall(nodes.reference)
    ]
    assert links == ["thing -> mat-/thing.m"]


def test_missing_hint_leaves_other_nodes_to_sphinx(make_app, tmp_path):
    app = build(make_app, tmp_path / "docs", "Title\n=====\n")
    node = addnodes.pending_xref(
        "", refdomain="py", reftype="func", reftarget="/excluded/hidden.m"
    )
    assert domain.missing_hint(app, None, node) is None
    node["refdomain"] = "mat"
    stage = app.env.domains["mat"].stage
    settings = stage.project.settings
    project = domain.Project(
        stage.project.file_types,
        type(settings)(**{**settings.__dict__, "root": None}),
        stage.project.index,
        stage.project.objects,
        stage.project.records,
    )
    app.env.domains["mat"].stage = replace(stage, project=project)
    assert domain.missing_hint(app, None, node) is None


# --- Sidecar docs, the folder index and the inventory --------------------------

SIDECAR_PAGE = """\
Title
=====

.. probe-sidecar:: /docs/intro.md
   :title: Intro

.. probe-sidecar:: /docs/ma\u00f1ana.md
   :title: Ma\u00f1ana

.. mat:folder:: /tools/
   :synopsis: Tools.
   :platform: Linux
   :deprecated:
.. mat:folder:: /+geom/
.. mat:folder:: /x/+multi/
.. mat:namespace:: multi
.. mat:function:: /tools/scale.m

* :mat:sidecar:`/docs/intro.md`
* :mat:sidecar:`Read </docs/intro.md>`
* :mat:sidecar:`/docs/intro.md`
* :mat:sidecar:`/docs/nothing.md`
* :mat:obj:`/docs/intro.md`
* :mat:sidecar:`/docs/man\u0303ana.md`
"""

OTHER_PAGE = """\
Other
=====

.. mat:folder:: /alpha/

* :mat:sidecar:`/docs/intro.md`
"""


def test_the_sidecar_role_links_the_described_sidecar_doc(make_app, tmp_path):
    pages = {"index": SIDECAR_PAGE, "other": OTHER_PAGE}
    app = build(make_app, tmp_path / "docs", pages)
    assert items(app) == [
        "Intro -> #section-intro-md | ",
        "Read -> #section-intro-md | ",
        "Intro -> #section-intro-md | ",
        "/docs/nothing.md -> -",
        "/docs/intro.md -> -",
        "Ma\u00f1ana -> #section-ma\u00f1ana-md | ",
    ]
    assert items(app, "other") == ["Intro -> index.html | "]
    # CHF-17: the text is inline, with or without an explicit text.
    doctree = resolved(app, "other")
    inline = next(iter(doctree.findall(nodes.reference)))[0]
    assert isinstance(inline, nodes.inline)
    mat = app.env.domains["mat"]
    node = addnodes.pending_xref(
        "",
        refdomain="mat",
        reftype="sidecar",
        reftarget="/docs/intro.md",
        reftargetid="part",
        refexplicit=True,
    )
    contnode = nodes.literal("Text", "Text", classes=["xref"])
    app.env.metadata["index"]["myst_slugs"] = {"part": (3, "part-id", "Part")}
    made = mat.resolve_xref(
        app.env, "other", app.builder, "sidecar", "/docs/intro.md", node, contnode
    )
    assert made is not None
    assert (made["refuri"], made.astext()) == ("index.html#part-id", "Text")
    assert isinstance(made[0], nodes.inline)
    node["reftargetid"] = "kept"
    made = mat.resolve_xref(
        app.env, "other", app.builder, "sidecar", "/docs/intro.md", node, contnode
    )
    assert made is not None and made["refuri"] == "index.html#kept"


def test_the_folder_index_and_the_inventory(make_app, tmp_path):
    pages = {"index": SIDECAR_PAGE, "other": OTHER_PAGE}
    app = build(make_app, tmp_path / "docs", pages)
    mat = app.env.domains["mat"]
    assert list(mat.get_objects()) == [
        ("/+geom/", "geom", "folder", "index", "mat-/+geom/", 0),
        ("/+multi", "multi", "namespace", "index", "mat-/+multi", 0),
        ("/alpha/", "/alpha/", "folder", "other", "mat-/alpha/", 0),
        ("/tools/", "/tools/", "folder", "index", "mat-/tools/", 0),
        ("/tools/scale.m", "scale", "function", "index", "mat-/tools/scale.m", 1),
        ("/x/+multi/", "/x/+multi/", "folder", "index", "mat-/x/+multi/", 0),
    ]
    index = mat.indices[0](mat)
    content, collapse = index.generate()
    assert collapse is False
    rows = [
        (
            letter,
            [
                (row.name, row.docname, row.extra, row.qualifier, row.descr)
                for row in letter_rows
            ],
        )
        for letter, letter_rows in content
    ]
    assert rows == [
        ("a", [("/alpha/", "other", "", "", "")]),
        ("g", [("geom", "index", "", "", "")]),
        ("m", [("multi", "index", "", "", "")]),
        (
            "t",
            [
                ("/tools/", "index", "Linux", "Deprecated", "Tools."),
            ],
        ),
        ("x", [("/x/+multi/", "index", "", "", "")]),
    ]
    other, _ = index.generate(["other"])
    assert [row.name for _, rows in other for row in rows] == ["/alpha/"]


# --- Reading and writing again --------------------------------------------------


def read_pages(app) -> list[str]:
    """Collect the pages each build of ``app`` reads."""
    pages: list[str] = []
    app.connect("env-before-read-docs", lambda _a, _e, names: pages.extend(names))
    return pages


def test_a_build_reads_again_only_the_pages_whose_files_changed(make_app, tmp_path):
    source = tmp_path / "docs"
    pages = {
        "index": (
            "Title\n=====\n\n.. toctree::\n\n"
            "   rendered\n   looks\n   folders\n   space\n   plain\n"
        ),
        "rendered": "Rendered\n========\n\n.. probe-rendered:: /alpha/f.m\n",
        "looks": "Looks\n=====\n\n.. mat:function:: newfile\n",
        "folders": "Folders\n=======\n\n.. mat:folder:: /tools/\n",
        "space": "Space\n=====\n\n.. mat:namespace:: geom\n",
        "plain": "Plain\n=====\n\n* :mat:func:`scale`\n",
    }
    first = build(make_app, source, pages)
    first.cleanup()
    rendered = (
        "SRC/code/alpha/f.m:1: WARNING: [sphinxcontrib-matlabdomain] /alpha/f.m was "
        "rendered [mat.probe]"
    )
    assert rendered in warnings_of(first)
    # The stamp of a rendered file changes: that page alone is read again.
    (source / "code/alpha/f.m").write_text(
        "function f\n% Changed.\nend\n", encoding="utf-8"
    )
    second = make_app("html", srcdir=source)
    read = read_pages(second)
    second.build()
    second.cleanup()
    assert sorted(read) == ["rendered"]
    # A file is added: the page that looked a name up is read again.
    (source / "code/newfile.m").write_text(
        FUNCTION.format(name="newfile"), encoding="utf-8"
    )
    third = make_app("html", srcdir=source)
    read = read_pages(third)
    third.build()
    third.cleanup()
    assert sorted(read) == ["folders", "looks", "space"]
    assert signatures(third, "looks") == ["mat-/newfile.m newfile()"]
    # Nothing changed: nothing is read, and the warnings come again, once.
    fourth = make_app("html", srcdir=source)
    read = read_pages(fourth)
    fourth.build()
    assert read == []
    assert warnings_of(fourth).count(rendered) == 1


def test_the_index_is_kept_and_a_build_that_writes_nothing_saves_nothing(
    make_app, tmp_path
):
    """Finding 7 of the agent review of #380: three builds with a counting type."""
    conf = (
        "from toy_file_type import CountingToy\n"
        "FILE_TYPES = FileTypes([MFileType(), CountingToy()])\n"
    )
    source = tmp_path / "docs"
    page = "Title\n=====\n\n.. mat:gadget:: gizmo\n\n   .. mat:part:: Lid\n"
    from toy_file_type import CountingToy

    CountingToy.classified.clear()
    first = build(make_app, source, page, conf)
    first.cleanup()
    assert sorted(CountingToy.classified) == [
        "/broken.toy",
        "/gizmo.toy",
        "/thing.toy",
    ]
    pickle = source / "_build" / "doctrees" / "environment.pickle"
    saved = pickle.stat().st_mtime_ns
    # A file that no page renders changes: classified again, no page read or
    # written, and Sphinx saves no environment.
    CountingToy.classified.clear()
    (source / "code/thing.toy").write_text("gadget\n- Handle\n", encoding="utf-8")
    second = make_app("html", srcdir=source)
    read = read_pages(second)
    written: list[str] = []
    second.connect("html-page-context", lambda _a, name, *_: written.append(name))
    second.build()
    second.cleanup()
    pages = [name for name in written if name in second.env.found_docs]
    assert (CountingToy.classified, read, pages) == (["/thing.toy"], [], [])
    assert pickle.stat().st_mtime_ns == saved
    # The next build compares with the index of the first: classified again.
    CountingToy.classified.clear()
    third = make_app("html", srcdir=source)
    third.build()
    assert CountingToy.classified == ["/thing.toy"]
    clean = build(make_app, tmp_path / "clean", page, conf)
    assert signatures(third) == signatures(clean)
    assert items(third) == items(clean)


def test_an_environment_of_another_data_version_is_read_anew(
    make_app, tmp_path, monkeypatch
):
    source = tmp_path / "docs"
    first = build(make_app, source, "Title\n=====\n\n.. mat:function:: scale\n")
    first.cleanup()
    monkeypatch.setattr(domain, "DATA_VERSION", domain.DATA_VERSION + 1)
    again = make_app("html", srcdir=source)
    read = read_pages(again)
    again.build()
    assert read == ["index"]
    assert "data of 'MATLAB' domain out of date" in again.status.getvalue()


PARALLEL_PAGES = {
    "index": "Title\n=====\n\n.. toctree::\n\n"
    + "".join(f"   p{n}\n" for n in range(8)),
    **{
        f"p{n}": (
            f"Page {n}\n======\n\n.. probe::\n\n.. probe-rendered:: /alpha/f.m\n\n"
            ".. mat:function:: /tools/scale.m\n\n* :mat:func:`scale`\n"
        )
        for n in range(8)
    },
}


def test_a_parallel_build_gives_what_a_serial_build_gives(make_app, tmp_path):
    if sys.platform != "win32":
        # Sphinx reads -j serially on Windows; elsewhere the workers run.
        assert parallel_available
    serial = build(make_app, tmp_path / "serial", PARALLEL_PAGES)
    serial.cleanup()
    parallel = build(make_app, tmp_path / "parallel", PARALLEL_PAGES, parallel=2)
    probes = [
        node.astext()
        for page in PARALLEL_PAGES
        for node in parallel.env.get_doctree(page).findall(nodes.paragraph)
        if node.astext().startswith("pid=")
    ]
    assert len(probes) == 8
    assert all(" same=True " in probe for probe in probes)
    if parallel_available:
        assert all(f"pid={os.getpid()} " not in probe for probe in probes)

    def kept(app):
        return [line.replace("parallel", "serial") for line in warnings_of(app)]

    assert kept(parallel) == kept(serial)
    assert sum("duplicate" in line for line in kept(parallel)) == 7

    def chosen(app):
        records = app.env.domaindata["mat"]["records"]
        return [
            (str(described.reference), described.page, described.line)
            for described in records.described_objects()
        ]

    assert chosen(parallel) == chosen(serial) == [("/tools/scale.m", "p7", 8)]
    assert items(parallel, "p3") == items(serial, "p3")


# --- What the modules above call ------------------------------------------------


def test_lookup_of_and_any_with_what_the_pages_do_not_describe(make_app, tmp_path):
    page = "Title\n=====\n\n.. mat:function:: /alpha/f.m\n.. mat:class:: geom.Circle\n"
    app = build(make_app, tmp_path / "docs", page)
    mat = app.env.domains["mat"]
    node = addnodes.pending_xref("", refdomain="", reftype="any", reftarget="~nothing")
    lookup = domain.lookup_of(app.env, node)
    assert (lookup.text, lookup.file, lookup.context.accepts) == (
        "nothing",
        None,
        None,
    )
    contnode = nodes.literal("x", "x")
    assert (
        mat.resolve_any_xref(app.env, "index", app.builder, "x", node, contnode) == []
    )
    for text, role in [("/alpha/f.m", "mat:func"), ("geom.Circle", "mat:class")]:
        node["reftarget"] = text
        [(found, _)] = mat.resolve_any_xref(
            app.env, "index", app.builder, "x", node, contnode
        )
        assert found == role
    # A stored type that no file type of the build has: found by :mat:obj:.
    mat.records.note_described(described("/beta/f.m", "f", "gone"))
    mat.forget()
    node["reftarget"] = "/beta/f.m"
    [(role, made)] = mat.resolve_any_xref(
        app.env, "index", app.builder, "x", node, contnode
    )
    assert (role, made["refid"]) == ("mat:obj", "a")


def test_the_pages_with_links_are_noted(make_app, tmp_path):
    pages = {
        "index": "Title\n=====\n\n.. toctree::\n\n   roles\n   any\n   plain\n",
        "roles": "Roles\n=====\n\n:mat:func:`nothing`\n",
        "any": "Any\n===\n\n:any:`nothing`\n",
        "plain": "Plain\n=====\n\n:ref:`genindex`\n",
    }
    app = build(make_app, tmp_path / "docs", pages)
    assert app.env.domaindata["mat"]["records"].linking == {"roles", "any"}


def test_a_problem_found_after_the_field_transform_has_the_fields_line(
    make_app, tmp_path
):
    # CHF-29: Sphinx's field transform makes new nodes; an unknown target in
    # them is reported at the line of its own entry.
    page = (
        "Title\n=====\n\n"
        ".. mat:function:: written\n\n"
        "   :param a: see missing_a_.\n"
        "   :param b: see missing_b_.\n"
        "   :raises Err: see missing_c_.\n"
        "   :raises Other: see missing_d_.\n"
        "   :returns: see missing_e_.\n"
    )
    app = build(make_app, tmp_path / "docs", page)
    # Sphinx words the location of an error with the system's separator.
    found = sorted(
        line.replace("\\", "/") for line in warnings_of(app) if "Unknown target" in line
    )
    assert found == sorted(
        f'SRC/index.rst:{line}: ERROR: Unknown target name: "missing_{x}". [docutils]'
        for line, x in ((6, "a"), (7, "b"), (8, "c"), (9, "d"), (10, "e"))
    )
