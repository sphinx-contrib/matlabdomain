"""``external``: links into other projects, by the spec.

Most tests build a small project once, put inventories built by hand into
the environment as intersphinx holds them, in both forms of an item (the
object of Sphinx 8.2 and the 4-tuple before), and give a ``mat`` reference
node to the callbacks of `external.resolvers`. The tests at the end build
with an ``objects.inv`` written to a file, so the callbacks run as Sphinx
calls them.
"""

import posixpath
import re
import zlib
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Any

import pytest
from docutils import nodes
from sphinx.addnodes import pending_xref

from sphinxcontrib.matlab import domain, external
from sphinxcontrib.matlab.model import FOLDER, NAMESPACE
from sphinxcontrib.matlab.naming import (
    folder_namespace,
    name_reference,
    parse_reference,
    placement,
)
from sphinxcontrib.matlab.resolution import (
    Context,
    Entry,
    NameTable,
    NotFound,
    resolve,
    role_accepts,
)

SITE = "https://lib.example.org/"

#: A 1.0 project: name, type, address, shown name.
LIB = (
    ("/util/scale.m", "mat:function", "mat/ref/util/scale.m.html", "scale"),
    ("/+geom/Circle.m", "mat:class", "mat/ref/%2Bgeom/Circle.m.html", "geom.Circle"),
    (
        "/+geom/Circle.m.area",
        "mat:method",
        "mat/ref/%2Bgeom/Circle.m.area.html",
        "geom.Circle.area",
    ),
    ("/util/", "mat:folder", "mat/ref/util/index.html", "-"),
    # A namespace whose name finds a class there, which no page describes.
    ("/+Twin", "mat:namespace", "mat/ref/%2BTwin.html", "-"),
    ("/+geom", "mat:namespace", "mat/ref/%2Bgeom.html", "geom"),
    # Two files of one name: the name is that of the one MATLAB runs.
    ("/toolbox/helper.m", "mat:function", "mat/ref/toolbox/helper.m.html", "-"),
    ("/examples/helper.m", "mat:function", "mat/ref/examples/helper.m.html", "helper"),
    ("/x/+p/", "mat:folder", "mat/ref/x/%2Bp/index.html", "-"),
    ("/y/+p/", "mat:folder", "mat/ref/y/%2Bp/index.html", "-"),
    ("/z/@C/+p/", "mat:folder", "mat/ref/z/%40C/%2Bp/index.html", "-"),
    # The only folder of a namespace has the namespace's name as its shown name.
    ("/a/+q/", "mat:folder", "mat/ref/a/%2Bq/index.html", "q"),
    # A file of a folder mat/name/ of the project.
    ("/mat/name/f.m", "mat:function", "mat/ref/mat/name/f.m.html", "f"),
    # A property and a method of one name have it both.
    ("/@Tank/Tank.m", "mat:class", "mat/ref/%40Tank/Tank.m.html", "Tank"),
    (
        "/@Tank/Tank.m.level",
        "mat:attribute",
        "mat/ref/%40Tank/Tank.m.level.html",
        "Tank.level",
    ),
    ("/@Tank/level.m", "mat:method", "mat/ref/%40Tank/level.m.html", "Tank.level"),
    # A class that inherits both: the property has the path.
    ("/Urn.m.level", "mat:attribute", "mat/ref/Urn.m.level.html", "Urn.level"),
    # A constant beside a namespace of its name.
    ("/Vat.m.util", "mat:attribute", "mat/ref/Vat.m.util.html", "Vat.util"),
    ("/+Vat/+util", "mat:namespace", "mat/ref/%2BVat/%2Butil.html", "-"),
    # Found by its text, were the suffix form looked up.
    (".area", "mat:method", "api.html#.area", "-"),
    ("/private/secret.m", "mat:function", "mat/ref/private/secret.m.html", "-"),
    ("/app/Viewer.xyz", "mat:widget", "mat/ref/app/Viewer.xyz.html", "Viewer"),
    ("/a//b.m", "mat:function", "mat/ref/a--b.html", "b"),
    # A path with two spaces in a row.
    ("/two  sp/g2.m", "mat:function", "mat/ref/two~20~20sp/g2.m.html", "g2"),
    ("scale", "py:function", "py.html#scale", "-"),
    # An object without a file has the address of its name, and no other object
    # has the name. A second type of one name is left out.
    ("Manual", "mat:class", "mat/name/Manual.html", "-"),
    ("Manual", "mat:function", "mat/name/Manual.html", "-"),
    # Also when a private file has the name, which finds no private file.
    ("inner", "mat:function", "mat/name/inner.html", "-"),
    ("/private/inner.m", "mat:function", "mat/ref/private/inner.m.html", "-"),
)

#: A 0.x project: items named by MATLAB name.
OLD = (
    ("geom.Circle", "mat:class", "api.html#geom.Circle", "-"),
    ("geom.Circle.area", "mat:method", "api.html#geom.Circle.area", "-"),
    ("pkg", "mat:module", "api.html#module-pkg", "-"),
    ("pkg", "mat:function", "api.html#pkg", "-"),
)

CONF = """\
extensions = ["sphinxcontrib.matlab", "sphinx.ext.intersphinx"]
from project_folders import every_folder
matlab_src_code_project_root = "src"
matlab_src_search_path = every_folder("src")
{extra}
"""


def _item(form: str, project: str, version: str, uri: str, shown: str) -> Any:
    """Return an item as intersphinx holds it, in one of its two forms."""
    if form == "tuple":
        return (project, version, uri, shown)
    return SimpleNamespace(
        project_name=project, project_version=version, uri=uri, display_name=shown
    )


class Held(dict[str, dict[str, Any]]):
    """An inventory as intersphinx holds it, with the target URI of its items."""

    def __init__(self, site: str) -> None:
        super().__init__()
        self.site = site


def inventory(
    rows: Iterable[tuple[str, str, str, str]],
    *,
    form: str = "object",
    project: str = "lib",
    version: str = "1.2",
    site: str = SITE,
) -> Held:
    """Return an inventory as intersphinx holds it: by type, then by name.

    Each address is joined to ``site`` as intersphinx joins it.
    """
    held = Held(site)
    for name, kind, uri, shown in rows:
        item = _item(form, project, version, posixpath.join(site, uri), shown)
        held.setdefault(kind, {})[name] = item
    return held


def mapping(inventories: Mapping[str, Held]) -> dict[str, Any]:
    """Return ``intersphinx_mapping`` as intersphinx leaves it, for the sites."""
    return {name: (name, (held.site, (None,))) for name, held in inventories.items()}


def project(make_app: Any, source: Path, extra: str = "") -> Any:
    """Build a project that describes ``local.m``; return the application."""
    files = {
        "conf.py": CONF.format(extra=extra),
        "index.rst": "Page\n====\n\n.. mat:autofunction:: /local.m\n",
        "src/local.m": "function local\n% LOCAL A function.\nend\n",
    }
    for path, text in files.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(text, encoding="utf-8")
    app = make_app("html", srcdir=source)
    app.build()
    return app


class Lookups:
    """The callbacks of one `external.resolvers` call, on a built project."""

    def __init__(self, app: Any, inventories: Mapping[str, Held]) -> None:
        self.app = app
        self.env = app.env
        self.env.intersphinx_named_inventory = dict(inventories)
        self.env.config.intersphinx_mapping = mapping(inventories)
        self.resolvers = external.resolvers()
        self._start = len(app.warning.getvalue())

    def node(
        self, role: str, text: str, *, title: str | None = None, **attributes: Any
    ) -> tuple[pending_xref, nodes.literal]:
        """Return a reference node as the domain's role makes it."""
        shown = text if title is None else title
        contnode = nodes.literal(shown, shown, classes=["xref", "mat", f"mat-{role}"])
        node = pending_xref(
            "",
            contnode,
            refdomain="mat",
            reftype=role,
            reftarget=text,
            refexplicit=title is not None,
            refdoc="index",
            **({"mat:short": False} if title is None else {}),
            **attributes,
        )
        node.source = str(Path(self.app.srcdir) / "index.rst")
        node.line = 3
        return node, contnode

    def missing(self, role: str, text: str, **kwargs: Any) -> nodes.Element | None:
        """Return what ``resolve_missing`` gives for a role."""
        node, contnode = self.node(role, text, **kwargs)
        return self.resolvers.resolve_missing(self.app, self.env, node, contnode)

    def quiet(self, role: str, text: str, **kwargs: Any) -> nodes.Element | None:
        """Return what ``keep_quiet`` gives for a role."""
        node, contnode = self.node(role, text, **kwargs)
        return self.resolvers.keep_quiet(self.app, self.env, node, contnode)

    def warnings(self) -> list[str]:
        """Return the warnings given since this object was made."""
        text = self.app.warning.getvalue()[self._start :]
        return re.findall(r"WARNING: (.*)", re.sub(r"\x1b\[[0-9;]*m", "", text))


def link(made: nodes.Element | None) -> tuple[str, str, str]:
    """Return the address, the shown text and the title of a link."""
    assert isinstance(made, nodes.reference), made
    return made["refuri"], made.astext(), made["reftitle"]


@pytest.fixture
def built(make_app, tmp_path):
    """Return a function that gives `Lookups` with inventories on one build."""
    app = project(make_app, tmp_path / "docs")

    def lookups(**inventories: Held) -> Lookups:
        return Lookups(app, inventories)

    return lookups


# --- The name table of an inventory -------------------------------------------


@pytest.mark.parametrize("form", ["object", "tuple"])
@pytest.mark.parametrize(
    ("role", "text", "address", "shown"),
    [
        pytest.param(
            "func", "scale", "mat/ref/util/scale.m.html", "scale()", id="name"
        ),
        pytest.param(
            "func", "/util/scale.m", "mat/ref/util/scale.m.html", "scale()", id="path"
        ),
        pytest.param(
            "class",
            "geom.Circle",
            "mat/ref/%2Bgeom/Circle.m.html",
            "geom.Circle",
            id="class",
        ),
        pytest.param(
            "meth",
            "geom.Circle.area",
            "mat/ref/%2Bgeom/Circle.m.area.html",
            "geom.Circle.area()",
            id="member",
        ),
        pytest.param(
            "namespace", "geom", "mat/ref/%2Bgeom.html", "geom", id="namespace"
        ),
        pytest.param(
            "namespace", "Twin", "mat/ref/%2BTwin.html", "Twin", id="namespace-twin"
        ),
        pytest.param(
            "folder", "/util/", "mat/ref/util/index.html", "/util/", id="folder"
        ),
        pytest.param(
            "folder",
            "/a/+q/",
            "mat/ref/a/%2Bq/index.html",
            "q",
            id="only-folder-of-a-namespace",
        ),
        pytest.param(
            "func", "f", "mat/ref/mat/name/f.m.html", "f()", id="in-a-folder-mat-name"
        ),
        pytest.param(
            "func",
            "/private/secret.m",
            "mat/ref/private/secret.m.html",
            "/private/secret.m()",
            id="private-by-path",
        ),
        # The file that the path of the other project chooses, and the other one.
        pytest.param(
            "func",
            "helper",
            "mat/ref/examples/helper.m.html",
            "helper()",
            id="shared-name",
        ),
        pytest.param(
            "func",
            "/toolbox/helper.m",
            "mat/ref/toolbox/helper.m.html",
            "/toolbox/helper.m()",
            id="shadowed-by-path",
        ),
        # The type of the role does not choose.
        pytest.param(
            "func",
            "geom.Circle",
            "mat/ref/%2Bgeom/Circle.m.html",
            "geom.Circle",
            id="wrong-role",
        ),
        pytest.param(
            "class", "Manual", "mat/name/Manual.html", "Manual", id="without-a-file"
        ),
        pytest.param(
            "func", "inner()", "mat/name/inner.html", "inner()", id="beside-a-private"
        ),
        *(
            pytest.param(role, text, f"mat/ref/{path}.html", shown, id=f"{role}-{text}")
            for role, text, path, shown in (
                ("attr", "Tank.level", "%40Tank/Tank.m.level", "Tank.level"),
                ("const", "Tank.level", "%40Tank/Tank.m.level", "Tank.level"),
                ("meth", "Tank.level", "%40Tank/level.m", "Tank.level()"),
                ("obj", "Tank.level", "%40Tank/level.m", "Tank.level"),
                ("meth", "/@Tank/level.m", "%40Tank/level.m", "Tank.level()"),
                (
                    "attr",
                    "/@Tank/Tank.m.level",
                    "%40Tank/Tank.m.level",
                    "Tank.level",
                ),
                ("meth", "Urn.level", "Urn.m.level", "Urn.level"),
                ("attr", "/Urn.m.level", "Urn.m.level", "Urn.level"),
                ("const", "Urn.level", "Urn.m.level", "Urn.level"),
                ("attr", "Vat.util", "Vat.m.util", "Vat.util"),
                ("obj", "Vat.util", "Vat.m.util", "Vat.util"),
                ("meth", "Vat.util", "Vat.m.util", "Vat.util"),
                ("namespace", "Vat.util", "%2BVat/%2Butil", "Vat.util"),
            )
        ),
        # A row of a type this project does not have.
        pytest.param(
            "obj",
            "/app/Viewer.xyz",
            "mat/ref/app/Viewer.xyz.html",
            "Viewer",
            id="other-type-any-role",
        ),
        pytest.param(
            "func",
            "/app/Viewer.xyz",
            "mat/ref/app/Viewer.xyz.html",
            "Viewer",
            id="other-type",
        ),
    ],
)
def test_a_role_finds_an_item_of_a_1_0_inventory(
    built, form, role, text, address, shown
):
    lookups = built(lib=inventory(LIB, form=form))
    assert link(lookups.missing(role, text)) == (
        SITE + address,
        shown,
        "(in lib v1.2)",
    )
    assert lookups.warnings() == []


@pytest.mark.parametrize(
    ("role", "text"),
    [
        pytest.param("func", "secret", id="private-by-name"),
        pytest.param("func", "/a//b.m", id="no-reference"),
        pytest.param("folder", "util", id="plain-folder-by-name"),
        pytest.param("folder", "/util", id="folder-without-its-slash"),
        pytest.param("func", "util/scale.m", id="path-without-its-slash"),
        # A relative path is read from a folder of this project.
        pytest.param("func", "./util/scale.m", id="relative-path"),
        pytest.param("func", "lib:./util/scale.m", id="relative-after-a-prefix"),
        pytest.param("func", '"/util/scale.m"', id="quotes"),
        pytest.param("func", "nowhere", id="unknown"),
        pytest.param("obj", "Twin", id="name-of-a-class-without-a-page"),
        pytest.param("meth", ".area", id="suffix-form"),
        pytest.param("meth", "lib:.area", id="suffix-form-after-a-prefix"),
        pytest.param("sidecar", "/util/scale.m", id="sidecar-role"),
        pytest.param("func", "py.html", id="other-domain-item"),
    ],
)
def test_a_role_finds_nothing(built, role, text):
    lookups = built(lib=inventory(LIB))
    assert lookups.missing(role, text) is None
    assert lookups.warnings() == []


@pytest.mark.parametrize("form", ["object", "tuple"])
@pytest.mark.parametrize(
    ("role", "text", "address"),
    [
        pytest.param("class", "geom.Circle", "api.html#geom.Circle", id="class"),
        pytest.param(
            "meth", "geom.Circle.area", "api.html#geom.Circle.area", id="member"
        ),
        # Two items named pkg: the first type in order keeps the row.
        pytest.param("obj", "pkg", "api.html#pkg", id="name-of-two-types"),
    ],
)
def test_a_role_finds_an_item_of_a_0_x_inventory(built, form, role, text, address):
    lookups = built(old=inventory(OLD, form=form, project="old", version="0.22"))
    assert link(lookups.missing(role, text)) == (
        SITE + address,
        f"{text}()" if role == "meth" else text,
        "(in old v0.22)",
    )


def test_a_module_of_a_0_x_inventory_has_no_object_type(built):
    lookups = built(old=inventory(OLD[2:3], project="old"))
    for role in ("folder", "namespace", "obj"):
        assert link(lookups.missing(role, "pkg"))[0] == SITE + "api.html#module-pkg"


def test_a_lookup_gives_what_resolution_gives_on_the_same_rows(built):
    """The rows the spec gives, searched by `resolution.resolve` directly."""
    lookups = built(lib=inventory(LIB))
    project_ = domain.of(lookups.env)
    syntax = project_.file_types.syntax()
    types = {
        t.name: t for t in (*project_.file_types.object_types(), FOLDER, NAMESPACE)
    }
    entries, addresses = [], {}
    for name, kind, uri, shown in LIB:
        reference = parse_reference(name, syntax) or name_reference(name)
        if not kind.startswith("mat:") or reference is None or reference in addresses:
            continue
        if reference.is_folder:
            matlab_name = folder_namespace(
                placement(reference), project_.settings.version
            )
        elif shown != "-":
            matlab_name = shown
        else:
            matlab_name = reference.name
        by_hand = reference.name is not None
        entry = Entry(reference, matlab_name, types.get(kind[4:]), by_hand=by_hand)
        entries.append(entry)
        addresses[reference] = SITE + uri
    table = NameTable(entries, syntax)
    texts = [
        "scale",
        "/util/scale.m",
        "/util/",
        "util",
        "geom",
        "geom.Circle",
        "helper",
        "p",
    ]
    for role in ("func", "class", "folder", "namespace", "obj"):
        for text in texts:
            accepts = role_accepts(role, types.values())
            expected = resolve(table, text, Context(accepts=accepts))
            if isinstance(expected, NotFound):
                expected = expected.other
            made = lookups.missing(role, text)
            if expected is None:
                assert made is None, (role, text)
            else:
                assert link(made)[0] == addresses[expected.reference], (role, text)


# --- The outcome --------------------------------------------------------------


def test_none_gives_none(built):
    lookups = built(lib=inventory(LIB))
    assert lookups.missing("func", "nowhere") is None


def test_one_gives_a_link_to_its_item(built):
    lookups = built(lib=inventory(LIB))
    assert link(lookups.missing("func", "/toolbox/helper.m"))[0] == (
        SITE + "mat/ref/toolbox/helper.m.html"
    )


def test_a_namespace_that_is_not_described_is_no_link_for_several_folders(built):
    """G4-u: ``x/+p/`` and ``y/+p/`` are its folders, and ``z/@C/+p/`` is none."""
    lookups = built(lib=inventory(LIB))
    assert lookups.missing("folder", "p") is None
    rows = [*LIB, ("/+p", "mat:namespace", "mat/ref/%2Bp.html", "p")]
    lookups = built(lib=inventory(rows))
    for role in ("folder", "namespace", "obj"):
        assert link(lookups.missing(role, "p"))[0] == SITE + "mat/ref/%2Bp.html"
    assert lookups.warnings() == []


def test_several_in_two_inventories_list_each_with_its_inventory(built):
    other = [(n, k, u, s) for n, k, u, s in LIB if n == "/util/scale.m"]
    lookups = built(
        lib=inventory(LIB),
        tools=inventory(other, project="tools", site="https://tools.example.org/"),
    )
    for text in ("scale", "scale()"):
        made = lookups.missing("func", text)
        assert isinstance(made, nodes.literal)
    assert lookups.warnings() == 2 * [
        "[sphinxcontrib-matlabdomain] 'scale' matches several objects: "
        "lib:/util/scale.m, tools:/util/scale.m; write one of them [mat.ambiguous]"
    ]
    assert link(lookups.missing("func", "tools:/util/scale.m"))[0] == (
        "https://tools.example.org/mat/ref/util/scale.m.html"
    )


def test_two_inventories_of_one_site_count_once(built):
    lookups = built(lib=inventory(LIB), mirror=inventory(LIB, project="mirror"))
    assert link(lookups.missing("func", "scale"))[0] == (
        SITE + "mat/ref/util/scale.m.html"
    )
    assert lookups.warnings() == []


@pytest.mark.parametrize(
    ("rows", "role", "linked"),
    [
        pytest.param(("/util/scale.m",), "func", False, id="of-two-projects"),
        pytest.param(("/util/scale.m",), "class", False, id="of-another-type"),
        # The type chooses between two projects.
        pytest.param(("/util/scale.m", "scale"), "class", True, id="one-of-the-type"),
    ],
)
def test_a_quiet_lookup_in_two_projects_gives_no_warning(built, rows, role, linked):
    more = [r for r in LIB if r[0] in rows]
    if len(rows) > 1:
        more = [("/util/scale.m", "mat:class", "mat/ref/util/scale.m.html", "scale")]
    lookups = built(
        lib=inventory(LIB), tools=inventory(more, site="https://tools.example.org/")
    )
    made = lookups.missing(role, "scale", **{"mat:quiet": True})
    assert isinstance(made, nodes.reference if linked else nodes.literal)
    assert lookups.warnings() == []


def test_a_name_alone_finds_no_member_of_another_project(built):
    """In a role that takes no members; another type there, as a function, may come."""
    member = inventory([("struct", "mat:attribute", "mat/name/struct.html", "-")])
    function = [("/struct.m", "mat:function", "struct.html", "struct")]
    assert built(lib=member).missing("class", "struct") is None
    # The name of an inventory may have a dot.
    assert built(**{"my.lib": member}).missing("class", "my.lib:struct") is None
    lookups = built(lib=member, tools=inventory(function, site=TOOLS))
    assert link(lookups.missing("class", "struct"))[0] == TOOLS + "struct.html"
    assert lookups.warnings() == []


TOOLS = "https://tools.example.org/"
ONLY_Q = [r for r in LIB if r[0] == "/a/+q/"]


@pytest.mark.parametrize(
    ("rows", "mirror", "name", "found"),
    [
        pytest.param(
            ONLY_Q, None, "q", SITE + "mat/ref/a/%2Bq/index.html", id="one-folder"
        ),
        pytest.param(
            [r for r in LIB if r[0] in ("/x/+p/", "/y/+p/")], None, "p", None, id="two"
        ),
        pytest.param([], None, "p", None, id="none"),
        # Folders with one address count once, as candidates do.
        pytest.param(
            ONLY_Q, SITE, "q", SITE + "mat/ref/a/%2Bq/index.html", id="one-site-twice"
        ),
    ],
)
@pytest.mark.parametrize("spelling", ["{}", " {}()"])
def test_a_namespace_without_a_namespace_object_finds_its_only_folder(
    built, rows, mirror, name, found, spelling
):
    more = {} if mirror is None else {"tools": inventory(rows, site=mirror)}
    lookups = built(lib=inventory(rows), **more)
    text = spelling.format(name)
    made = lookups.missing("namespace", text)
    assert (None if made is None else link(made)[0]) == found


@pytest.mark.parametrize(
    ("kind", "found"),
    [
        ("mat:function", SITE + "mat/ref/a/%2Bq/index.html"),
        ("mat:namespace", "https://tools.example.org/q.html"),
    ],
)
def test_the_only_folder_counts_as_the_namespace_between_projects(built, kind, found):
    name = "/+q" if kind == "mat:namespace" else "/q.m"
    tools = inventory([(name, kind, "q.html", "q")], site="https://tools.example.org/")
    lookups = built(lib=inventory(ONLY_Q), tools=tools)
    assert link(lookups.missing("namespace", "q"))[0] == found
    assert lookups.warnings() == []


# --- Which inventories ----------------------------------------------------------


def test_a_prefix_names_one_inventory_and_is_not_shown(built):
    lookups = built(
        lib=inventory(LIB),
        tools=inventory(LIB, project="tools", site="https://tools.example.org/"),
    )
    assert link(lookups.missing("folder", "lib:/util/")) == (
        SITE + "mat/ref/util/index.html",
        "/util/",
        "(in lib v1.2)",
    )
    assert link(lookups.missing("func", "lib:/two  sp/g2.m"))[:2] == (
        SITE + "mat/ref/two~20~20sp/g2.m.html",
        "g2()",
    )
    assert link(lookups.missing("func", "lib:helper", title="Help"))[:2] == (
        SITE + "mat/ref/examples/helper.m.html",
        "Help",
    )
    assert lookups.warnings() == []


#: A 0.x module, a type that a 1.0 project of MATLAB files does not have.
MODULE = (("pkg", "mat:module", "api.html#module-pkg", "-"),)
PLAIN = ("func", "obj")


@pytest.mark.parametrize(
    ("disabled", "roles", "text", "linked"),
    [
        pytest.param([], PLAIN, "scale", True, id="none"),
        pytest.param(["*"], PLAIN, "scale", False, id="all"),
        pytest.param(["mat:*"], PLAIN, "scale", False, id="the-domain"),
        pytest.param(["mat:function"], PLAIN, "scale", False, id="the-object-type"),
        pytest.param(["mat:class"], PLAIN, "scale", True, id="another-object-type"),
        pytest.param(["py:*", "std:doc"], PLAIN, "scale", True, id="another-domain"),
        # As in intersphinx, a text that names its inventory is no implicit link.
        pytest.param(["*"], PLAIN, "lib:/util/scale.m", True, id="prefix"),
        # A type is left out of the inventory, not of what the role accepts:
        # the one folder of a namespace is a folder, and a type that this
        # project does not have is named like any other.
        pytest.param(["mat:folder"], ("obj", "namespace"), "q", False, id="folder"),
        pytest.param(["mat:namespace"], ("obj", "namespace"), "q", True, id="ns"),
        pytest.param(["mat:function"], ("obj",), "pkg", True, id="unknown-type"),
        pytest.param(["mat:module"], ("obj",), "pkg", False, id="unknown-named"),
        pytest.param(["mat:function"], ("obj",), "/app/Viewer.xyz", True, id="xyz"),
        pytest.param(["mat:widget"], ("obj",), "/app/Viewer.xyz", False, id="widget"),
        # A property does not get the name of a method that is left out.
        pytest.param(
            ["mat:method"], ("meth", "obj"), "Tank.level", False, id="its-method"
        ),
        pytest.param(["mat:method"], ("attr",), "Tank.level", True, id="its-property"),
        # Nor a method that of a property that is left out.
        pytest.param(
            ["mat:attribute"], ("attr", "const"), "Tank.level", False, id="no-property"
        ),
        pytest.param(
            ["mat:attribute"], ("meth", "obj"), "Tank.level", True, id="its-namesake"
        ),
    ],
)
def test_a_plain_role_keeps_the_opt_out_of_intersphinx(
    built, disabled, roles, text, linked
):
    lookups = built(lib=inventory(LIB + MODULE))
    lookups.env.config.intersphinx_disabled_reftypes = disabled
    try:
        made = [lookups.missing(role, text) for role in roles]
    finally:
        lookups.env.config.intersphinx_disabled_reftypes = []
    assert [isinstance(each, nodes.reference) for each in made] == [linked] * len(roles)
    assert lookups.warnings() == []
    # The same inventory is searched whole once the setting is gone.
    assert all(isinstance(lookups.missing(r, text), nodes.reference) for r in roles)


def test_a_text_before_a_colon_that_is_no_inventory_is_looked_up_whole(built):
    lookups = built(lib=inventory(LIB))
    assert lookups.missing("func", "other:/util/scale.m") is None


# --- The link -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("version", "title"),
    [
        pytest.param("1.2", "(in lib v1.2)", id="number"),
        pytest.param("", "(in lib)", id="none"),
        pytest.param("latest", "(in lib latest)", id="word"),
    ],
)
def test_the_title_names_the_project_and_its_version(built, version, title):
    lookups = built(lib=inventory(LIB, version=version))
    assert link(lookups.missing("func", "scale"))[2] == title


def test_an_explicit_text_is_kept(built):
    lookups = built(lib=inventory(LIB))
    made = lookups.missing("func", "scale", title="Scale it")
    assert link(made) == (
        SITE + "mat/ref/util/scale.m.html",
        "Scale it",
        "(in lib v1.2)",
    )


def test_a_shown_name_keeps_the_class_and_classes_of_the_role(built):
    """CHF-14: a link without its own text keeps ``xref mat mat-<role>``."""
    lookups = built(lib=inventory(LIB))
    made = lookups.missing("meth", "geom.Circle.area", title=None)
    assert isinstance(made, nodes.reference)
    (content,) = made.children
    assert isinstance(content, nodes.literal)
    assert content["classes"] == ["xref", "mat", "mat-meth"]
    assert content.astext() == "geom.Circle.area()"


@pytest.mark.parametrize(
    ("refdoc", "address"),
    [
        pytest.param("index", "../lib/mat/ref/util/scale.m.html", id="top"),
        pytest.param("a/b/page", "../../../lib/mat/ref/util/scale.m.html", id="deep"),
    ],
)
def test_an_address_of_a_local_inventory_is_taken_from_the_page(built, refdoc, address):
    lookups = built(lib=inventory(LIB, site="../lib/"))
    node, contnode = lookups.node("func", "scale")
    node["refdoc"] = refdoc
    made = lookups.resolvers.resolve_missing(lookups.app, lookups.env, node, contnode)
    assert link(made)[0] == address


# --- The two callers and keep_quiet -----------------------------------------------


def test_resolve_missing_leaves_other_nodes_alone(built):
    lookups = built(lib=inventory(LIB))
    node, contnode = lookups.node("func", "scale")
    node["refdomain"] = "py"
    assert (
        lookups.resolvers.resolve_missing(lookups.app, lookups.env, node, contnode)
        is None
    )
    node, contnode = lookups.node("func", "scale", intersphinx=True, inventory=None)
    assert (
        lookups.resolvers.resolve_missing(lookups.app, lookups.env, node, contnode)
        is None
    )


@pytest.mark.parametrize(
    ("role", "text", "quiet", "kept"),
    [
        pytest.param("class", "handle", False, True, id="default-name"),
        pytest.param("class", "matlab.mixin.Copyable", False, True, id="pattern"),
        pytest.param("func", "sin", False, False, id="not-listed"),
        pytest.param("class", "handles", False, False, id="not-whole"),
        pytest.param("class", '"handle"', False, False, id="quotes"),
        pytest.param("class", "nowhere", True, True, id="quiet"),
    ],
)
def test_keep_quiet_keeps_a_listed_name_and_a_quiet_lookup(
    built, role, text, quiet, kept
):
    lookups = built()
    node, contnode = lookups.node(role, text, **({"mat:quiet": True} if quiet else {}))
    made = lookups.resolvers.keep_quiet(lookups.app, lookups.env, node, contnode)
    assert (made is contnode) is kept
    assert made is contnode or made is None


def test_keep_quiet_reads_the_setting_and_leaves_other_domains(built):
    lookups = built()
    lookups.env.config.matlab_external_names = [r"sin|cos"]
    try:
        assert lookups.quiet("func", "sin") is not None
        assert lookups.quiet("func", "sin()") is not None
        assert lookups.quiet("class", "handle") is None
    finally:
        del lookups.env.config.matlab_external_names
    node, contnode = lookups.node("class", "handle")
    node["refdomain"] = "py"
    assert (
        lookups.resolvers.keep_quiet(lookups.app, lookups.env, node, contnode) is None
    )


def test_the_tables_are_kept_and_made_again_for_another_inventory(built, monkeypatch):
    made: list[str] = []
    table = external._table

    def counted(name: str, *args: Any) -> Any:
        made.append(name)
        return table(name, *args)

    monkeypatch.setattr(external, "_table", counted)
    lookups = built(lib=inventory(LIB))
    first = lookups.missing("func", "scale")
    assert lookups.missing("class", "geom.Circle") is not None
    assert made == ["lib"]
    moved = {"lib": inventory(LIB, site="https://moved.example.org/")}
    lookups.env.intersphinx_named_inventory.update(moved)
    lookups.env.config.intersphinx_mapping = mapping(moved)
    assert link(first)[0] == SITE + "mat/ref/util/scale.m.html"
    assert link(lookups.missing("func", "scale"))[0] == (
        "https://moved.example.org/mat/ref/util/scale.m.html"
    )
    assert made == ["lib", "lib"]
    other = external.resolvers()
    assert other.role_resolver is not lookups.resolvers.role_resolver


# --- Builds ---------------------------------------------------------------------


def write_inventory(
    path: Path, rows: Iterable[tuple[str, str, str, str]], version: str = "1.2"
) -> None:
    """Write an ``objects.inv`` of the rows, as Sphinx writes one."""
    header = (
        "# Sphinx inventory version 2\n# Project: lib\n"
        f"# Version: {version}\n"
        "# The remainder of this file is compressed using zlib.\n"
    )
    body = "".join(
        f"{name} {kind} {-1 if '/name/' in uri else 1} {uri} {shown}\n"
        for name, kind, uri, shown in rows
    )
    path.write_bytes(header.encode() + zlib.compress(body.encode()))


PAGE = """\
Page
====

.. mat:autofunction:: /local.m

* :mat:func:`scale`, :mat:func:`local`, :mat:func:`lib:/util/scale.m`
* :external:mat:func:`scale`, :external+lib:mat:func:`/util/scale.m`
* :external:mat:func:`local`
* :external:mat:func:`helper`
* :mat:func:`lib:/two  sp/g2.m`, :mat:func:`lib:/two  sp/g2.m()`
* :mat:class:`handle`, :mat:func:`nowhere`

.. mat:function:: typed(x)

   :param x: A value.
   :type x: geom.Circle
   :param y: Another.
   :type y: double
   :param z: A third.
   :type z: nowhere_type
"""


#: A property that another project describes without a class, a class there that has
#: the name of a member here, and a function with the name of a class of MATLAB.
MORE = (
    ("Gauge", "mat:attribute", "mat/name/Gauge.html", "-"),
    ("Sub.Tank", "mat:class", "mat/name/Sub.Tank.html", "-"),
    ("struct", "mat:function", "mat/name/struct.html", "-"),
    ("handle", "mat:attribute", "mat/name/handle.html", "-"),
)
MEMBERS = (
    "properties\nTank % TANK The tank.\nValve % VALVE The valve.\n"
    "scale % SCALE The scale.\nhandle % HANDLE The handle.\n"
    "struct % STRUCT The data.\nq % Q The heat.\nend\n"
)
LOCAL = {"src/local.m": "function local\n% LOCAL A function.\nend\n"}


def build_with_inventory(
    make_app: Any,
    source: Path,
    parallel: int = 0,
    extra: str = "",
    files: Mapping[str, str] = MappingProxyType({"index.rst": PAGE, **LOCAL}),
) -> Any:
    source.mkdir(parents=True)
    write_inventory(source / "lib.inv", (*LIB, *MORE))
    conf = CONF.format(
        extra=f"intersphinx_mapping = {{'lib': ({SITE!r}, 'lib.inv')}}\n{extra}"
    )
    for path, text in {"conf.py": conf, **files}.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(text, encoding="utf-8")
    app = make_app(
        "html", srcdir=source, confoverrides={"nitpicky": True}, parallel=parallel
    )
    app.build()
    return app


def links_of(app: Any) -> list[tuple[str, str]]:
    html = (Path(app.outdir) / "index.html").read_text(encoding="utf-8")
    return re.findall(
        r'<a class="reference external" href="([^"]*)"[^>]*>(.*?)</a>', html
    )


SCALE = SITE + "mat/ref/util/scale.m.html"
HELPER = SITE + "mat/ref/examples/helper.m.html"
G2 = SITE + "mat/ref/two~20~20sp/g2.m.html"


@pytest.mark.parametrize(
    ("extra", "linked"),
    [
        pytest.param(
            "",
            [SCALE] * 4
            + [HELPER]
            + [G2] * 2
            + [SITE + "mat/ref/%2Bgeom/Circle.m.html"],
        ),
        # Only the plain roles without lib: keep the opt-out of intersphinx.
        pytest.param(
            "intersphinx_disabled_reftypes = ['*']",
            [SCALE] * 3 + [HELPER] + [G2] * 2,
            id="off",
        ),
    ],
)
def test_a_build_links_by_role_and_external_role(make_app, tmp_path, extra, linked):
    app = build_with_inventory(make_app, tmp_path / "docs", extra=extra)
    assert [address for address, _ in links_of(app)] == linked
    warnings = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue())
    assert "external mat:func reference target not found: local" in warnings
    assert "mat.ambiguous" not in warnings
    assert "nowhere [ref.func]" in warnings
    assert "handle" not in warnings
    assert "double" not in warnings
    assert "nowhere_type" not in warnings


@pytest.mark.parametrize(
    ("body", "options", "member"),
    [
        ("", "", "mat-/Base.m"),
        ("", "   :members:\n   :inherited-members:\n", "mat-/Sub.m"),
        (MEMBERS, "   :members:\n", "mat-/Sub.m"),
    ],
    ids=["inherited", "in-full", "own"],
)
def test_a_member_does_not_hide_a_class_of_another_project(
    make_app, tmp_path, body, options, member
):
    files = {
        "src/Base.m": f"classdef Base\n{MEMBERS}end\n",
        "src/Hue.m": "classdef Hue\nenumeration\nTank % TANK One hue.\nend\nend\n",
        "src/Sub.m": f"classdef Sub < Base\n{body}end\n",
        "index.rst": "T\n=\n\n.. mat:autoclass:: Base\n   :members:\n\n"
        f".. mat:autoclass:: Sub\n{options}\n"
        "   * :mat:class:`Tank`\n   * :mat:class:`Valve`\n   * :mat:class:`scale`\n"
        "   * :mat:class:`handle`\n   * :external:mat:class:`handle`\n"
        "   * :mat:class:`struct`\n"
        "   * :mat:namespace:`q`\n   * :mat:class:`Sub.Tank`\n\n"
        "   :param g: One.\n   :type g: Gauge\n\n"
        ".. mat:autoclass:: Hue\n   :members:\n\n   * :mat:enum:`Tank`\n",
    }
    app = build_with_inventory(make_app, tmp_path / "docs", files=files)
    page = app.env.get_and_resolve_doctree("index", app.builder)
    links = [item.next_node(nodes.reference) for item in page.findall(nodes.list_item)]
    # A name alone is never the member: `Valve` is no link, and `scale` is the
    # function there. A name with its class is, and a role that takes members finds
    # them. `handle` is text by `matlab_external_names`, and `struct` the function
    # there. The only folder of a namespace there is the namespace.
    assert [link and (link.get("refuri") or link.get("refid")) for link in links] == [
        SITE + "mat/ref/%40Tank/Tank.m.html",
        None,
        SITE + "mat/ref/util/scale.m.html",
        None,
        None,
        SITE + "mat/name/struct.html",
        SITE + "mat/ref/a/%2Bq/index.html",
        f"{member}.Tank",
        "mat-/Hue.m.Tank",
    ]
    # A type is a class, there too.
    (field,) = page.findall(nodes.field_body)
    assert field.next_node(nodes.reference) is None
    # The :external: role leaves the member there to intersphinx, which finds no class.
    warnings = re.sub(r"\x1b\[[0-9;]*m", "", app.warning.getvalue()).splitlines()
    assert {line.partition("WARNING: ")[2] for line in warnings} == {
        "mat:class reference target not found: Valve [ref.class]",
        "external mat:class reference target not found: handle [ref.class]",
    }


def test_a_parallel_build_links_as_a_serial_one(make_app, tmp_path):
    serial = links_of(build_with_inventory(make_app, tmp_path / "serial"))
    parallel = links_of(build_with_inventory(make_app, tmp_path / "parallel", 2))
    assert parallel == serial
