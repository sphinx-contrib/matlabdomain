"""``output_names``: the tables and invariants of its spec, ``output_names.md``."""

import hashlib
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
    is_page_name,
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
    assert name_addresses([segment], suffix=".html") == {segment: f"mat/name/{escaped}"}


@pytest.mark.parametrize(
    ("segment", "suffix", "escaped"),
    [
        # The last segment of an address is tested alone and with the suffix.
        ("nu", "l", "~6Eu"),
        ("nu", ".html", "nu"),
        ("co", "n", "~63o"),
        ("NUL", "_x", "~4EUL"),
        ("NUL", ".html", "~4EUL"),
        ("NUL", "", "~4EUL"),
    ],
)
def test_a_device_name_is_tested_with_the_suffix(segment, suffix, escaped):
    assert name_addresses([segment], suffix=suffix) == {segment: f"mat/name/{escaped}"}
    reference = file_in(f"a/{segment}")
    assert ref_addresses([reference], suffix=suffix) == {
        reference: f"mat/ref/a/{escaped}"
    }


def shortened(kept: str, whole: str, digits: int = 16) -> str:
    """Return ``kept``, ``~~`` and the first hex digits of the hash of ``whole``."""
    digest = hashlib.sha256(whole.encode("utf-8")).hexdigest().upper()
    return f"{kept}~~{digest[:digits]}"


CJK = "\u6f22" * 30  # each is 3 bytes in UTF-8, so 9 characters escaped
LONG_NAME = "n" * 2048
LONG_KEY = "k" * 2048

# Rule 8. Each row: the references, the MATLAB names, and the addresses of
# both with the suffix `.html`.
LONG = [
    pytest.param(
        [file_in("a" * 180)], [], {"/" + "a" * 180: "mat/ref/" + "a" * 180}, id="180"
    ),
    pytest.param(
        [file_in("a" * 181)],
        [],
        {"/" + "a" * 181: "mat/ref/" + shortened("a" * 160, "a" * 181)},
        id="181",
    ),
    pytest.param(
        [file_in("ab" + "\xe9" * 60)],
        [],
        {
            "/" + "ab" + "\xe9" * 60: "mat/ref/"
            + shortened("ab" + "~C3~A9" * 26, "ab" + "~C3~A9" * 60)
        },
        id="cut-at-158",
    ),
    pytest.param(
        [file_in("\xe9" * 60)],
        [],
        {
            "/" + "\xe9" * 60: "mat/ref/"
            + shortened("~C3~A9" * 26 + "~C3", "~C3~A9" * 60)
        },
        id="cut-at-159",
    ),
    pytest.param(
        [],
        ["\xe9" * 50 + ".m"],
        {"\xe9" * 50 + ".m": "mat/name/" + "~C3~A9" * 26 + "~C3~~B75E63AE74B069C2"},
        id="the-example",
    ),
    pytest.param(
        [],
        [LONG_NAME],
        {LONG_NAME: "mat/name/" + shortened("n" * 160, LONG_NAME)},
        id="matlab-name",
    ),
    pytest.param(
        [file_in("Cls.m").with_member(LONG_KEY, ".")],
        [],
        {
            f"/Cls.m.{LONG_KEY}": "mat/ref/"
            + shortened(f"Cls.m.{LONG_KEY}"[:160], f"Cls.m.{LONG_KEY}")
        },
        id="member-key",
    ),
    pytest.param(
        [ROOT.with_folder(CJK)],
        [],
        {
            f"/{CJK}/": "mat/ref/"
            + shortened("~E6~BC~A2" * 17 + "~E6~BC", "~E6~BC~A2" * 30)
            + "/index"
        },
        id="cjk-folder",
    ),
    # Case twins keep their spelling, and the hash tells them apart.
    pytest.param(
        [],
        ["Ab" * 100, "aB" * 100],
        {
            "Ab" * 100: "mat/name/" + shortened(("Ab" * 100)[:160], "Ab" * 100),
            "aB" * 100: "mat/name/" + shortened(("aB" * 100)[:160], "aB" * 100),
        },
        id="long-case-twins",
    ),
]


@pytest.mark.parametrize(("references", "names", "expected"), LONG)
def test_a_long_segment_is_shortened(references, names, expected):
    addresses = {
        **ref_addresses(references, suffix=".html"),
        **name_addresses(names, suffix=".html"),
    }
    assert {str(key): address for key, address in addresses.items()} == expected
    segments = [part for address in addresses.values() for part in address.split("/")]
    assert max(len(segment) for segment in segments) <= 180


# --- API pages --------------------------------------------------------------


@pytest.mark.parametrize(
    ("texts", "sidecars", "expected"),
    [
        pytest.param(
            ["/a/+p/", "/a/+p/Cls.m", "/"],
            [],
            {"/a/+p/": "a/+p/index", "/a/+p/Cls.m": "a/+p/Cls.m", "/": "root"},
            id="folder-file-root",
        ),
        pytest.param(
            [],
            ["/a/guide.md", "/README.rst", "/a.b.txt"],
            {
                "/a/guide.md": "a/guide-md",
                "/README.rst": "README-rst",
                "/a.b.txt": "a.b-txt",
            },
            id="sidecar-docs",
        ),
        pytest.param(
            ["/my folder/nm_spaced.m", "/données/"],
            [],
            {
                "/my folder/nm_spaced.m": "my~20folder/nm_spaced.m",
                "/données/": "donn~C3~A9es/index",
            },
            id="escaped-folders",
        ),
        pytest.param(
            ["/_util/", "/_util/a.m", "/_x.m", "/b/_c/"],
            [],
            {
                "/_util/": "~5Futil/index",
                "/_util/a.m": "~5Futil/a.m",
                "/_x.m": "_x.m",
                "/b/_c/": "b/~5Fc/index",
            },
            id="rule-4-leading-underscore",
        ),
        pytest.param(
            ["/aux/x.m", "/Nul.m"],
            [],
            {"/aux/x.m": "~61ux/x.m", "/Nul.m": "~4Eul.m"},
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
        ["/guide-md.rst/"],
        ["/guide.md"],
        {},
        {"/guide-md.rst/": "guide-md~2Erst/index", "/guide.md": "guide-md"},
        [("", ("guide-md.rst/", "guide.md"))],
        id="rule-6-folder-named-like-a-page-file",
    ),
    pytest.param(
        ["/" + "Q" * 70 + ".m", "/" + "q" * 70 + ".m"],
        [],
        {},
        {
            "/" + "Q" * 70 + ".m": shortened(("~51" * 70)[:159], "~51" * 70 + ".m"),
            "/" + "q" * 70 + ".m": "q" * 70 + ".m",
        },
        [("", ("Q" * 70 + ".m", "q" * 70 + ".m"))],
        id="rule-5-lengthens-before-rule-8",
    ),
    pytest.param(
        ["/Utils/", "/utils/", "/Utils/x.m"],
        [],
        {},
        {
            "/Utils/": "~55tils/index",
            "/utils/": "utils/index",
            "/Utils/x.m": "~55tils/x.m",
        },
        [("", ("Utils/", "utils/"))],
        id="rule-5-folders",
    ),
    pytest.param(
        ["/Cls.m", "/cls.m.rst/"],
        [],
        {},
        {"/Cls.m": "~43ls.m", "/cls.m.rst/": "cls.m.rst/index"},
        [("", ("Cls.m", "cls.m.rst/"))],
        id="rule-5-page-and-folder",
    ),
    pytest.param(
        ["/Guide-md.rst/"],
        ["/guide.md"],
        {},
        {"/Guide-md.rst/": "~47uide-md.rst/index", "/guide.md": "guide-md"},
        [("", ("Guide-md.rst/", "guide.md"))],
        id="rule-5-not-rule-6",
    ),
    pytest.param(
        ["/Guide-md.rst/"],
        ["/Guide.md"],
        {},
        {"/Guide-md.rst/": "~47uide-md~2Erst/index", "/Guide.md": "~47uide-md"},
        [("", ("Guide-md.rst/", "Guide.md"))],
        id="rule-5-before-rule-6",
    ),
    pytest.param(
        ["/my folder/A.m", "/my folder/a.m"],
        [],
        {},
        {"/my folder/A.m": "my~20folder/~41.m", "/my folder/a.m": "my~20folder/a.m"},
        [("my~20folder", ("A.m", "a.m"))],
        id="rule-5-in-an-escaped-folder",
    ),
    pytest.param(
        ["/Données/", "/données/"],
        [],
        {},
        {"/Données/": "~44onn~C3~A9es/index", "/données/": "donn~C3~A9es/index"},
        [("", ("Données/", "données/"))],
        id="rule-5-keeps-the-hex-digits",
    ),
    pytest.param(
        ["/a/index.rst/"],
        [],
        {},
        {"/a/index.rst/": "a/~69ndex.rst/index"},
        [("a", ("index.rst/",))],
        id="rule-7-own-page",
    ),
    pytest.param(
        ["/Index.rst/"],
        [],
        {},
        {"/Index.rst/": "~49ndex.rst/index"},
        [("", ("Index.rst/",))],
        id="rule-5-own-page",
    ),
    pytest.param(
        ["/contents.rst/", "/a/contents.rst/"],
        [],
        {"tocfile": "contents"},
        {
            "/contents.rst/": "~63ontents.rst/index",
            "/a/contents.rst/": "a/contents.rst/index",
        },
        [("", ("contents.rst/",))],
        id="rule-7-tocfile-at-the-top",
    ),
    pytest.param(
        ["/~x.m", "/~7Ex.m"],
        [],
        {"tocfile": "~7Ex.m"},
        {"/~x.m": "~7E~78.m", "/~7Ex.m": "~7E7Ex.m"},
        [("", ("~x.m",))],
        id="rule-7-keeps-the-escapes-at-the-start",
    ),
    pytest.param(
        ["/" + "f" * 181 + ".m"],
        [],
        {"tocfile": shortened("f" * 160, "f" * 181 + ".m")},
        {
            "/" + "f" * 181 + ".m": shortened(
                "~66" + "f" * 157, "~66" + "f" * 180 + ".m"
            )
        },
        [],
        id="rule-7-tests-the-shortened-name",
    ),
    pytest.param(
        ["/"],
        [],
        {"tocfile": "ROOT"},
        {"/": "~72oot"},
        [],
        id="root-beside-a-tocfile-root",
    ),
    pytest.param(
        ["/"],
        [],
        {"tocfile": "root-2"},
        {"/": "~72oot"},
        [],
        id="root-beside-a-split-tocfile-root",
    ),
    pytest.param(
        ["/"], [], {"tocfile": "api-2"}, {"/": "root"}, [], id="root-beside-api-2"
    ),
    pytest.param(
        ["/"], [], {"tocfile": "root-1"}, {"/": "~72oot"}, [], id="root-beside-root-1"
    ),
    pytest.param(
        ["/"], [], {"tocfile": "root-02"}, {"/": "root"}, [], id="root-beside-root-02"
    ),
    pytest.param(
        [
            "/index-2.rst/",
            "/a/index-12.rst/",
            "/a/index-x.rst/",
            "/index-.rst/",
            "/index-1.rst/",
            "/index-01.rst/",
        ],
        [],
        {},
        {
            "/index-1.rst/": "~69ndex-1.rst/index",
            "/index-01.rst/": "index-01.rst/index",
            "/index-2.rst/": "~69ndex-2.rst/index",
            "/a/index-12.rst/": "a/~69ndex-12.rst/index",
            "/a/index-x.rst/": "a/index-x.rst/index",
            "/index-.rst/": "index-.rst/index",
        },
        [],
        id="rule-7-split-own-page",
    ),
    pytest.param(
        ["/", "/a/", "/b/x.m"],
        [],
        {"tocfile": "contents"},
        {"/": "root", "/a/": "a/index", "/b/x.m": "b/x.m"},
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
    references = [ROOT, file_in("root.m"), file_in("a/guide-md.m"), ref("/a/")]
    sidecars = [file_in("a/guide.md"), file_in("root.md")]
    names = api_page_names(references, sidecars).names
    assert names == {
        ROOT: "root",
        file_in("root.m"): "root.m",
        file_in("a/guide-md.m"): "a/guide-md.m",
        ref("/a/"): "a/index",
        file_in("a/guide.md"): "a/guide-md",
        file_in("root.md"): "root-md",
    }


def test_the_collisions_are_sorted_and_name_the_output_folder():
    result = api_page_names(
        [
            ref(text)
            for text in ["/z/B.m", "/z/b.m", "/x y/C.m", "/x y/c.m", "/A/", "/a/"]
        ]
    )
    assert result.collisions == (
        Collision("", ("A/", "a/")),
        Collision("x~20y", ("C.m", "c.m")),
        Collision("z", ("B.m", "b.m")),
    )


def test_a_name_changes_only_when_it_or_a_folder_of_it_collides():
    alone = pages(["/a/x.m", "/b/y.m"])
    assert pages(["/a/x.m", "/b/y.m", "/c/", "/a/z.m"])["/a/x.m"] == alone["/a/x.m"]
    assert pages(["/a/x.m", "/b/y.m", "/A/"])["/a/x.m"] == alone["/a/x.m"]
    assert pages(["/a/x.m", "/b/y.m", "/B/"])["/b/y.m"] == "b/y.m"
    assert pages(["/a/x.m", "/A/x.m"]) == {"/a/x.m": "a/x.m", "/A/x.m": "~41/x.m"}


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
            [None, "a"],
            {"tocfile": "global-2"},
            {None: "~67lobal", "a": "a"},
            id="tocfile-split",
        ),
        pytest.param(
            [None], {"tocfile": "GLOBAL-2"}, {None: "~67lobal"}, id="tocfile-split-case"
        ),
        pytest.param(
            [None], {"tocfile": "api-2"}, {None: "global"}, id="tocfile-api-2"
        ),
        pytest.param(
            [None], {"tocfile": "global-1"}, {None: "~67lobal"}, id="tocfile-global-1"
        ),
        pytest.param(
            [None], {"tocfile": "global-02"}, {None: "global"}, id="tocfile-global-02"
        ),
        pytest.param(
            ["n" * 200],
            {},
            {
                "n" * 200: "n" * 160
                + "~~"
                + hashlib.sha256(b"n" * 200).hexdigest()[:16].upper()
            },
            id="long",
        ),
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
        pytest.param(
            ["p" * 181],
            {"tocfile": shortened("p" * 160, "p" * 181)},
            {"p" * 181: shortened("~70" + "p" * 157, "~70" + "p" * 180)},
            id="tocfile-tests-the-shortened-name",
        ),
        pytest.param(
            # The page of the file p...p.m at the top, as api_page_names names it.
            ["p" * 180 + ".m"],
            {"taken": {shortened("p" * 160, "p" * 180 + ".m").lower()}},
            {"p" * 180 + ".m": shortened("~70" + "p" * 157, "~70" + "p" * 179 + ".m")},
            id="taken-tests-the-shortened-name",
        ),
        pytest.param(
            # The page of the file x.m at the top, with this tocfile.
            ["x.m"],
            {"tocfile": "x.m", "taken": {"~78.m"}},
            {"x.m": "~78~2Em"},
            id="tocfile-then-taken",
        ),
        pytest.param(
            # The pages of the file p...p.m at the top: the tocfile, and the
            # file's page beside a tocfile of that name.
            ["p" * 180 + ".m"],
            {
                "tocfile": shortened("p" * 160, "p" * 180 + ".m"),
                "taken": {
                    shortened("~70" + "p" * 157, "~70" + "p" * 179 + ".m").lower()
                },
            },
            {
                "p" * 180 + ".m": shortened(
                    "~70~70" + "p" * 154, "~70~70" + "p" * 178 + ".m"
                )
            },
            id="tocfile-then-taken-shortened",
        ),
        pytest.param(["a", "a"], {}, {"a": "a"}, id="repeated"),
        pytest.param(
            ["self", "Self", "a.self", "a.md", "a.RST", "md", "a.mdx"],
            {},
            {
                "self": "~73elf",
                "Self": "Self",
                "a.self": "a.self",
                "a.md": "a~2Emd",
                "a.RST": "a~2ERST",
                "md": "md",
                "a.mdx": "a.mdx",
            },
            id="what-a-toctree-reads-otherwise",
        ),
    ],
)
def test_the_names_of_namespace_pages(namespaces, options, expected):
    assert namespace_page_names(namespaces, **options) == expected


@pytest.mark.parametrize(
    ("name", "number", "expected"),
    [
        ("global", 1, "global-1"),
        ("global", 2, "global-2"),
        ("global", 4, "global-4"),
        ("a/index", 3, "a/index-3"),
    ],
)
def test_a_ranged_page_name(name, number, expected):
    assert ranged_page_name(name, number) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        *((name, True) for name in ("index", "global", "x.m", "_a+@-.b", "n" * 180)),
        *((name, True) for name in ("rst", "index.rst.x", "auxiliary", "..x")),
        *((name, False) for name in ("", ".", "..", "x.", "n" * 181)),
        *((name, False) for name in ("a/b", "a\\b", "a:b", "a b", "~41", "übersicht")),
        *((name, False) for name in ("aux", "Con.x", "index.rst", "a.MD", ".md")),
    ],
)
def test_which_names_an_api_page_can_have_as_written(name, expected):
    assert is_page_name(name) is expected


# --- Stable addresses -------------------------------------------------------

ADDRESSES = [
    (ref("/tools/"), "mat/ref/tools/index"),
    (ref("/+shapes/"), "mat/ref/+shapes/index"),
    (ref("/+shapes/Circle.m"), "mat/ref/+shapes/Circle.m"),
    (ref("/+shapes/Circle.m.area"), "mat/ref/+shapes/Circle.m.area"),
    (namespace_reference("a.b"), "mat/ref/+a/+b"),
    (ref("/my folder/spaced.m"), "mat/ref/my~20folder/spaced.m"),
    (ref("/données/"), "mat/ref/donn~C3~A9es/index"),
    (file_in("café.m"), "mat/ref/caf~C3~A9.m"),
    (file_in("Manual"), "mat/ref/Manual"),
    (file_in("manual"), "mat/ref/manual"),
    (ref("/lib.slx/Group/Gain"), "mat/ref/lib.slx~2FGroup~2FGain"),
    (ROOT, "mat/ref/index"),
    (file_in("index"), "mat/ref/~69ndex"),
    (ref("/_util/x.m"), "mat/ref/~5Futil/x.m"),
]


def test_the_addresses_of_references():
    addresses = ref_addresses([reference for reference, _ in ADDRESSES], suffix=".html")
    assert addresses == dict(ADDRESSES)


def test_a_method_and_a_file_with_one_text_get_one_address():
    # CHF-19: the method `m` of `Odd.m` and the file `Odd.m.m`.
    method = file_in("Odd.m").with_member("m", ".")
    file = file_in("Odd.m.m")
    assert method != file
    assert ref_addresses([method, file], suffix=".html") == {
        method: "mat/ref/Odd.m.m",
        file: "mat/ref/Odd.m.m",
    }


# One set of references with each suffix: the sibling rules compare files.
SUFFIX_SET = ["x", "/x.htm/", "/x.html/", "/+shapes", "/+shapes/Circle.m"]


@pytest.mark.parametrize(
    ("suffix", "expected"),
    [
        (
            ".html",
            [
                "mat/ref/x",
                "mat/ref/x.htm/index",
                "mat/ref/x~2Ehtml/index",
                "mat/ref/+shapes",
                "mat/ref/+shapes/Circle.m",
            ],
        ),
        (
            ".htm",
            [
                "mat/ref/x",
                "mat/ref/x~2Ehtm/index",
                "mat/ref/x.html/index",
                "mat/ref/+shapes",
                "mat/ref/+shapes/Circle.m",
            ],
        ),
        (
            "",
            [
                "mat/ref/x",
                "mat/ref/x.htm/index",
                "mat/ref/x.html/index",
                "mat/ref/+shapes",
                "mat/ref/~2Bshapes/Circle.m",
            ],
        ),
        (
            "_x",
            [
                "mat/ref/x",
                "mat/ref/x.htm/index",
                "mat/ref/x.html/index",
                "mat/ref/+shapes",
                "mat/ref/+shapes/Circle.m",
            ],
        ),
    ],
)
def test_the_suffix_takes_part_in_the_sibling_rules(suffix, expected):
    references = [file_in("x"), *(ref(text) for text in SUFFIX_SET[1:])]
    assert list(ref_addresses(references, suffix=suffix).values()) == expected


# Rule 6 without a `.`: files without an extension, with the suffix "".
@pytest.mark.parametrize(
    ("files", "folders", "expected"),
    [
        pytest.param(
            ["+geom"],
            ["/+geom/"],
            ["mat/ref/+geom", "mat/ref/~2Bgeom/index"],
            id="+geom",
        ),
        pytest.param(
            ["nul"],
            ["/nul/", "/~6Eul/"],
            ["mat/ref/~6Eul", "mat/ref/~6E~75l/index", "mat/ref/~7E6Eul/index"],
            id="escapes-at-the-start-stay",
        ),
        pytest.param(
            ["Ab"],
            ["/Ab/", "/aB/"],
            ["mat/ref/Ab", "mat/ref/~41b/index", "mat/ref/~61B/index"],
            id="in-lower-case",
        ),
        pytest.param(
            ["A"],
            ["/A/", "/~41/"],
            ["mat/ref/A", "mat/ref/~41/index", "mat/ref/~7E41/index"],
            id="a-capital-beside-its-escape",
        ),
        pytest.param(
            [" "],
            ["/ /", "/~20/"],
            ["mat/ref/~20", "mat/ref/~7E20/index", "mat/ref/~7E20/index"],
            id="only-escapes",
        ),
    ],
)
def test_a_folder_named_like_a_page_without_a_dot(files, folders, expected):
    references = [*map(file_in, files), *(ref(text) for text in folders)]
    assert list(ref_addresses(references, suffix="").values()) == expected


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (["shapes.Circle.area"], ["mat/name/shapes.Circle.area"]),
        (["helper"], ["mat/name/helper"]),
        (["index"], ["mat/name/~69ndex"]),
        (["Index"], ["mat/name/~49ndex"]),
        (["index-3"], ["mat/name/~69ndex-3"]),
        (
            ["Foo", "foo", "bar"],
            ["mat/name/Foo", "mat/name/foo", "mat/name/bar"],
        ),
        (["INDEX", "Index"], ["mat/name/~49NDEX", "mat/name/~49ndex"]),
    ],
)
def test_the_addresses_of_names(names, expected):
    addresses = name_addresses(names, suffix=".html")
    assert addresses == dict(zip(names, expected, strict=True))
    assert all(address.startswith(f"{STABLE_FOLDER}/name/") for address in expected)


# Case twins: references or names that differ only in case, in one output
# folder. Each row: the references as text, the MATLAB names, the folders
# whose file system takes twins as one, and the addresses with `.html`.
TWINS = [
    pytest.param(
        ["/geom/Circle.m.area", "/geom/Circle.m.Area", "/geom/Circle.m"],
        ["CaseDemo", "casedemo"],
        set(),
        {
            "/geom/Circle.m.area": "mat/ref/geom/Circle.m.area",
            "/geom/Circle.m.Area": "mat/ref/geom/Circle.m.Area",
            "/geom/Circle.m": "mat/ref/geom/Circle.m",
            "CaseDemo": "mat/name/CaseDemo",
            "casedemo": "mat/name/casedemo",
        },
        id="exact-names",
    ),
    pytest.param(
        ["/geom/Circle.m.area", "/geom/Circle.m.Area", "/geom/Circle.m"],
        ["CaseDemo", "casedemo", "helper"],
        {"mat/ref/geom", "mat/name"},
        {
            "/geom/Circle.m.area": "mat/ref/geom/Circle.m.Area",
            "/geom/Circle.m.Area": "mat/ref/geom/Circle.m.Area",
            "/geom/Circle.m": "mat/ref/geom/Circle.m",
            "CaseDemo": "mat/name/CaseDemo",
            "casedemo": "mat/name/CaseDemo",
            "helper": "mat/name/helper",
        },
        id="one-file-for-twins",
    ),
    pytest.param(
        ["/geom/Circle.m.area", "/geom/Circle.m.Area", "/Geom/x.m"],
        [],
        {"mat/name"},
        {
            "/geom/Circle.m.area": "mat/ref/geom/Circle.m.area",
            "/geom/Circle.m.Area": "mat/ref/geom/Circle.m.Area",
            "/Geom/x.m": "mat/ref/Geom/x.m",
        },
        id="only-where-the-folder-folds",
    ),
    # Twin folders are one folder: their files are compared in it.
    pytest.param(
        ["/utils/a.m", "/Utils/b.m", "/utils/A.m", "/Utils/", "/utils/"],
        [],
        {"mat/ref"},
        {
            "/utils/a.m": "mat/ref/Utils/a.m",
            "/Utils/b.m": "mat/ref/Utils/b.m",
            "/utils/A.m": "mat/ref/Utils/A.m",
            "/Utils/": "mat/ref/Utils/index",
            "/utils/": "mat/ref/Utils/index",
        },
        id="twin-folders",
    ),
    pytest.param(
        ["/utils/a.m", "/Utils/b.m", "/utils/A.m"],
        [],
        {"mat/ref", "mat/ref/Utils"},
        {
            "/utils/a.m": "mat/ref/Utils/A.m",
            "/Utils/b.m": "mat/ref/Utils/b.m",
            "/utils/A.m": "mat/ref/Utils/A.m",
        },
        id="twin-folders-then-their-files",
    ),
    # Rules 7 and 8 keep apart what they change: no twins are left.
    pytest.param(
        ["/x/Index.m", "/x/index.m"],
        ["index", "Index", "a" * 181, "A" * 181],
        {"mat/name", "mat/ref/x"},
        {
            "/x/Index.m": "mat/ref/x/Index.m",
            "/x/index.m": "mat/ref/x/Index.m",
            "index": "mat/name/~69ndex",
            "Index": "mat/name/~49ndex",
            "a" * 181: "mat/name/" + shortened("a" * 160, "a" * 181),
            "A" * 181: "mat/name/" + shortened("A" * 160, "A" * 181),
        },
        id="rules-7-and-8",
    ),
]


@pytest.mark.parametrize(("references", "names", "folding", "expected"), TWINS)
def test_case_twins_keep_their_names_or_share_one(references, names, folding, expected):
    asked: list[str] = []

    def folds_case(folder: str) -> bool:
        asked.append(folder)
        return folder in folding

    addresses = {
        **ref_addresses(
            [ref(text) for text in references], suffix=".html", folds_case=folds_case
        ),
        **name_addresses(names, suffix=".html", folds_case=folds_case),
    }
    assert {str(key): address for key, address in addresses.items()} == expected
    # Asked at most once for a folder, and only for one that holds twins.
    exact = [
        *ref_addresses([ref(text) for text in references], suffix=".html").values(),
        *name_addresses(names, suffix=".html").values(),
    ]
    paths = {("file", address) for address in exact} | {
        ("folder", address.rsplit("/", depth)[0])
        for address in exact
        for depth in range(1, address.count("/"))
    }
    holding = {
        path.rpartition("/")[0].lower()
        for kind, path in paths
        for other_kind, other in paths
        if kind == other_kind and path != other and path.lower() == other.lower()
    }
    assert len(asked) == len(set(asked))
    assert {folder.lower() for folder in asked} <= holding


@pytest.mark.parametrize(
    ("address", "link_suffix", "uri"),
    [
        ("mat/ref/+shapes/Circle.m", ".html", "mat/ref/%2Bshapes/Circle.m.html"),
        ("mat/ref/@Box/index", ".html", "mat/ref/%40Box/index.html"),
        ("mat/ref/my~20folder/a_b-c.d", ".html", "mat/ref/my~20folder/a_b-c.d.html"),
        ("mat/name/helper", "", "mat/name/helper"),
        ("mat/ref/+shapes", "?v=2", "mat/ref/%2Bshapes?v=2"),
    ],
)
def test_the_uri_of_an_address(address, link_suffix, uri):
    assert address_uri(address, link_suffix=link_suffix) == uri


# --- The invariants, over random references ---------------------------------

TOKENS = ["a", "A", "b", "B", "_", ".", "~", " ", "é", "aux", "Aux", "index", "x.rst"]
# Long tokens, which rule 8 shortens: escaped, or with rule 5, they pass 180.
TOKENS += ["é" * 25, "Q" * 70, "q" * 70, "-2"]
SUFFIXES = [".html", ".htm", "", "_x"]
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


def check_invariants(
    names: dict, suffix: str, own: str, top: str = "index", *, twins: bool = False
):
    """Check the first four invariants of the spec for one result.

    With ``twins``, as for stable addresses, two files or two folders may be
    equal in lower case, but a file and a folder may not.
    """
    texts: dict[str, str] = {}
    for reference, name in names.items():
        assert NAME_CHARACTERS.fullmatch(name), name
        assert max(len(segment) for segment in name.split("/")) <= 226, name
        assert texts.setdefault(name, str(reference)) == str(reference)
    files = {name + suffix for name in names.values()}
    folders = {name.rpartition("/")[0] for name in names.values()} - {""}
    folders |= {folder.rpartition("/")[0] for folder in folders} - {""}
    files |= {f"{folder}/{own}{suffix}" for folder in folders} | {top + suffix}
    for paths in (files, folders):
        assert len({path if twins else path.lower() for path in paths}) == len(paths)
    assert not {path.lower() for path in files} & {path.lower() for path in folders}


def check_merged(exact: dict, merged: dict, prefix: str, suffix: str):
    """Check the addresses with every case twin merged, against the exact ones.

    Each is a spelling of the exact one, two are one exactly when the exact
    ones are equal in lower case, and none is equal in lower case to another
    file or folder, as on a file system that ignores case.
    """
    assert set(merged) == set(exact)
    for key, address in merged.items():
        assert address.lower() == exact[key].lower()
        for other in merged:
            same = exact[key].lower() == exact[other].lower()
            assert (address == merged[other]) is same
    names = {address.removeprefix(prefix) for address in merged.values()}
    check_invariants({name: name for name in names}, suffix, "index")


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
    suffix = SUFFIXES[seed % len(SUFFIXES)]
    addresses = ref_addresses(references, suffix=suffix)
    assert set(addresses) == set(references)
    prefix = "mat/ref/"
    assert all(address.startswith(prefix) for address in addresses.values())
    names = {key: address.removeprefix(prefix) for key, address in addresses.items()}
    check_invariants(names, suffix, "index", twins=True)
    merged = ref_addresses(references, suffix=suffix, folds_case=lambda _: True)
    check_merged(addresses, merged, prefix, suffix)
    rng.shuffle(references)
    assert ref_addresses(references, suffix=suffix) == addresses


@pytest.mark.parametrize("seed", range(10))
def test_the_invariants_of_name_addresses(seed):
    rng = random.Random(seed)
    matlab_names = [random_name(rng) for _ in range(rng.randint(1, 30))]
    suffix = SUFFIXES[seed % len(SUFFIXES)]
    addresses = name_addresses(matlab_names, suffix=suffix)
    assert set(addresses) == set(matlab_names)
    names = {
        name: address.removeprefix("mat/name/") for name, address in addresses.items()
    }
    check_invariants(names, suffix, "index", twins=True)
    merged = name_addresses(matlab_names, suffix=suffix, folds_case=lambda _: True)
    check_merged(addresses, merged, "mat/name/", suffix)
    rng.shuffle(matlab_names)
    assert name_addresses(matlab_names, suffix=suffix) == addresses
