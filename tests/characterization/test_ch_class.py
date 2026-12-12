"""CH-CLASS: class documentation.

The fixture ``class-features`` holds small classes in ``src/`` and one page
per scenario: ``attrs`` (class attributes and bases), ``props`` (property
defaults, specs and attributes), ``methods`` (method attributes), ``events``
(events and enumerations), ``getset`` (property methods and converters),
``inherit`` and ``inherit_off`` (inherited members) and ``signature`` (the
class signature line). Each scenario builds its page alone, as the root page
(the other pages are removed from the copy), so its warnings are its own.

``class-skip`` is laid over a copy of ``roots/test_skip_member``: a class
whose member ``second`` the root's ``autodoc-skip-member`` hook skips.
The other reused roots (``test_classfolder``, ``test_documented_properties``)
are built as they are.
"""

import shutil

from characterization.charsnap import PROJECTS, Build, build, copy_project, scenario

FEATURES = "class-features"
#: The pages of ``class-features``.
_PAGES = (
    "attrs",
    "props",
    "methods",
    "events",
    "getset",
    "inherit",
    "inherit_off",
    "signature",
)


def _page_build(tmp_path, page, conf=None, nitpicky=True, case=""):
    """Return the build of ``class-features`` with ``page`` as its only page,
    the root page, in ``tmp_path/case``.
    """
    folder = tmp_path / case if case else tmp_path
    src = copy_project(
        FEATURES,
        folder,
        remove=[f"{name}.rst" for name in _PAGES if name != page],
    )
    result = build(
        src, folder, conf={"root_doc": page, **(conf or {})}, nitpicky=nitpicky
    )
    assert result.exception is None
    return result


def _files(result: Build, pages, prefix=""):
    """Return the pages, inventory and warnings of ``result`` for a snapshot,
    below the case folder ``prefix``.
    """
    found = {
        **result.pages(pages),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }
    return {prefix + name: text for name, text in found.items()}


def _page_files(tmp_path, page, conf=None, case=""):
    """Build ``page`` of ``class-features`` (in the case folder ``case``) and
    return its snapshot files.
    """
    result = _page_build(tmp_path, page, conf=conf, case=case)
    return _files(result, [page], f"{case}/" if case else "")


@scenario(
    "CH-CLASS-01",
    fixture=FEATURES,
    intent="classdef attributes Abstract, Sealed, HandleCompatible, Hidden, "
    "ConstructOnLoad and AllowedSubclasses, and bases (handle, a project class, "
    "several with a mixin): the class signature line and the Bases line of "
    ":show-inheritance:",
)
def test_ch_class_01_class_attributes(tmp_path, snapshot):
    """Page ``attrs``: five classes, each with ``:show-inheritance:`` and no
    members, ``nitpicky`` on.
    """
    snapshot(_page_files(tmp_path, "attrs"))


@scenario(
    "CH-CLASS-02",
    fixture=FEATURES,
    intent="property defaults (two over three lines, with and without ...) "
    "and specs (size, class, validators) with matlab_show_property_default_value and "
    "matlab_show_property_specs on (default) and each off; the attribute "
    "words for Constant, Dependent, SetAccess, GetAccess, Access and Hidden "
    "properties",
    defects=("CHF-40",),
)
def test_ch_class_02_property_defaults_specs(tmp_path, snapshot):
    """Page ``props``: one class with every kind of property, documented with
    ``:members:`` and the protected, private and hidden options; built with
    both values on, the default value off and the specs off.
    """
    snapshot(
        {
            **_page_files(tmp_path, "props", case="default"),
            **_page_files(
                tmp_path,
                "props",
                conf={"matlab_show_property_default_value": False},
                case="no-default-value",
            ),
            **_page_files(
                tmp_path,
                "props",
                conf={"matlab_show_property_specs": False},
                case="no-specs",
            ),
        }
    )


@scenario(
    "CH-CLASS-03",
    fixture=FEATURES,
    intent="method attributes Static, Abstract (a methods block without "
    "bodies), Access protected and private, Hidden, Sealed, and the "
    "constructor: summary sections, attribute words, and which ones "
    ":members: alone leaves out",
)
def test_ch_class_03_method_attributes(tmp_path, snapshot):
    """Page ``methods``: an abstract class with a method of each attribute,
    documented with every access option, then with ``:members:`` alone
    (``:no-index:``).
    """
    snapshot(_page_files(tmp_path, "methods"))


@scenario(
    "CH-CLASS-04",
    fixture=FEATURES,
    intent="events with ListenAccess (protected, private), NotifyAccess and "
    "Hidden attributes under :members:; an enumeration whose values have "
    "constructor arguments; an enumeration "
    "deriving from int32: Event Summary, Enumeration Values and their "
    "arguments",
)
def test_ch_class_04_events_enumerations(tmp_path, snapshot):
    """Page ``events``: ``Signal`` (five event blocks), ``Color`` (values with
    three arguments, one without help) and ``Level < int32`` with
    ``:show-inheritance:``, each with ``:members:``.
    """
    snapshot(_page_files(tmp_path, "events"))


@scenario(
    "CH-CLASS-05",
    fixture=FEATURES,
    intent="get.Value and set.Value methods and the dotted converter zoo.Kelvin "
    "are not documented, with :members: and with :undoc-members:; a built-in "
    "converter (double) is; a role to Temp.get.Value",
)
def test_ch_class_05_property_methods(tmp_path, snapshot):
    """Page ``getset``: ``Temp`` with help in its get., set. and converter
    methods, documented with ``:members:`` and again with ``:undoc-members:``
    (``:no-index:``); roles to ``Temp.double`` and ``Temp.get.Value``,
    ``nitpicky`` on.
    """
    snapshot(_page_files(tmp_path, "getset"))


@scenario(
    "CH-CLASS-06",
    fixture="roots/test_classfolder",
    intent="class folders @First (with private/ and a dlls/ subfolder), "
    "src/@Second and +pkg/@Third: the method files among the methods, "
    "their help and signatures",
)
def test_ch_class_06_class_folder(tmp_path, snapshot):
    """A copy of ``roots/test_classfolder``: three class folders with a method
    file each, one page each with ``:members:`` and ``:show-inheritance:``;
    the root's conf (``nitpicky`` on).
    """
    src = copy_project("roots/test_classfolder", tmp_path)
    result = build(src, tmp_path)
    assert result.exception is None
    snapshot(_files(result, ["index_first", "index_second", "index_third"]))


@scenario(
    "CH-CLASS-07",
    fixture=FEATURES,
    intent=":inherited-members: on a diamond Bottom < Left & Right (both < "
    "zoo.Top < handle) with matlab_inherited_members off (default) and on: "
    "which members are inherited, from which owner (depth-first, first owner "
    "wins), Inherited from lines and link targets",
)
def test_ch_class_07_inherited_members(tmp_path, snapshot):
    """Page ``inherit``: ``Bottom`` with ``:members:``, ``:inherited-members:``
    and ``:show-inheritance:``; its bases without members. Built with
    ``matlab_inherited_members`` off and on.
    """
    snapshot(
        {
            **_page_files(tmp_path, "inherit", case="off"),
            **_page_files(
                tmp_path, "inherit", conf={"matlab_inherited_members": True}, case="on"
            ),
        }
    )


@scenario(
    "CH-CLASS-08",
    fixture=FEATURES,
    intent=":inherited-members: written in autoclass and autofolder directives "
    "while matlab_inherited_members is off: one mat.directive warning per "
    "directive; set in autodoc_default_options: one warning for the build",
)
def test_ch_class_08_inherited_members_off(tmp_path, snapshot):
    """Page ``inherit_off``: two autoclass and one autofolder directive with
    ``:inherited-members:`` and one without; then the page with the options
    removed and ``autodoc_default_options`` setting ``inherited-members``
    (its page is asserted equal to the first one, so not snapshotted).
    """
    written = _page_files(tmp_path, "inherit_off", case="directive")
    folder = tmp_path / "default-options"
    page = (PROJECTS / FEATURES / "inherit_off.rst").read_text(encoding="utf-8")
    page = "".join(
        line
        for line in page.splitlines(keepends=True)
        if ":inherited-members:" not in line
    )
    src = copy_project(
        FEATURES,
        folder,
        files={"inherit_off.rst": page},
        remove=[f"{name}.rst" for name in _PAGES if name != "inherit_off"],
    )
    result = build(
        src,
        folder,
        conf={
            "root_doc": "inherit_off",
            "autodoc_default_options": {"inherited-members": True},
        },
        nitpicky=True,
    )
    assert result.exception is None
    found = _files(result, ["inherit_off"], "default-options/")
    # The same page as with the written options: only the warnings differ.
    page_file = "pages/inherit_off.txt"
    assert (
        found.pop(f"default-options/{page_file}") == written[f"directive/{page_file}"]
    )
    snapshot({**written, **found})


@scenario(
    "CH-CLASS-09",
    fixture=FEATURES,
    intent="matlab_class_signature off (default) and on: the class signature "
    "line of a class with constructor arguments (x, y, varargin) and of one "
    "without a constructor",
)
def test_ch_class_09_class_signature(tmp_path, snapshot):
    """Page ``signature``: ``Point`` and ``Bare`` without members, then
    ``Point`` with ``:members:`` (``:no-index:``); built with the value off
    and on.
    """
    snapshot(
        {
            **_page_files(tmp_path, "signature", case="off"),
            **_page_files(
                tmp_path, "signature", conf={"matlab_class_signature": True}, case="on"
            ),
        }
    )


#: The hook of ``roots/test_skip_member`` returns ``name == "second"``: False,
#: "do not skip", for every other member. This one leaves them to the options.
_NONE_HOOK = 'return True if name == "second" else None'


def _gadget_build(tmp_path, case, hook=None):
    """Return the build of ``roots/test_skip_member`` with ``class-skip`` laid
    over it and ``gadget`` the root page, in ``tmp_path/case``; ``hook``
    replaces the return line of the root's ``autodoc-skip-member`` hook.
    """
    folder = tmp_path / case
    src = copy_project("roots/test_skip_member", folder, remove=["index.rst"])
    shutil.copytree(PROJECTS / "class-skip", src, dirs_exist_ok=True)
    if hook is not None:
        conf = src / "conf.py"
        text = conf.read_text(encoding="utf-8")
        assert 'return name == "second"' in text
        conf.write_text(text.replace('return name == "second"', hook), "utf-8")
    result = build(src, folder, conf={"root_doc": "gadget"})
    assert result.exception is None
    return _files(result, ["gadget"], f"{case}/")


@scenario(
    "CH-CLASS-10",
    fixture="roots/test_skip_member, class-skip",
    intent=":members: with names, :exclude-members:, :private-members: (all and "
    "named) under an autodoc-skip-member hook that returns False for every "
    "name but second (then private and undocumented members are documented "
    "too) and under one that returns None: which class members each "
    "directive documents",
    defects=("CHF-39",),
)
def test_ch_class_10_member_selection(tmp_path, snapshot):
    """A copy of ``roots/test_skip_member`` (its hook skips ``second``): its
    autofolder page as it is (``folder``); then with ``class-skip`` laid over
    it and ``gadget`` the root page: five autoclass directives of
    ``lib/Gadget.m`` with different member options, under the root's hook
    (``class-false-hook``) and a hook returning None for the other names
    (``class-none-hook``).
    """
    folder = tmp_path / "folder"
    src = copy_project("roots/test_skip_member", folder)
    root = build(src, folder)
    assert root.exception is None
    snapshot(
        {
            **_files(root, ["index"], "folder/"),
            **_gadget_build(tmp_path, "class-false-hook"),
            **_gadget_build(tmp_path, "class-none-hook", _NONE_HOOK),
        }
    )


@scenario(
    "CH-CLASS-11",
    fixture="roots/test_documented_properties",
    intent="documented against undocumented properties and methods: "
    ":no-undoc-members: with an empty :exclude-members:, :undoc-members: with "
    "an excluded method, autoattribute by name and by path, a constructor "
    "named unlike its class",
    defects=("CHF-18",),
)
def test_ch_class_11_documented_members(tmp_path, snapshot):
    """A copy of ``roots/test_documented_properties`` as it is: an autofolder
    page and one page per class (``nitpicky`` on in its conf).
    """
    src = copy_project("roots/test_documented_properties", tmp_path)
    result = build(src, tmp_path)
    assert result.exception is None
    snapshot(_files(result, ["index", "index_first", "index_second"]))
