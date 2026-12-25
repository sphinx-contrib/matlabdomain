"""How a page writes a reference, end to end, in reST and in MyST.

The rules themselves are tested where they are built: ``test_naming``,
``test_resolution`` and ``test_domain``. Here one project is documented in
both markups, so that what a markup does to a text before the package sees it
would show. Then every object of the project is found by the one text that
``objects.inv`` holds, from its own project and from another one.
"""

import re
import zlib
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pytest
from sphinx import addnodes

CONF = """\
extensions = ['sphinxcontrib.matlab', 'myst_parser', 'sphinx.ext.intersphinx']
from project_folders import every_folder
matlab_src_code_project_root = 'code'
matlab_src_search_path = every_folder('code')
matlab_src_exclude_patterns = ['/excluded/*']
matlab_src_sidecar_suffixes = ['.md']
exclude_patterns = ['code']
nitpicky = True
"""

METHOD = "function {name}(obj)\n% {name} A method.\nend\n"
CLASS = (
    "classdef {name}\n% {name} A class.\nproperties\nSize = 1 % SIZE A size.\nend\n"
    "methods\n" + METHOD.format(name="area") + "end\nend\n"
)

PROJECT = {
    **dict.fromkeys(
        (
            "top.m",
            "tools/scale.m",
            "tools/run-analysis.m",
            "tools/two  sp/g.m",
            "tools/v(2)/k.m",
            "tools/café.m",
            "tools/sub/deep.m",
            "excluded/hidden.m",
            "+a/+b/h.m",
        ),
        "function named\n% X A function.\nend\n",
    ),
    "tools/Contents.m": "% TOOLS The tools.\n",
    "Cls.m": CLASS.format(name="Cls"),
    "Cls.m.md": "# About Cls\n",
    "@C/C.m": CLASS.format(name="C"),
    "@C/run.m": METHOD.format(name="run"),
    # A property and a method file of one name.
    "@P/P.m": CLASS.format(name="P").replace("area", "go"),
    "@P/Size.m": METHOD.format(name="Size"),
}


def rest(name: str, argument: str = "", *options: str) -> str:
    lines = [f".. mat:{name}:: {argument}", *(f"   {option}" for option in options)]
    return "\n".join(lines) + "\n\n"


def myst(name: str, argument: str = "", *options: str) -> str:
    if name.startswith("auto") and name != "autosidecar":
        # An auto directive writes reST: MyST has {eval-rst} for that.
        return f"```{{eval-rst}}\n{rest(name, argument, *options)}```\n\n"
    return "\n".join([f"```{{mat:{name}}} {argument}", *options, "```"]) + "\n\n"


MARKUPS = [
    pytest.param(".rst", rest, "* :mat:{0}:`{1}`\n", id="rest"),
    pytest.param(".md", myst, "* {{mat:{0}}}`{1}`\n", id="myst"),
]


def build(
    make_app: Any,
    source: Path,
    pages: dict[str, str],
    conf: str = "",
    code: dict[str, str] | None = None,
) -> Any:
    every = PROJECT if code is None else code
    files = {f"code/{path}": text for path, text in every.items()}
    files["conf.py"] = CONF + conf
    for path, text in pages.items():
        files[path] = "# T\n\n" + text if path.endswith(".md") else "T\n=\n\n" + text
    for path, text in files.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(text, encoding="utf-8")
    app = make_app("html", srcdir=source)
    app.build()
    return app


def warnings_of(app: Any) -> list[str]:
    """Return the warnings, each without its place and the package's name.

    The oldest Sphinx gives the warning of a page in no toctree without a type.
    """
    text = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
    text = text.replace(" [toc.not_included]", "")
    return [
        line.partition("WARNING: ")[2].removeprefix("[sphinxcontrib-matlabdomain] ")
        for line in text.splitlines()
        if "WARNING: " in line
    ]


def signatures(app: Any) -> list[str]:
    """Return ``<anchor> <text>`` of each signature of the page."""
    return [
        f"{node['ids'][0] if node['ids'] else '-'} {node.astext()}"
        for node in app.env.get_doctree("index").findall(addnodes.desc_signature)
    ]


ITEM = re.compile(r"<li><p>(.*?)</p></li>", re.DOTALL)


def items(app: Any, page: str = "index") -> list[str]:
    """Return ``<text> <address>`` of each item of the page's list."""
    html = (Path(app.outdir) / f"{page}.html").read_text(encoding="utf-8")
    found = []
    for item in ITEM.findall(html[html.index('role="main"') :]):
        address = re.search(r'href="([^"]*)"', item)
        text = re.sub(r"<[^>]*>", "", item)
        found.append(unescape(f"{text} {address[1] if address else '-'}"))
    return found


# --- The rules, in both markups ------------------------------------------------

# A directive, its argument and options, and what it describes.
DIRECTIVES = [
    # From the root, and from the root when no folder is current.
    ("autofunction", "/top.m", [], ["mat-/top.m top()"]),
    ("autofunction", "./tools/scale.m", [], ["mat-/tools/scale.m scale()"]),
    # A name inside another name's white space is kept as written.
    (
        "autofunction",
        "/tools/two  sp/g.m",
        [],
        ["mat-/tools/two~20~20sp/g.m g()"],
    ),
    # Arguments and a result follow the extension.
    (
        "function",
        "/tools/v(2)/k.m(x, y) -> z",
        [],
        ["mat-/tools/v(2)/k.m z = k(x, y)"],
    ),
    # A member follows its file; the method file is another path of the method.
    ("autoclass", "/Cls.m", [], ["mat-/Cls.m class Cls"]),
    ("automethod", "/Cls.m.area", [], ["mat-/Cls.m.area Cls.area()"]),
    ("automethod", "/@C/run.m", [], ["mat-/@C/C.m.run C.run()"]),
    ("automethod", "/@P/Size.m", [], ["mat-/@P/Size.m P.Size()"]),
    ("autoattribute", "/@P/P.m.Size", [], ["mat-/@P/P.m.Size P.Size = 1"]),
    # In a listing, a name without its extension, or a file name.
    (
        "autofolder",
        "/tools/",
        [":members: scale, run-analysis.m", ":no-index:"],
        ["- folder /tools/", "- /tools/run-analysis.m()", "- scale()"],
    ),
    # An item that is no name of a file; one read by name, by its file name.
    (
        "autofolder",
        "/tools/sub/",
        [":members: /tools/sub/deep.m, deep"],
        ["mat-/tools/sub/ folder /tools/sub/", "mat-/tools/sub/deep.m deep()"],
    ),
    # A namespace by its name; its folder by its path.
    ("autonamespace", "a.b", [], ["mat-/+a/+b namespace a.b"]),
    ("autofolder", "/+a/+b/", [":no-index:"], ["- namespace a.b"]),
    ("autofunction", "a.b.h", [], ["mat-/+a/+b/h.m a.b.h()"]),
    # An object without a file.
    ("function", "Manual", [], ["mat-Manual Manual()"]),
    # From the current folder; one above the root is not found.
    ("currentfolder", "/tools/sub/", [], []),
    (
        "autofunction",
        "../caf\u00e9.m",
        [],
        ["mat-/tools/caf\u00e9.m /tools/caf\u00e9.m()"],
    ),
    ("function", "../../../top.m", [], ["- ../../../top.m"]),
    # Neither a folder without its last slash nor quotes are a path.
    ("autofolder", "tools", [], []),
    ("autofunction", '"/top.m"', [], []),
]

# A role, its text, and what it shows and links to.
ROLES = [
    ("func", "/tools/scale.m", "scale() #mat-/tools/scale.m"),
    ("func", "scale", "scale() #mat-/tools/scale.m"),
    ("func", "~/tools/scale.m", "scale() #mat-/tools/scale.m"),
    ("func", "Text </tools/scale.m>", "Text #mat-/tools/scale.m"),
    # The current folder is /tools/sub/ here.
    ("func", "../scale.m", "scale() #mat-/tools/scale.m"),
    ("func", "../../top.m", "top() #mat-/top.m"),
    ("func", "../../../top.m", "../../../top.m() -"),
    ("func", "/tools/two  sp/g.m", "g() #mat-/tools/two~20~20sp/g.m"),
    ("func", "/tools/v(2)/k.m", "k() #mat-/tools/v(2)/k.m"),
    ("func", "/tools/caf\u00e9.m", "/tools/caf\u00e9.m() #mat-/tools/caf\u00e9.m"),
    # No MATLAB name: the path reference is the shown name.
    ("folder", "./", "/tools/sub/ #mat-/tools/sub/"),
    ("folder", "~./", "sub #mat-/tools/sub/"),
    ("meth", "/Cls.m.area", "Cls.area() #mat-/Cls.m.area"),
    ("meth", "/@C/run.m", "C.run() #mat-/@C/C.m.run"),
    ("meth", "/@C/C.m.run", "C.run() #mat-/@C/C.m.run"),
    ("attr", "P.Size", "P.Size #mat-/@P/P.m.Size"),
    ("attr", "/@P/P.m.Size", "P.Size #mat-/@P/P.m.Size"),
    ("meth", "P.Size", "P.Size() #mat-/@P/Size.m"),
    ("meth", "/@P/Size.m", "P.Size() #mat-/@P/Size.m"),
    ("obj", "P.Size", "P.Size #mat-/@P/Size.m"),
    ("namespace", "a.b", "a.b #mat-/+a/+b"),
    # A plain folder has no MATLAB name, and a path starts with a slash.
    ("folder", "tools", "tools -"),
    ("func", "tools/scale.m", "tools/scale.m() -"),
    ("func", '"/tools/scale.m"', '"/tools/scale.m"() -'),
    # A sidecar doc by its path; elsewhere the text names a member.
    ("sidecar", "/Cls.m.md", "About Cls #mat-sidecar-/Cls.m.md"),
    ("obj", "/Cls.m.md", "/Cls.m.md -"),
    # The patterns are read from where the text is.
    ("func", "../../excluded/hidden.m", "../../excluded/hidden.m() -"),
]

NOT_CALLABLE = (
    " is not callable in MATLAB R2026b (its name '{0}' is not a valid MATLAB "
    "identifier); it is left out of folder listings and API pages, and a page can "
    "document it by its path reference. [mat.not_callable]"
)
BOTH = (
    "/@P/P.m declares the property 'Size' at line 4 and has the method file "
    "/@P/Size.m. MATLAB has both: write /@P/P.m.Size for the property and /@P/Size.m "
    "for the method. Rename one of them, or add 'mat.property_and_method' to "
    "suppress_warnings to keep both. [mat.property_and_method]"
)
NO_NAME = (
    "finds nothing: a MATLAB name holds no / and no file extension, and a path starts "
    "with /, ./ or ../"
)
NO_FILE = (
    "finds nothing: it is a path, and the project has no such file; write the path of "
    "a file of the project, or a MATLAB name for an object without a file "
    "[mat.not_found]"
)
FOLDER = (
    "'tools' finds nothing: a folder is written as a path that ends in /; write "
    "/tools/ [mat.not_found]"
)


@pytest.mark.parametrize(("suffix", "directive", "role"), MARKUPS)
def test_the_rules_are_the_same_in_both_markups(
    make_app, tmp_path, suffix, directive, role
):
    page = "".join(directive(*row[:2], *row[2]) for row in DIRECTIVES)
    page += directive("autosidecar", "/Cls.m.md")
    page += "".join(role.format(*row[:2]) for row in ROLES)
    app = build(make_app, tmp_path / "docs", {f"index{suffix}": page})
    assert signatures(app) == [line for *_, lines in DIRECTIVES for line in lines]
    assert items(app) == [each for *_, each in ROLES]
    assert warnings_of(app) == [
        "/tools/caf\u00e9.m" + NOT_CALLABLE.format("caf\u00e9"),
        "/tools/run-analysis.m" + NOT_CALLABLE.format("run-analysis"),
        "'/tools/sub/deep.m' in :members: of folder /tools/sub/ is no name of a "
        "file; write its file name without the folders, such as deep.m "
        "[mat.directive]",
        f"'../../../top.m' {NO_FILE}",
        FOLDER,
        "don't know which object to document for '\"/top.m\"' (use a path reference, a "
        'MATLAB name, or a "mat:currentfolder" directive) [mat.not_found]',
        BOTH,
        "mat:func reference target not found: ../../../top.m [ref.func]",
        "mat:folder reference target not found: tools [ref.folder]",
        f"'tools/scale.m' {NO_NAME}; write /tools/scale.m [mat.not_found]",
        'mat:func reference target not found: "/tools/scale.m" [ref.func]',
        "mat:obj reference target not found: /Cls.m.md [ref.obj]",
        "'../../excluded/hidden.m' names /excluded/hidden.m, which "
        "matlab_src_exclude_patterns leaves out of the project [mat.not_found]",
    ]


# --- One text for each object ---------------------------------------------------

# Every object of the project, documented on one page.
WHOLE = "".join(
    rest("autofolder", path, ":members:", ":undoc-members:")
    for path in ("/", "/tools/", "/tools/two  sp/", "/tools/v(2)/", "/tools/sub/")
) + "".join(
    [
        rest("function", "Manual"),
        rest("autofolder", "/+a/", ":members:"),
        rest("autofolder", "/+a/+b/", ":members:"),
        rest("autonamespace", "a.b"),
        rest("autoclass", "/@C/C.m", ":members:", ":undoc-members:"),
        rest("autoclass", "/@P/P.m", ":members:", ":undoc-members:"),
        rest("autofunction", "/tools/run-analysis.m"),
        rest("autofunction", "/tools/caf\u00e9.m"),
    ]
)

ALL_OBJECTS = {
    "/": "folder",
    "/+a/": "folder",
    "/+a/+b": "namespace",
    "/+a/+b/": "folder",
    "/+a/+b/h.m": "function",
    "/@C/C.m": "class",
    "/@C/C.m.Size": "attribute",
    "/@C/C.m.area": "method",
    "/@C/C.m.run": "method",
    "/@P/P.m": "class",
    "/@P/P.m.Size": "attribute",
    "/@P/P.m.go": "method",
    "/@P/Size.m": "method",
    "/Cls.m": "class",
    "/Cls.m.Size": "attribute",
    "/Cls.m.area": "method",
    "/tools/": "folder",
    "/tools/caf\u00e9.m": "function",
    "/tools/run-analysis.m": "function",
    "/tools/scale.m": "function",
    "/tools/sub/": "folder",
    "/tools/sub/deep.m": "function",
    "/tools/two  sp/": "folder",
    "/tools/two  sp/g.m": "function",
    "/tools/v(2)/": "folder",
    "/tools/v(2)/k.m": "function",
    "/top.m": "function",
    "Manual": "function",
}
#: Sphinx squeezes the two spaces of the others in :any:.
FOR_ANY = [text for text in ALL_OBJECTS if "  " not in text]
#: What a page writes for a namespace object, whose text is ``/+a/+b``.
WRITTEN = {"/+a/+b": "a.b"}


def inventory(app: Any) -> dict[str, tuple[str, str]]:
    """Return the ``mat`` items of ``objects.inv``: the type and the address."""
    body = (Path(app.outdir) / "objects.inv").read_bytes().split(b"\n", 4)[4]
    lines = zlib.decompress(body).decode("utf-8").splitlines()
    rows = re.findall(r"^(.+?) mat:(\w+) -?\d (\S+) ", "\n".join(lines), re.MULTILINE)
    # A $ at the end of an address stands for the name.
    return {n: (kind, re.sub(r"\$$", n, address)) for n, kind, address in rows}


def test_an_object_has_one_text(make_app, tmp_path):
    """The inventory, a warning, ``:reference:`` and a role have the same text."""
    again = "".join(
        rest(kind, "shown", f":reference: {text}", ":no-index:")
        for text, kind in ALL_OBJECTS.items()
        if kind not in {"folder", "namespace"}
    )
    roles = "".join(
        f"* :{role}:`{WRITTEN.get(text, text)}`\n"
        for role, texts in (("mat:obj", ALL_OBJECTS), ("any", FOR_ANY))
        for text in texts
    )
    app = build(
        make_app,
        tmp_path / "docs",
        {"index.rst": WHOLE, "twice.rst": WHOLE, "roles.rst": again + roles},
    )
    found = inventory(app)
    assert {name: kind for name, (kind, _) in found.items()} == ALL_OBJECTS
    warnings = warnings_of(app)
    duplicates = [
        re.fullmatch(r"duplicate object description of (.*), other instance .*", line)
        for line in warnings
    ]
    # A folder and a namespace may be described on several pages.
    assert {match[1] for match in duplicates if match} == {
        text
        for text, kind in ALL_OBJECTS.items()
        if kind not in {"folder", "namespace"}
    }
    left = [line for line in warnings if "duplicate" not in line]
    left = [line for line in left if "mat.not_callable" not in line]
    assert left == [BOTH, *["document isn't included in any toctree"] * 2]
    anchors = [line.partition(" ")[0] for line in signatures(app)]
    assert len(set(anchors)) == len(ALL_OBJECTS)
    linked = [item.partition("#")[2] for item in items(app, "roles")]
    by_text = dict(zip(ALL_OBJECTS, linked[: len(ALL_OBJECTS)], strict=True))
    assert set(by_text.values()) == set(anchors)
    assert linked[len(ALL_OBJECTS) :] == [by_text[text] for text in FOR_ANY]


SITE = "https://lib.example.org/"


ROLES_OUTSIDE = [
    ("mat:obj", ""),
    ("mat:obj", "lib:"),
    ("external:mat:obj", ""),
    ("external+lib:mat:obj", ""),
]


def test_another_project_finds_the_same_text(make_app, tmp_path):
    """By a role, by ``:external:``, by ``:any:`` and by MyST's ``inv:``."""
    lib = build(make_app, tmp_path / "lib", {"index.rst": WHOLE})
    found = inventory(lib)
    roles = [
        f"* {{{role}}}`{prefix}{WRITTEN.get(text, text)}`\n"
        for text in ALL_OBJECTS
        for role, prefix in ROLES_OUTSIDE
    ]
    objects = str(Path(lib.outdir) / "objects.inv")
    conf = f"intersphinx_mapping = {{'lib': ({SITE!r}, {objects!r})}}\n"
    # Intersphinx looks :any: up as written.
    anys = [f"* {{any}}`{text}`\n" for text in FOR_ANY]
    links = [
        f"* [x](<inv:lib:mat:{kind}#{quote(text, safe='/+@()')}>)\n"
        for text, kind in ALL_OBJECTS.items()
    ]
    app = build(
        make_app,
        tmp_path / "app",
        {"index.md": "".join(roles), "links.md": "".join([*anys, *links])},
        conf,
        code={"other.m": "function other\nend\n"},
    )
    addresses = {text: SITE + address for text, (_, address) in found.items()}
    linked = [item.rpartition(" ")[2] for item in items(app)]
    assert linked == [addresses[text] for text in ALL_OBJECTS for _ in ROLES_OUTSIDE]
    linked = [item.rpartition(" ")[2] for item in items(app, "links")]
    assert linked == [addresses[text] for text in (*FOR_ANY, *ALL_OBJECTS)]
    assert [line for line in warnings_of(app) if "registered" not in line] == [
        "document isn't included in any toctree"
    ]
