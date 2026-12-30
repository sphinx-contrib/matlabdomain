"""The search path in a whole build: what names link, and the four warnings.

`test_resolution` tests the rules of the lookup on tables. Here a small project
is built with Sphinx, and each advice of a warning is followed: the page or the
setting that it asks for makes the name a link. The runs in MATLAB behind the
order are ``matlab-checks-5.md``, ``-6``, ``-9``, ``-10``, ``-20`` and ``-22`` in
``tests/matlab_runs/``.
"""

import inspect
import re
from pathlib import Path

import pytest
from docutils import nodes
from sphinx import addnodes

CONF = """\
extensions = ['sphinxcontrib.matlab']
matlab_src_code_project_root = 'code'
matlab_auto_link = 'all'
"""
PREFIX = "[sphinxcontrib-matlabdomain] "


class Built:
    """What a build of one page shows."""

    def __init__(self, app) -> None:
        self.app = app
        text = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
        self.warnings = [
            line.partition(PREFIX)[2] for line in text.splitlines() if PREFIX in line
        ]
        self.places = [
            Path(line.partition(": WARNING")[0]).name
            for line in text.splitlines()
            if PREFIX in line
        ]
        resolve = app.env.get_and_resolve_doctree
        tags = (
            {"tags": app.builder.tags}
            if "tags" in inspect.signature(resolve).parameters
            else {}
        )
        self.tree = resolve("index", app.builder, **tags)

    def links(self, kind=nodes.list_item) -> list[tuple[str, str]]:
        """Return the text and the target of the bullets, or of another node."""
        found = []
        for item in self.tree.findall(kind):
            link = item.next_node(nodes.reference)
            target = "-" if link is None else link.get("refid", link.get("refuri"))
            found.append((item.astext(), target.removeprefix("mat-")))
        return found

    def see_also(self) -> dict[str, str]:
        """Return where each link of the "See also" paragraphs leads."""
        return {
            link.astext().removesuffix("()"): link["refid"].removeprefix("mat-")
            for paragraph in self.tree.findall(nodes.paragraph)
            if paragraph.astext().startswith("See also")
            for link in paragraph.findall(nodes.reference)
        }

    def anchors(self) -> list[str]:
        """Return the anchor of each signature."""
        return [
            node["ids"][0].removeprefix("mat-") if node["ids"] else "-"
            for node in self.tree.findall(addnodes.desc_signature)
        ]


@pytest.fixture
def built(make_app, tmp_path):
    """Return what builds a project: its files, one page and its settings."""
    count = iter(range(100))

    def build(files, page, path=("/",), off=(), conf="", **settings) -> Built:
        source = tmp_path / f"docs{next(count)}"
        for name, text in files.items():
            target = source / "code" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        settings = {
            "matlab_src_search_path": list(path),
            "matlab_src_off_path_folders": list(off),
            **settings,
        }
        lines = [f"{name} = {value!r}\n" for name, value in settings.items()]
        (source / "conf.py").write_text(CONF + "".join(lines) + conf, encoding="utf-8")
        page = f"Title\n=====\n\n{page}"
        (source / "index.rst").write_text(page, encoding="utf-8")
        app = make_app("html", srcdir=source)
        app.build()
        return Built(app)

    return build


def function(name: str, *text: str) -> str:
    lines = "".join(f"%\n% {line}\n" for line in text)
    return f"function {name}\n% {name.upper()} A function.\n{lines}end\n"


def bullets(*roles: str) -> str:
    return "\n" + "".join(f"* {role}\n" for role in roles) + "\n"


# --- Where the text stands ----------------------------------------------------

EXAMPLE = {
    "+geom/Circle.m": "classdef Circle\nmethods\nfunction scale(c)\nend\nend\nend\n",
    "+geom/scale.m": function("scale"),
    "tools/scale.m": function("scale"),
    "lib/scale.m": function("scale", "See also scale."),
    "tools/private/fit.m": function("fit"),
    "examples/scale.m": function("scale"),
    "examples/demo.m": function("demo", "See also scale."),
}
EXAMPLE_PATH = {"path": ("/", "/tools/", "/lib/"), "off": ("/examples/",)}
EXAMPLE_PAGE = """\
.. mat:autoclass:: geom.Circle
   :members:
   :undoc-members:

   * :mat:obj:`scale`

.. mat:autonamespace:: geom

.. mat:autofunction:: geom.scale
.. mat:autofunction:: /tools/scale.m
.. mat:autofunction:: /examples/scale.m
.. mat:autofunction:: /examples/demo.m
.. mat:autofunction:: /tools/private/fit.m
.. mat:currentfolder:: /lib/

* :mat:obj:`scale`

.. mat:autofunction:: scale
.. mat:currentfolder:: /tools/

* :mat:obj:`fit`

.. mat:namespace:: geom
   :no-index:

* :mat:obj:`scale`

.. mat:currentfolder:: None

* :mat:obj:`scale`
* :mat:obj:`geom`
* :mat:obj:`fit`
* :mat:obj:`demo`

"""


def test_a_name_finds_what_matlab_finds_where_it_stands(built):
    page = built(EXAMPLE, EXAMPLE_PAGE, **EXAMPLE_PATH, nitpicky=True)
    assert page.links() == [
        ("scale", "/+geom/Circle.m.scale"),
        ("scale", "/lib/scale.m"),
        ("fit", "/tools/private/fit.m"),
        ("scale", "/+geom/scale.m"),
        ("scale", "/tools/scale.m"),
        ("geom", "/+geom"),
        ("fit", "-"),
        ("demo", "-"),
    ]
    hint = (
        "'{}' finds nothing: MATLAB does not find such a file by its name from here; "
        "write {} [mat.not_found]"
    )
    assert page.warnings == [
        hint.format("fit", "/tools/private/fit.m"),
        hint.format("demo", "/examples/demo.m"),
    ]
    # Each hint is a link.
    page = built(
        EXAMPLE,
        EXAMPLE_PAGE.replace("`fit`\n* ", "`/tools/private/fit.m`\n* ").replace(
            "`demo`", "`/examples/demo.m`"
        ),
        **EXAMPLE_PATH,
    )
    assert page.links()[-2:] == [
        ("fit", "/tools/private/fit.m"),
        ("demo", "/examples/demo.m"),
    ]
    assert page.warnings == []


@pytest.mark.parametrize(
    ("file", "finds"),
    [("/lib/scale.m", "/tools/scale.m"), ("/examples/demo.m", "/examples/scale.m")],
)
def test_help_text_finds_what_its_file_would_call(built, file, finds):
    page = built(
        EXAMPLE,
        f".. mat:autofunction:: {file}\n.. mat:autofunction:: {finds}\n",
        **EXAMPLE_PATH,
    )
    assert page.see_also() == {"scale": finds}


# --- A class and a namespace of one name --------------------------------------

# /Cls.m beside /+Cls/ (matlab-checks-20.md, sections 1 and 2). The name of a
# member starts with its kind: static, constant, enumeration, ordinary.
TWIN_CLASS = """\
classdef Cls
% CLS The class.
properties (Constant)
    cf = 1
    CK = 1
    csub = 1
end
enumeration
    ef
    esub
end
methods (Static)
    function sf
    end
    function SK
    end
    function ssub
    end
end
methods
    function of(obj)
    end
end
end
"""
_FUNCTIONS, _CLASSES, _NESTED = (
    ("sf", "cf", "ef", "of"),
    ("SK", "CK"),
    ("ssub", "csub", "esub"),
)
# The class's folder, the namespace's, and the search path.
TWIN_LAYOUTS = [
    pytest.param("", "", ("/",), id="one-folder"),
    pytest.param("a/", "b/", ("/a/", "/b/"), id="class-first"),
    pytest.param("a/", "b/", ("/b/", "/a/"), id="namespace-first"),
]


@pytest.mark.parametrize(("own", "other", "path"), TWIN_LAYOUTS)
def test_a_class_and_a_namespace_of_one_name(built, own, other, path):
    """What MATLAB runs: ``matlab-checks-20.md``, sections 1 and 2."""
    space = f"/{other}+Cls"
    member = f"/{own}Cls.m"
    # The text, what it finds, and the directive that documents it.
    finds = [
        ("Cls", member, "class"),
        *((f"Cls.{f}", f"{space}/{f}.m", "function") for f in _FUNCTIONS),
        *((f"Cls.{c}", f"{space}/{c}.m", "class") for c in _CLASSES),
        ("Cls.ssub", f"{member}.ssub", "method"),
        ("Cls.csub", f"{member}.csub", "attribute"),
        ("Cls.esub", f"{member}.esub", "attribute"),
        *((f"Cls.{n}.x", f"{space}/+{n}/x.m", "function") for n in _NESTED),
        # A namespace that no member hides: "See also" links it too, as help
        # shows its contents (section 5).
        ("Cls.sub", "/+Cls/+sub", "namespace"),
    ]
    see_also = f"See also {', '.join(text for text, _, _ in finds)}."
    code = {
        f"{own}Cls.m": TWIN_CLASS,
        **{f"{other}+Cls/{f}.m": function(f) for f in _FUNCTIONS},
        **{f"{other}+Cls/{c}.m": f"classdef {c}\nend\n" for c in _CLASSES},
        **{f"{other}+Cls/+{n}/x.m": function("x") for n in (*_NESTED, "sub")},
        "zz_caller.m": function("zz_caller", see_also),
    }
    page = (
        f".. mat:autoclass:: {member}\n   :members:\n   :undoc-members:\n\n"
        ".. mat:autonamespace:: Cls\n   :members:\n   :undoc-members:\n\n"
        + "".join(
            f".. mat:autonamespace:: Cls.{n}\n   :members:\n\n"
            for n in (*_NESTED, "sub")
        )
        + ".. mat:autofunction:: /zz_caller.m\n\n.. mat:currentfolder:: None\n"
        + bullets(
            *(f":mat:obj:`{text}`" for text, _, _ in finds),
            # The type does not choose, and a member is written by its path.
            ":mat:meth:`Cls.sf`",
            ":mat:attr:`Cls.cf`",
            f":mat:meth:`{member}.sf`",
            f":mat:attr:`{member}.cf`",
            # But for the namespace object, which has no path.
            ":mat:namespace:`Cls`",
            ":mat:namespace:`Cls.ssub`",
        )
    )
    settings = {"path": ("/", *path) if own else path}
    first = built(code, page, **settings)
    links = [target for _, target in first.links()]
    assert links == [
        *(target for _, target, _ in finds),
        f"{space}/sf.m",
        f"{space}/cf.m",
        f"{member}.sf",
        f"{member}.cf",
        "/+Cls",
        "/+Cls/+ssub",
    ]
    assert first.see_also() == {text: target for text, target, _ in finds}
    assert first.warnings == []
    # What an auto directive documents.
    page = "".join(f".. mat:auto{kind}:: {text}\n" for text, _, kind in finds)
    auto = built(code, page, **settings)
    assert auto.anchors() == [target for _, target, _ in finds]
    assert auto.warnings == []


# What a page describes of /+geom/ and /+geom/+sub/, and where "See also" leads.
DESCRIBED = [
    pytest.param(
        ".. mat:namespace:: geom\n.. mat:namespace:: geom.sub\n",
        {"geom.sub": "/+geom/+sub"},
        id="namespace",
    ),
    pytest.param(
        ".. mat:folder:: /+geom/\n.. mat:folder:: /+geom/+sub/\n",
        {"geom.sub": "/+geom/+sub/"},
        id="folder",
    ),
    pytest.param(
        ".. mat:folder:: /+geom/+sub/\n.. mat:folder:: /tools/+geom/+sub/\n",
        {},
        id="both-folders",
    ),
    pytest.param("", {}, id="nothing"),
]


@pytest.mark.parametrize(("described", "linked"), DESCRIBED)
def test_see_also_links_a_namespace_or_its_folder(built, described, linked):
    """A namespace without a class, ``matlab-checks-20.md`` section 5.

    ``geom`` stays text, as ``help`` links no namespace by a name without a dot
    (``matlab-checks-28.md``, section 1). A plain folder stays text, and so does
    a namespace elsewhere in the text. A plain folder stays text, also as
    ``tools/``, which finds it, where ``help`` links it (``matlab-checks-28.md``,
    section 1). A namespace that stays text gives no warning under ``-n``; a
    role that the help text writes for it warns, as on a page.
    """
    code = {
        "+geom/g.m": function("g"),
        "+geom/+sub/k.m": function("k"),
        "tools/+geom/+sub/x.m": function("x"),
        "tools/t.m": function("t"),
        "use.m": function(
            "use",
            "Uses geom.sub.",
            "Or :mat:namespace:`geom.sub`.",
            "See also geom, geom.sub, tools, tools/.",
        ),
    }
    page = f"{described}\n.. mat:autofunction:: /use.m\n"
    result = built(code, page, path=("/", "/tools/"), nitpicky=True)
    assert result.see_also() == linked
    assert not any(
        link.astext() == "geom.sub"
        for paragraph in result.tree.findall(nodes.paragraph)
        if paragraph.astext().startswith("Uses")
        for link in paragraph.findall(nodes.reference)
    )
    assert result.warnings == []
    warned = result.app.warning.getvalue()
    # The role of line 6 warns; the entry of "See also", on line 8, does not.
    found = re.findall(r":(\d+): WARNING: .*target not found: (\S+)", warned)
    assert set(found) == (set() if linked else {("6", "geom.sub")})


# --- A plain folder below a private folder ------------------------------------


def test_a_listed_folder_below_a_private_folder_is_an_ordinary_one(built):
    """MATLAB finds its files once it is on the path (matlab-checks-19.md, 3b)."""
    code = {
        "f.m": function("f", "See also own."),
        "private/own.m": function("own", "See also ax."),
        "private/x/ax.m": function("ax"),
        "private/x/+q/f.m": function("f"),
        "private/x/@K/K.m": "classdef K\nend\n",
    }
    page = "".join(
        f".. mat:auto{kind}:: {text}\n"
        for kind, text in (
            ("function", "ax"),
            ("function", "q.f"),
            ("class", "K"),
            ("function", "/private/own.m"),
            ("function", "f"),
        )
    ) + bullets(*(f":mat:obj:`{text}`" for text in ("ax", "q.f", "K", "own")))
    files = ["/private/x/ax.m", "/private/x/+q/f.m", "/private/x/@K/K.m"]
    page = built(code, page, path=("/", "/private/x/"))
    assert page.anchors() == [*files, "/private/own.m", "/f.m"]
    assert [target for _, target in page.links()] == [*files, "-"]
    assert page.see_also() == {"own": "/private/own.m", "ax": files[0]}


# --- The warnings -------------------------------------------------------------

SHARED = {
    "a/f.m": function("f"),
    "b/f.m": function("f"),
    "a/user.m": function("user", "See also f."),
    "b/other.m": function("other", "See :mat:func:`f`."),
}
SHADOWED = (
    "'f' is /a/f.m here, which shadows /b/f.m; write the path reference to name "
    "another one [mat.shadowed]"
)


def test_each_use_of_a_name_that_shadows_a_file_warns_when_asked(built):
    page = (
        ".. mat:autofunction:: f\n.. mat:function:: f\n   :no-index:\n\n"
        ".. mat:autofunction:: user\n.. mat:autofunction:: other\n\n"
        ".. mat:currentfolder:: None\n\n* :mat:func:`f`\n* :mat:func:`/a/f.m`\n"
        "* :mat:func:`user`\n"
    )
    path = ("/a/", "/b/")
    assert built(SHARED, page, path=path).warnings == []
    asked = built(SHARED, page, path=path, matlab_warn_shadowed=True)
    assert asked.warnings == [SHADOWED] * 5
    assert sorted(place.partition(":")[0] for place in asked.places) == [
        "index.rst",
        "index.rst",
        "index.rst",
        "other.m",
        "user.m",
    ]
    # A file with an entry in the changes has an order that a person chose, for
    # its help text and for the content of its description.
    content = (
        ".. mat:function:: /a/user.m\n   :no-index:\n\n"
        "   .. mat:autofunction:: f\n      :no-index:\n\n"
    )
    changes = {"/a/user.m": {"top": ["/b/"]}, "/b/other.m": {"top": ["/b/"]}}
    changed = built(
        SHARED,
        f".. mat:autofunction:: /b/f.m\n\n{content}{page}",
        path=path,
        matlab_warn_shadowed=True,
        matlab_src_search_path_changes=changes,
    )
    assert changed.warnings == [SHADOWED] * 3


UNDESCRIBED = (
    "'f' is /a/f.m here, which no page describes, and stays text; a page describes "
    "/b/f.m, which it shadows: describe /a/f.m, or write the path reference of the "
    "other [mat.undescribed]"
)


@pytest.mark.parametrize(
    ("page", "warned"),
    [
        pytest.param(":mat:func:`f`\n", [UNDESCRIBED], id="role"),
        pytest.param(":any:`f`\n", [UNDESCRIBED], id="any"),
        pytest.param(".. mat:autofunction:: user\n", [UNDESCRIBED], id="help-text"),
        pytest.param(":mat:func:`/a/f.m`\n", [], id="path"),
        pytest.param(":mat:func:`user`\n", [], id="another-name"),
        # The two pieces of advice.
        pytest.param(".. mat:autofunction:: f\n\n:mat:func:`f`\n", [], id="described"),
        pytest.param(":mat:func:`/b/f.m`\n", [], id="path-of-the-other"),
    ],
)
def test_a_shadowed_file_with_a_page_is_no_link_for_the_name(built, page, warned):
    page = f".. mat:autofunction:: /b/f.m\n\n{page}"
    result = built(SHARED, page, path=("/a/", "/b/"))
    assert result.warnings == warned
    assert ("/b/f.m" in [target for _, target in result.links(nodes.paragraph)]) == (
        "/b/f.m`" in page
    )


NEAR = "classdef Near\nmethods\nfunction fit(n)\n% FIT Fit.\nend\nend\nend\n"


@pytest.mark.parametrize("name", ["Near", "Near.fit"])
@pytest.mark.parametrize("asked", [False, True])
def test_a_member_of_a_shadowed_class_with_a_page(built, name, asked):
    code = {
        "a/Near.m": NEAR,
        "b/Near.m": NEAR,
        "use.m": function("use", "See also Near.fit, Near/fit."),
    }
    page = (
        ".. mat:autoclass:: /b/Near.m\n   :members:\n\n.. mat:autofunction:: use\n\n"
        f".. mat:currentfolder:: None\n\n* :mat:obj:`{name}`\n"
    )
    result = built(code, page, path=("/", "/a/", "/b/"), matlab_warn_shadowed=asked)
    given = [name, "Near.fit", "Near/fit"]
    messages = [UNDESCRIBED, *([SHADOWED] if asked else [])]
    assert sorted(result.warnings) == sorted(
        message.replace("'f'", repr(each)).replace("/f.m", "/Near.m")
        for each in given
        for message in messages
    )
    assert result.links() == [(name, "-")]


def test_any_leaves_a_name_that_it_does_not_link_to_other_domains(built):
    page = (
        ".. mat:autofunction:: /b/f.m\n\n.. py:function:: f()\n\n"
        "* :any:`f`\n* :any:`user`\n"
    )
    result = built(SHARED, page, path=("/a/", "/b/"))
    assert (result.links()[0], result.warnings) == (("f", "f"), [])


def test_a_private_file_without_a_page_gives_no_warning(built):
    code = {"f.m": function("f"), "private/f.m": function("f"), "g.m": function("g")}
    page = ".. mat:autofunction:: /f.m\n\n.. mat:currentfolder:: /\n\n* :mat:func:`f`\n"
    result = built(code, page)
    assert (result.links(), result.warnings) == ([("f()", "-")], [])


OFF_PATH = {
    "Shape.m": "classdef Shape < Base\n% SHAPE See also helper.\nend\n",
    "old/Base.m": "classdef Base\nmethods\nfunction area(b)\nend\nend\nend\n",
    "old/helper.m": function("helper"),
    "use.m": function("use", "See :mat:meth:`Base.area`."),
}
OFF_PATH_WARNING = (
    "'{name}' finds nothing from {file}, but {found}, which is not on the search path, "
    "has the name; if the code of {file} puts its folder on the path, add '/old/' to "
    "'{end}' of the entry '{file}' in matlab_src_search_path_changes [mat.off_path]"
)


def test_a_name_in_a_file_that_only_an_off_path_file_has(built):
    page = (
        ".. mat:autoclass:: Shape\n   :show-inheritance:\n\n.. mat:autofunction:: use\n"
        ".. mat:autofunction:: /old/helper.m\n.. mat:autoclass:: /old/Base.m\n"
        "   :members:\n   :undoc-members:\n"
    )
    first = built(OFF_PATH, page, off=("/old/",))
    warnings = {
        OFF_PATH_WARNING.format(name=name, file=file, found=found, end="bottom")
        for name, file, found in (
            ("Base", "/Shape.m", "/old/Base.m"),
            ("helper", "/Shape.m", "/old/helper.m"),
            ("Base.area", "/use.m", "/old/Base.m.area"),
        )
    }
    assert set(first.warnings) == warnings
    assert len(first.warnings) == 3
    assert {place.partition(":")[0] for place in first.places} == {"Shape.m", "use.m"}
    # The entries that the warnings give.
    advice = r"add '(.*?)' to '(.*?)' of the entry '(.*?)'"
    changes: dict[str, dict[str, list[str]]] = {}
    for message in first.warnings:
        ((folder, end, key),) = re.findall(advice, message)
        changes[key] = {end: [folder]}
    second = built(
        OFF_PATH, page, off=("/old/",), matlab_src_search_path_changes=changes
    )
    assert second.warnings == []
    targets = [node.get("refid") for node in second.tree.findall(nodes.reference)]
    assert [each for each in targets if each and "/old/" in each] == [
        "mat-/old/Base.m",
        "mat-/old/helper.m",
        "mat-/old/Base.m.area",
    ]


DEMO = {
    "old/demo.m": function("demo"),
    "old/K.m": "classdef K\nmethods\nfunction run(k)\n% RUN Run.\nend\nend\nend\n",
    "K2.m": NEAR.replace("Near", "K2"),
    "old/K2.m": "classdef K2\nmethods\nfunction run(k)\n% RUN Run.\nend\nend\nend\n",
    # Two names that differ in case, in files that every file system keeps
    # apart, and a third off the path.
    "+two/@Low/Low.m": "classdef Low\nend\n",
    "+two/low.m": function("low"),
    "old/+two/LOW.m": function("LOW"),
}


@pytest.mark.parametrize(
    ("entry", "found", "end"),
    [
        ("demo", "/old/demo.m", "bottom"),
        ("DEMO", "/old/demo.m", "bottom"),
        ("K.run", "/old/K.m.run", "bottom"),
        ("K/run", "/old/K.m.run", "bottom"),
        ("k.RUN", "/old/K.m.run", "bottom"),
        # The class on the path has no such member: its folder must come after.
        ("K2.run", "/old/K2.m.run", "top"),
        ("k2.RUN", "/old/K2.m.run", "top"),
        ("two.LOW", "/old/+two/LOW.m", "bottom"),
    ],
)
def test_each_form_of_a_see_also_entry_off_the_path(built, entry, found, end):
    code = {**DEMO, "use.m": function("use", f"See also {entry}.")}
    page = (
        ".. mat:autofunction:: use\n.. mat:autofunction:: /old/demo.m\n"
        ".. mat:autoclass:: /old/K.m\n   :members:\n\n"
        ".. mat:autoclass:: /old/K2.m\n   :members:\n\n"
        ".. mat:autofunction:: /old/+two/LOW.m\n"
    )
    warning = OFF_PATH_WARNING.format(name=entry, file="/use.m", found=found, end=end)
    assert built(code, page, off=("/old/",)).warnings == [warning]
    changes = {"/use.m": {end: ["/old/"]}}
    result = built(code, page, off=("/old/",), matlab_src_search_path_changes=changes)
    assert (result.see_also(), result.warnings) == ({entry: found}, [])


def test_an_ambiguous_see_also_entry_gets_no_advice_that_leaves_it_text(built):
    code = {**DEMO, "use.m": function("use", "See also two.lOW.")}
    result = built(code, ".. mat:autofunction:: use\n", off=("/old/",))
    assert (result.see_also(), result.warnings) == ({}, [])


@pytest.mark.parametrize(
    ("files", "entry", "change", "found", "end"),
    [
        pytest.param(
            {"K2.m": DEMO["K2.m"], "old/k2.m": DEMO["old/K2.m"].replace("K2", "k2")},
            "k2.RUN",
            {"current_folder": "/"},
            None,
            None,
            id="current-folder-comes-first",
        ),
        pytest.param(
            {
                "K2.m": DEMO["K2.m"],
                "old/K2.m": DEMO["K2.m"],
                "alt/K2.m": DEMO["old/K2.m"],
            },
            "K2.run",
            {"top": ["/old/"]},
            "/alt/K2.m.run",
            "the start of 'top'",
            id="before-the-folder-of-the-entry",
        ),
        pytest.param(
            {
                "old/+n/@Foo/Foo.m": "classdef Foo\nend\n",
                "old/+n/foo.m": function("foo"),
                "alt/FOo.m": function("FOo"),
            },
            "FOO",
            None,
            "/alt/FOo.m",
            "'bottom'",
            id="after-an-ambiguous-pair-of-the-namespace",
        ),
    ],
)
def test_the_advice_for_an_off_path_file_works(built, files, entry, change, found, end):
    """Or there is none, when no entry makes the name a link."""
    code = {**files, "+n/use.m": function("use", f"See also {entry}.")}
    file = "/+n/use.m"
    page = f".. mat:autofunction:: {file}\n" + "".join(
        f".. mat:auto{'class' if 'classdef' in text else 'function'}:: /{name}\n"
        + ("   :members:\n\n" if "classdef" in text else "\n")
        for name, text in files.items()
    )

    def build(entry_of_file):
        changes = {file: entry_of_file} if entry_of_file else {}
        off = sorted({f"/{name.partition('/')[0]}/" for name in files if "/" in name})
        return built(code, page, off=off, matlab_src_search_path_changes=changes)

    first = build(change)
    assert first.see_also() == {}
    if found is None:
        assert first.warnings == []
        return
    (warning,) = first.warnings
    assert f"but {found}, which" in warning
    assert f"add '/alt/' to {end} of the entry '{file}'" in warning
    key = "bottom" if "bottom" in end else "top"
    advised = {**(change or {}), key: ["/alt/", *(change or {}).get(key, [])]}
    second = build(advised)
    assert (second.see_also(), second.warnings) == ({entry: found}, [])


@pytest.mark.parametrize("change", [{}, {"current_folder": "/"}])
@pytest.mark.parametrize("kind", ["class", "function"])
def test_a_private_folder_does_not_hide_an_off_path_superclass(built, change, kind):
    """The advice makes it a link; a function gets none, as it is no superclass."""
    code = {
        "Shape.m": "classdef Shape < Base\nend\n",
        "private/Base.m": function("Base"),
        "old/Base.m": "classdef Base\nend\n" if kind == "class" else function("Base"),
    }
    page = (
        ".. mat:autoclass:: Shape\n   :show-inheritance:\n\n"
        f".. mat:auto{kind}:: /old/Base.m\n"
    )

    def build(entry):
        changes = {"/Shape.m": entry} if entry else {}
        return built(code, page, off=("/old/",), matlab_src_search_path_changes=changes)

    def bases(result):
        return [
            target
            for text, target in result.links(nodes.paragraph)
            if text.startswith("Bases:")
        ]

    first = build(change)
    warning = OFF_PATH_WARNING.format(
        name="Base", file="/Shape.m", found="/old/Base.m", end="bottom"
    )
    assert first.warnings == ([warning] if kind == "class" else [])
    assert bases(first) == ["-"]
    if kind == "class":
        second = build({**change, "bottom": ["/old/"]})
        assert (bases(second), second.warnings) == (["/old/Base.m"], [])


def test_one_line_of_help_shown_by_several_classes_warns_once(built):
    """And a superclass off the path is named by the class that writes it."""
    code = {
        **DEMO,
        "Base.m": NEAR.replace("Near", "Base < K").replace("Fit.", "See also demo."),
        "One.m": "classdef One < Base\nend\n",
        "Two.m": "classdef Two < Base\nend\n",
    }
    page = "".join(
        f".. mat:autoclass:: {name}\n   :members:\n   :inherited-members:\n\n"
        for name in ("One", "Two")
    )
    result = built(code, page, off=("/old/",))
    assert result.warnings == [
        OFF_PATH_WARNING.format(name=name, file="/Base.m", found=found, end="bottom")
        for name, found in (("K", "/old/K.m"), ("demo", "/old/demo.m"))
    ]


@pytest.mark.parametrize("help_text", ["", "% SUB A static method.\n"])
def test_a_static_method_beside_a_nested_namespace_with_or_without_help(
    built, help_text
):
    """``tests/matlab_runs/matlab-checks-20.md``: MATLAB runs the method."""
    code = {
        "Cls.m": "classdef Cls\nmethods (Static)\nfunction sub()\n"
        f"{help_text}end\nend\nend\n",
        "+Cls/+sub/x.m": function("x"),
    }
    page = (
        ".. mat:autoclass:: Cls\n   :members:\n\n.. mat:autonamespace:: Cls.sub\n\n"
        ".. mat:currentfolder:: None\n\n* :mat:obj:`Cls.sub`\n"
        "* :mat:namespace:`Cls.sub`\n"
    )
    result = built(code, page)
    method = "/Cls.m.sub" if help_text else "-"
    assert [target for _, target in result.links()] == [method, "/+Cls/+sub"]
    shown = {
        name: shown for name, shown, *_ in result.app.env.domains["mat"].get_objects()
    }
    assert shown["/+Cls/+sub"] == "/+Cls/+sub"


def test_an_inherited_member_of_an_off_path_class(built):
    code = {
        "old/Root.m": "classdef Root\nmethods\nfunction area(b)\nend\nend\nend\n",
        "old/Base.m": "classdef Base < Root\nend\n",
        "use.m": function("use", "See :mat:meth:`Base.area`."),
        # A member that no page describes is none for a role that takes none.
        "Spare.m": "classdef Spare\nproperties\nhelp2\nend\nend\n",
        "Kit.m": "classdef Kit < Spare\n% KIT See :mat:class:`help2`.\nend\n",
        "old/help2.m": function("help2"),
    }
    page = ".. mat:autofunction:: use\n.. mat:autoclass:: Kit\n"
    result = built(code, page, off=("/old/",))
    warnings = [
        OFF_PATH_WARNING.format(name=name, file=file, found=found, end="bottom")
        for name, file, found in (
            ("Base.area", "/use.m", "/old/Base.m.area"),
            ("help2", "/Kit.m", "/old/help2.m"),
        )
    ]
    assert sorted(result.warnings) == sorted(warnings)


# Boiler has the property level, and inherits drain and the method level. The
# project has functions of both names.
HEIR = {
    "Boiler.m": "classdef Boiler < Tank\n% BOILER A tank, see :mat:meth:`drain`.\n%\n"
    "% See also drain\nproperties\nlevel % The level.\nend\nend\n",
    "Tank.m": "classdef Tank\nmethods\nfunction drain(t)\n% DRAIN Empty it.\nend\n"
    "function level(t)\n% LEVEL Even it out.\nend\nend\nend\n",
    "drain.m": function("drain"),
    "level.m": function("level"),
}
FUNCTIONS = ".. mat:autofunction:: /drain.m\n.. mat:autofunction:: /level.m\n\n"
TANK = ".. mat:autoclass:: Tank\n   :members:\n\n"
IN_FULL = "   :members:\n   :inherited-members:\n"


@pytest.mark.parametrize(
    "project",
    # The setting, and more files. Of a class beside a namespace of its name the
    # pages know every member.
    [(False, {}), (True, {}), (False, {"+Boiler/fill.m": function("fill")})],
    ids=["off", "on", "namespace"],
)
@pytest.mark.parametrize(
    ("page", "options", "drain", "method", "prop"),
    [
        pytest.param(
            TANK, "", "/Tank.m.drain", "/Tank.m.level", "-", id="declaring-class"
        ),
        pytest.param(
            f"{TANK}.. mat:method:: Boiler.drain\n.. mat:attribute:: Boiler.level\n\n",
            "",
            "/Boiler.m.drain",
            "/Tank.m.level",
            "/Boiler.m.level",
            id="by-hand",
        ),
        pytest.param(
            TANK,
            IN_FULL,
            "/Boiler.m.drain",
            "/Tank.m.level",
            "/Boiler.m.level",
            id="in-full",
        ),
        pytest.param(
            "", IN_FULL, "/Boiler.m.drain", "-", "/Boiler.m.level", id="class-alone"
        ),
        pytest.param("", "", "-", "-", "-", id="nowhere"),
    ],
)
def test_a_name_finds_an_inherited_member(
    built, project, page, options, drain, method, prop
):
    """Under the class, else in the class that declares it, and never the function."""
    setting, more = project
    names = {
        ":mat:meth:`Boiler.drain`": drain,
        ":mat:meth:`/Boiler.m.drain`": drain,
        ":any:`Boiler.drain`": drain,
        ":mat:attr:`Boiler.level`": prop,
        ":mat:const:`Boiler.level`": prop,
        ":mat:meth:`Boiler.level`": method,
        ":mat:obj:`Boiler.level`": method,
        # With its class a name is a member in every role; `enum` takes no type.
        ":mat:class:`Boiler.level`": method,
        ":mat:enum:`Boiler.level`": method,
        ":any:`Boiler.level`": method,
        # A path is that of the property.
        ":mat:meth:`/Boiler.m.level`": prop,
        ":mat:meth:`/Boiler.m.level@Tank`": "-",
    }
    inside = {
        ":mat:meth:`drain`": drain,
        ":any:`drain`": drain,
        # A role that takes no members: none hides a function, inherited or the
        # class's own, whatever the pages describe.
        ":mat:func:`drain`": "/drain.m",
        ":mat:func:`level`": "/level.m",
        ":mat:enum:`level`": method,
    }
    types = {"Boiler.drain": drain, "/Boiler.m.drain": drain, "Boiler.level": method}
    fields = "".join(
        f".. mat:function:: typed{number}(a)\n\n   :param a: One.\n"
        f"   :type a: {name}\n\n"
        for number, name in enumerate(types)
    )
    roles = fields + bullets(*names) + f".. mat:autoclass:: Boiler\n{options}\n"
    roles += "".join(f"   * {role}\n" for role in inside)
    settings = {"matlab_inherited_members": setting, "nitpicky": True}
    result = built(HEIR | more, FUNCTIONS + page + roles, **settings)
    expected = {**names, **inside}
    targets = [target for _, target in result.links()]
    assert dict(zip(expected, targets, strict=True)) == expected
    # A type with the name of its class, or a path, is looked up as a role's text.
    in_fields = [target for _, target in result.links(nodes.field_body)]
    assert in_fields == list(types.values())
    in_help = dict(result.links(nodes.paragraph))["BOILER A tank, see drain()."]
    assert in_help == drain
    assert result.see_also() == ({} if drain == "-" else {"drain": drain})
    # Text has the warning of every link without a target.
    missing = r"index\.rst:\d+: WARNING: '?([\w:]+)'? reference target not found: (\S+)"
    assert {
        f":{role}:`{text}`"
        for role, text in re.findall(missing, result.app.warning.getvalue())
    } == {role for role, target in expected.items() if target == "-"}


@pytest.mark.parametrize("options", ["", IN_FULL])
@pytest.mark.parametrize(
    ("body", "attribute"),
    # A link to its own property goes to the class while no page describes that.
    [
        ("", "/Base.m.Engine"),
        ("properties\nEngine % ENGINE Its own.\nend\n", "/Engine.m"),
    ],
    ids=["inherited", "own"],
)
def test_a_member_does_not_hide_a_class_of_its_name(built, options, body, attribute):
    """A property often has the name of its class; a type is always the class.

    A name alone in a role that takes no members is never a member, described or
    not, and a name of `matlab_external_names` is none either. With its class it is.
    """
    code = {
        "Car.m": f"classdef Car < Base & Tap\n{body}end\n",
        "Base.m": "classdef Base\nproperties\nEngine % ENGINE The engine.\nend\nend\n",
        "Tap.m": "classdef Tap\nproperties\npump % PUMP\nstruct % STRUCT\nend\nend\n",
        "Engine.m": "classdef Engine\nend\n",
        "pump.m": "function pump\nend\n",
        "struct.m": "function struct\nend\n",
    }
    page = (
        ".. mat:autoclass:: Engine\n\n.. mat:autoclass:: Base\n   :members:\n\n"
        ".. mat:autofunction:: pump\n\n.. mat:autofunction:: struct\n\n"
        f".. mat:autoclass:: Car\n{options}\n   .. mat:attribute:: foo:bar\n\n"
        "   * :mat:class:`Engine`\n"
        "   * :mat:attr:`Engine`\n   * :mat:class:`pump`\n   * :mat:class:`struct`\n"
        "   * :mat:class:`Base.Engine`\n   * :mat:class:`Car.foo:bar`\n"
        "   * :mat:class:`/Car.m.foo:bar`\n\n"
        "   :param e: One.\n   :type e: Engine\n"
    )
    result = built(code, page)
    assert [target for _, target in result.links()] == [
        "/Engine.m",
        "/Car.m.Engine" if options else attribute,
        "/pump.m",
        "/struct.m",
        "/Base.m.Engine",
        # A member key may have a colon.
        "/Car.m.foo:bar",
        "/Car.m.foo:bar",
    ]
    assert [target for _, target in result.links(nodes.field_body)] == ["/Engine.m"]


@pytest.mark.parametrize("options", ["", IN_FULL])
def test_two_inherited_members_in_a_row_hide_nothing(built, options):
    """In `pkg.Car` a name means the member of `Car`, then that of the class `pkg`."""
    engine = "properties\nEngine % ENGINE The engine.\nend\n"
    code = {
        "Engine.m": "classdef Engine\nend\n",
        "Base.m": f"classdef Base\n{engine}end\n",
        "Other.m": f"classdef Other\n{engine}end\n",
        "pkg.m": "classdef pkg < Base\nend\n",
        "+pkg/Car.m": "classdef Car < Other\nend\n",
        "+Kit/Gear.m": "classdef Gear\nend\n",
    }
    page = (
        ".. mat:autoclass:: Engine\n\n.. mat:autoclass:: Other\n   :members:\n\n"
        f".. mat:autoclass:: pkg\n{options}\n.. mat:autoclass:: pkg.Car\n{options}\n"
        "   * :mat:class:`Engine`\n\n   :param e: One.\n   :type e: Engine\n\n"
        # A member by hand of a class beside the namespace hides nothing either.
        ".. mat:class:: Kit\n\n   .. mat:attribute:: Engine\n\n"
        ".. mat:autoclass:: Kit.Gear\n\n   * :mat:class:`Engine`\n"
    )
    result = built(code, page)
    assert result.links() == [("Engine", "/Engine.m"), ("Engine", "/Engine.m")]
    assert [target for _, target in result.links(nodes.field_body)] == ["/Engine.m"]


def test_what_a_page_describes_as_data_is_not_hidden_by_a_member(built):
    """No file is data: only a page says so. A property by hand is no type.

    ``:mat:class:`Flow``` finds the script by the lenient rule, never the property.
    """
    code = {
        "Flow.m": "% FLOW The data.\nx = 1;\n",
        "Car.m": "classdef Car\nproperties\nFlow % FLOW The flow.\nend\nend\n",
    }
    page = (
        ".. mat:data:: Flow\n\n.. mat:attribute:: Loose\n\n"
        ".. mat:autoclass:: Car\n   :members:\n\n"
        "   * :mat:data:`Flow`\n   * :mat:scpt:`Flow`\n   * :mat:class:`Flow`\n\n"
        "   :param a: One.\n   :type a: Loose\n"
    )
    result = built(code, page)
    targets = [target for _, target in result.links()]
    assert targets == ["/Flow.m", "/Flow.m", "/Flow.m"]
    assert [target for _, target in result.links(nodes.field_body)] == ["-"]


def test_a_class_beside_a_namespace_gives_its_inherited_member(built):
    """`fill` of `Pot` has no description: the name is that of the class `Boiler`."""
    fill = "methods\nfunction fill(t)\n{}end\nend\n"
    code = {
        "Tank.m": f"classdef Tank\n{fill.format('% FILL Fill it.' + chr(10))}end\n",
        "Boiler.m": "classdef Boiler < Tank\nend\n",
        "+Boiler/Pot.m": f"classdef Pot\n{fill.format('')}end\n",
    }
    page = (
        ".. mat:autoclass:: Tank\n   :members:\n\n"
        ".. mat:autoclass:: Boiler.Pot\n\n   * :mat:meth:`fill`\n"
    )
    assert built(code, page).links() == [("fill()", "/Tank.m.fill")]


def test_no_name_of_the_project_is_ambiguous(built):
    """Two files, and a namespace of two folders that both have a file."""
    code = {
        **SHARED,
        "a/+p/g.m": function("g"),
        "b/+p/g.m": function("g"),
    }
    page = (
        ".. mat:autonamespace:: p\n   :members:\n\n.. mat:autofunction:: f\n"
        + bullets(":mat:obj:`f`", ":mat:obj:`p.g`", ":mat:obj:`p`")
    )
    result = built(code, page, path=("/a/", "/b/"))
    assert [target for _, target in result.links()] == [
        "/a/f.m",
        "/a/+p/g.m",
        "/+p",
    ]
    assert result.anchors() == ["/+p", "/a/+p/g.m", "/b/+p/g.m", "/a/f.m"]
    assert result.warnings == []


# --- What a member of the current class takes ---------------------------------


def test_a_member_of_the_current_class_comes_before_a_file(built):
    code = {
        "C.m": "classdef C\nmethods\nfunction plain(c)\nend\nend\nend\n",
        "plain.m": function("plain"),
    }
    page = ".. mat:class:: C\n\n   .. mat:autofunction:: {}\n"
    result = built(code, page.format("plain"))
    assert result.warnings == [
        "mat:autofunction cannot document /C.m.plain, whose object type is method, "
        "not function [mat.directive]"
    ]
    assert built(code, page.format("/plain.m")).anchors() == ["/C.m", "/plain.m"]
