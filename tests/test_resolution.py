"""``resolution``: the lookup order and the invariants of its spec, ``resolution.md``.

One made-up project, with ``.m`` files and gadget files of the made-up file
type of the test suite (`toy_file_type.Toy`, member separator ``/``), gives
three tables: the project's, whose files have the member separator of their file
type; that of the objects its pages describe, whose members are rows; and that
of its inventory, without a search path, where only the object that a MATLAB
name finds has the name.

What MATLAB does is recorded in ``tests/matlab_runs/``: the order of the current
folder and the path in ``matlab-checks-22.md``; a ``+``, ``@`` or private folder
as the current one, and names in another letter case, in ``matlab-checks-6.md``;
superclasses in ``matlab-checks-5.md``; two files of one name in
``matlab-checks-9.md`` and ``matlab-checks-10.md``; a class and a namespace of
one name in ``matlab-checks-20.md``.
"""

import unicodedata
from dataclasses import replace

import pytest
from toy_file_type import GADGET, PART, Toy

from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    EVENT,
    FOLDER,
    FUNCTION,
    METHOD,
    NAMESPACE,
    SCRIPT,
    STATIC_METHOD,
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    PathReference,
    ReferenceSyntax,
    name_reference,
    parse_reference,
)
from sphinxcontrib.matlab.resolution import (
    ANY_ROLE,
    Context,
    Entry,
    Found,
    InheritedMember,
    MemberKeys,
    NameTable,
    NotFound,
    find_file,
    name_first,
    near_folder,
    near_miss,
    off_path,
    off_path_class,
    resolve,
    role_accepts,
    shadowed,
)

SYNTAX = ReferenceSyntax(
    ((".m", "."), (".mlapp", "."), *((extension, "/") for extension in Toy.extensions))
)
OBJECT_TYPES = (FUNCTION, CLASS, SCRIPT, METHOD, STATIC_METHOD, ATTRIBUTE, EVENT)
OBJECT_TYPES += (FOLDER, NAMESPACE, GADGET, PART)


def ref(text):
    """Return the reference of a text; a reference stays as it is."""
    if isinstance(text, PathReference):
        return text
    reference = parse_reference(text, SYNTAX)
    assert reference is not None, text
    return reference


# Two references that are not made by parsing: the file Odd.m.m, whose text
# parses as the method m of Odd.m (CHF-19), and an object without a file.
ODD_FILE = ROOT.with_file("Odd.m.m")
WRITTEN = name_reference("written")
assert WRITTEN is not None


# The files and folders of the project: reference, MATLAB name, object type.
FILES = [
    ("/", None, FOLDER),
    ("/f.m", "f", FUNCTION),
    ("/C.m", "C", CLASS),
    ("/App.m", "App", CLASS),
    ("/Box.m", "Box", CLASS),
    ("/thing.m", "thing", FUNCTION),
    ("/thing.toy", "thing", GADGET),
    ("/gizmo.toy", "gizmo", GADGET),
    ("/notes.m", "notes", FUNCTION),
    ("/notes.toy", "notes", None),
    ("/Odd.m", "Odd", CLASS),
    (ODD_FILE, None, None),
    ("/Café.m", "Café", FUNCTION),
    ("/private/", None, FOLDER),
    ("/private/helper.m", "helper", FUNCTION),
    ("/private/p.m", "p", FUNCTION),
    ("/+p/", "p", FOLDER),
    ("/+p/p.m", "p.p", CLASS),
    ("/alpha/", None, FOLDER),
    ("/alpha/g.m", "g", FUNCTION),
    ("/alpha/sub/", None, FOLDER),
    ("/alpha/private/", None, FOLDER),
    ("/alpha/private/g.m", "g", FUNCTION),
    ("/util/", None, FOLDER),
    ("/+pkg/", "pkg", FOLDER),
    ("/+pkg/App.m", "pkg.App", CLASS),
    ("/+Box/", "Box", FOLDER),
    ("/+Box/Lid.m", "Box.Lid", CLASS),
    ("/lib/", None, FOLDER),
    # A + folder in a private folder is no folder of a namespace.
    ("/lib/private/", None, FOLDER),
    ("/lib/private/+pkg/", None, FOLDER),
    ("/lib/+pkg/", "pkg", FOLDER),
    ("/lib/+pkg/tool.m", "pkg.tool", FUNCTION),
    ("/@EdgeBox/", None, FOLDER),
    ("/@EdgeBox/EdgeBox.m", "EdgeBox", CLASS),
    ("/@EdgeBox/private/", None, FOLDER),
    # A property and a method file of one name; in +Duo/ a function too.
    ("/@Pair/", None, FOLDER),
    ("/@Pair/Pair.m", "Pair", CLASS),
    ("/@Duo/", None, FOLDER),
    ("/@Duo/Duo.m", "Duo", CLASS),
    ("/+Duo/", "Duo", FOLDER),
    ("/+Duo/area.m", "Duo.area", FUNCTION),
    ("/@EdgeBox/private/edge.m", "edge", FUNCTION),
    # Class folders: one without a class, one of an app, one in a namespace.
    ("/@Bare/", None, FOLDER),
    ("/@Bare/Bare.m", None, FUNCTION),
    ("/@Vi/", None, FOLDER),
    ("/@Vi/Vi.toy", "Vi", GADGET),
    ("/lib/+pkg/@Deep/", None, FOLDER),
    ("/lib/+pkg/@Deep/Deep.m", "pkg.Deep", CLASS),
    # Names with white space and other characters, written as they are on disk.
    ("/ leading space/", None, FOLDER),
    ("/ leading space/test.m", "test", FUNCTION),
    ("/leading space/", None, FOLDER),
    ("/leading space/test.m", "test", FUNCTION),
    ("/two  spaces/", None, FOLDER),
    ("/two  spaces/test.m", "test", FUNCTION),
    ("/two\u00a0spaces/", None, FOLDER),
    ("/two\u00a0spaces/test.m", "test", FUNCTION),
    ("/two spaces/", None, FOLDER),
    ("/two spaces/test.m", "test", FUNCTION),
    ("/old (copy)/", None, FOLDER),
    ("/old (copy)/test.m", "test", FUNCTION),
    ('/say "hi".m', None, SCRIPT),
    # A plain folder below a private one that the search path has.
    ("/private/x/", None, FOLDER),
    ("/private/x/ax.m", "ax", FUNCTION),
    # Off the path.
    ("/off/", None, FOLDER),
    ("/off/f.m", "f", FUNCTION),
    ("/off/only.m", "only", CLASS),
    ("/off/+pkg/", "pkg", FOLDER),
    ("/off/+pkg/late.m", "pkg.late", FUNCTION),
    # The namespace objects, wherever their folders are.
    ("/+pkg", "pkg", NAMESPACE),
    ("/+p", "p", NAMESPACE),
    ("/+Box", "Box", NAMESPACE),
    ("/+Duo", "Duo", NAMESPACE),
]

SEARCH_PATH = (
    "/",
    "/alpha/",
    "/lib/",
    "/two spaces/",
    "/old (copy)/",
    "/private/x/",
)

#: The members of the files whose members are known.
MEMBERS = {
    "/C.m": {"area", "size", "C"},
    "/App.m": {"area"},
    "/+pkg/App.m": {"run"},
    "/Box.m": {"Box", "open"},
    "/Odd.m": {"m"},
    "/@EdgeBox/EdgeBox.m": {"open"},
    "/@Pair/Pair.m": {"area"},
    "/@Duo/Duo.m": {"area"},
    "/f.m": set(),
}

# What the pages describe beyond the files: members, and an object without a file.
DESCRIBED = [
    ("/C.m.area", "C.area", METHOD),
    ("/App.m.area", "App.area", ATTRIBUTE),
    ("/Box.m.Box", "Box.Box", METHOD),
    ("/Box.m.open", "Box.open", METHOD),
    ("/Odd.m.m", "/Odd.m", METHOD),
    ("/@EdgeBox/EdgeBox.m.open", "EdgeBox.open", METHOD),
    ("/@Pair/Pair.m.area", None, ATTRIBUTE),
    ("/@Pair/area.m", "Pair.area", METHOD),
    ("/gizmo.toy/Group/Gain", "gizmo/Group/Gain", PART),
    ("/private/helper.m.run", "helper.run", METHOD),
]


def _separator(text, object_type):
    reference = ref(text)
    if reference.file is None or object_type is None:
        return ""
    return SYNTAX.separator(reference.extension or "")


#: The path of a method file, which names the member of its class.
METHODS = {ref("/@EdgeBox/open.m"): ref("/@EdgeBox/EdgeBox.m.open")}
#: The method file beside each property of its name; its path is the method's.
BESIDE = {
    ref(f"/@{name}/{name}.m.area"): ref(f"/@{name}/area.m") for name in ("Pair", "Duo")
}
METHODS |= {file: file for file in BESIDE.values()}


def _entry(text, name, object_type):
    # As an app comes before a .m file.
    precedence = 1 if ref(text).extension == ".toy" else 0
    separator = _separator(text, object_type)
    return Entry(ref(text), name, object_type, separator, precedence)


PROJECT = NameTable(
    (_entry(*row) for row in FILES),
    SYNTAX,
    METHODS,
    [ref(folder) for folder in SEARCH_PATH],
    BESIDE,
)


PAGES = NameTable(
    [
        *(replace(entry, member_separator="") for entry in PROJECT),
        Entry(WRITTEN, "written", FUNCTION, by_hand=True),
        Entry(WRITTEN.with_member("run", "."), "written.run", METHOD, by_hand=True),
        *(Entry(ref(text), name, object_type) for text, name, object_type in DESCRIBED),
    ],
    SYNTAX,
    METHODS,
    [ref(folder) for folder in SEARCH_PATH],
    BESIDE,
)


def _in_inventory(entry):
    """Return the row of another project: a name only where it finds the object."""
    found = resolve(PAGES, entry.matlab_name or "", Context())
    if not isinstance(found, Found) or found.entry != entry:
        entry = replace(entry, matlab_name=None)
    return entry


INVENTORY = NameTable(map(_in_inventory, PAGES), SYNTAX)


def outcome(result):
    """Write a result short: ``row [member]``, ``-``, ``- other``, ``-? lacking``.

    The method of a method file beside a property is ``row [member: method file]``,
    and an inherited member ``row [member: where it is declared]``.
    """
    if isinstance(result, Found):
        if result.placed is not None:
            assert result.reference == result.placed
            return f"{result.entry.reference} [{result.member}: {result.reference}]"
        if result.inherited is not None:
            declared = result.inherited.declared
            return f"{result.entry.reference} [{result.member}: {declared}]"
        text = str(result.entry.reference)
        return text if result.member is None else f"{text} [{result.member}]"
    if result.lacking is not None:
        return f"-? {outcome(result.lacking)}"
    return "-" if result.other is None else f"- {outcome(result.other)}"


def members(file):
    return MEMBERS.get(str(file))


def accepts(role):
    return role_accepts(role, OBJECT_TYPES)


#: What ``Sub`` inherits: `drain`, and of three names a property, a method or both.
SUB = MemberKeys(
    frozenset({"size", "area", "run"}),
    properties={
        "level": InheritedMember(ref("/Prop.m.level")),
        "run": InheritedMember(ref("/Prop.m.run"), beside=True),
    },
    others={
        "drain": InheritedMember(ref("/Tank.m.drain")),
        "fill": InheritedMember(ref("/Tank.m.fill")),
        "level": InheritedMember(ref("/Meth.m.level"), beside=True),
        "area": InheritedMember(ref("/Meth.m.area"), beside=True),
    },
)
WITH_SUB = NameTable(
    [
        _entry("/Sub.m", "Sub", CLASS),
        *(_entry(f"/{name}.m", name, FUNCTION) for name in ("drain", "level", "area")),
        _entry("/@Pair/Pair.m", "Pair", CLASS),
    ],
    SYNTAX,
    METHODS,
    [ROOT],
    BESIDE,
)


def sub_members(file):
    return SUB if file == ref("/Sub.m") else MemberKeys(frozenset({"area"}))


# Each row: a key, whether the method is asked for, the member's path in the
# class that declares it, `None` for the class's own, and the path of what is found.
SUB_KEYS = [
    ("size", False, None, "/Sub.m.size"),
    ("size", True, None, "/Sub.m.size"),
    ("drain", False, "/Tank.m.drain", "/Sub.m.drain"),
    ("drain", True, "/Tank.m.drain", "/Sub.m.drain"),
    # Both are inherited: the property has the path.
    ("level", False, "/Prop.m.level", "/Sub.m.level"),
    ("level", True, "/Meth.m.level", "/Meth.m.level"),
    # The class's own property, and an inherited method.
    ("area", False, None, "/Sub.m.area"),
    ("area", True, "/Meth.m.area", "/Meth.m.area"),
    # The class's own method, and an inherited property.
    ("run", False, "/Prop.m.run", "/Prop.m.run"),
    ("run", True, None, "/Sub.m.run"),
]


@pytest.mark.parametrize(("key", "method", "declared", "reference"), SUB_KEYS)
def test_an_inherited_member_is_found_by_name_and_in_its_class(
    key, method, declared, reference
):
    """tests/matlab_runs/matlab-checks-24.md, sections 4 and 5."""
    inherited = SUB.inherited(key, method=method)
    assert (inherited and inherited.declared) == (declared and ref(declared))
    accepted = accepts("meth" if method else "attr")
    in_sub = Context(current_class=ref("/Sub.m"), accepts=accepted)
    # In the class `drain` is the member, not the function.
    for text, context in ((f"Sub.{key}", Context(accepts=accepted)), (key, in_sub)):
        found = resolve(WITH_SUB, text, context, sub_members)
        assert isinstance(found, Found)
        assert (found.entry.reference, found.member) == (ref("/Sub.m"), key)
        assert found.inherited == inherited
        assert found.reference == ref(reference)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("drain", "/drain.m"),
        # Both a property and a method, and both are inherited.
        ("level", "/level.m"),
        # The class declares the member itself, also beside an inherited method.
        ("area", "- /Sub.m [area]"),
        ("size", "- /Sub.m [size]"),
        # Nothing else has the name.
        ("fill", "- /Sub.m [fill: /Tank.m.fill]"),
        # With its class a name keeps the member.
        ("Sub.drain", "- /Sub.m [drain: /Tank.m.drain]"),
        ("/Sub.m.drain", "- /Sub.m [drain: /Tank.m.drain]"),
    ],
)
def test_an_inherited_member_hides_nothing_from_a_role_without_members(text, expected):
    """A directive of functions, say, in the content of `Sub`."""
    context = Context(current_class=ref("/Sub.m"), accepts=accepts("func"))
    assert outcome(resolve(WITH_SUB, text, context, sub_members)) == expected


@pytest.mark.parametrize("role", ["attr", "meth", None])
@pytest.mark.parametrize(
    ("text", "declared"),
    [
        ("/Sub.m.size", None),
        ("/Sub.m.drain", "/Tank.m.drain"),
        ("/Sub.m.level", "/Prop.m.level"),
        ("/Sub.m.area", None),
        ("/Sub.m.run", None),
        # A method file beside a property of its name is the class's own method.
        ("/@Pair/area.m", None),
    ],
)
def test_a_path_finds_the_member_that_has_it_whatever_the_role(text, declared, role):
    context = Context(accepts=None if role is None else accepts(role))
    found = resolve(WITH_SUB, text, context, sub_members)
    assert isinstance(found, Found)
    assert found.reference == ref(text)
    assert (found.inherited and found.inherited.declared) == (
        declared and ref(declared)
    )


def test_the_member_keys_are_a_collection_of_the_keys():
    keys = MemberKeys(frozenset({"level"}))
    assert ("level" in keys, "Base" in keys, [*keys], len(keys)) == (
        True,
        False,
        ["level"],
        1,
    )


NONE = Context()
AT_ROOT = Context(current_folder=ROOT)
IN_ALPHA = Context(current_folder=ref("/alpha/"))
IN_PRIVATE = Context(current_folder=ref("/alpha/private/"))
IN_EDGEBOX = Context(current_folder=ref("/@EdgeBox/"))
IN_PKG = Context(namespace="pkg")
IN_C = Context(current_class=ref("/C.m"))
IN_PAIR = Context(current_class=ref("/@Pair/Pair.m"))
IN_OFF = Context(current_folder=ref("/off/"), own_folder=ref("/off/"))

IN_LIB = Context(current_folder=ref("/lib/"))

PAIR_METHOD = "/@Pair/Pair.m [area: /@Pair/area.m]"

# text, context, what it finds in the project
LOOKUPS = [
    # A path from the root, whatever the context.
    ("/f.m", IN_ALPHA, "/f.m"),
    ("/", IN_ALPHA, "/"),
    ("/+pkg/App.m", IN_PKG, "/+pkg/App.m"),
    ("/g.m", IN_ALPHA, "-"),
    # A path from the current folder, or from the root when there is none.
    ("./g.m", IN_ALPHA, "/alpha/g.m"),
    ("./", IN_ALPHA, "/alpha/"),
    ("./sub/", IN_ALPHA, "/alpha/sub/"),
    ("../f.m", IN_ALPHA, "/f.m"),
    ("../g.m", IN_PRIVATE, "/alpha/g.m"),
    ("../../../g.m", IN_PRIVATE, "-"),
    ("./C.m.area", AT_ROOT, "/C.m [area]"),
    ("./open.m", IN_EDGEBOX, "/@EdgeBox/EdgeBox.m [open]"),
    # In the text of a file, from its own folder.
    ("./g.m", replace(IN_LIB, own_folder=ref("/alpha/")), "/alpha/g.m"),
    # No path names the class that declares an inherited member.
    ("/C.m.area@App", NONE, "-? /C.m [area@App]"),
    ("./+pkg", AT_ROOT, "-"),
    ("sub", IN_ALPHA, "-"),
    (".", IN_ALPHA, "-"),
    ("..", IN_ALPHA, "-"),
    # Step 2.1: a member of the current class.
    ("area", IN_C, "/C.m [area]"),
    ("f", replace(IN_C, current_folder=ref("/off/")), "/off/f.m"),
    ("f", Context(current_class=WRITTEN), "/f.m"),
    # The class before its constructor, but where no class is looked for.
    ("C", replace(IN_C, accepts=accepts("class")), "/C.m"),
    ("C", replace(IN_C, accepts=accepts("meth")), "/C.m [C]"),
    ("C", IN_C, "/C.m [C]"),
    # A property and a method file of one name: the method, but for a role that
    # takes properties and no methods (tests/matlab_runs/matlab-checks-24.md).
    ("area", IN_PAIR, PAIR_METHOD),
    ("area", replace(IN_PAIR, accepts=accepts("attr")), "/@Pair/Pair.m [area]"),
    ("area", Context(namespace="Duo"), "/+Duo/area.m"),
    ("./area.m", Context(current_folder=ref("/@Pair/")), PAIR_METHOD),
    # Step 2.2: names in the namespace, before the current folder.
    ("App", IN_PKG, "/+pkg/App.m"),
    ("App", replace(IN_PKG, current_folder=ROOT), "/+pkg/App.m"),
    # The file is chosen before its member: /App.m has the member.
    ("App.area", IN_PKG, "-? /+pkg/App.m [area]"),
    ("tool", IN_PKG, "/lib/+pkg/tool.m"),
    ("Deep", IN_PKG, "/lib/+pkg/@Deep/Deep.m"),
    ("late", IN_PKG, "-"),
    ("late", replace(IN_PKG, current_folder=ref("/off/")), "/off/+pkg/late.m"),
    # A name that starts with the first part of the current namespace is written in
    # full: tests/matlab_runs/matlab-checks-20.md, section 1.
    ("Box", Context(namespace="Box"), "/Box.m"),
    ("Box", Context(namespace="Box.sub"), "/Box.m"),
    ("Box.Lid", Context(namespace="Box"), "/+Box/Lid.m"),
    ("Box.open", Context(namespace="Box"), "/Box.m [open]"),
    ("pkg", IN_PKG, "/+pkg"),
    # The namespace of a name comes before a class of that name in it.
    ("p", Context(namespace="p"), "/+p"),
    ("p", Context(namespace="p", accepts=accepts("class")), "- /+p"),
    ("p.p", Context(namespace="p"), "/+p/p.m"),
    ("Lid", Context(namespace="Box"), "/+Box/Lid.m"),
    ("open", Context(namespace="Box"), "/Box.m [open]"),
    ("run", Context(namespace="helper"), "-"),
    # A member that the class of the namespace lacks says nothing about the text.
    ("nope", Context(namespace="Box"), "-"),
    # Step 2.3: the private folder beside the text (CH-NAMES-05, CH-ANCHORS-06).
    ("g", IN_ALPHA, "/alpha/private/g.m"),
    ("g", replace(IN_ALPHA, namespace="pkg"), "/alpha/private/g.m"),
    ("g", IN_PRIVATE, "/alpha/private/g.m"),
    ("g", replace(IN_LIB, own_folder=ref("/alpha/")), "/alpha/private/g.m"),
    ("helper", AT_ROOT, "/private/helper.m"),
    ("p", AT_ROOT, "/private/p.m"),
    ("helper", IN_ALPHA, "-"),
    ("edge", AT_ROOT, "-"),
    ("edge", IN_EDGEBOX, "/@EdgeBox/private/edge.m"),
    # Step 2.4: the current folder, with its + and @ folders.
    ("f", IN_OFF, "/off/f.m"),
    ("only", IN_OFF, "/off/only.m"),
    ("only.x", IN_OFF, "/off/only.m [x]"),
    ("pkg.late", IN_OFF, "/off/+pkg/late.m"),
    ("pkg.late", Context(current_folder=ref("/off/+pkg/")), "/off/+pkg/late.m"),
    ("f", Context(current_folder=ref("/off/+pkg/")), "/off/f.m"),
    # A private folder as the current folder has only its own files.
    ("f", Context(current_folder=ref("/off/private/")), "/f.m"),
    # Steps 2.5 and 2.7: the folders before and after the search path.
    ("f", Context(top=(ref("/off/"),)), "/off/f.m"),
    ("f", Context(bottom=(ref("/off/"),)), "/f.m"),
    ("only", Context(bottom=(ref("/off/"),)), "/off/only.m"),
    ("test", Context(top=(ref("/old (copy)/"), ref("/off/"))), "/old (copy)/test.m"),
    ("f", replace(AT_ROOT, top=(ref("/off/"),)), "/f.m"),
    ("written", AT_ROOT, "written"),
]

# text, the object types taken, what it finds in the project, in its inventory
ANYWHERE = [
    ("/f.m", None, "/f.m", "/f.m"),
    ("/", None, "/", "/"),
    ("/Café.m", None, "/Café.m", "/Café.m"),
    (unicodedata.normalize("NFD", "/Café.m"), None, "/Café.m", "/Café.m"),
    ("/alpha/", None, "/alpha/", "/alpha/"),
    ("/nope/", None, "-", "-"),
    ("./g.m", None, "-", "-"),
    ("./f.m", None, "/f.m", "/f.m"),
    ("../f.m", None, "-", "-"),
    # A member: the project goes into its file, the inventory has a row.
    ("/C.m.area", None, "/C.m [area]", "/C.m.area"),
    ("/C.m.size", None, "/C.m [size]", "-"),
    ("/C.m.nope", None, "-? /C.m [nope]", "-"),
    ("/gizmo.toy/Group/Gain", None, "/gizmo.toy [Group/Gain]", "/gizmo.toy/Group/Gain"),
    ("/Nope.m.x", None, "-", "-"),
    # A method file is another path of its method, a member of the class's file.
    ("/@EdgeBox/open.m", None, "/@EdgeBox/EdgeBox.m [open]", "-"),
    # Beside a property of its name the method keeps that path.
    ("/@Pair/area.m", None, PAIR_METHOD, "/@Pair/area.m"),
    ("/@Pair/area.m", "meth", PAIR_METHOD, "/@Pair/area.m"),
    ("/@Pair/Pair.m.area", None, "/@Pair/Pair.m [area]", "/@Pair/Pair.m.area"),
    ("/@Pair/Pair.m.area", "attr", "/@Pair/Pair.m [area]", "/@Pair/Pair.m.area"),
    ("Pair.area", None, PAIR_METHOD, "/@Pair/area.m"),
    ("Pair.area", "meth", PAIR_METHOD, "/@Pair/area.m"),
    ("Pair.area", "attr", "/@Pair/Pair.m [area]", "- /@Pair/area.m"),
    # A function of the namespace has the name, as in MATLAB.
    ("Duo.area", None, "/+Duo/area.m", "/+Duo/area.m"),
    ("Duo.area", "attr", "- /+Duo/area.m", "- /+Duo/area.m"),
    ("/@Duo/area.m", None, "/@Duo/Duo.m [area: /@Duo/area.m]", "-"),
    # CHF-19: the text finds the method m of Odd.m, never the file Odd.m.m.
    ("/Odd.m.m", None, "/Odd.m [m]", "/Odd.m.m"),
    # A path without its extension is not found (CH-NAMES-07).
    ("/alpha/g", None, "-", "-"),
    ("/alpha", None, "-", "-"),
    # A namespace object is written by its MATLAB name; the folder has its own path.
    ("/+pkg", None, "-", "-"),
    ("/+pkg/", None, "/+pkg/", "/+pkg/"),
    # A text that starts otherwise is a MATLAB name, never a path.
    ("f.m", None, "-? /f.m [m]", "-"),
    ("alpha/g.m", None, "-", "-"),
    ("alpha/", None, "-", "-"),
    ("util", None, "-", "-"),
    ("+pkg", None, "-", "-"),
    # A MATLAB name, split into a member: the first folder of the search path.
    ("f", None, "/f.m", "/f.m"),
    ("g", None, "/alpha/g.m", "/alpha/g.m"),
    ("test", None, "/two spaces/test.m", "/two spaces/test.m"),
    ("App", None, "/App.m", "/App.m"),
    ("pkg.App", None, "/+pkg/App.m", "/+pkg/App.m"),
    ("EdgeBox", None, "/@EdgeBox/EdgeBox.m", "/@EdgeBox/EdgeBox.m"),
    ("C.area", None, "/C.m [area]", "/C.m.area"),
    ("C.size", None, "/C.m [size]", "-"),
    ("C.nope", None, "-? /C.m [nope]", "-"),
    ("Box.Lid.open", None, "/+Box/Lid.m [open]", "-"),
    ("gizmo/Group/Gain", None, "/gizmo.toy [Group/Gain]", "/gizmo.toy/Group/Gain"),
    ("gizmo.Gain", None, "-", "-"),
    ("C.x/", None, "-", "-"),
    # The precedence of the file type, in one folder.
    ("thing", None, "/thing.toy", "/thing.toy"),
    ("notes", None, "/notes.toy", "/notes.toy"),
    # Private, off the path, and below a private folder but on the path.
    ("helper", None, "-", "-"),
    ("helper.run", None, "-", "-"),
    ("edge", None, "-", "-"),
    ("only", None, "-", "-"),
    ("pkg.late", None, "-", "-"),
    ("ax", None, "/private/x/ax.m", "/private/x/ax.m"),
    # A namespace is its namespace object, and a class of its name comes first.
    ("pkg", None, "/+pkg", "/+pkg"),
    ("Box", None, "/Box.m", "/Box.m"),
    ("Box", "namespace", "/+Box", "- /Box.m"),
    # An object without a file.
    ("written", None, "written", "written"),
    ("written.run", None, "written.run", "written.run"),
    ("/written", None, "-", "-"),
    # No suffix step (CHF-71): a member key alone finds no member.
    ("area", None, "-", "-"),
    # The text: outer white space, one (), an empty text (CH-REFS-05).
    ("  f()  ", None, "/f.m", "/f.m"),
    ("  /f.m()  ", None, "/f.m", "/f.m"),
    ("f()()", None, "-", "-"),
    ("()", None, "-", "-"),
    ("", None, "-", "-"),
    ("nothing", None, "-", "-"),
    ("F", None, "-", "-"),
    # White space inside a path belongs to a name; quotes are characters of one.
    ("/ leading space/test.m", None, *2 * ("/ leading space/test.m",)),
    ("/leading space/test.m", None, *2 * ("/leading space/test.m",)),
    ("/two  spaces/test.m", None, *2 * ("/two  spaces/test.m",)),
    ("/two\u00a0spaces/test.m", None, *2 * ("/two\u00a0spaces/test.m",)),
    ("/two spaces/test.m", None, *2 * ("/two spaces/test.m",)),
    ('/say "hi".m', None, *2 * ('/say "hi".m',)),
    ("/old (copy)/test.m", None, *2 * ("/old (copy)/test.m",)),
    ('"/f.m"', None, "-", "-"),
    ('"f"', None, "-", "-"),
    # The types do not choose: what the text means is in NotFound.other (CHF-12).
    ("thing", "func", "- /thing.toy", "- /thing.toy"),
    ("thing", "gadget", "/thing.toy", "/thing.toy"),
    ("notes", "gadget", "- /notes.toy", "- /notes.toy"),
    ("f", "class", "- /f.m", "- /f.m"),
    ("f", "const", "- /f.m", "- /f.m"),
    ("/f.m", "class", "- /f.m", "- /f.m"),
    ("/f.m", "meth", "- /f.m", "- /f.m"),
    ("C.area", "meth", "/C.m [area]", "/C.m.area"),
    ("/C.m.area", "meth", "/C.m [area]", "/C.m.area"),
    ("/C.m.area", "class", "- /C.m [area]", "- /C.m.area"),
    ("C.area", "attr", "/C.m [area]", "- /C.m.area"),
    ("Box.Lid", "meth", *2 * ("- /+Box/Lid.m",)),
    ("pkg", "folder", *2 * ("- /+pkg",)),
    ("pkg", "namespace", *2 * ("/+pkg",)),
    ("nothing", "func", "-", "-"),
]


@pytest.mark.parametrize(("text", "context", "project"), LOOKUPS)
def test_the_lookup_order(text, context, project):
    hand = [entry for entry in PAGES if entry.by_hand]
    path = [ref(folder) for folder in SEARCH_PATH]
    table = NameTable([*PROJECT, *hand], SYNTAX, METHODS, path, BESIDE)
    assert outcome(resolve(table, text, context, members)) == project


@pytest.mark.parametrize(("text", "role", "project", "inventory"), ANYWHERE)
def test_the_lookup_from_anywhere_and_from_another_project(
    text, role, project, inventory
):
    context = Context(accepts=None if role is None else accepts(role))
    test_the_lookup_order(text, context, project)
    assert outcome(resolve(INVENTORY, text, context)) == inventory


# --- What MATLAB runs ---------------------------------------------------------


def files(*texts, path):
    """Return the table of a project with these files, and their namespaces.

    A file whose name starts with a capital letter is a class with the members
    ``f``, ``K``, ``sub`` and ``own``.
    """
    rows = {}
    for text in texts:
        file = ref(text)
        stem = file.stem or ""
        name = ".".join(
            [folder[1:] for folder in file.folders if folder[0] == "+"] + [stem]
        )
        object_type = CLASS if stem[0].isupper() else FUNCTION
        rows[file] = Entry(file, name, object_type, ".", file.extension == ".mlapp")
        spaces = name.split(".")[:-1]
        for end in range(1, len(spaces) + 1):
            name = ".".join(spaces[:end])
            namespace = ROOT
            for space in spaces[:end]:
                namespace = namespace.with_folder(f"+{space}")
            namespace = replace(namespace, namespace=True)
            rows[namespace] = Entry(namespace, name, NAMESPACE)
    return NameTable(rows.values(), SYNTAX, None, [ref(folder) for folder in path])


def class_members(file):
    return {"f", "K", "sub", "own"} if file.stem[0].isupper() else set()


# The example of the search path: a text, where it stands, what it finds.
EXAMPLE = files(
    "/+geom/Circle.m",
    "/+geom/scale.m",
    "/tools/scale.m",
    "/lib/scale.m",
    "/tools/private/fit.m",
    "/examples/scale.m",
    "/examples/demo.m",
    path=["/", "/tools/", "/lib/"],
)
EXAMPLES = ref("/examples/")


@pytest.mark.parametrize(
    ("text", "context", "finds"),
    [
        ("own", Context(current_class=ref("/+geom/Circle.m")), "/+geom/Circle.m [own]"),
        ("scale", Context(namespace="geom"), "/+geom/scale.m"),
        ("scale", Context(current_folder=ref("/lib/")), "/lib/scale.m"),
        # The help text of /lib/scale.m, and of /examples/demo.m.
        ("scale", Context(own_folder=ref("/lib/")), "/tools/scale.m"),
        (
            "scale",
            Context(current_folder=EXAMPLES, own_folder=EXAMPLES),
            "/examples/scale.m",
        ),
        ("scale", NONE, "/tools/scale.m"),
        ("fit", Context(current_folder=ref("/tools/")), "/tools/private/fit.m"),
        ("fit", NONE, "-"),
        ("demo", NONE, "-"),
        ("geom", NONE, "/+geom"),
    ],
)
def test_the_example_of_the_search_path(text, context, finds):
    assert outcome(resolve(EXAMPLE, text, context, class_members)) == finds
    if finds == "-":
        near = near_miss(EXAMPLE, text, context)
        assert near is not None and near.reason == NOT_BY_NAME
        assert near.instead in {("/tools/private/fit.m",), ("/examples/demo.m",)}


@pytest.mark.parametrize("path", [("/one/", "/two/"), ("/two/", "/one/")])
@pytest.mark.parametrize("folder", ["/one/", "/two/"])
@pytest.mark.parametrize(
    ("text", "role", "finds"),
    [
        ("Cls", None, "/one/Cls.m"),
        ("Cls", "class", "/one/Cls.m"),
        ("Cls", "namespace", "/+Cls"),
        ("Cls.f", None, "{}+Cls/f.m"),
        ("Cls.f", "meth", "- {}+Cls/f.m"),
        ("Cls.f", "attr", "- {}+Cls/f.m"),
        ("Cls.K", None, "{}+Cls/K.m"),
        ("Cls.own", None, "/one/Cls.m [own]"),
        ("Cls.sub", None, "/one/Cls.m [sub]"),
        ("Cls.sub", "namespace", "/+Cls/+sub"),
        ("Cls.sub.x", None, "{}+Cls/+sub/x.m"),
        ("/one/Cls.m.f", None, "/one/Cls.m [f]"),
    ],
)
def test_a_class_and_a_namespace_of_one_name(text, role, finds, folder, path):
    """``tests/matlab_runs/matlab-checks-20.md``, sections 1 and 2."""
    inside = ("+Cls/f.m", "+Cls/K.m", "+Cls/+sub/x.m")
    table = files("/one/Cls.m", *(folder + each for each in inside), path=path)
    context = Context(accepts=None if role is None else accepts(role))
    found = resolve(table, text, context, class_members)
    assert outcome(found) == finds.format(folder)


@pytest.mark.parametrize(
    ("texts", "others"),
    [
        # matlab-checks-9.md, section 1, and matlab-checks-10.md, section 1.
        (("/f.mlapp", "/f.m", "/@f/f.mlapp", "/@f/f.m"), 3),
        (("/f.m", "/@f/f.mlapp", "/@f/f.m"), 2),
        (("/@f/f.mlapp", "/@f/f.m"), 1),
        # The folder comes first, whatever the file type.
        (("/@f/f.m", "/lib/f.mlapp"), 1),
        # A private file shadows none.
        (("/lib/f.m", "/private/f.m"), 0),
    ],
)
def test_the_precedence_of_the_files_of_one_name(texts, others):
    """The first wins, and shadows this many of those that follow."""
    for order in (texts, texts[::-1]):
        table = files(*order, path=["/", "/lib/"])
        found = resolve(table, "f", NONE)
        assert outcome(found) == texts[0]
        assert isinstance(found, Found)
        shown = tuple(str(entry.reference) for entry in shadowed(table, found, NONE))
        assert shown == texts[1 : 1 + others]


def test_the_file_is_chosen_before_its_member():
    """``tests/matlab_runs/matlab-checks-6.md``, section 3."""
    table = files("/a/Near.m", "/b/Near.m", path=["/a/", "/b/"])

    def known(file):
        return {"extra"} if file.folders == ("b",) else {"own"}

    assert outcome(resolve(table, "Near.own", NONE, known)) == "/a/Near.m [own]"
    assert outcome(resolve(table, "Near.extra", NONE, known)) == "-? /a/Near.m [extra]"
    assert near_miss(table, "Near.extra", NONE) is None


@pytest.mark.parametrize(
    ("text", "finds"),
    [
        ("SCALE", "/b/Scale.m"),
        ("scale.OWN", "/b/Scale.m [own]"),
        ("scale.nope", "-? /b/Scale.m [nope]"),
        ("scale.TWO", "-? /b/Scale.m [TWO]"),
        # Two of one folder, one of which has the exact name.
        ("twin", "-"),
        ("q.F", "/a/+q/f.m"),
        # Two such files end the lookup: no member of a class, no later step.
        ("c.LOW", "-"),
        ("pair.OWN", "-"),
        ("pair.nope", "-? /a/Pair.m [nope]"),
        ("HID", "-"),
    ],
)
def test_a_name_without_regard_to_case(text, finds):
    """``tests/matlab_runs/matlab-checks-6.md``, section 4."""
    table = files(
        "/a/Twin.m",
        "/a/twin.m",
        "/b/Scale.m",
        "/c/scale.m",
        "/a/+q/f.m",
        "/a/C.m",
        "/a/+C/Low.m",
        "/a/+C/low.m",
        "/a/Pair.m",
        "/a/pair.m",
        "/a/private/Hid.m",
        "/a/private/hid.m",
        "/b/hid.m",
        path=["/a/", "/b/", "/c/"],
    )
    known = {"own", "two", "Two", "low"}
    context = Context(own_folder=ref("/a/"))
    found = resolve(table, text, context, lambda _: known, fold=True)
    assert outcome(found) == finds


@pytest.mark.parametrize(
    ("name", "context", "finds"),
    [
        ("Near", NONE, "/a/Near.m"),
        ("Near", Context(current_folder=ref("/off/")), "/off/Near.m"),
        ("Near", Context(bottom=(ref("/off/"),)), "/a/Near.m"),
        ("p.Base", NONE, "/a/+p/Base.m"),
        # A full name: neither the namespace nor the private folder counts.
        ("Base", Context(namespace="p", own_folder=ref("/a/")), None),
        ("Hidden", Context(own_folder=ref("/a/")), None),
        # A file that is no class, and one off the path.
        ("fun", NONE, "/a/fun.m"),
        ("Far", NONE, None),
    ],
)
def test_the_file_of_a_superclass(name, context, finds):
    """``tests/matlab_runs/matlab-checks-5.md`` and ``matlab-checks-6.md``."""
    table = files(
        "/a/Near.m",
        "/a/+p/Base.m",
        "/a/private/Hidden.m",
        "/a/fun.m",
        "/b/fun.m",
        "/off/Near.m",
        "/off/Far.m",
        path=["/a/", "/b/"],
    )
    found = find_file(table, name, context)
    assert (found and str(found.reference)) == finds


@pytest.mark.parametrize(
    ("text", "context", "found"),
    [
        ("only", NONE, ["/off/only.m"]),
        ("only.x", NONE, ["/off/only.m.x"]),
        ("only.nope", NONE, []),
        ("late", IN_PKG, ["/off/+pkg/late.m"]),
        ("pkg.late", NONE, ["/off/+pkg/late.m"]),
        # Found, private, a path, and nothing at all.
        ("only", IN_OFF, []),
        ("helper", NONE, []),
        ("/off/only.m", NONE, []),
        ("nothing", NONE, []),
        ("only/x", NONE, []),
        ("", NONE, []),
    ],
)
def test_the_off_path_files_of_a_name(text, context, found):
    def known(file):
        return {"x"} if file.stem == "only" else set()

    result = off_path(PROJECT, text, context, known)
    assert [str(each.reference) for each in (result.found if result else ())] == found


@pytest.mark.parametrize(
    ("text", "fold", "found"),
    [
        ("FAR", True, ["/off/far.m"]),
        ("k.OWN", True, ["/off/K.m.own"]),
        # Two files on the path that differ in case: not only the third has it.
        ("c.LOW", True, []),
        ("c.LOW", False, []),
        ("C.LOW", False, ["/off/+C/LOW.m"]),
        # Two off the path, in one folder and in two.
        ("PAIR", True, []),
        ("pair.OWN", True, []),
        ("APART", True, ["/off/apart.m", "/old/Apart.m"]),
    ],
)
def test_the_off_path_files_of_a_name_without_regard_to_case(text, fold, found):
    table = files(
        "/a/k.m",
        "/a/+C/Low.m",
        "/a/+C/low.m",
        "/off/+C/LOW.m",
        "/off/far.m",
        "/off/K.m",
        "/off/Pair.m",
        "/off/pair.m",
        "/off/apart.m",
        "/old/Apart.m",
        path=["/a/"],
    )

    def known(file):
        return {"own"} if file.stem in {"K", "Pair"} else set()

    result = off_path(table, text, NONE, known, fold=fold)
    assert [str(each.reference) for each in (result.found if result else ())] == found


@pytest.mark.parametrize(
    ("text", "context", "found", "end"),
    [
        ("Far", NONE, ["/off/Far.m"], "bottom"),
        # A class of the name on the path lacks the member: only a folder before
        # it helps, and none is before the current folder.
        ("K.run", NONE, ["/off/K.m.run"], "top"),
        ("K.run", Context(current_folder=ref("/a/")), [], None),
        ("K.run", Context(top=(ref("/old/"),)), ["/off/K.m.run"], "start of top"),
        # An empty reading, or one that no place helps, leaves the next ones.
        ("PAIR", Context(namespace="n"), ["/alt/PaiR.m"], "bottom"),
        ("two.LOW", NONE, ["/alt/two.m.low"], "bottom"),
        # A name in the namespace finds the class there, which lacks the member.
        ("n.L.run", NONE, ["/off/+n/L.m.run"], "top"),
    ],
)
def test_where_the_folder_of_an_off_path_file_must_be_added(text, context, found, end):
    table = files(
        "/a/K.m",
        "/a/+n/L.m",
        "/old/K.m",
        "/off/K.m",
        "/off/Far.m",
        "/off/+n/L.m",
        "/off/+n/Pair.m",
        "/off/+n/pair.m",
        "/off/+two/Low.m",
        "/off/+two/low.m",
        "/alt/PaiR.m",
        "/alt/two.m",
        path=["/a/"],
    )

    def known(file):
        members = {"/off/K.m": "run", "/off/+n/L.m": "run", "/alt/two.m": "low"}
        return {members.get(str(file), "")}

    fold = text.isupper() or text == "two.LOW"
    result = off_path(table, text, context, known, fold=fold)
    given = result and ([str(each.reference) for each in result.found], result.end)
    assert given == ((found, end) if end else None)


@pytest.mark.parametrize(
    ("name", "context", "found"),
    [
        ("Far", NONE, ["/alt/Far.m", "/off/Far.m"]),
        # The private folder counts neither with nor without a current folder.
        ("Far", Context(own_folder=ref("/a/")), ["/alt/Far.m", "/off/Far.m"]),
        ("Far", Context(current_folder=ref("/a/")), ["/alt/Far.m", "/off/Far.m"]),
        # A full name: not the one in the namespace, and no member.
        ("Base", Context(namespace="p"), []),
        ("p.Base", Context(namespace="p"), ["/off/+p/Base.m"]),
        ("Far.own", NONE, []),
        # No class: a function, and a class that a function of its folder hides.
        ("fun", NONE, []),
        ("Two", NONE, []),
        ("nothing", NONE, []),
    ],
)
def test_the_off_path_classes_of_a_superclass(name, context, found):
    table = files(
        "/a/private/Far.m",
        "/off/Far.m",
        "/alt/Far.m",
        "/off/+p/Base.m",
        "/off/fun.m",
        "/off/@Two/Two.m",
        path=["/a/"],
    )
    hiding = Entry(ref("/off/Two.m"), "Two", FUNCTION)
    table = NameTable([*table, hiding], SYNTAX, None, [ref("/a/")])
    result = off_path_class(table, name, context)
    given = [str(each.reference) for each in result.found] if result else []
    assert given == found
    assert result is None or result.end == "bottom"


def test_only_a_searched_folder_makes_a_file_shadow_another():
    table = files("/a/f.m", "/b/f.m", "/off/f.m", path=["/a/", "/b/"])
    for text, context, others in [
        ("f", NONE, ["/b/f.m"]),
        ("f", Context(current_folder=ref("/b/")), ["/a/f.m"]),
        ("f", Context(bottom=(ref("/off/"),)), ["/b/f.m", "/off/f.m"]),
        ("/a/f.m", NONE, []),
    ]:
        found = resolve(table, text, context)
        assert isinstance(found, Found)
        shown = [str(entry.reference) for entry in shadowed(table, found, context)]
        assert shown == others


NO_NAME = (
    "a MATLAB name holds no / and no file extension, and a path starts with /, ./ or "
    "../"
)
IS_FOLDER = "a folder is written as a path that ends in /"
IS_CLASS = "a class folder is documented through its class"
IS_NAMESPACE = "a namespace is written by its MATLAB name"
IS_FILE = "only the path of a folder ends in /"
NOT_BY_NAME = "MATLAB does not find such a file by its name from here"
NO_CLASS_FILE = f"{IS_CLASS}, and the project has no file of this one"
EDGEBOX = ("/@EdgeBox/EdgeBox.m",)

# text, context, the reason, what to write: from the project's rows and from
# those of the pages, where they differ. No reason: no near miss.
NEAR_MISSES = [
    ("/f.m/", NONE, IS_FILE, ("/f.m",)),
    ("/nope.m/", NONE, None, ()),
    # A member, and the file of a method, which has no row among the objects.
    ("/C.m.area/", NONE, IS_FILE, ("/C.m.area",)),
    ("/@EdgeBox/open.m/", NONE, IS_FILE, ("/@EdgeBox/open.m",)),
    ("/@EdgeBox/", NONE, IS_CLASS, EDGEBOX),
    ("/@EdgeBox", NONE, IS_CLASS, EDGEBOX),
    ("/alpha", NONE, IS_FOLDER, ("/alpha/",)),
    ("./sub", IN_ALPHA, IS_FOLDER, ("/alpha/sub/",)),
    ("/+pkg", NONE, IS_NAMESPACE, ("pkg",)),
    ("/+pkg/", NONE, None, ()),
    # Its name finds the class first.
    ("/+Box", NONE, IS_FOLDER, ("/+Box/",)),
    ("/+p", NONE, IS_NAMESPACE, ("p",)),
    # The namespace of a folder that is no row.
    ("/x/+pkg/", NONE, IS_NAMESPACE, ("pkg",)),
    # A + folder of no namespace: its own path, and nothing when it is no row.
    ("/lib/private/+pkg", NONE, IS_FOLDER, ("/lib/private/+pkg/",)),
    ("/x/private/+pkg", NONE, None, ()),
    ("/@EdgeBox/+pkg", NONE, None, ()),
    ("/@EdgeBox/x/+pkg/", NONE, None, ()),
    # A class folder without a class, where the pages have no such folder.
    ("/@Bare/", NONE, NO_CLASS_FILE, ()),
    ("/@Bare", NONE, NO_CLASS_FILE, ()),
    ("@Bare", NONE, NO_CLASS_FILE, ()),
    ("@Bare/", NONE, NO_NAME, ()),
    # A class folder below another folder, and the class of one that is an app.
    ("@Deep/", NONE, NO_NAME, ("/lib/+pkg/@Deep/Deep.m",)),
    ("@Vi", NONE, IS_CLASS, ("/@Vi/Vi.toy",)),
    ("/nope", NONE, None, ()),
    ("../../x", NONE, None, ()),
    # A / or an extension: from the current folder, from the root, anywhere.
    ("g.m", IN_ALPHA, NO_NAME, ("./g.m",)),
    ("sub/", IN_ALPHA, NO_NAME, ("./sub/",)),
    ("f.m", IN_ALPHA, NO_NAME, ("/f.m",)),
    ("f.m()", NONE, NO_NAME, ("/f.m",)),
    ("alpha/g.m", NONE, NO_NAME, ("/alpha/g.m",)),
    ("alpha/g", NONE, NO_NAME, ("/alpha/g.m",)),
    ("g.m", NONE, NO_NAME, ("/alpha/g.m", "/alpha/private/g.m")),
    ("+pkg/tool.m", NONE, NO_NAME, ("/lib/+pkg/tool.m",)),
    ("EdgeBox.m.open", NONE, NO_NAME, ("/@EdgeBox/EdgeBox.m.open",)),
    ("@EdgeBox/", NONE, NO_NAME, EDGEBOX),
    ("C.m.area", NONE, NO_NAME, ("/C.m.area",)),
    # The end of a folder's name is no folder.
    ("kg/tool.m", NONE, NO_NAME, ()),
    ("x/y.m", NONE, NO_NAME, ()),
    ("//f.m", NONE, None, ()),
    # A stem: a private file, and one without a MATLAB name.
    ("edge", AT_ROOT, NOT_BY_NAME, ("/@EdgeBox/private/edge.m",)),
    ('say "hi"', NONE, NOT_BY_NAME, ('/say "hi".m',)),
    # Off the path, by the name and by a member's.
    ("only", NONE, NOT_BY_NAME, ("/off/only.m",)),
    ("pkg.late", NONE, NOT_BY_NAME, ("/off/+pkg/late.m",)),
    ("late", IN_PKG, NOT_BY_NAME, ("/off/+pkg/late.m",)),
    ("open", NONE, None, ()),
    ("alpha", NONE, IS_FOLDER, ("/alpha/",)),
    ("sub", IN_ALPHA, IS_FOLDER, ("/alpha/sub/",)),
    # A folder elsewhere is none.
    ("sub", NONE, None, ()),
    ("C.size", NONE, None, ()),
    ("nothing", NONE, None, ()),
    ("", NONE, None, ()),
]


@pytest.mark.parametrize(("text", "context", "reason", "instead"), NEAR_MISSES)
@pytest.mark.parametrize("table", [PROJECT, PAGES], ids=["project", "pages"])
def test_a_near_miss_names_the_rule_and_what_to_write(
    table, text, context, reason, instead
):
    near = near_miss(table, text, context)
    if reason is None:
        assert near is None
        return
    assert near is not None
    assert (near.reason, near.instead) == (reason, instead)
    written = text.removesuffix("()")
    end = f"; write {' or '.join(instead)}" if instead else ""
    assert near.message == f"{written!r} finds nothing: {reason}{end}"
    # What it says to write is found.
    for each in instead:
        assert not isinstance(resolve(table, each, context), NotFound)


@pytest.mark.parametrize(
    ("text", "context", "instead"),
    [
        ("/+pkg", Context(accepts=frozenset({FOLDER})), ("pkg",)),
        # A folder, and a private file of its name.
        ("sub", IN_ALPHA, ("/util/private/sub.m",)),
        (
            "sub",
            Context(
                current_folder=IN_ALPHA.current_folder, accepts=frozenset({FOLDER})
            ),
            ("/alpha/sub/",),
        ),
    ],
)
def test_what_a_near_miss_says_to_write_depends_on_the_role(text, context, instead):
    rows = [*PAGES, Entry(ref("/util/private/sub.m"), "sub", FUNCTION)]
    near = near_miss(NameTable(rows, SYNTAX), text, context)
    assert near is not None and near.instead == instead


# The path of an object, where the text stands, and what a page writes for it.
NAMES_FIRST = [
    ("/f.m", NONE, "f"),
    ("/+pkg/App.m", NONE, "pkg.App"),
    ("/@EdgeBox/EdgeBox.m", NONE, "EdgeBox"),
    ("/private/x/ax.m", NONE, "ax"),
    ("./f.m", AT_ROOT, "f"),
    # A member goes with its file.
    ("/C.m.area", NONE, "C.area"),
    ("/@EdgeBox/open.m", NONE, "EdgeBox.open"),
    ("/gizmo.toy/Group/Gain", NONE, "gizmo/Group/Gain"),
    ("/C.m.nope", NONE, "/C.m.nope"),
    # Another file has the name: by the search path, by the precedence of the
    # file type, and off the path.
    ("/two  spaces/test.m", NONE, "/two  spaces/test.m"),
    ("/thing.toy", NONE, "thing"),
    ("/thing.m", NONE, "/thing.m"),
    ("/off/f.m", NONE, "/off/f.m"),
    ("/off/only.m", NONE, "/off/only.m"),
    # A private file has a name only for the folder beside it, and hides the file
    # of its name there. So does a name in the namespace of the text.
    ("/alpha/private/g.m", NONE, "/alpha/private/g.m"),
    ("/alpha/private/g.m", IN_ALPHA, "/alpha/private/g.m"),
    ("/alpha/g.m", NONE, "g"),
    ("/alpha/g.m", IN_ALPHA, "/alpha/g.m"),
    ("/App.m", NONE, "App"),
    ("/App.m", IN_PKG, "/App.m"),
    ("/+pkg/App.m", IN_PKG, "pkg.App"),
    # No MATLAB name.
    ("/@Bare/Bare.m", NONE, "/@Bare/Bare.m"),
    ("/alpha/", NONE, "/alpha/"),
    ("/+pkg/", NONE, "/+pkg/"),
    # A MATLAB name, and a text that finds nothing.
    ("f", NONE, "f"),
    ("/nothing.m", NONE, "/nothing.m"),
]


@pytest.mark.parametrize(("path", "context", "written"), NAMES_FIRST)
def test_the_matlab_name_is_written_first(path, context, written):
    assert name_first(PROJECT, path, context, members) == written


def test_a_near_miss_of_a_role_names_a_namespace_of_several_folders_by_its_folder():
    """Two folders of the namespace are described, and the namespace is not."""
    rows = (row for row in PAGES if row.object_type != NAMESPACE)
    near = near_miss(
        NameTable(rows, SYNTAX), "/+pkg", Context(accepts=frozenset({FOLDER}))
    )
    assert near is not None and near.instead == ("/+pkg/",)


def test_a_method_file_is_a_near_miss_only_with_its_class():
    """Its row has no MATLAB name, but a page writes its method's."""
    rows = [
        Entry(ref("/@EdgeBox/open.m"), None, METHOD),
        Entry(ref("/@EdgeBox/EdgeBox.m"), "EdgeBox", CLASS, "."),
    ]
    assert near_miss(NameTable(rows, SYNTAX, METHODS), "open", NONE) is None
    rows[1] = replace(rows[1], matlab_name=None)
    near = near_miss(NameTable(rows, SYNTAX, METHODS), "open", NONE)
    assert near is not None and near.instead == ("/@EdgeBox/open.m",)


@pytest.mark.parametrize(
    ("text", "context", "instead"),
    [
        (".", IN_ALPHA, ("./",)),
        ("..", IN_ALPHA, ("../",)),
        ("..", NONE, ()),
        ("alpha", NONE, ("/alpha/",)),
        ("/alpha", IN_ALPHA, ("/alpha/",)),
        # From the current folder, then from the root, then anywhere.
        ("sub", IN_ALPHA, ("/alpha/sub/",)),
        ("alpha", IN_ALPHA, ("/alpha/",)),
        ("sub", NONE, ("/alpha/sub/",)),
        ("pkg", NONE, ("/+pkg/", "/lib/+pkg/", "/off/+pkg/")),
        ("lib/+pkg", IN_ALPHA, ("/lib/+pkg/",)),
        ("@EdgeBox", NONE, ("/@EdgeBox/",)),
        ("f", NONE, ()),
        ("/f.m", NONE, ()),
        ("../../x", NONE, ()),
    ],
)
def test_a_folder_argument_is_told_the_path_of_the_folder(text, context, instead):
    near = near_folder(PROJECT, text, context, class_folders=True)
    assert (near.text, near.reason, near.instead) == (text, IS_FOLDER, instead)


def test_a_folder_argument_that_takes_no_class_folder_is_told_the_class():
    near = near_folder(PROJECT, "@EdgeBox", NONE, class_folders=False)
    assert (near.reason, near.instead) == (IS_CLASS, EDGEBOX)
    # Of several folders, each with a class counts.
    rows = [
        *PROJECT,
        *(Entry(ref(f"/{name}/@Two/"), None, FOLDER) for name in "abc"),
        *(Entry(ref(f"/{name}/@Two/Two.m"), "Two", CLASS) for name in "bc"),
    ]
    near = near_folder(NameTable(rows, SYNTAX), "@Two", NONE, class_folders=False)
    assert near.instead == ("/b/@Two/Two.m", "/c/@Two/Two.m")


# --- The table, the context and the result ----------------------------------


def test_a_table_keeps_its_rows_in_order():
    rows = list(PAGES)
    assert len(PAGES) == len(rows) == len(FILES) + 2 + len(DESCRIBED)
    assert PAGES.syntax == SYNTAX
    assert PAGES.by_reference(ref("/f.m")) == rows[1]
    assert PAGES.by_reference(ref("/nothing.m")) is None
    assert [str(row.reference) for row in PAGES.by_text("/Odd.m.m")] == ["/Odd.m.m"] * 2
    assert PAGES.by_text("nothing") == ()
    assert [str(row.reference) for row in PAGES.named("pkg")] == [
        "/+pkg/",
        "/lib/+pkg/",
        "/off/+pkg/",
        "/+pkg",
    ]
    assert PAGES.named("nothing") == ()


def test_two_rows_with_one_reference_are_refused():
    row = Entry(ref("/a/f.m"), "f", FUNCTION)
    message = "Two rows of a name table have the reference /a/f.m."
    with pytest.raises(ValueError, match=f"^{message}$".replace(".", r"\.")):
        NameTable([row, Entry(ref("/a/f.m"), None, None)], SYNTAX)


@pytest.mark.parametrize(
    ("text", "private", "is_folder"),
    [
        ("/", False, True),
        ("/alpha/", False, True),
        ("/alpha/private/", True, True),
        ("/alpha/private/g.m", True, False),
        ("/@EdgeBox/private/edge.m", True, False),
        # A plain folder below a private one is a folder of its own.
        ("/private/x/f.m", False, False),
        ("/private/x/private/f.m", True, False),
        ("/+pkg", False, False),
        ("/Private/f.m", False, False),
        ("/C.m.area", False, False),
    ],
)
def test_a_row_is_private_or_a_folder_by_its_reference(text, private, is_folder):
    row = Entry(ref(text), None, None)
    assert (row.private, row.is_folder) == (private, is_folder)


@pytest.mark.parametrize(
    ("role", "names"),
    [
        ("func", {"function"}),
        ("meth", {"method", "staticmethod"}),
        ("part", {"part"}),
        ("const", {"attribute"}),
        ("enum", set()),
    ],
)
def test_a_role_accepts_the_object_types_of_its_name(role, names):
    found = role_accepts(role, OBJECT_TYPES)
    assert found is not None
    assert {object_type.name for object_type in found} == names


def test_the_any_role_accepts_everything():
    assert ANY_ROLE == "obj"
    assert role_accepts(ANY_ROLE, OBJECT_TYPES) is None


@pytest.mark.parametrize(
    ("field", "text", "message"),
    [
        (
            "current_folder",
            "/f.m",
            "Context.current_folder: '/f.m' is not a folder or the root.",
        ),
        (
            "current_folder",
            "/+pkg",
            "Context.current_folder: '/+pkg' is not a folder or the root.",
        ),
        ("current_class", "/alpha/", "Context.current_class: '/alpha/' is not a file."),
        (
            "current_class",
            "/C.m.area",
            "Context.current_class: '/C.m.area' is not a file.",
        ),
    ],
)
def test_a_context_refuses_a_wrong_folder_or_class(field, text, message):
    with pytest.raises(
        ValueError, match="^" + message.replace(".", r"\.").replace("+", r"\+") + "$"
    ):
        replace(NONE, **{field: ref(text)})


def test_a_found_member_has_the_reference_made_with_its_rows_separator():
    gizmo = PROJECT.by_reference(ref("/gizmo.toy"))
    assert gizmo is not None
    assert str(Found(gizmo, "Group/Gain").reference) == "/gizmo.toy/Group/Gain"
    assert Found(gizmo).reference == gizmo.reference


# --- The invariants -----------------------------------------------------------

CONTEXTS = [NONE, AT_ROOT, IN_ALPHA, IN_PRIVATE, IN_EDGEBOX, IN_PKG, IN_C]
CONTEXTS += [Context(current_folder=ref("/+pkg/"), namespace="Box")]


@pytest.mark.parametrize(
    "table", [PROJECT, PAGES, INVENTORY], ids=["project", "pages", "inventory"]
)
@pytest.mark.parametrize("context", CONTEXTS)
def test_the_text_of_a_rows_reference_finds_it_from_everywhere(table, context):
    for entry in table:
        types = (
            [None]
            if entry.object_type is None
            else [None, frozenset({entry.object_type})]
        )
        if entry.reference.namespace or entry.reference.name:
            continue  # Written by its MATLAB name; LOOKUPS has it.
        written = str(entry.reference)
        for accepted in types:
            found = resolve(table, written, replace(context, accepts=accepted))
            assert isinstance(found, Found), written
            parsed = parse_reference(written, SYNTAX)
            assert found.entry == entry or found.reference == parsed, written


@pytest.mark.parametrize("table", [PROJECT, PAGES], ids=["project", "pages"])
def test_a_private_row_is_found_by_name_only_from_the_folder_that_sees_it(table):
    sees = {
        "/alpha/private/g.m": ["/alpha/", "/alpha/private/"],
        "/private/helper.m": ["/"],
        "/private/p.m": ["/"],
        "/private/helper.m.run": ["/"],
    }
    sees["/@EdgeBox/private/edge.m"] = ["/@EdgeBox/"]
    for entry in table:
        if not entry.private or entry.matlab_name is None:
            continue
        for folder in [None, "/", "/alpha/", "/alpha/private/", "/@EdgeBox/", "/util/"]:
            context = Context(
                current_folder=None if folder is None else ref(folder), namespace="pkg"
            )
            result = resolve(table, entry.matlab_name, context)
            found = isinstance(result, Found) and result.entry == entry
            assert found == (folder in sees[str(entry.reference)]), (entry, folder)


def test_every_result_keeps_the_invariants_of_its_kind():
    lookups = [(text, context) for text, context, _ in LOOKUPS]
    lookups += [
        (text, Context(accepts=accepts(role or "func"))) for text, role, *_ in ANYWHERE
    ]
    for text, context in lookups:
        for table in (PROJECT, PAGES, INVENTORY):
            result = resolve(table, text, context, members)
            if isinstance(result, NotFound):
                assert result.other is None or context.accepts is not None
                assert result.other is None or result.lacking is None
            elif context.accepts is None:
                continue
            elif result.member is None:
                assert result.entry.object_type in context.accepts
            else:
                assert any(object_type.member for object_type in context.accepts)


@pytest.mark.parametrize(
    "text",
    [
        "",
        " ",
        "\n",
        "a\nb",
        "..",
        ".",
        "/",
        "//",
        "../../..",
        "+",
        "/+a/+",
        "/f.m.",
        "/C.m. x",
        "/C.m.x\ny",
        "\x00",
        "a b.m",
        "@",
        "private",
        "/private/",
        ".area",
        "/C..area",
        "/gizmo.toy/",
        "/gizmo.toy//x",
        "./../f.m",
        '"',
        '"/f.m"',
    ],
)
@pytest.mark.parametrize("table", [PROJECT, PAGES], ids=["project", "pages"])
def test_any_text_gives_a_result_and_the_same_one_twice(table, text):
    context = Context(
        current_folder=ref("/alpha/private/"),
        namespace="pkg",
        current_class=ref("/C.m"),
        accepts=accepts("func"),
    )
    assert resolve(table, text, context) == resolve(table, text, context)


def test_no_current_folder_is_not_the_root():
    """CH-NAMES-05: only the root as current folder sees the root's private folder."""
    assert outcome(resolve(PROJECT, "helper", Context())) == "-"
    assert (
        outcome(resolve(PROJECT, "helper", Context(current_folder=ROOT)))
        == "/private/helper.m"
    )


def test_comparison_is_exact_in_case():
    assert outcome(resolve(PROJECT, "/c.m", NONE)) == "-"
    assert outcome(resolve(PROJECT, "c", NONE)) == "-"
