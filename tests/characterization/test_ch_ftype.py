"""CH-FTYPE: file types (.m, .mlapp).

``projects/ftype-mlapp`` has one page per scenario (each scenario builds
its page alone, as the root page) and the ``.m`` files those pages name;
every ``.mlapp`` file is written by the test at run time (a copy of
``projects/test_data/Application.mlapp``, a small zip made here, or
malformed bytes), so each build holds only the apps its scenario is about.
``projects/ftype-m`` holds function files with different signatures.
"""

import io
import zipfile
from collections.abc import Mapping
from pathlib import Path

from project_folders import every_folder

from characterization.charsnap import PROJECTS, Build, build, copy_project, scenario

APP = (PROJECTS / "test_data" / "Application.mlapp").read_bytes()

# The pages of ``projects/ftype-mlapp``: each scenario builds one alone.
_MLAPP_PAGES = ("index", "app", "folder", "twin", "kinds", "broken", "namespace")

_META = "metadata/appMetadata.xml"
_CORE = "metadata/coreProperties.xml"
_DOCUMENT = "matlab/document.xml"


def _meta(description: str = "") -> str:
    """Return an ``appMetadata.xml`` with ``description`` (none if empty)."""
    inner = f"<description>{description}</description>" if description else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?><metadata xmlns="http://schemas.'
        f'mathworks.com/appDesigner/app/2017/appMetadata">{inner}</metadata>'
    )


def _core(summary: str = "") -> str:
    """Return a ``coreProperties.xml`` with ``summary`` (none if empty)."""
    inner = f"<dc:description>{summary}</dc:description>" if summary else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?><cp:coreProperties xmlns:cp="http://'
        'schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        f'xmlns:dc="http://purl.org/dc/elements/1.1/">{inner}</cp:coreProperties>'
    )


def _zip(members: Mapping[str, str]) -> bytes:
    """Return the bytes of a zip file of ``{member name: text}``."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, text in members.items():
            archive.writestr(name, text)
    return data.getvalue()


#: An app whose summary and description are both empty.
BLANK = _zip({_META: _meta(), _CORE: _core(), _DOCUMENT: "<document/>"})


def _mlapp_build(tmp_path: Path, page: str, files: Mapping[str, str | bytes]) -> Build:
    """Build ``ftype-mlapp`` with ``page`` as its only page, with ``-n``.

    ``page`` is the root page; the other pages are removed from the copy.
    ``files`` (the apps, and a page that replaces one) are written over it.
    """
    source = copy_project("ftype-mlapp", tmp_path, files=files)
    for name in _MLAPP_PAGES:
        if name != page:
            (source / f"{name}.rst").unlink()
    conf = {
        "root_doc": page,
        "matlab_src_search_path": every_folder(source / "src"),
    }
    return build(source, tmp_path, conf=conf, nitpicky=True, pages=(page,))


def _snapshot_files(result: Build, prefix: str = "") -> dict[str, str]:
    """Return the page, inventory and warnings of ``result`` for a snapshot.

    Each name is below ``prefix``: a case folder with its ``/``, or empty.
    """
    files = {
        **result.pages(),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }
    return {prefix + name: text for name, text in files.items()}


@scenario(
    "CH-FTYPE-01",
    fixture="ftype-mlapp",
    intent="mat:autoapplication of an app by path and by MATLAB name: help "
    "(summary, then description), a signature without parentheses, the "
    "mat:application inventory entry; :mat:app: and :mat:obj: link, and so "
    "do :mat:func: and :mat:class: to an app, under -n",
    defects=("CHF-12",),
)
def test_ch_ftype_01_autoapplication(tmp_path, snapshot):
    """Page ``app``: an app by path and one by MATLAB name, and roles.

    ``apps/Application.mlapp`` by path and ``Viewer`` (a copy) by MATLAB
    name, then roles to them by name, path, the wrong kind and a
    name that matches nothing.
    """
    result = _mlapp_build(
        tmp_path,
        "app",
        {"src/apps/Application.mlapp": APP, "src/apps/Viewer.mlapp": APP},
    )
    snapshot(_snapshot_files(result))


@scenario(
    "CH-FTYPE-02",
    fixture="ftype-mlapp",
    intent="apps in mat:autofolder with :members: and with :members: "
    ":undoc-members:: whether an app with help and one without are listed, "
    "how, and next to a function",
)
def test_ch_ftype_02_app_in_folder(tmp_path, snapshot):
    """Page ``folder``: two folders with a function and two apps each.

    ``lista/`` and ``listb/`` each hold a function, an app with help (a copy
    of ``Application.mlapp``) and an app whose summary and description are
    empty.
    """
    result = _mlapp_build(
        tmp_path,
        "folder",
        {
            "src/lista/AppA.mlapp": APP,
            "src/lista/BlankA.mlapp": BLANK,
            "src/listb/AppB.mlapp": APP,
            "src/listb/BlankB.mlapp": BLANK,
        },
    )
    snapshot(_snapshot_files(result))


_TWIN_DIRECTIVES = """\
Same name, two files
====================

.. mat:autofunction:: thing

.. mat:autoapplication:: thing

Roles: :mat:obj:`thing`, :mat:func:`thing`, :mat:app:`thing`.
"""

_TWIN_BY_PATH = """\
Same name, two files
====================

.. mat:autofunction:: /twin/thing.m

.. mat:autoapplication:: /twin/thing.mlapp

.. mat:autoapplication:: /twin/thing

Roles: :mat:obj:`thing`, :mat:func:`thing`, :mat:app:`thing`,
:mat:obj:`/twin/thing`.
"""


@scenario(
    "CH-FTYPE-03",
    fixture="ftype-mlapp",
    intent="thing.m and thing.mlapp in one folder share the MATLAB name thing: "
    "the folder page lists both; by MATLAB name mat:autofunction finds the "
    "function and mat:autoapplication the app; by path both are documented, "
    "and twin/thing without extension is not found; :mat:func:/:mat:app: "
    "`thing` pick their kind, :mat:obj: is ambiguous",
    defects=(
        "FT1-R10",
        "CHF-12",
    ),
    note="FT1-R12 (.m before .mlapp) not visible: a name is ambiguous where "
    "the kind does not pick, and a path without extension is not found",
)
def test_ch_ftype_03_same_name_m_and_mlapp(tmp_path, snapshot):
    """``twin/thing.m`` (a function) next to ``twin/thing.mlapp``, three ways.

    The app is a copy of ``Application.mlapp``. Case ``folder``:
    ``mat:autofolder:: twin/`` and roles by name and by path. Case
    ``directives``: ``mat:autofunction:: thing``, ``mat:autoapplication::
    thing`` and roles. Case ``by-path``: both files by path, ``twin/thing``
    without extension, and roles.
    """
    apps = {"src/twin/thing.mlapp": APP}
    folder = _mlapp_build(tmp_path / "folder", "twin", apps)
    directives = _mlapp_build(
        tmp_path / "directives", "twin", {**apps, "twin.rst": _TWIN_DIRECTIVES}
    )
    by_path = _mlapp_build(
        tmp_path / "by-path", "twin", {**apps, "twin.rst": _TWIN_BY_PATH}
    )
    snapshot(
        {
            **_snapshot_files(folder, "folder/"),
            **_snapshot_files(directives, "directives/"),
            **_snapshot_files(by_path, "by-path/"),
        }
    )


@scenario(
    "CH-FTYPE-04",
    fixture="ftype-mlapp",
    intent="mat:autofunction and mat:autoclass on an app, mat:autoapplication "
    "on a function: each warns mat.directive (cannot document) and documents "
    "nothing, so no inventory entry and no role links",
    defects=(
        "FT1-R8",
        "CHF-12",
    ),
)
def test_ch_ftype_04_kind_directive_on_other_kind(tmp_path, snapshot):
    """Page ``kinds``: the directive of another object type on each file.

    ``kinds/AsFunction.mlapp`` with ``mat:autofunction``,
    ``kinds/AsClass.mlapp`` with ``mat:autoclass`` and ``kinds/add.m`` with
    ``mat:autoapplication``, then roles of each kind to them.
    """
    result = _mlapp_build(
        tmp_path,
        "kinds",
        {"src/kinds/AsFunction.mlapp": APP, "src/kinds/AsClass.mlapp": APP},
    )
    snapshot(_snapshot_files(result))


@scenario(
    "CH-FTYPE-05",
    fixture="ftype-mlapp",
    intent="malformed .mlapp files (not a zip, a zip without the metadata "
    "parts, a zip without matlab/document.xml, a zip with broken XML, an "
    "empty file) with mat:autoapplication: one mat.parse_error each in words, "
    "at the file (none for the zip without document.xml; the file that is no "
    "zip and the empty file have no classification and no MATLAB name, so "
    "they are documented by path reference and :mat:app: by name finds "
    "neither), each documented without help, exit 0",
    defects=("CHF-22", "CHF-45"),
)
def test_ch_ftype_05_malformed_apps(tmp_path, snapshot):
    """Page ``broken``: five malformed apps written at run time.

    Each is named by ``mat:autoapplication`` and by ``:mat:app:``.
    """
    files = {
        "src/broken/NotZip.mlapp": b"This is not a zip file.\n",
        "src/broken/NoMetadata.mlapp": _zip({_DOCUMENT: "<document/>"}),
        "src/broken/NoDocument.mlapp": _zip(
            {_META: _meta("Description"), _CORE: _core("Summary")}
        ),
        "src/broken/BadXml.mlapp": _zip(
            {
                _META: "<metadata><description>broken",
                _CORE: _core("Summary"),
                _DOCUMENT: "<document/>",
            }
        ),
        "src/broken/Empty.mlapp": b"",
    }
    result = _mlapp_build(tmp_path, "broken", files)
    snapshot({**_snapshot_files(result), "exit.txt": f"{result.exit}\n"})


@scenario(
    "CH-FTYPE-06",
    fixture="ftype-mlapp",
    intent="an app in a namespace (+pkg/App.mlapp, by MATLAB name pkg.App) and "
    "one of the same stem in a plain folder (plain/App.mlapp): names, roles "
    "by name, path and from mat:namespace, inventory",
)
def test_ch_ftype_06_app_in_namespace(tmp_path, snapshot):
    """Page ``namespace``: an app in a namespace and one in a plain folder.

    ``+pkg/App.mlapp`` and ``plain/App.mlapp`` are copies of
    ``Application.mlapp``; roles to both, then the same short name after
    ``mat:namespace:: pkg``.
    """
    result = _mlapp_build(
        tmp_path,
        "namespace",
        {"src/+pkg/App.mlapp": APP, "src/plain/App.mlapp": APP},
    )
    snapshot(_snapshot_files(result))


@scenario(
    "CH-FTYPE-07",
    fixture="ftype-m",
    intent="signatures of .m functions: input and output arguments blocks with "
    "defaults and validators, varargin/varargout, no parentheses, empty "
    "parentheses, output lists, ~, continuation lines, a signature-like first "
    "help line and one given in the directive: signature and page",
    defects=("CHF-10",),
    note="outputs appear in no signature read from the code; arguments-block "
    "defaults, validators and name-value fields appear nowhere",
)
def test_ch_ftype_07_function_signatures(tmp_path, snapshot):
    """``mat:autofunction`` of thirteen function files, one signature form each."""
    src = copy_project("ftype-m", tmp_path)
    result = build(src, tmp_path, nitpicky=True)
    snapshot({**result.pages(), "warnings.txt": result.warnings()})
