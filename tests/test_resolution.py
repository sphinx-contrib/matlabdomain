"""``resolution``: the lookup order and the invariants of its spec, ``resolution.md``.

One made-up project, with ``.m`` files and gadget files of the made-up file
type of the test suite (`toy_file_type.Toy`, member separator ``/``), gives
two tables: the project's, whose files have the member separator of their file
type, and the table of the objects its pages describe, whose members are rows.
One list of texts runs against both.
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
    Ambiguous,
    Context,
    Entry,
    Found,
    NameTable,
    NotFound,
    advice,
    near_folder,
    near_miss,
    resolve,
    role_accepts,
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
]

# What the pages describe beyond the files: members, a namespace object and an
# object without a file.
DESCRIBED = [
    ("/C.m.area", "C.area", METHOD),
    ("/App.m.area", "App.area", ATTRIBUTE),
    ("/Box.m.Box", "Box.Box", METHOD),
    ("/Box.m.open", "Box.open", METHOD),
    ("/Odd.m.m", "/Odd.m", METHOD),
    ("/@EdgeBox/EdgeBox.m.open", "EdgeBox.open", METHOD),
    ("/gizmo.toy/Group/Gain", "gizmo/Group/Gain", PART),
    ("/+pkg", "pkg", NAMESPACE),
    ("/+p", "p", NAMESPACE),
    ("/private/helper.m.run", "helper.run", METHOD),
]


def _separator(text, object_type):
    reference = ref(text)
    if reference.file is None or object_type is None:
        return ""
    return SYNTAX.separator(reference.extension or "")


#: The path of a method file, which names the member of its class.
METHODS = {ref("/@EdgeBox/open.m"): ref("/@EdgeBox/EdgeBox.m.open")}

PROJECT = NameTable(
    (
        Entry(ref(text), name, object_type, _separator(text, object_type))
        for text, name, object_type in FILES
    ),
    SYNTAX,
    METHODS,
)
PAGES = NameTable(
    [
        *(Entry(ref(text), name, object_type) for text, name, object_type in FILES),
        Entry(WRITTEN, "written", FUNCTION),
        Entry(WRITTEN.with_member("run", "."), "written.run", METHOD),
        *(Entry(ref(text), name, object_type) for text, name, object_type in DESCRIBED),
    ],
    SYNTAX,
    METHODS,
)


def outcome(result):
    """Write a result short: a row, ``row [member]``, ``a | b``, ``-`` or ``- x``."""
    if isinstance(result, Found):
        text = str(result.entry.reference)
        return text if result.member is None else f"{text} [{result.member}]"
    if isinstance(result, Ambiguous):
        return " | ".join(outcome(found) for found in result.candidates)
    return "-" if result.other is None else f"- {outcome(result.other)}"


def accepts(role):
    return role_accepts(role, OBJECT_TYPES)


NONE = Context()
AT_ROOT = Context(current_folder=ROOT)
IN_ALPHA = Context(current_folder=ref("/alpha/"))
IN_PRIVATE = Context(current_folder=ref("/alpha/private/"))
IN_EDGEBOX = Context(current_folder=ref("/@EdgeBox/"))
IN_PKG = Context(namespace="pkg")
IN_C = Context(current_class=ref("/C.m"))

# text, context, the project's result, the pages' result
LOOKUPS = [
    # A path from the root, whatever the context.
    ("/f.m", NONE, "/f.m", "/f.m"),
    ("/f.m", IN_ALPHA, "/f.m", "/f.m"),
    ("/", NONE, "/", "/"),
    ("/", IN_ALPHA, "/", "/"),
    ("/+pkg/App.m", IN_PKG, "/+pkg/App.m", "/+pkg/App.m"),
    ("/Café.m", NONE, "/Café.m", "/Café.m"),
    (unicodedata.normalize("NFD", "/Café.m"), NONE, "/Café.m", "/Café.m"),
    ("/g.m", IN_ALPHA, "-", "-"),
    ("/alpha/", NONE, "/alpha/", "/alpha/"),
    ("/nope/", NONE, "-", "-"),
    # A path from the current folder, or from the root when there is none.
    ("./g.m", IN_ALPHA, "/alpha/g.m", "/alpha/g.m"),
    ("./g.m", NONE, "-", "-"),
    ("./f.m", NONE, "/f.m", "/f.m"),
    ("./", IN_ALPHA, "/alpha/", "/alpha/"),
    ("./sub/", IN_ALPHA, "/alpha/sub/", "/alpha/sub/"),
    ("../f.m", IN_ALPHA, "/f.m", "/f.m"),
    ("../g.m", IN_PRIVATE, "/alpha/g.m", "/alpha/g.m"),
    ("../../../g.m", IN_PRIVATE, "-", "-"),
    ("../f.m", NONE, "-", "-"),
    # A member: the project goes into its file, the pages have a row.
    ("/C.m.area", NONE, "/C.m [area]", "/C.m.area"),
    ("/C.m.size", NONE, "/C.m [size]", "-"),
    ("./C.m.area", AT_ROOT, "/C.m [area]", "/C.m.area"),
    ("/gizmo.toy/Group/Gain", NONE, "/gizmo.toy [Group/Gain]", "/gizmo.toy/Group/Gain"),
    ("/Nope.m.x", NONE, "-", "-"),
    # A method file is another path of its method, a member of the class's file.
    (
        "/@EdgeBox/open.m",
        NONE,
        "/@EdgeBox/EdgeBox.m [open]",
        "/@EdgeBox/EdgeBox.m.open",
    ),
    ("./open.m", IN_EDGEBOX, "/@EdgeBox/EdgeBox.m [open]", "/@EdgeBox/EdgeBox.m.open"),
    # CHF-19: the text finds the method m of Odd.m, never the file Odd.m.m.
    ("/Odd.m.m", NONE, "/Odd.m [m]", "/Odd.m.m"),
    # A path without its extension is not found (CH-NAMES-07).
    ("/alpha/g", NONE, "-", "-"),
    ("/alpha", NONE, "-", "-"),
    # A namespace object is written by its MATLAB name; the folder has its own path.
    ("/+pkg", NONE, "-", "-"),
    ("./+pkg", AT_ROOT, "-", "-"),
    ("/+pkg/", NONE, "/+pkg/", "/+pkg/"),
    # A text that starts otherwise is a MATLAB name, never a path.
    ("f.m", NONE, "/f.m [m]", "-"),
    ("alpha/g.m", NONE, "-", "-"),
    ("alpha/", NONE, "-", "-"),
    ("util", NONE, "-", "-"),
    ("sub", IN_ALPHA, "-", "-"),
    ("+pkg", NONE, "-", "-"),
    (".", IN_ALPHA, "-", "-"),
    ("..", IN_ALPHA, "-", "-"),
    # Step 1.1: a member of the current class, only where members are rows.
    ("area", IN_C, "-", "/C.m.area"),
    ("f", Context(current_class=WRITTEN), "/f.m", "/f.m"),
    # A class without a file: its members follow ".".
    ("run", Context(current_class=WRITTEN), "-", "written.run"),
    # Step 1.2: names in the namespace, before the current folder.
    ("App", IN_PKG, "/+pkg/App.m", "/+pkg/App.m"),
    # A name that starts with the first part of the current namespace is written in
    # full: tests/matlab_runs/matlab-checks-20.md, section 1.
    ("Box", Context(namespace="Box"), "/Box.m", "/Box.m"),
    ("Box", Context(namespace="Box.sub"), "/Box.m", "/Box.m"),
    ("Box.Lid", Context(namespace="Box"), "/+Box/Lid.m", "/+Box/Lid.m"),
    ("Box.open", Context(namespace="Box"), "/Box.m [open]", "/Box.m.open"),
    # A namespace of that name does not hide a class of its name in it.
    (
        "p",
        Context(namespace="p", accepts=accepts("class")),
        "/+p/p.m",
        "/+p/p.m",
    ),
    ("Lid", Context(namespace="Box"), "/+Box/Lid.m", "/+Box/Lid.m"),
    ("open", Context(namespace="Box"), "/Box.m [open]", "/Box.m.open"),
    (
        "App",
        Context(current_folder=ROOT, namespace="pkg"),
        "/+pkg/App.m",
        "/+pkg/App.m",
    ),
    ("tool", IN_PKG, "/lib/+pkg/tool.m", "/lib/+pkg/tool.m"),
    ("run", Context(namespace="helper"), "-", "-"),
    (
        "g",
        Context(current_folder=ref("/alpha/"), namespace="pkg"),
        *2 * ("/alpha/g.m | /alpha/private/g.m",),
    ),
    # Step 1.3: what the current folder sees, its private folder included
    # (CH-NAMES-05, CH-ANCHORS-06, CHF-20).
    ("g", IN_ALPHA, *2 * ("/alpha/g.m | /alpha/private/g.m",)),
    ("g", IN_PRIVATE, "/alpha/private/g.m", "/alpha/private/g.m"),
    ("g", NONE, "/alpha/g.m", "/alpha/g.m"),
    ("helper", AT_ROOT, "/private/helper.m", "/private/helper.m"),
    ("p", AT_ROOT, "/private/p.m", "/private/p.m"),
    ("helper", NONE, "-", "-"),
    ("helper", IN_ALPHA, "-", "-"),
    ("edge", AT_ROOT, "-", "-"),
    ("edge", IN_EDGEBOX, "/@EdgeBox/private/edge.m", "/@EdgeBox/private/edge.m"),
    # Step 2: a MATLAB name, split into a member, the longest name first.
    ("f", NONE, "/f.m", "/f.m"),
    ("App", NONE, "/App.m", "/App.m"),
    ("pkg.App", NONE, "/+pkg/App.m", "/+pkg/App.m"),
    ("C.area", NONE, "/C.m [area]", "/C.m.area"),
    ("C.size", NONE, "/C.m [size]", "-"),
    ("Box.Lid.open", NONE, "/+Box/Lid.m [open]", "-"),
    ("gizmo/Group/Gain", NONE, "/gizmo.toy [Group/Gain]", "/gizmo.toy/Group/Gain"),
    ("gizmo.Gain", NONE, "-", "-"),
    ("C.x/", NONE, "-", "-"),
    ("thing", NONE, *2 * ("/thing.m | /thing.toy",)),
    ("notes", NONE, *2 * ("/notes.m | /notes.toy",)),
    # An object without a file, which only the pages have.
    ("written", NONE, "-", "written"),
    ("written", AT_ROOT, "-", "written"),
    ("written.run", NONE, "-", "written.run"),
    ("/written", NONE, "-", "-"),
    # Folders only after everything else: a namespace object first.
    ("pkg", NONE, "/+pkg/ | /lib/+pkg/", "/+pkg"),
    ("Box", NONE, "/Box.m", "/Box.m"),
    # No suffix step (CHF-71): a member key alone finds no member.
    ("area", NONE, "-", "-"),
    # The text: outer white space, one (), an empty text (CH-REFS-05).
    ("  f()  ", NONE, "/f.m", "/f.m"),
    ("  /f.m()  ", NONE, "/f.m", "/f.m"),
    ("f()()", NONE, "-", "-"),
    ("()", NONE, "-", "-"),
    ("", NONE, "-", "-"),
    ("nothing", NONE, "-", "-"),
    ("F", NONE, "-", "-"),
    # White space inside a path belongs to a name; quotes are characters of one.
    ("/ leading space/test.m", NONE, *2 * ("/ leading space/test.m",)),
    ("/leading space/test.m", NONE, *2 * ("/leading space/test.m",)),
    ("/two  spaces/test.m", NONE, *2 * ("/two  spaces/test.m",)),
    ("/two\u00a0spaces/test.m", NONE, *2 * ("/two\u00a0spaces/test.m",)),
    ("/two spaces/test.m", NONE, *2 * ("/two spaces/test.m",)),
    ('/say "hi".m', NONE, *2 * ('/say "hi".m',)),
    ("/old (copy)/test.m", NONE, *2 * ("/old (copy)/test.m",)),
    ('"/f.m"', NONE, "-", "-"),
    ('"f"', NONE, "-", "-"),
    # accepts: strict, with the any-type result in NotFound.other (CHF-12,
    # FT1-R8); a row without a type only with accepts=None.
    ("thing", Context(accepts=accepts("func")), "/thing.m", "/thing.m"),
    ("thing", Context(accepts=accepts("gadget")), "/thing.toy", "/thing.toy"),
    ("notes", Context(accepts=accepts("func")), "/notes.m", "/notes.m"),
    ("notes", Context(accepts=accepts("gadget")), *2 * ("- /notes.m | /notes.toy",)),
    ("f", Context(accepts=accepts("class")), "- /f.m", "- /f.m"),
    ("f", Context(accepts=accepts("const")), "- /f.m", "- /f.m"),
    ("/f.m", Context(accepts=accepts("class")), "- /f.m", "- /f.m"),
    ("/f.m", Context(accepts=accepts("meth")), "- /f.m", "- /f.m"),
    ("C.area", Context(accepts=accepts("meth")), "/C.m [area]", "/C.m.area"),
    ("/C.m.area", Context(accepts=accepts("meth")), "/C.m [area]", "/C.m.area"),
    ("/C.m.area", Context(accepts=accepts("class")), "- /C.m [area]", "- /C.m.area"),
    ("C.area", Context(accepts=accepts("attr")), "/C.m [area]", "- /C.m.area"),
    ("Box.Lid", Context(accepts=accepts("meth")), *2 * ("- /+Box/Lid.m",)),
    ("pkg", Context(accepts=accepts("folder")), *2 * ("/+pkg/ | /lib/+pkg/",)),
    ("pkg", Context(accepts=accepts("namespace")), "- /+pkg/ | /lib/+pkg/", "/+pkg"),
    ("nothing", Context(accepts=accepts("func")), "-", "-"),
]


@pytest.mark.parametrize(("text", "context", "project", "pages"), LOOKUPS)
def test_the_lookup_order_on_the_project_and_its_pages(text, context, project, pages):
    assert outcome(resolve(PROJECT, text, context)) == project
    assert outcome(resolve(PAGES, text, context)) == pages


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
    # A stem: a private file, and one without a MATLAB name.
    ("edge", AT_ROOT, NOT_BY_NAME, ("/@EdgeBox/private/edge.m",)),
    ('say "hi"', NONE, NOT_BY_NAME, ('/say "hi".m',)),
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
        # The name finds two folders, or another object: the folder's path.
        ("/+pkg", Context(role="folder", accepts=frozenset({FOLDER})), ("/+pkg/",)),
        ("/+Box", Context(role="obj"), ("/+Box/",)),
        ("/+p", Context(role="obj"), ("p",)),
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


def test_a_near_miss_of_a_role_names_no_ambiguous_namespace():
    """Two folders of a namespace are described, and the namespace is not."""
    rows = (row for row in PAGES if row.object_type != NAMESPACE)
    near = near_miss(NameTable(rows, SYNTAX), "/+pkg", Context(role="folder"))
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
        ("pkg", NONE, ("/+pkg/", "/lib/+pkg/")),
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


def test_an_ambiguous_result_has_the_name_the_candidates_share():
    by_name = resolve(PROJECT, "g", Context(current_folder=ref("/alpha/"), role="func"))
    by_path = resolve(PROJECT, "./g.m", Context(current_folder=ref("/alpha/")))
    assert isinstance(by_name, Ambiguous)
    assert (by_name.text, by_name.matlab_name, by_name.role) == ("g", "g", "func")
    assert not by_name.namespace_listed
    assert not isinstance(by_path, Ambiguous)


def test_namespace_listed_needs_a_namespace_object_of_the_folders_name():
    context = Context(accepts=accepts("folder"), role="folder")
    on_project = resolve(PROJECT, "pkg", context)
    on_pages = resolve(PAGES, "pkg", context)
    assert isinstance(on_project, Ambiguous)
    assert isinstance(on_pages, Ambiguous)
    assert not on_project.namespace_listed
    assert on_pages.namespace_listed


# --- The advice -------------------------------------------------------------


def row(table, text):
    """Return the row of a reference text, which the table has."""
    entry = table.by_reference(ref(text))
    assert entry is not None, text
    return entry


def _folders(role=None, namespace_listed=False):
    folders = tuple(Found(row(PROJECT, text)) for text in ("/+pkg/", "/lib/+pkg/"))
    return Ambiguous("pkg", folders, "pkg", role, namespace_listed)


ADVICE = [
    (
        resolve(PROJECT, "g", IN_ALPHA),
        "'g' matches several objects: /alpha/g.m, /alpha/private/g.m; "
        "use a path reference",
    ),
    (
        _folders(),
        "'pkg' matches several objects: /+pkg/, /lib/+pkg/; use a path reference for "
        "one folder, or mat:namespace, mat:autonamespace or :mat:namespace: for the "
        "whole namespace",
    ),
    (
        _folders(role="namespace"),
        "'pkg' matches several objects: /+pkg/, /lib/+pkg/; use a path reference for "
        "one folder, or document the namespace with mat:namespace or "
        "mat:autonamespace",
    ),
    (
        _folders(role="namespace", namespace_listed=True),
        "'pkg' matches several objects: /+pkg/, /lib/+pkg/; use a path reference for "
        "one folder, or document the namespace with mat:namespace or "
        "mat:autonamespace",
    ),
    (
        _folders(namespace_listed=True),
        "'pkg' matches several objects: /+pkg/, /lib/+pkg/; use a path reference for "
        "one folder, or :mat:namespace: for the whole namespace",
    ),
    (
        _folders(role="folder", namespace_listed=True),
        "'pkg' matches several objects: /+pkg/, /lib/+pkg/; use a path reference for "
        "one folder, or :mat:namespace: for the whole namespace",
    ),
    (
        Ambiguous("it's", (Found(row(PROJECT, "/C.m")), Found(row(PROJECT, "/f.m")))),
        '"it\'s" matches several objects: /C.m, /f.m; use a path reference',
    ),
]


@pytest.mark.parametrize(("ambiguous", "message"), ADVICE)
def test_the_advice_of_an_ambiguous_name(ambiguous, message):
    assert advice(ambiguous) == message


def test_the_advice_does_not_name_the_role_the_user_wrote():
    """E2E-F7 and CHF-16: the hint follows what resolve copied into the result."""
    by_role = resolve(
        PROJECT, "pkg", Context(accepts=accepts("namespace"), role="namespace")
    )
    on_pages = resolve(PAGES, "pkg", Context(accepts=accepts("folder"), role="folder"))
    assert isinstance(by_role, NotFound)
    assert isinstance(by_role.other, Ambiguous)
    assert isinstance(on_pages, Ambiguous)
    assert ":mat:namespace:" not in advice(by_role.other)
    assert "mat:namespace or" not in advice(on_pages)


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
        ("const", set()),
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


@pytest.mark.parametrize("table", [PROJECT, PAGES], ids=["project", "pages"])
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
            found = resolve(
                table, written, Context(**{**vars(context), "accepts": accepted})
            )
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
            found = entry in [found.entry for found in candidates(result)]
            assert found == (folder in sees[str(entry.reference)]), (entry, folder)


def candidates(result: Found | Ambiguous | NotFound | None) -> list[Found]:
    """Return the objects of a result; those of `NotFound.other` for `NotFound`."""
    if isinstance(result, NotFound):
        result = result.other
    if isinstance(result, Ambiguous):
        return list(result.candidates)
    return [] if result is None else [result]


def _results():
    for text, context, _, _ in LOOKUPS:
        for table in (PROJECT, PAGES):
            yield context, resolve(table, text, context)


def test_every_result_keeps_the_invariants_of_its_kind():
    for context, result in _results():
        if isinstance(result, NotFound):
            assert result.other is None or context.accepts is not None
            continue
        found = [result] if isinstance(result, Found) else list(result.candidates)
        for one in found:
            if context.accepts is None:
                continue
            if one.member is None:
                assert one.entry.object_type in context.accepts
            else:
                assert any(object_type.member for object_type in context.accepts)
        if isinstance(result, Ambiguous):
            texts = [str(one.reference) for one in found]
            assert len(found) >= 2
            assert texts == sorted(set(texts))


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
