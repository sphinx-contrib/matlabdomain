"""``output_names``: the tables and invariants of its spec, ``output_names.md``."""

import random
import re

import pytest

from sphinxcontrib.matlab.naming import (
    ROOT,
    PathReference,
    ReferenceSyntax,
    namespace_reference,
    parse_reference,
)
from sphinxcontrib.matlab.output_names import (
    STABLE_FOLDER,
    Collision,
    address_uri,
    api_page_names,
    is_name_address,
    name_addresses,
    namespace_page_names,
    ranged_page_name,
    ref_addresses,
)

# The `.m` file type, and a separator of `/` like that of the made-up file
# type of the test suite.
SYNTAX = ReferenceSyntax(((".m", "."), (".slx", "/")))


def ref(text: str) -> PathReference:
    """Return the reference that ``text`` parses to with `SYNTAX`."""
    parsed = parse_reference(text, SYNTAX)
    assert parsed is not None, text
    return parsed


def file_in(path: str) -> PathReference:
    """Return the file at ``path``, made with the ``with_`` methods.

    So a file without an extension, a sidecar doc and ``Odd.m.m`` are files.
    """
    folders, _, name = path.rpartition("/")
    reference = ROOT
    for folder in filter(None, folders.split("/")):
        reference = reference.with_folder(folder)
    return reference.with_file(name)


def pages(texts, sidecars=(), **options):
    """Return `api_page_names` of references given as text, by text."""
    result = api_page_names(
        [ref(text) for text in texts],
        [file_in(text) for text in sidecars],
        **options,
    )
    return {str(reference): name for reference, name in result.names.items()}


# --- The escape rule --------------------------------------------------------


@pytest.mark.parametrize(
    ("segment", "escaped"),
    [
        ("+pkg", "+pkg"),
        ("@Cls", "@Cls"),
        ("Cls.m.area", "Cls.m.area"),
        ("a_b-c.d", "a_b-c.d"),
        ("my folder", "my~20folder"),
        ("données", "donn~C3~A9es"),
        ("~x", "~7Ex"),
        ("50%#", "50~25~23"),
        ("lib.slx/Group/Gain", "lib.slx~2FGroup~2FGain"),
        ("aux", "~61ux"),
        ("AUX.m", "~41UX.m"),
        ("com1.m.rst", "~63om1.m.rst"),
        ("Lpt9", "~4Cpt9"),
        ("COM0", "~43OM0"),
        ("con", "~63on"),
        ("Prn.x.y", "~50rn.x.y"),
        ("COM10", "COM10"),
        ("auxiliary", "auxiliary"),
        ("x.", "x~2E"),
        ("nul.", "~6Eul~2E"),
        ("a..", "a.~2E"),
        ("tab\there", "tab~09here"),
        ("\U0001f600", "~F0~9F~98~80"),
        # A lone surrogate, as a file name that is not UTF-8 gives on Linux.
        ("\udce9", "~ED~B3~A9"),
    ],
)
def test_a_segment_is_escaped(segment, escaped):
    assert name_addresses([segment]) == {segment: f"mat/name/{escaped}.html"}


# --- API pages --------------------------------------------------------------


@pytest.mark.parametrize(
    ("texts", "sidecars", "expected"),
    [
        pytest.param(
            ["a/+p/", "a/+p/Cls.m", "./"],
            [],
            {"a/+p/": "a/+p/index", "a/+p/Cls.m": "a/+p/Cls.m", "./": "root"},
            id="folder-file-root",
        ),
        pytest.param(
            [],
            ["a/guide.md", "README.rst", "a.b.txt"],
            {
                "a/guide.md": "a/guide-md",
                "README.rst": "README-rst",
                "a.b.txt": "a.b-txt",
            },
            id="sidecar-docs",
        ),
        pytest.param(
            ["my folder/nm_spaced.m", "données/"],
            [],
            {
                "my folder/nm_spaced.m": "my~20folder/nm_spaced.m",
                "données/": "donn~C3~A9es/index",
            },
            id="escaped-folders",
        ),
        pytest.param(
            ["_util/", "_util/a.m", "_x.m", "b/_c/"],
            [],
            {
                "_util/": "~5Futil/index",
                "_util/a.m": "~5Futil/a.m",
                "_x.m": "_x.m",
                "b/_c/": "b/~5Fc/index",
            },
            id="rule-4-leading-underscore",
        ),
        pytest.param(
            ["aux/x.m", "Nul.m"],
            [],
            {"aux/x.m": "~61ux/x.m", "Nul.m": "~4Eul.m"},
            id="device-names",
        ),
    ],
)
def test_the_names_of_api_pages(texts, sidecars, expected):
    assert pages(texts, sidecars) == expected


# Each row: the references as text, the sidecar docs, the options, the names
# that the sibling rules give, and the collisions as (folder, names).
SIBLINGS = [
    pytest.param(
        ["guide-md.rst/"],
        ["guide.md"],
        {},
        {"guide-md.rst/": "guide-md~2Erst/index", "guide.md": "guide-md"},
        [("", ("guide-md.rst/", "guide.md"))],
        id="rule-5-folder-named-like-a-page-file",
    ),
    pytest.param(
        ["Utils/", "utils/", "Utils/x.m"],
        [],
        {},
        {
            "Utils/": "~55tils/index",
            "utils/": "utils/index",
            "Utils/x.m": "~55tils/x.m",
        },
        [("", ("Utils/", "utils/"))],
        id="rule-6-folders",
    ),
    pytest.param(
        ["Cls.m", "cls.m.rst/"],
        [],
        {},
        {"Cls.m": "~43ls.m", "cls.m.rst/": "cls.m.rst/index"},
        [("", ("Cls.m", "cls.m.rst/"))],
        id="rule-6-page-and-folder",
    ),
    pytest.param(
        ["Guide-md.rst/"],
        ["guide.md"],
        {},
        {"Guide-md.rst/": "~47uide-md.rst/index", "guide.md": "guide-md"},
        [("", ("Guide-md.rst/", "guide.md"))],
        id="rule-6-not-rule-5",
    ),
    pytest.param(
        ["my folder/A.m", "my folder/a.m"],
        [],
        {},
        {"my folder/A.m": "my~20folder/~41.m", "my folder/a.m": "my~20folder/a.m"},
        [("my~20folder", ("A.m", "a.m"))],
        id="rule-6-in-an-escaped-folder",
    ),
    pytest.param(
        ["Données/", "données/"],
        [],
        {},
        {"Données/": "~44onn~C3~A9es/index", "données/": "donn~C3~A9es/index"},
        [("", ("Données/", "données/"))],
        id="rule-6-keeps-the-hex-digits",
    ),
    pytest.param(
        ["a/index.rst/"],
        [],
        {},
        {"a/index.rst/": "a/~69ndex.rst/index"},
        [("a", ("index.rst/",))],
        id="rule-7-own-page",
    ),
    pytest.param(
        ["Index.rst/"],
        [],
        {},
        {"Index.rst/": "~49ndex.rst/index"},
        [("", ("Index.rst/",))],
        id="rule-6-own-page",
    ),
    pytest.param(
        ["contents.rst/", "a/contents.rst/"],
        [],
        {"tocfile": "contents"},
        {
            "contents.rst/": "~63ontents.rst/index",
            "a/contents.rst/": "a/contents.rst/index",
        },
        [("", ("contents.rst/",))],
        id="rule-7-tocfile-at-the-top",
    ),
    pytest.param(
        ["./"],
        [],
        {"tocfile": "ROOT"},
        {"./": "~72oot"},
        [],
        id="root-beside-a-tocfile-root",
    ),
    pytest.param(
        ["./", "a/", "b/x.m"],
        [],
        {"tocfile": "contents"},
        {"./": "root", "a/": "a/index", "b/x.m": "b/x.m"},
        [],
        id="no-collision",
    ),
]


@pytest.mark.parametrize(
    ("texts", "sidecars", "options", "names", "collisions"), SIBLINGS
)
def test_the_sibling_rules_of_api_pages(texts, sidecars, options, names, collisions):
    references = [ref(text) for text in texts]
    docs = [file_in(text) for text in sidecars]
    result = api_page_names(references, docs, **options)
    assert {str(key): name for key, name in result.names.items()} == names
    assert result.collisions == tuple(Collision(*row) for row in collisions)


def test_files_with_extensions_never_take_the_name_of_the_root_or_a_sidecar_doc():
    # The invariant holds for API pages when every file has the extension of
    # a file type and every sidecar doc a suffix.
    references = [ROOT, file_in("root.m"), file_in("a/guide-md.m"), ref("a/")]
    sidecars = [file_in("a/guide.md"), file_in("root.md")]
    names = api_page_names(references, sidecars).names
    assert names == {
        ROOT: "root",
        file_in("root.m"): "root.m",
        file_in("a/guide-md.m"): "a/guide-md.m",
        ref("a/"): "a/index",
        file_in("a/guide.md"): "a/guide-md",
        file_in("root.md"): "root-md",
    }


def test_the_collisions_are_sorted_and_name_the_output_folder():
    result = api_page_names(
        [ref(text) for text in ["z/B.m", "z/b.m", "x y/C.m", "x y/c.m", "A/", "a/"]]
    )
    assert result.collisions == (
        Collision("", ("A/", "a/")),
        Collision("x~20y", ("C.m", "c.m")),
        Collision("z", ("B.m", "b.m")),
    )


def test_a_name_changes_only_when_it_or_a_folder_of_it_collides():
    alone = pages(["a/x.m", "b/y.m"])
    assert pages(["a/x.m", "b/y.m", "c/", "a/z.m"])["a/x.m"] == alone["a/x.m"]
    assert pages(["a/x.m", "b/y.m", "A/"])["a/x.m"] == alone["a/x.m"]
    assert pages(["a/x.m", "b/y.m", "B/"])["b/y.m"] == "b/y.m"
    assert pages(["a/x.m", "A/x.m"]) == {"a/x.m": "a/x.m", "A/x.m": "~41/x.m"}


@pytest.mark.parametrize(
    ("namespaces", "options", "expected"),
    [
        pytest.param(
            [None, "a", "a.b", "nmpkg"],
            {},
            {None: "global", "a": "a", "a.b": "a.b", "nmpkg": "nmpkg"},
            id="CH-APIDOC-01",
        ),
        pytest.param([None], {"tocfile": "global"}, {None: "~67lobal"}, id="tocfile"),
        pytest.param(
            ["Shapes", "shapes", "Other"],
            {},
            {"Shapes": "~53hapes", "shapes": "shapes", "Other": "Other"},
            id="case",
        ),
        pytest.param(
            [None, "Global"],
            {},
            {None: "global", "Global": "~47lobal"},
            id="case-with-global",
        ),
        pytest.param(
            ["index", "Index", "Contents"],
            {"tocfile": "contents"},
            {"index": "index", "Index": "~49ndex", "Contents": "~43ontents"},
            id="tocfile-in-any-case",
        ),
        pytest.param(
            ["index"], {}, {"index": "~69ndex"}, id="tocfile-index-by-default"
        ),
        pytest.param(
            ["cls", "Util", "keep"],
            {"taken": {"cls", "util"}},
            {"cls": "~63ls", "Util": "~55til", "keep": "keep"},
            id="taken",
        ),
        pytest.param(["a", "a"], {}, {"a": "a"}, id="repeated"),
    ],
)
def test_the_names_of_namespace_pages(namespaces, options, expected):
    assert namespace_page_names(namespaces, **options) == expected


@pytest.mark.parametrize(
    ("name", "number", "expected"),
    [
        ("global", 1, "global"),
        ("global", 2, "global-2"),
        ("global", 4, "global-4"),
        ("a/index", 3, "a/index-3"),
    ],
)
def test_a_ranged_page_name(name, number, expected):
    assert ranged_page_name(name, number) == expected


# --- Stable addresses -------------------------------------------------------

ADDRESSES = [
    (ref("tools/"), "mat/ref/tools/index.html"),
    (ref("+shapes"), "mat/ref/+shapes.html"),
    (ref("+shapes/"), "mat/ref/+shapes/index.html"),
    (ref("+shapes/Circle.m"), "mat/ref/+shapes/Circle.m.html"),
    (ref("+shapes/Circle.m.area"), "mat/ref/+shapes/Circle.m.area.html"),
    (ref("+a/+b"), "mat/ref/+a/+b.html"),
    (ref("my folder/spaced.m"), "mat/ref/my~20folder/spaced.m.html"),
    (ref("données/"), "mat/ref/donn~C3~A9es/index.html"),
    (file_in("café.m"), "mat/ref/caf~C3~A9.m.html"),
    (file_in("Manual"), "mat/ref/~4Danual.html"),
    (file_in("manual"), "mat/ref/manual.html"),
    (ref("lib.slx/Group/Gain"), "mat/ref/lib.slx~2FGroup~2FGain.html"),
    (ROOT, "mat/ref/index.html"),
    (file_in("index"), "mat/ref/~69ndex.html"),
    (ref("_util/x.m"), "mat/ref/~5Futil/x.m.html"),
]


def test_the_addresses_of_references():
    addresses = ref_addresses([reference for reference, _ in ADDRESSES])
    assert addresses == dict(ADDRESSES)


def test_a_method_and_a_file_with_one_text_get_one_address():
    # CHF-19: the method `m` of `Odd.m` and the file `Odd.m.m`.
    method = file_in("Odd.m").with_member("m", ".")
    file = file_in("Odd.m.m")
    assert method != file
    assert ref_addresses([method, file]) == {
        method: "mat/ref/Odd.m.m.html",
        file: "mat/ref/Odd.m.m.html",
    }


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (["shapes.Circle.area"], ["mat/name/shapes.Circle.area.html"]),
        (["helper"], ["mat/name/helper.html"]),
        (["index"], ["mat/name/~69ndex.html"]),
        (["Index"], ["mat/name/~49ndex.html"]),
        (
            ["Foo", "foo", "bar"],
            ["mat/name/~46oo.html", "mat/name/foo.html", "mat/name/bar.html"],
        ),
    ],
)
def test_the_addresses_of_names(names, expected):
    assert name_addresses(names) == dict(zip(names, expected, strict=True))
    assert all(address.startswith(f"{STABLE_FOLDER}/name/") for address in expected)


@pytest.mark.parametrize(
    ("address", "uri"),
    [
        ("mat/ref/+shapes/Circle.m.html", "mat/ref/%2Bshapes/Circle.m.html"),
        ("mat/ref/@Box/index.html", "mat/ref/%40Box/index.html"),
        ("mat/ref/my~20folder/a_b-c.d.html", "mat/ref/my~20folder/a_b-c.d.html"),
    ],
)
def test_the_uri_of_an_address(address, uri):
    assert address_uri(address) == uri


@pytest.mark.parametrize(
    ("uri", "expected"),
    [
        ("https://x.org/docs/mat/name/helper.html", True),
        ("mat/name/helper.html", True),
        ("../mat/name/helper.html#x", True),
        ("mat/ref/a/helper.m.html", False),
        ("x.html?to=/mat/name/", False),
        ("x.html#/mat/name/", False),
        ("format/name/x.html", False),
    ],
)
def test_a_name_address_is_recognized(uri, expected):
    assert is_name_address(uri) is expected


# --- The invariants, over random references ---------------------------------

TOKENS = ["a", "A", "b", "B", "_", ".", "~", " ", "é", "aux", "Aux", "index", "x.rst"]
NAME_CHARACTERS = re.compile(r"[A-Za-z0-9_.+@~/-]*")


def random_name(rng: random.Random) -> str:
    """Return a name of one to three tokens that is a folder or file name."""
    name = "".join(rng.choices(TOKENS, k=rng.randint(1, 3)))
    return "b" if name in (".", "..") else name


def random_references(rng: random.Random, *, members: bool) -> list[PathReference]:
    """Return folders, files and, with ``members``, members and namespaces."""
    references = []
    for _ in range(rng.randint(1, 25)):
        reference = ROOT
        for _ in range(rng.randint(0, 2)):
            reference = reference.with_folder(random_name(rng))
        kind = rng.choice(["folder", "file", "member", "namespace"])
        if kind == "folder" or not reference.folders:
            references.append(reference)
            continue
        file = reference.with_file(random_name(rng) + rng.choice([".m", ".M", ".slx"]))
        if not members or kind == "file":
            references.append(file)
        elif kind == "member":
            references.append(file.with_member(random_name(rng).strip() or "k", "."))
        else:
            name = rng.choice(["a", "A.b", "x"])
            namespace = namespace_reference(name)
            assert namespace is not None
            references.append(namespace)
    return references


def check_invariants(names: dict, suffix: str, own: str, top: str = "index"):
    """Check the first four invariants of the spec for one result."""
    texts: dict[str, str] = {}
    for reference, name in names.items():
        assert NAME_CHARACTERS.fullmatch(name), name
        assert texts.setdefault(name, str(reference)) == str(reference)
    files = {name + suffix for name in names.values()}
    folders = {name.rpartition("/")[0] for name in names.values()} - {""}
    folders |= {folder.rpartition("/")[0] for folder in folders} - {""}
    files |= {f"{folder}/{own}{suffix}" for folder in folders} | {top + suffix}
    for paths in (files, folders):
        assert len({path.lower() for path in paths}) == len(paths)
    assert not {path.lower() for path in files} & {path.lower() for path in folders}


@pytest.mark.parametrize("seed", range(40))
def test_the_invariants_of_api_page_names(seed):
    rng = random.Random(seed)
    references = random_references(rng, members=False)
    sidecars = [
        reference.folder.with_file(random_name(rng) + ".md") for reference in references
    ]
    result = api_page_names(references, sidecars)
    assert set(result.names) == set(references) | set(sidecars)
    names = {key: value for key, value in result.names.items() if key != ROOT}
    check_invariants(names, ".rst", "index")
    rng.shuffle(references)
    rng.shuffle(sidecars)
    assert api_page_names(references, sidecars) == result


@pytest.mark.parametrize("seed", range(40))
def test_the_invariants_of_ref_addresses(seed):
    rng = random.Random(seed)
    references = random_references(rng, members=True)
    addresses = ref_addresses(references)
    assert set(addresses) == set(references)
    prefix = "mat/ref/"
    assert all(address.startswith(prefix) for address in addresses.values())
    names = {
        key: address.removeprefix(prefix).removesuffix(".html")
        for key, address in addresses.items()
    }
    check_invariants(names, ".html", "index")
    rng.shuffle(references)
    assert ref_addresses(references) == addresses


@pytest.mark.parametrize("seed", range(10))
def test_the_invariants_of_name_addresses(seed):
    rng = random.Random(seed)
    matlab_names = [random_name(rng) for _ in range(rng.randint(1, 30))]
    addresses = name_addresses(matlab_names)
    assert set(addresses) == set(matlab_names)
    names = {
        name: address.removeprefix("mat/name/").removesuffix(".html")
        for name, address in addresses.items()
    }
    check_invariants(names, ".html", "index")
    rng.shuffle(matlab_names)
    assert name_addresses(matlab_names) == addresses
