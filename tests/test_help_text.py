"""``help_text``: help text to reST lines, without Sphinx.

The name table is made by hand: ``.m`` files whose members are not rows, a
script, a file without a classification, a name of two files, one of a private
folder and files off the search path. The members of the classes are a
dictionary that stands in for ``ObjectStore.member``.
"""

import re
import unicodedata
from typing import Any, cast

import pytest
from docutils import nodes
from docutils.core import publish_doctree
from docutils.parsers.rst import roles
from docutils.utils import unescape
from sphinx.ext.napoleon.docstring import GoogleDocstring
from sphinx.util.docutils import ReferenceRole

from sphinxcontrib.matlab import help_text
from sphinxcontrib.matlab.help_text import Help, HelpContext, Options, render
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    FOLDER,
    FUNCTION,
    METHOD,
    NAMESPACE,
    SCRIPT,
    AttributeMember,
    Method,
)
from sphinxcontrib.matlab.naming import (
    ReferenceSyntax,
    namespace_reference,
    parse_reference,
)
from sphinxcontrib.matlab.resolution import Context, Entry, NameTable

SYNTAX = ReferenceSyntax(((".m", "."),))


def ref(text: str):
    reference = parse_reference(text, SYNTAX)
    assert reference is not None
    return reference


ROWS = [
    Entry(ref("/tools/scale.m"), "scale", FUNCTION),
    Entry(ref("/tools/run.m"), "run", SCRIPT),
    Entry(ref("/tools/raw.m"), "raw", None),
    Entry(ref("/geom/Circle.m"), "Circle", CLASS, "."),
    Entry(ref("/geom/Rows.m"), "Rows", CLASS),
    Entry(ref("/a/h.m"), "h", FUNCTION),
    Entry(ref("/b/h.m"), "h", FUNCTION),
    Entry(ref("/we`ird/odd.m"), "odd", FUNCTION),
    Entry(ref("/back\\slash/sl.m"), "sl", FUNCTION),
    Entry(ref("/two  sp/sp.m"), "sp", FUNCTION),
    Entry(ref("/a<b/lt.m"), "lt", FUNCTION),
    Entry(ref("/tools/v.m"), "v", FUNCTION),
]
OTHERS = [
    Entry(ref("/geom/area.m"), "area", FUNCTION),
    Entry(ref("/tools/private/fit.m"), "fit", FUNCTION),
    Entry(ref("/off/scale.m"), "scale", FUNCTION),
    Entry(ref("/off/demo.m"), "demo", FUNCTION),
    Entry(ref("/a/twin.m"), "twin", FUNCTION),
    Entry(ref("/a/TWIN.m"), "TWIN", FUNCTION),
    Entry(ref("/geom/Disk.m"), "Disk", CLASS, "."),
    Entry(ref("/a/+Disk/Turn.m"), "Disk.Turn", FUNCTION),
    Entry(ref("/a/+Disk/turn.m"), "Disk.turn", FUNCTION),
    Entry(ref("/geom/@Pair/Pair.m"), "Pair", CLASS, "."),
    # Namespace objects: one of the class Disk, one nested in it, one beside a
    # constant of the class, one without a class, and one off the path; each
    # with its folder.
    *(
        Entry(namespace_reference(name), name, NAMESPACE)  # type: ignore[arg-type]
        for name in ("Disk", "Disk.sub", "Disk.lim", "pkg", "pkg.sub", "offns.sub")
    ),
    *(
        Entry(ref(f"/{folder}/+{name.replace('.', '/+')}/"), name, FOLDER)
        for folder, name in (
            ("a", "Disk"),
            ("a", "Disk.sub"),
            ("a", "Disk.lim"),
            ("a", "pkg"),
            ("a", "pkg.sub"),
            ("off", "offns.sub"),
        )
    ),
]
PATH = [ref(f"/{name}/") for name in ("tools", "geom", "a", "b")]
PATH += [ref(folder) for folder in ("/we`ird/", "/back\\slash/", "/two  sp/", "/a<b/")]
PAIR = ref("/geom/@Pair/Pair.m")
PAIR_FILE = ref("/geom/@Pair/size.m")
NAMES = NameTable(
    [*ROWS, *OTHERS],
    SYNTAX,
    {PAIR_FILE: PAIR_FILE},
    PATH,
    {PAIR.with_member("size", "."): PAIR_FILE},
)
CIRCLE = ref("/geom/Circle.m")
MEMBERS = {
    CIRCLE.with_member("area", "."): Method(object_type=METHOD, key="area"),
    CIRCLE.with_member("r", "."): AttributeMember(object_type=ATTRIBUTE, key="r"),
    ref("/geom/Disk.m.turn"): Method(object_type=METHOD, key="turn"),
    ref("/geom/Disk.m.lim"): AttributeMember(object_type=ATTRIBUTE, key="lim"),
    PAIR.with_member("size", "."): AttributeMember(object_type=ATTRIBUTE, key="size"),
    PAIR_FILE: Method(object_type=METHOD, key="size", file=PAIR_FILE),
}


# As the documenter sets it: the object types of the file types.
ACCEPTS = frozenset({FUNCTION, CLASS, SCRIPT, METHOD, ATTRIBUTE})


def function_context(reference: str = "/tools/other.m", **kwargs) -> HelpContext:
    reference_ = ref(reference)
    lookup = Context(own_folder=reference_.folder, accepts=ACCEPTS)
    return HelpContext(
        reference=reference_,
        lookup=lookup,
        member=MEMBERS.get,
        members=member_keys,
        **kwargs,
    )


def member_keys(file):
    """Stand in for `domain.members_of`."""
    return {member.key for each, member in MEMBERS.items() if each.parent == file}


def class_context(reference=CIRCLE, current_class=CIRCLE, member=MEMBERS.get):
    lookup = Context(
        own_folder=CIRCLE.folder, current_class=current_class, accepts=ACCEPTS
    )
    members = None if member is None else member_keys
    return HelpContext(
        reference=reference, lookup=lookup, member=member, members=members
    )


def lines(text, auto_link="basic", context=None, **options):
    rendered = render(
        Help(text, 1),
        Options(auto_link, **options),
        NAMES,
        context or function_context(),
    )
    return list(rendered.lines[:-1])


SCALE = ":mat:func:`scale() </tools/scale.m>`"
RUN = ":mat:scpt:`run </tools/run.m>`"
AREA = ":mat:meth:`area() </geom/Circle.m.area>`"
R = ":mat:attr:`r </geom/Circle.m.r>`"
V = ":mat:func:`v() </tools/v.m>`"

# --- Steps 1 and 2 ----------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "first", "tab_width", "expected", "line_of"),
    [
        (
            "F Help.\n   More.\n      Indented.\n",
            3,
            8,
            ["F Help.", "More.", "   Indented.", ""],
            [3, 4, 5, 5],
        ),
        ("\n\n  A\n  B", 1, 8, ["A", "B", ""], [3, 4, 4]),
        ("  F.\n    x\n\n    y  ", 1, 8, ["F.", "x", "", "y  ", ""], [1, 2, 3, 4, 4]),
        ("A\n\tB\n\t  C", 1, 8, ["A", "B", "  C", ""], [1, 2, 3, 3]),
        ("A\n\tB\n  \tC", 1, 4, ["A", "B", "C", ""], [1, 2, 3, 3]),
        ("F\x00 here.\r\n  \x07B\x9f", 1, 8, ["F here.", "B", ""], [1, 2, 2]),
        ("  \n \n", 1, 8, [], []),
        ("", 1, 8, [], []),
        ("A\nB", None, 8, ["A", "B", ""], [None, None, None]),
    ],
    ids=[
        "indented",
        "blank-start",
        "first-line-indented",
        "tabs",
        "tab-width",
        "control-characters",
        "blank",
        "empty",
        "no-line",
    ],
)
def test_lines_and_indentation(text, first, tab_width, expected, line_of):
    rendered = render(
        Help(text, first), Options(tab_width=tab_width), NAMES, function_context()
    )
    assert list(rendered.lines) == expected
    assert list(rendered.line_of) == line_of
    assert (rendered.looked_up, rendered.used) == (False, ())


def test_without_auto_link_nothing_is_looked_up():
    asked = []
    context = HelpContext(
        reference=CIRCLE,
        lookup=Context(current_folder=CIRCLE.folder, current_class=CIRCLE),
        member=asked.append,
    )
    rendered = render(
        Help("Circle Properties:\n  r - radius\nSee also scale, h", 1),
        Options(None),
        NAMES,
        context,
    )
    assert rendered.lines == (
        "Circle Properties:",
        "  r - radius",
        "See also scale, h",
        "",
    )
    assert (rendered.looked_up, rendered.used) == (False, ())
    assert asked == []


# --- Step 3: "See also" -----------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("See also scale", [f"See also {SCALE}"]),
        ("see ALSO: scale, run", [f"see ALSO: {SCALE}, {RUN}"]),
        ("See also scale()", [f"See also {SCALE}"]),
        ("See also nothing", ["See also ``nothing``"]),
        ("See also scale.", [f"See also {SCALE}."]),
        ("See also `scale`", ["See also `scale`"]),
        ("See also raw", ["See also ``raw``"]),
        ("  See also  scale ,run", [f"See also  {SCALE} ,{RUN}"]),
        (
            "F.\nSee also scale,\n   run\n\nscale",
            ["F.", f"See also {SCALE},", f"   {RUN}", "", "scale"],
        ),
        ("F.\nSee also scale\n---\nrun", ["F.", f"See also {SCALE}", "---", "run"]),
        ("Text. See also scale", ["Text. See also scale"]),
        ("Also see scale", ["Also see scale"]),
        ("See alsoscale", ["See alsoscale"]),
        ("See also", ["See also"]),
        ("See also Circle.area", [f"See also {AREA.replace('`area', '`Circle.area')}"]),
        ("See also Circle.nothing", ["See also ``Circle.nothing``"]),
        # A method as MATLAB's help writes it, and other letter case:
        # tests/matlab_runs/matlab-checks-6.md, section 4.
        ("See also Circle/area", [f"See also {AREA.replace('`area', '`Circle/area')}"]),
        ("See also SCALE", [f"See also {SCALE.replace('`scale', '`SCALE')}"]),
        ("See also CIRCLE.AREA", [f"See also {AREA.replace('`area', '`CIRCLE.AREA')}"]),
        ("See also Twin", ["See also ``Twin``"]),
        # Two functions of the namespace, and a method of the class of its name.
        ("See also DISK.TURN", ["See also ``DISK.TURN``"]),
        # The first folder of the path, the private folder beside, off the path.
        ("See also h", ["See also :mat:func:`h() </a/h.m>`"]),
        ("See also fit", ["See also :mat:func:`fit() </tools/private/fit.m>`"]),
        ("See also demo", ["See also ``demo``"]),
        # A namespace that no file or member of its name hides, which help
        # shows: tests/matlab_runs/matlab-checks-20.md, section 5, ZqT.sub. A
        # constant comes first, the class is the class, and a plain folder
        # stays text. A name without a dot is text, as help links none, and so
        # is a namespace off the path: tests/matlab_runs/matlab-checks-28.md,
        # section 1.
        (
            "See also Disk.sub, pkg, PKG, pkg.sub, PKG.SUB, offns.sub",
            [
                "See also :mat:namespace:`Disk.sub <Disk.sub>`, ``pkg``, ``PKG``, "
                ":mat:namespace:`pkg.sub <pkg.sub>`, "
                ":mat:namespace:`PKG.SUB <pkg.sub>`, ``offns.sub``"
            ],
        ),
        (
            "See also Disk.lim, Disk, tools",
            [
                "See also :mat:attr:`Disk.lim </geom/Disk.m.lim>`, "
                ":mat:class:`Disk </geom/Disk.m>`, ``tools``"
            ],
        ),
        (
            "See also /two  sp/sp.m",
            ["See also :mat:func:`/two  sp/sp.m() </two  sp/sp.m>`"],
        ),
        # As MATLAB's help does, "See also" also takes a path without the
        # leading /, from the project root or from the folder of the file.
        (
            "See also tools/scale.m, ../tools/scale.m, ./scale.m, scale.m",
            [
                "See also :mat:func:`tools/scale.m() </tools/scale.m>`, "
                ":mat:func:`../tools/scale.m() </tools/scale.m>`, "
                ":mat:func:`./scale.m() </tools/scale.m>`, "
                ":mat:func:`scale.m() </tools/scale.m>`"
            ],
        ),
        (
            "See also geom/Circle.m.area, ../../scale.m, a//h.m",
            [
                "See also :mat:meth:`geom/Circle.m.area() </geom/Circle.m.area>`, "
                "``../../scale.m``, ``a//h.m``"
            ],
        ),
        (
            "F.\n\nExample::\n\n  See also scale\n\nSee also run",
            ["F.", "", "Example::", "", "  See also scale", "", f"See also {RUN}"],
        ),
        (
            "See also :ref:`a, b <x>`, scale",
            [f"See also :ref:`a, b <x>`, {SCALE}"],
        ),
        ("See also `scale`_, run", [f"See also `scale`_, {RUN}"]),
        (
            "See also https://example.org/x, scale",
            [f"See also https://example.org/x, {SCALE}"],
        ),
        (
            "F.\n\n.. note::\n\n   See also scale",
            ["F.", "", ".. note::", "", f"   See also {SCALE}"],
        ),
        (
            "See also scale\n.. note:: x\n:param x: y\n--opt the run",
            [f"See also {SCALE}", ".. note:: x", ":param x: y", "--opt the run"],
        ),
        ("See also the page http://x.org/a", ["See also the page http://x.org/a"]),
        (
            "F.\n\n``start\nSee also scale\nfinish``",
            ["F.", "", "``start", "See also scale", "finish``"],
        ),
        (
            "See also run, ``a\nscale\nb``",
            [f"See also {RUN}, ``a", "scale", "b``"],
        ),
    ],
    ids=[
        "one",
        "case-colon-script",
        "parentheses",
        "unknown",
        "tail",
        "backquote",
        "no-classification",
        "white-space",
        "continued",
        "no-word-ends",
        "mid-line",
        "other-order",
        "no-word-boundary",
        "no-entries",
        "member-of-another-class",
        "unknown-member",
        "class-and-method",
        "case",
        "case-of-a-member",
        "case-of-two-files",
        "case-of-two-files-and-a-member",
        "two-folders",
        "private",
        "off-path",
        "namespace",
        "member-class-and-folder-before-a-namespace",
        "path-with-white-space",
        "path-without-a-leading-slash",
        "path-of-a-member-and-of-nothing",
        "literal-block",
        "comma-in-a-role",
        "hyperlink-reference",
        "url",
        "in-a-directive",
        "markup-ends-it",
        "url-in-an-entry",
        "in-markup",
        "entry-in-markup",
    ],
)
def test_see_also(text, expected):
    assert lines(text) == expected


def test_see_also_without_function_parentheses():
    assert lines("See also scale()", parentheses=False) == [
        "See also :mat:func:`scale </tools/scale.m>`"
    ]


def test_see_also_in_a_class_links_its_members():
    assert lines("See also area, r, nothing", context=class_context()) == [
        f"See also {AREA}, {R}, ``nothing``"
    ]


def test_the_member_of_the_class_comes_first():
    """Not the function /geom/area.m beside it, in "See also" and in the text."""
    assert lines("See also area", context=class_context()) == [f"See also {AREA}"]
    assert lines("See also area") == ["See also :mat:func:`area() </geom/area.m>`"]


def test_an_object_s_own_name_is_not_linked():
    """CHF-15: in the help of tools/scale.m and of the method area."""
    assert lines("See also scale", context=function_context("/tools/scale.m")) == [
        "See also ``scale``"
    ]
    method = class_context(reference=CIRCLE.with_member("area", "."))
    assert lines("Use area() here.", "all", context=method) == ["Use area() here."]


def test_what_the_names_find_is_given_once_each_with_the_first_line():
    """For the warnings: what a folder of the path gave, and what finds nothing.

    Neither the object's own name nor a private file is among them.
    """
    text = (
        "Uses h, SCALE and demo.\n\n"
        "See also h, SCALE, fit, demo, run, other\n\nh again."
    )
    context = function_context("/tools/run.m")
    rendered = render(Help(text, 7), Options("all"), NAMES, context)
    assert rendered.looked_up
    assert [
        (use.name, use.line, use.found and str(use.found.reference))
        for use in rendered.used
    ] == [
        ("h", 7, "/a/h.m"),
        ("demo", 7, None),
        ("SCALE", 9, "/tools/scale.m"),
        ("other", 9, None),
    ]


# --- Step 4: the member lists of a class ------------------------------------


@pytest.mark.parametrize(
    ("text", "context", "expected"),
    [
        (
            "C.\nCircle Properties:\n  r - the radius\n  q - none\n"
            "  no dash here\n\nr - after",
            class_context(),
            [
                "C.",
                "Circle Properties:",
                f"  * {R} - the radius",
                "  * q - none",
                "  no dash here",
                "",
                "r - after",
            ],
        ),
        (
            "C.\nCircle methods:  \n  * area   - the area",
            class_context(),
            ["C.", "Circle methods:  ", f"  * {AREA}   - the area"],
        ),
        (
            "P.\nPair Methods:\n  size - a\nPair Properties:\n  size - b\n\n"
            "Call size() or size.",
            class_context(PAIR, PAIR),
            [
                "P.",
                "Pair Methods:",
                "  * :mat:meth:`size() </geom/@Pair/size.m>` - a",
                "Pair Properties:",
                "  * :mat:attr:`size </geom/@Pair/Pair.m.size>` - b",
                "",
                "Call size() or size.",
            ],
        ),
        (
            "C.\nProperties:\n  r - the radius",
            class_context(),
            ["C.", "Properties:", "  r - the radius"],
        ),
        (
            "F.\nCircle Properties:\n  r - the radius",
            class_context(reference=CIRCLE.with_member("area", ".")),
            ["F.", "Circle Properties:", "  r - the radius"],
        ),
        (
            "C.\nCircle Properties:\n  r - the radius",
            class_context(member=None),
            ["C.", "Circle Properties:", "  * r - the radius"],
        ),
        (
            "C.\nRows Properties:\n  r - the radius",
            class_context(ref("/geom/Rows.m"), ref("/geom/Rows.m")),
            ["C.", "Rows Properties:", "  * r - the radius"],
        ),
        (
            "C.\nX Properties:\n  r - the radius",
            class_context(ref("/geom/Gone.m"), ref("/geom/Gone.m")),
            ["C.", "X Properties:", "  * r - the radius"],
        ),
    ],
    ids=[
        "properties",
        "methods-star",
        "a-property-and-a-method-of-one-name",
        "no-class-name",
        "not-the-class",
        "no-member-callable",
        "members-are-rows",
        "class-not-in-table",
    ],
)
def test_member_lists(text, context, expected):
    assert lines(text, context=context) == expected


# --- Step 5: names anywhere -------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Use scale here.", [f"Use {SCALE} here."]),
        ("Use scale() here.", [f"Use {SCALE} here."]),
        ("Use run, raw, nothing.", [f"Use {RUN}, raw, nothing."]),
        # Only "See also" links a namespace.
        ("Use pkg.sub and Disk.sub.", None),
        ("x.scale +scale <scale @scale *scale /scale |scale", None),
        # A link that ends before an @ is no markup in reST: a superclass's
        # method, and an email address.
        ("scale` scale* scale/ scale| scale@geom.Circle(x) scale@example.org", None),
        ("a\N{NO-BREAK SPACE}scale and scale\N{NO-BREAK SPACE}b", None),
        ("xscale scale1 scale_", None),
        (
            "Circle.area and Circle.r",
            [
                f"{AREA.replace('`area', '`Circle.area')} and "
                ":mat:attr:`Circle.r </geom/Circle.m.r>`"
            ],
        ),
        ("Circle Properties: and Circle methods:", None),
        ("``scale x`` and :mat:func:`scale` and `scale x`_", None),
        ("=scale= #scale#", [f"=\\ {SCALE}\\ = #{SCALE}#"]),
        ("(scale), -scale-", [f"({SCALE}), -{SCALE}-"]),
        (
            "F.\n\nExample::\n\n    scale(1)\n\n  more\nscale",
            [
                "F.",
                "",
                "Example::",
                "",
                "    scale(1)",
                "",
                "  more",
                SCALE,
            ],
        ),
        ("F.\n\nExample::\n  scale(1)", ["F.", "", "Example::", f"  {SCALE}\\ (1)"]),
        (
            "odd and sl",
            [
                ":mat:func:`odd() </we\\`ird/odd.m>` and "
                ":mat:func:`sl() </back\\\\slash/sl.m>`"
            ],
        ),
        ("sp here", [":mat:func:`sp() </two  sp/sp.m>` here"]),
        (
            "F.\n\n.. code-block:: matlab\n\n   y = scale(2);\n\nscale",
            ["F.", "", ".. code-block:: matlab", "", "   y = scale(2);", "", SCALE],
        ),
        (
            "F.\n\n.. note::\n   Use scale.",
            ["F.", "", ".. note::", f"   Use {SCALE}."],
        ),
        ("F.\n\n.. scale:: arg\n.. _scale: https://x", None),
        ("F.\n\n.. a comment on scale\n   and scale", None),
        (
            "F.\n\n:param scale: uses scale",
            ["F.", "", f":param scale: uses {SCALE}"],
        ),
        (
            "F.\n\n--scale  the factor\n-k  the scale",
            [
                "F.",
                "",
                "--scale  the factor",
                f"-k  the {SCALE}",
            ],
        ),
        ("See https://example.com/my-scale and mailto:scale@x.org.", None),
        ("F. `the scale\nfunction`_ and ``scale\nscale``", None),
        ("The `page https://example.org/scale`_ here.", None),
        ("*Use scale here*. **scale x** |my scale| *scale\nscale*", None),
        (
            r"*Use scale here\\* and scale, **scale\\** scale.",
            [rf"*Use scale here\\* and {SCALE}, **scale\\** {SCALE}."],
        ),
        (
            "F.\n\nExample::\n\n> scale(2)\n> scale\n\nscale",
            ["F.", "", "Example::", "", "> scale(2)", "> scale", "", SCALE],
        ),
        (
            "F.\n\n.. figure:: pic.png\n   :name: scale\n   :alt: scale\n\n"
            "   The scale.",
            [
                "F.",
                "",
                ".. figure:: pic.png",
                "   :name: scale",
                "   :alt: scale",
                "",
                f"   The {SCALE}.",
            ],
        ),
        ("F.\n\n.. |pic| image:: pic.png\n   :alt: scale\n   :name: scale", None),
        (
            "F.\n\n.. |pic\n   scale| image:: pic.png\n   :alt: scale\n\n"
            ".. |run|\n   image:: pic.png\n   :alt: scale\n\nHere |pic scale|.",
            None,
        ),
        (
            "F.\n\n.. |scale\n\n.. |run\nscale",
            ["F.", "", ".. |scale", "", ".. |run", SCALE],
        ),
        (
            "F.\n\n.. note:: x\n   Use scale.\n   :class: scale",
            ["F.", "", ".. note:: x", f"   Use {SCALE}.", "   :class: scale"],
        ),
        ("F.\n\nscale\n=====\n\n======\nscale\n======\n\nrun\n---", None),
        ("F.\n\nv\n=\n\n=\nv\n=\n\nv", ["F.", "", "v", "=", "", "=", "v", "=", "", V]),
        ("F.\n\nscale and run\n---", ["F.", "", f"{SCALE} and {RUN}", "---"]),
        (
            "F.\n\n+-------+-----+\n| scale | run |\n+=======+=====+\n| scale |"
            " run |\n+-------+-----+\n\nscale",
            [
                "F.",
                "",
                "+-------+-----+",
                "| scale | run |",
                "+=======+=====+",
                "| scale | run |",
                "+-------+-----+",
                "",
                SCALE,
            ],
        ),
        (
            "F.\n\n=====  =====\nscale  run\n=====  =====\nscale  run\n\nrun\n"
            "=====  =====\n\n=====  =====\nscale  run\n=====  =====\n\nscale",
            [
                "F.",
                "",
                "=====  =====",
                "scale  run",
                "=====  =====",
                "scale  run",
                "",
                "run",
                "=====  =====",
                "",
                "=====  =====",
                "scale  run",
                "=====  =====",
                "",
                SCALE,
            ],
        ),
        ("F.\n\n=====  =====\nscale  run", None),
    ],
    ids=[
        "name",
        "called",
        "every-object-type",
        "no-namespace",
        "not-after",
        "not-before",
        "no-break-space",
        "whole-word",
        "member-of-another-class",
        "list-heading",
        "markup",
        "touching",
        "allowed-neighbours",
        "literal-block",
        "no-blank-after-colons",
        "backquote-and-backslash",
        "quoted-target",
        "code-block",
        "directive-content",
        "explicit-markup-lines",
        "comment",
        "field-name",
        "option",
        "url",
        "markup-over-two-lines",
        "url-in-markup",
        "emphasis-and-substitution",
        "escaped-backslash-before-the-end",
        "quoted-literal-block",
        "directive-options",
        "substitution-options",
        "substitution-over-lines",
        "substitution-without-end",
        "options-after-content",
        "section-title",
        "one-character-title",
        "short-underline",
        "grid-table",
        "simple-table",
        "simple-table-without-bottom",
    ],
)
def test_names_anywhere(text, expected):
    assert lines(text, "all") == (expected or text.split("\n"))


def test_names_anywhere_without_function_parentheses():
    assert lines("Use scale() here.", "all", parentheses=False) == [
        "Use :mat:func:`scale </tools/scale.m>`\\ () here."
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Use area() here.", [f"Use {AREA} here."]),
        ("Use area here.", ["Use area here."]),
        ("Use r() here.", ["Use r() here."]),
    ],
    ids=["method-called", "method-not-called", "property-called"],
)
def test_names_anywhere_in_a_class(text, expected):
    assert lines(text, "all", context=class_context()) == expected


def test_basic_does_not_link_names_anywhere():
    assert lines("Use scale here.") == ["Use scale here."]


@pytest.mark.parametrize(
    "row",
    [
        row
        for row in ROWS
        if row.object_type is not None and row.reference != ref("/b/h.m")
    ],
    ids=lambda row: str(row.reference),
)
def test_a_link_reads_back_as_its_text_and_target(row):
    """A reference with a backslash or a backquote can stand in a role."""
    seen = []

    def role(name, rawtext, text, lineno, inliner, options=None, content=None):
        match = ReferenceRole.explicit_title_re.match(text)
        assert match is not None
        seen.append((unescape(match[1]), unescape(match[2])))
        return [], []

    expected_text = f"{row.matlab_name}()" if row.object_type.parentheses else None

    rendered = render(
        Help(f"See also {row.matlab_name}", 1),
        Options("all"),
        NAMES,
        function_context(),
    )
    for name in ("mat:func", "mat:scpt", "mat:class"):
        roles.register_local_role(name, role)
    publish_doctree(rendered.lines[0], settings_overrides={"report_level": 4})
    text, target = seen[0]
    assert text == (expected_text or row.matlab_name)
    assert unicodedata.normalize("NFC", target.strip('"')) == str(row.reference)


def _blocks(lines) -> list[str]:
    """Return the block structure docutils reads from reST lines."""

    def role(name, rawtext, text, lineno, inliner, options=None, content=None):
        return [nodes.literal(rawtext, text)], []

    for name in ("func", "scpt", "class", "meth", "attr", "obj"):
        # The stubs of docutils want other node types than a role may give.
        roles.register_local_role(f"mat:{name}", cast(Any, role))
    document = publish_doctree("\n".join(lines), settings_overrides={"report_level": 5})
    inline = (nodes.Inline, nodes.Text)
    return [
        type(node).__name__
        for node in document.findall()
        if not isinstance(node, inline) and not isinstance(node, nodes.system_message)
    ] + [
        f"error {node.astext()}"
        for node in document.findall(nodes.system_message)
        if node["level"] > 1
    ]


@pytest.mark.parametrize(
    "text",
    [
        "F uses scale.\n\n:param scale: the scale\n:returns: scale\n",
        "F uses scale.\n\n.. code-block:: matlab\n\n   y = scale(2);\n",
        "F.\n\n.. note::\n\n   See also scale, run\n",
        "See also scale\n.. note:: x\n:param x: y\n",
        "F.\n\n--scale  the factor\n-k       the scale\n",
        "F, see https://example.com/my-scale and `the scale\nfunction <x>`_, scale.\n",
        "F.\n\n.. _scale: https://example.com\n\nSee also :ref:`a, b <x>`, scale\n",
        "=scale= #scale# (scale) scale's",
        "F uses scale.\n\nscale\n=====\n\nText.\n",
        "F uses v.\n\nv\n=\n\n=\nv\n=\n\nText.\n",
        "F uses scale.\n\n+-------+\n| scale |\n+-------+\n",
        "F uses scale.\n\n=====  =====\nscale  run\n=====  =====\n",
        "F uses scale.\n\nExample::\n\n> scale(2)\n",
    ],
    ids=[
        "field-list",
        "code-block",
        "note",
        "see-also-then-markup",
        "option-list",
        "url-and-link",
        "target-and-role",
        "touching",
        "heading",
        "one-character-heading",
        "grid-table",
        "simple-table",
        "quoted-literal-block",
    ],
)
def test_linking_keeps_the_rest_structure(text):
    """The links change inline text only: the blocks docutils reads stay."""
    plain = render(Help(text, 1), Options(None), NAMES, class_context())
    linked = render(Help(text, 1), Options("all"), NAMES, class_context())
    assert linked.lines != plain.lines
    assert _blocks(linked.lines) == _blocks(plain.lines)


@pytest.mark.parametrize(
    "entry", ["/a<b/lt.m", "/back\\slash/sl.m"], ids=["less-than", "backslash"]
)
def test_an_entry_with_markup_characters_reads_back_as_its_text(entry):
    seen = []

    def role(name, rawtext, text, lineno, inliner, options=None, content=None):
        match = ReferenceRole.explicit_title_re.match(text)
        assert match is not None
        seen.append((unescape(match[1]), unescape(match[2])))
        return [], []

    roles.register_local_role("mat:func", role)
    rendered = render(
        Help(f"See also {entry}", 1), Options("basic"), NAMES, function_context()
    )
    publish_doctree(rendered.lines[0], settings_overrides={"report_level": 4})
    assert seen == [(f"{entry}()", entry)]


# --- The invariants ----------------------------------------------------------

TEXTS = [
    "F Help.\n\tSee also scale, h\n\x00Circle Properties:\n  r - x\n\nscale() and h",
    "\n\n  Example::\n\n      scale\n  End.\n\n",
    "One line",
]


@pytest.mark.parametrize("text", TEXTS)
@pytest.mark.parametrize("auto_link", [None, *help_text.AUTO_LINK])
def test_the_invariants(text, auto_link):
    rendered = render(Help(text, 4), Options(auto_link), NAMES, class_context())
    assert len(rendered.lines) == len(rendered.line_of)
    assert None not in rendered.line_of
    assert list(rendered.line_of) == sorted(rendered.line_of)  # type: ignore[type-var]
    assert not any(re.search(r"[\x00-\x1f\x7f-\x9f]", line) for line in rendered.lines)
    again = render(Help(text, 4), Options(auto_link), NAMES, class_context())
    assert again == rendered
    plain = render(Help(text, 4), Options(None), NAMES, class_context())
    if text.split("\n")[0].strip():
        assert plain.lines[0].split() == help_text.summary(text).split()


# --- follow -----------------------------------------------------------------

DOCSTRING = [
    "Scale a value.",
    "",
    "Args:",
    "    x (double): The value.",
    "    k (double): The factor.",
    "",
    "Returns:",
    "    double: The result.",
    "",
]


def test_follow_gives_each_napoleon_line_the_line_of_its_entry():
    """LOC-4 and CHF-29: never the block's first line, and never none."""
    numbers = list(range(10, 10 + len(DOCSTRING)))
    after = list(GoogleDocstring(DOCSTRING).lines())
    found = dict(zip(after, help_text.follow(DOCSTRING, numbers, after), strict=True))
    assert found[":param x: The value."] == 13
    assert found[":type x: double"] == 13
    assert found[":param k: The factor."] == 14
    assert found[":type k: double"] == 14
    assert found[":returns: The result."] == 17
    assert found[":rtype: double"] == 17
    assert None not in found.values()


@pytest.mark.parametrize(
    ("before", "line_of", "after", "expected"),
    [
        (["a", "b"], [1, 2], ["a", "b"], (1, 2)),
        (["a  b", "c"], [1, 2], ["a b", " c"], (1, 2)),
        (["a", "b", "c"], [1, 2, 3], ["a", "x", "c"], (1, 2, 3)),
        (["a", "b"], [1, 2], ["new", "a", "b"], (1, 1, 2)),
        (["a", "b"], [1, 2], ["a", "new", "b"], (1, 1, 2)),
        (["a", "b", "c"], [1, 2, 3], ["a", "c"], (1, 3)),
        (["a", "b c", "d"], [1, 2, 3], ["a", "c 1", "zz", "b", "d"], (1, 2, 2, 2, 3)),
        (["a", "b"], [None, None], ["a", "z", "b"], (None, None, None)),
        ([], [], ["a"], (None,)),
        (["a"], [5], ["x", "y"], (5, 5)),
    ],
    ids=[
        "same",
        "white-space",
        "same-length-block",
        "added-first",
        "added",
        "dropped",
        "not-earlier",
        "no-numbers",
        "empty-before",
        "like-none-first",
    ],
)
def test_follow(before, line_of, after, expected):
    assert help_text.follow(before, line_of, after) == expected


# --- summary and has_section --------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("F Scale it.\nMore.", "F Scale it."),
        ("  F \x00Scale\t ", "F Scale"),
        ("\nF Scale it.", ""),
        ("", ""),
    ],
)
def test_summary(text, expected):
    assert help_text.summary(text) == expected


# The labels of the API check (PR 15), as its built-in ones will be.
_NV = r"name[-/\s]?value"
_OPTIONAL = r"optional (?:inputs?|arguments?|parameters?)"
_NV_LABELS = (
    rf"(?:optional )?{_NV} (?:arguments?|pairs?|pair arguments?|parameters?|options?)",
    rf"input arguments? \({_NV} arguments?\)",
)
LABELS = {
    "inputs": (
        r"inputs?(?:\(s\))?",
        r"input (?:arguments?|parameters?)",
        r"arguments?",
        r"param(?:eter)?s?",
        r"required (?:inputs?|arguments?)",
        _OPTIONAL,
        _NV_LABELS[1],
    ),
    "outputs": (
        r"outputs?(?:\(s\))?",
        r"output (?:arguments?|parameters?)",
        r"returns?",
        r"return (?:values?|arguments?)",
    ),
    "name-value": (r"options?", _OPTIONAL, *_NV_LABELS),
    "example": (
        r"examples?(?:\(s\))?(?:[ \t]+\d+)?",
        r"usage",
        r"example usage",
        r"usage examples?(?:\(s\))?",
    ),
}


def has(section, text, names=()):
    return help_text.has_section(text, LABELS[section], names)


@pytest.mark.parametrize(
    ("section", "line"),
    [
        *(
            ("inputs", line)
            for line in (
                "Inputs:",
                "  INPUT",
                "Input Arguments",
                "input(s): x - data",
                "Arguments",
                "Parameters",
                "params:",
                "Required inputs:",
                "Optional parameters:",
                "Input Arguments (Name-Value Arguments):",
                "Inputs (all optional except H, C, A and L):",
                "Parameters and their meaning:",
                "Inputs :",
                "Inputs : S, the spectra",
                "Inputs:ROIS3D1, ROIS3D2 are indexes",
            )
        ),
        *(
            ("outputs", line)
            for line in (
                "Outputs:",
                "OUTPUT",
                "Output(s):",
                "Output Arguments:",
                "Returns",
                "Return values:",
                "Return arguments:",
                "Outputs (all optional):",
            )
        ),
        *(
            ("name-value", line)
            for line in (
                "Name-Value Arguments:",
                "name value pairs",
                "Name/Value Pair Arguments:",
                "Optional Name-Value Pairs:",
                "Name-Value Options:",
                "OPTIONS - Name-value arguments:",
                "Options::",
                "OPTIONS",
                "Optional inputs:",
                "Input Arguments (Name-Value Arguments):",
            )
        ),
        ("example", "Example 2:"),
    ],
)
def test_a_heading_starts_a_section(section, line):
    assert has(section, f"F Help.\n\n{line}\n")


@pytest.mark.parametrize(
    "text",
    [
        "Y = F(X) returns the inputs doubled.",
        "The inputs are scalars.",
        "Outputs are cached",
        "Returns the sum.",
        "See also options, inputs",
        "Inputs, see below:",
        "It supports the following\noptions\n  cfg.a = 1",
    ],
)
def test_prose_starts_no_section(text):
    assert not any(has(section, f"F Help.\n{text}\n") for section in LABELS)


@pytest.mark.parametrize(
    "text",
    [
        "Input\nF Help.",
        "F Help.\nWrapped prose\nParameters\n----------\nx : data",
        "F Help.\nx : data\nOUTPUT\n  y : result",
        "F Help.\nsome text\noutputs\n-------",
    ],
    ids=["first-line", "underlined", "capitalized", "lowercase-underlined"],
)
def test_a_label_alone(text):
    assert has("inputs", text) or has("outputs", text)


def test_an_argument_named_like_a_label_is_an_entry():
    text = "F Help.\n\ninput: the original data\nOutput:\n  data"
    assert not has("inputs", text, {"input", "data"})
    assert has("outputs", text, {"input", "data"})
    assert has("inputs", text)
    assert not has("outputs", "F Help.\n\noutput : the result", {"output", "obj"})
    assert has("inputs", "F Help.\nINPUTS:\n  inputs: levels", {"inputs", "y"})


def test_labels_are_the_caller_s():
    assert help_text.has_section("F.\n\nEingaben (optional):\n", ["eingaben"])
    assert help_text.has_section("F.\n\nDeux   Mots:\n", ["deux mots"])
    assert not help_text.has_section("F.\n\nInputs:\n", ["eingaben"])
    assert not help_text.has_section("F.\n\nInputs:\n", [])
    assert not help_text.has_section("F. Some\neingaben\n  x - data\n", ["eingaben"])
    assert help_text.has_section("F. Some\neingaben\n--------\n", ["eingaben"])
