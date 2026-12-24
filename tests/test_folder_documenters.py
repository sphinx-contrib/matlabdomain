"""``folder_documenters``: the folder and namespace listings, by the spec.

The builds use a ``conf.py`` whose own ``setup`` calls ``extension.setup_with``
with ``.m``, the made-up file type of the test suite (``toy_file_type``) and
its page part (``toy_pages``), so a listing renders a file type's documenter
as it renders the core's. Each test reads the descriptions of the page, by
their object type and their reference, and the warnings.
"""

import inspect
import re
from pathlib import Path
from typing import Any

import pytest
import toy_pages
from sphinx import addnodes

from sphinxcontrib.matlab import documenters, domain, folder_documenters
from sphinxcontrib.matlab.class_documenters import ClassDocumenter
from sphinxcontrib.matlab.documenters import (
    MEMBER_OPTIONS,
    FunctionDocumenter,
    MatDocumenter,
)
from sphinxcontrib.matlab.folder_documenters import (
    LISTING_OPTIONS,
    FolderDocumenter,
    NamespaceDocumenter,
    directives,
)
from sphinxcontrib.matlab.model import FunctionObject

CONF = """\
import sys
sys.path.insert(0, {tests!r})
from sphinxcontrib.matlab import extension
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from toy_file_type import Toy
import toy_pages
{root}
autodoc_member_order = "alphabetical"
{extra}
def setup(app):
    result = extension.setup_with(
        app,
        FileTypes([MFileType(), Toy()]),
        (*extension.pages(), toy_pages.PAGES),
    )
{setup}
    return result
"""

ROOT_SET = "matlab_src_code_project_root = 'src'"
TESTS = str(Path(__file__).resolve().parent)

SKIPPED: list[tuple[str, str, str, bool]] = []
"""What the callback of ``autodoc-skip-member`` was given, for one test."""

FILES = {
    "tools/greet.m": "function greet(name)\n% GREET Say hello.\nend\n",
    "tools/quiet.m": "function quiet\nend\n",
    "tools/box.toy": "gadget\nA box.\n- Lid\n- Hinge\n",
    "tools/notes.toy": "not a gadget\n",
    "tools/thing.m": "function thing\n% THING A function.\nend\n",
    "tools/thing.toy": "gadget\nA thing.\n",
    "tools/Contents.m": "% TOOLS The tools.\n",
    "tools/odd-name.m": "function odd\n% ODD Not callable.\nend\n",
    "tools/run_me.m": "% RUN_ME A script.\nx = 1;\n",
    "tools/sub/deep.m": "function deep\n% DEEP Below.\nend\n",
    "tools/private/secret.m": "function secret\n% SECRET Private.\nend\n",
    "tools/@Cls/Cls.m": "classdef Cls\n% CLS A class.\nend\n",
    "+pkg/one.m": "function one\n% ONE First.\nend\n",
    "+pkg/shared.m": "function shared\n% SHARED In the first folder.\nend\n",
    "+pkg/@Shape/Shape.m": (
        "classdef Shape\n% SHAPE A class.\n"
        "    properties\n        Size % SIZE The size.\n    end\nend\n"
    ),
    "+pkg/odd-name.m": "function odd\n% ODD In the first folder.\nend\n",
    "+pkg/+inner/in.m": "function in\n% IN Inner.\nend\n",
    "lib/+pkg/two.m": "function two\n% TWO Second.\nend\n",
    "lib/+pkg/shared.m": "function shared\n% SHARED In the second folder.\nend\n",
    "lib/+pkg/odd-name.m": "function odd\n% ODD In the second folder.\nend\n",
    "+solo/alone.m": "function alone\n% ALONE Only.\nend\n",
    "v(2)/f.m": "function f\n% F In a folder with parentheses.\nend\n",
}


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

    def described(self) -> list[str]:
        """Return ``<object type> <text of the signature>`` of each description."""
        found = []
        for description in self.tree.findall(addnodes.desc):
            signature = description.next_node(addnodes.desc_signature)
            text = " ".join(signature.astext().split())
            found.append(f"{description['objtype']} {text}")
        return found

    def lines(self) -> list[str]:
        """Return the warnings of the page, each without its path."""
        return [
            line.split("index.rst:", 1)[-1]
            for line in self.warnings.splitlines()
            if "index.rst:" in line
        ]

    def text(self) -> str:
        """Return the text of the page, its white space joined."""
        return " ".join(self.tree.astext().split())


def build(
    make_app: Any,
    source: Path,
    rst: str,
    *,
    extra: str = "",
    setup: str = "",
    root: str = ROOT_SET,
    files: dict[str, str] | None = None,
) -> Page:
    """Build the project of ``FILES`` below ``src/`` and one page of ``rst``."""
    every = {f"src/{path}": text for path, text in (files or FILES).items()}
    every["conf.py"] = CONF.format(tests=TESTS, root=root, extra=extra, setup=setup)
    every["index.rst"] = "T\n=\n\n" + rst
    for path, content in every.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(content, encoding="utf-8")
    app = make_app("html", srcdir=source)
    app.build()
    return Page(app)


# --- The interface ----------------------------------------------------------


def test_the_options_of_a_listing():
    assert set(LISTING_OPTIONS) == {
        *MEMBER_OPTIONS,
        "synopsis",
        "platform",
        "deprecated",
    }
    assert LISTING_OPTIONS["deprecated"](None) is True
    with pytest.raises(ValueError, match="no argument"):
        LISTING_OPTIONS["deprecated"]("yes")
    assert FolderDocumenter.option_spec is LISTING_OPTIONS
    assert FolderDocumenter.object_class is None
    assert issubclass(NamespaceDocumenter, FolderDocumenter)


def test_directives_makes_two_new_classes_that_hold_the_documenters():
    first = directives([FunctionDocumenter, ClassDocumenter, MatDocumenter])
    second = directives([FunctionDocumenter])
    assert [cls.__name__ for cls in first] == ["AutoFolder", "AutoNamespace"]
    assert first[0] is not second[0]
    held = first[0].documenters  # pyright: ignore[reportAttributeAccessIssue]
    assert held == {FunctionObject: FunctionDocumenter, **_class_of(ClassDocumenter)}
    assert second[1].documenters == {FunctionObject: FunctionDocumenter}  # pyright: ignore[reportAttributeAccessIssue]


def _class_of(documenter: type[MatDocumenter]) -> dict[type, type[MatDocumenter]]:
    assert documenter.object_class is not None
    return {documenter.object_class: documenter}


def test_directives_refuses_two_documenters_of_one_object_class():
    class Twin(FunctionDocumenter):
        pass

    with pytest.raises(
        ValueError,
        match=r"^FunctionDocumenter and Twin both render FunctionObject\.$",
    ):
        directives([FunctionDocumenter, Twin])


# --- What a listing shows ---------------------------------------------------


def test_a_folder_listing_renders_each_file_with_its_own_documenter(make_app, tmp_path):
    page = build(make_app, tmp_path, ".. mat:autofolder:: /tools/\n   :members:\n")
    # A part has no help, so the gadget box shows none without undoc-members.
    assert page.described() == [
        "folder folder tools/",
        "gadget box red",
        "function greet(name)",
        "script run_me",
        "function thing()",
        "gadget thing red",
    ]
    assert page.lines() == []


def test_a_listing_leaves_out_what_is_not_listed_or_has_no_help(make_app, tmp_path):
    page = build(
        make_app,
        tmp_path,
        ".. mat:autofolder:: /tools/\n   :members:\n   :undoc-members:\n",
    )
    shown = page.described()
    # quiet.m has no help: listed with undoc-members. Contents.m is not listed,
    # odd-name.m is not callable, notes.toy has no classification, and
    # subfolders are never listed.
    assert "function quiet()" in shown
    assert [each for each in shown if each.startswith("part")] == [
        "part Hinge",
        "part Lid",
    ]
    left_out = ("Contents", "notes", "odd", "deep", "secret", "Cls")
    assert not any(name in " ".join(shown) for name in left_out)


@pytest.mark.parametrize(
    ("members", "shown", "missing"),
    [
        pytest.param("box", ["gadget box red"], [], id="name-without-extension"),
        pytest.param("box.toy", ["gadget box red"], [], id="name-with-extension"),
        pytest.param(
            "thing",
            ["function thing()", "gadget thing red"],
            [],
            id="two-file-types-one-name",
        ),
        pytest.param("thing.toy", ["gadget thing red"], [], id="one-of-two"),
        pytest.param(
            "Contents.m", ["script tools/Contents.m"], [], id="read-by-name-and-named"
        ),
        # The file has no MATLAB name.
        pytest.param("Contents", [], ["Contents"], id="read-by-name-by-its-stem"),
        pytest.param(
            "odd-name", ["function tools/odd-name.m()"], [], id="not-callable-by-stem"
        ),
        pytest.param(
            "odd-name.m",
            ["function tools/odd-name.m()"],
            [],
            id="not-callable-by-file-name",
        ),
        pytest.param("quiet", [], [], id="named-without-help"),
        pytest.param("notes", [], ["notes"], id="no-classification"),
        pytest.param("sub/deep", [], ["sub/deep"], id="path-below"),
        pytest.param("secret, nosuch", [], ["secret", "nosuch"], id="not-in-folder"),
    ],
)
def test_names_in_members(make_app, tmp_path, members, shown, missing):
    page = build(
        make_app, tmp_path, f".. mat:autofolder:: /tools/\n   :members: {members}\n"
    )
    assert page.described()[1:] == shown
    assert page.lines() == [
        f"4: WARNING: [sphinxcontrib-matlabdomain] missing attribute mentioned in "
        f":members:: folder tools/, attribute {name} [mat.not_found]"
        for name in missing
    ]


@pytest.mark.parametrize(
    ("order", "shown"),
    [
        pytest.param(
            "bysource",
            ["box", "greet(name)", "run_me", "thing()", "thing"],
            id="bysource-the-order-of-the-references",
        ),
        pytest.param(
            "alphabetical",
            ["box", "greet(name)", "run_me", "thing()", "thing"],
            id="alphabetical",
        ),
        pytest.param(
            "groupwise",
            ["box", "run_me", "thing", "greet(name)", "thing()"],
            id="groupwise-by-the-documenters-order",
        ),
    ],
)
def test_the_order_of_a_listing(make_app, tmp_path, order, shown):
    page = build(
        make_app,
        tmp_path,
        f".. mat:autofolder:: /tools/\n   :members:\n   :member-order: {order}\n",
    )
    names = [each.removesuffix(" red").split(" ")[-1] for each in page.described()[1:]]
    assert names == shown


def test_bysource_follows_the_texts_of_the_references(make_app, tmp_path):
    files = {
        "f/b.m": "function b\n% B b.\nend\n",
        "f/a.toy": "gadget\nA a.\n",
        "f/C.m": "function C\n% C c.\nend\n",
    }
    page = build(
        make_app,
        tmp_path,
        ".. mat:autofolder:: /f/\n   :members:\n   :member-order: bysource\n",
        files=files,
    )
    assert page.described()[1:] == ["function C()", "gadget a red", "function b()"]


def test_the_skip_event_gets_the_listing_and_decides(make_app, tmp_path):
    setup = (
        "    import test_folder_documenters as tests\n"
        "    def skip(app, what, name, obj, skip, options):\n"
        "        tests.SKIPPED.append((what, name, type(obj).__name__, skip))\n"
        "        return name == 'greet' or None\n"
        "    app.connect('autodoc-skip-member', skip)\n"
    )
    SKIPPED.clear()
    page = build(
        make_app,
        tmp_path,
        ".. mat:autofolder:: /tools/\n   :members:\n",
        setup=setup,
    )
    assert ("folder", "greet", "FunctionObject", False) in SKIPPED
    assert ("folder", "quiet", "FunctionObject", True) in SKIPPED
    assert "function greet(name)" not in page.described()


def test_options_reach_the_description_and_the_files(make_app, tmp_path):
    page = build(
        make_app,
        tmp_path,
        ".. mat:autofolder:: /tools/\n"
        "   :members: box\n"
        "   :no-index:\n"
        "   :synopsis: The tools.\n"
        "   :platform: Linux\n"
        "   :deprecated:\n"
        "   :exclude-members: Lid\n"
        "\n"
        "   Text after the description.\n",
    )
    assert page.described() == ["folder folder tools/", "gadget box red"]
    text = page.text()
    assert text.index("box") > text.index("Text after the description.")
    signatures = list(page.tree.findall(addnodes.desc_signature))
    assert all(not signature["ids"] for signature in signatures)


def test_a_namespace_lists_all_its_folders_and_their_classes(make_app, tmp_path):
    page = build(make_app, tmp_path, ".. mat:autonamespace:: pkg\n   :members:\n")
    assert page.described() == [
        "namespace namespace pkg",
        "class class pkg.Shape",
        "attribute Size",
        "function pkg.one()",
        "function pkg.shared()",
        "function pkg.shared()",
        "function pkg.two()",
    ]
    assert page.lines() == [
        "4: WARNING: [sphinxcontrib-matlabdomain] 'pkg.shared' matches several "
        "objects: +pkg/shared.m, lib/+pkg/shared.m; each is documented; link to one "
        "by its path reference [mat.ambiguous]"
    ]
    # A class in a listing shows its members (Size): the listing hands them on.


def test_files_that_are_not_callable_share_no_name(make_app, tmp_path):
    page = build(
        make_app, tmp_path, ".. mat:autonamespace:: pkg\n   :members: odd-name\n"
    )
    assert page.described()[1:] == [
        "function +pkg/odd-name.m()",
        "function lib/+pkg/odd-name.m()",
    ]
    assert page.lines() == []


def test_a_folder_listing_lists_no_class_folder(make_app, tmp_path):
    page = build(make_app, tmp_path, ".. mat:autofolder:: /+pkg/\n   :members:\n")
    shown = page.described()
    assert "class class pkg.Shape" not in shown
    assert "function pkg.one()" in shown


def test_the_files_of_a_listing_are_noted_shown_or_not(make_app, tmp_path):
    page = build(make_app, tmp_path, ".. mat:autofolder:: /tools/\n   :members: box\n")
    noted = {str(each) for each in domain.of(page.app.env).records.rendered["index"]}
    assert noted == {
        "tools/Contents.m",
        "tools/box.toy",
        "tools/greet.m",
        "tools/notes.toy",
        "tools/odd-name.m",
        "tools/quiet.m",
        "tools/run_me.m",
        "tools/thing.m",
        "tools/thing.toy",
    }


def test_without_members_nothing_is_listed_or_noted(make_app, tmp_path):
    page = build(make_app, tmp_path, ".. mat:autofolder:: /tools/\n")
    assert page.described() == ["folder folder tools/"]
    assert "index" not in domain.of(page.app.env).records.rendered


def test_a_documenter_that_is_not_given_is_not_listed(make_app, tmp_path):
    setup = (
        "    from sphinxcontrib.matlab import documenters, folder_documenters\n"
        "    only = [documenters.FunctionDocumenter]\n"
        "    folder, _ = folder_documenters.directives(only)\n"
        "    app.add_directive_to_domain('mat', 'autofolder', folder, override=True)\n"
    )
    page = build(
        make_app, tmp_path, ".. mat:autofolder:: /tools/\n   :members:\n", setup=setup
    )
    assert page.described() == [
        "folder folder tools/",
        "function greet(name)",
        "function thing()",
    ]
    noted = domain.of(page.app.env).records.rendered["index"]
    assert "tools/box.toy" in {str(each) for each in noted}


# --- The argument and its warnings ------------------------------------------


@pytest.mark.parametrize(
    ("rst", "shown", "warnings"),
    [
        pytest.param(".. mat:autofolder:: ./\n", ["folder folder ./"], [], id="root"),
        pytest.param(".. mat:autofolder:: /\n", ["folder folder ./"], [], id="dot"),
        pytest.param(
            ".. mat:autofolder:: tools\n", ["folder folder tools/"], [], id="no-slash"
        ),
        pytest.param(
            ".. mat:autofolder:: solo\n",
            ["folder namespace solo"],
            [],
            id="namespace-of-one-folder",
        ),
        pytest.param(
            ".. mat:autofolder:: pkg\n",
            [],
            [
                "4: WARNING: [sphinxcontrib-matlabdomain] 'pkg' matches several "
                "objects: +pkg/, lib/+pkg/; use a path reference for one folder, or "
                "mat:namespace, mat:autonamespace or :mat:namespace: for the whole "
                "namespace [mat.ambiguous]"
            ],
            id="several-folders",
        ),
        *(
            pytest.param(
                f"{before}.. mat:autofolder:: {text}\n",
                [],
                [
                    f"{line}: WARNING: [sphinxcontrib-matlabdomain] don't know which "
                    f"object to document for {text!r} (use a path reference from the "
                    "project root, such as tools/, or the MATLAB name of a namespace "
                    "of one folder) [mat.not_found]"
                ],
                id=f"no-folder-{case}",
            )
            for case, before, line, text in (
                ("missing", "", 4, "nothere/"),
                # mat:autofolder does not read from the current folder.
                (
                    "below-the-current-folder",
                    ".. mat:currentfolder:: tools\n\n",
                    6,
                    "sub/",
                ),
                ("unclosed-parenthesis", "", 4, "tools/(x"),
            )
        ),
        pytest.param(
            ".. mat:autofolder:: v(2)\n   :members:\n",
            ["folder folder v(2)/", "function f()"],
            [],
            id="a-folder-name-with-parentheses",
        ),
        pytest.param(
            ".. mat:autofolder:: /tools/\n   :deprecated: yes\n",
            [],
            [
                "4: ERROR: [sphinxcontrib-matlabdomain] An option to mat:autofolder "
                "is either unknown or has an invalid value: no argument is allowed; "
                '"yes" supplied [mat.directive]'
            ],
            id="a-value-on-a-flag",
        ),
        *(
            pytest.param(
                f".. mat:autofolder:: {text}\n",
                [],
                [
                    f"4: WARNING: [sphinxcontrib-matlabdomain] {text!r} is no "
                    "folder of the project and cannot be the path of one; write a "
                    'path such as tools/ or "two  spaces/", or the MATLAB name of a '
                    "namespace [mat.directive]"
                ],
                id=f"no-folder-as-for-mat-folder-{case}",
            )
            for case, text in (
                ("double-slash", "a//b"),
                ("unclosed-quote", '"tools'),
                ("text-after-quote", '"tools/" x'),
                ("a-file", "tools/greet.m"),
            )
        ),
        pytest.param(
            ".. mat:autofolder:: /tools/@Cls/\n   :members:\n",
            ["folder tools/@Cls/"],
            [
                "4: WARNING: [sphinxcontrib-matlabdomain] tools/@Cls/ is a class "
                "folder; document its class instead [mat.directive]"
            ],
            id="class-folder",
        ),
        pytest.param(
            ".. mat:autonamespace:: nothere\n",
            [],
            [
                "4: WARNING: [sphinxcontrib-matlabdomain] 'nothere' is not a "
                "namespace of the project; write the MATLAB name of a namespace (a.b "
                "for +a/+b/) [mat.not_found]"
            ],
            id="no-namespace",
        ),
        pytest.param(
            ".. mat:autofolder:: /tools/(a) -> b\n",
            ["folder folder tools/"],
            [
                "4: WARNING: [sphinxcontrib-matlabdomain] signature arguments or "
                "return annotation given for autofolder tools/ [mat.directive]"
            ],
            id="folder-arguments",
        ),
        pytest.param(
            ".. mat:autonamespace:: solo(a)\n",
            ["namespace namespace solo"],
            [
                "4: WARNING: [sphinxcontrib-matlabdomain] signature arguments or "
                "return annotation given for autonamespace solo [mat.directive]"
            ],
            id="namespace-arguments",
        ),
        pytest.param(
            ".. mat:autofolder:: /tools/\n   :nosuch:\n",
            [],
            [
                "4: ERROR: [sphinxcontrib-matlabdomain] An option to mat:autofolder "
                "is either unknown or has an invalid value: unknown option 'nosuch' "
                "[mat.directive]"
            ],
            id="unknown-option",
        ),
    ],
)
def test_the_argument_of_a_listing(make_app, tmp_path, rst, shown, warnings):
    page = build(make_app, tmp_path, rst)
    assert page.described() == shown
    assert page.lines() == warnings


VAULT = (
    "classdef Vault\n% VAULT A class.\n"
    "    properties (Access = private)\n        Secret % SECRET Private.\n    end\n"
    "    properties (Hidden)\n        Unseen % UNSEEN Hidden.\n    end\n"
    "    properties\n        Bare\n        Open % OPEN Public.\n    end\nend\n"
)
VAULT_DEFAULTS = (
    "autodoc_default_options = "
    "{'private-members': True, 'hidden-members': True, 'undoc-members': True}"
)


@pytest.mark.parametrize(
    ("rst", "extra", "shown"),
    [
        # A written value replaces a default the files refuse, which is never
        # converted for the listing or for the files it lists.
        (
            ".. mat:autofolder:: /tools/\n   :members: greet\n"
            "   :member-order: bysource\n",
            "autodoc_default_options = {'member-order': 'bogus'}",
            ["function greet(name)"],
        ),
        # A default the listing turns off stays off in its classes.
        (
            ".. mat:autofolder:: /tools/\n   :members: Vault\n",
            VAULT_DEFAULTS,
            [
                "class class Vault",
                "attribute Bare",
                "attribute Open",
                "attribute Secret",
                "attribute Unseen",
            ],
        ),
        (
            ".. mat:autofolder:: /tools/\n   :members: Vault\n   :no-private-members:\n",
            VAULT_DEFAULTS,
            [
                "class class Vault",
                "attribute Bare",
                "attribute Open",
                "attribute Unseen",
            ],
        ),
        (
            ".. mat:autofolder:: /tools/\n   :members: Vault\n   :no-hidden-members:\n",
            VAULT_DEFAULTS,
            [
                "class class Vault",
                "attribute Bare",
                "attribute Open",
                "attribute Secret",
            ],
        ),
        (
            ".. mat:autofolder:: /tools/\n   :members: Vault\n   :no-undoc-members:\n",
            VAULT_DEFAULTS,
            [
                "class class Vault",
                "attribute Open",
                "attribute Secret",
                "attribute Unseen",
            ],
        ),
        (
            ".. mat:autonamespace:: pkg\n   :members: Vault\n   :no-private-members:\n",
            VAULT_DEFAULTS,
            [
                "class class pkg.Vault",
                "attribute Bare",
                "attribute Open",
                "attribute Unseen",
            ],
        ),
    ],
    ids=["refused", "defaults", "private", "hidden", "undoc", "namespace"],
)
def test_the_listing_decides_over_the_defaults_of_its_files(
    make_app, tmp_path, rst, extra, shown
):
    files = {**FILES, "tools/Vault.m": VAULT, "+pkg/Vault.m": VAULT}
    page = build(make_app, tmp_path, rst, extra=extra, files=files)
    assert page.described()[1:] == shown
    assert page.lines() == []


def test_a_default_that_a_listed_files_documenter_refuses_is_an_error(
    make_app, tmp_path
):
    setup = (
        "    from docutils.parsers.rst import directives\n"
        "    from sphinxcontrib.matlab import documenters, folder_documenters\n"
        "    class Strict(documenters.FunctionDocumenter):\n"
        "        option_spec = {\n"
        "            **documenters.BASE_OPTIONS, 'width': directives.positive_int\n"
        "        }\n"
        "    folder, _ = folder_documenters.directives([Strict])\n"
        "    app.add_directive_to_domain('mat', 'autofolder', folder, override=True)\n"
    )
    page = build(
        make_app,
        tmp_path,
        ".. mat:autofolder:: /tools/\n   :members: greet, thing\n",
        extra="autodoc_default_options = {'width': 'wide'}",
        setup=setup,
    )
    assert page.described() == ["folder folder tools/"]
    refused = (
        "4: ERROR: [sphinxcontrib-matlabdomain] An option to mat:autofunction is "
        "either unknown or has an invalid value: invalid literal for int() with "
        "base 10: 'wide' [mat.directive]"
    )
    assert page.lines() == [refused, refused]


def test_without_a_project_root_the_warning_says_so(make_app, tmp_path):
    page = build(make_app, tmp_path, ".. mat:autofolder:: /tools/\n", root="")
    assert page.lines() == [
        "4: WARNING: [sphinxcontrib-matlabdomain] don't know which object to "
        "document for 'tools/': matlab_src_code_project_root is not set, so the "
        "project has no files [mat.not_found]"
    ]


def test_inherited_members_written_while_the_setting_is_off_warns_once(
    make_app, tmp_path
):
    page = build(
        make_app,
        tmp_path,
        ".. mat:autonamespace:: pkg\n   :members:\n   :inherited-members:\n",
    )
    assert [line for line in page.lines() if "inherited" in line] == [
        "4: WARNING: [sphinxcontrib-matlabdomain] :inherited-members: needs "
        "matlab_inherited_members = True in conf.py; the inherited members are "
        "left out [mat.directive]"
    ]


def test_the_module_knows_no_documenter():
    source = Path(folder_documenters.__file__).read_text(encoding="utf-8")
    for name in ("FunctionDocumenter", "ClassDocumenter", "toy", ".m'", '".m"'):
        assert name not in source
    assert documenters.not_found.__module__ == "sphinxcontrib.matlab.documenters"
    assert toy_pages.GadgetDocumenter.object_class is not None
