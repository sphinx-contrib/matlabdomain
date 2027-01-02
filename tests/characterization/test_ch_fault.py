"""CH-FAULT: fault tolerance; one bad file never stops a build.

CH-FAULT-01 builds the whole ``projects/test_data`` corpus. The other
scenarios copy ``projects/fault-files`` (a conf.py and one good function,
``ft_ok.m``) and write their bad files at run time, as bytes where the bytes
matter, so no malformed file is committed: ``.gitattributes`` would change
its line ends. Links, permissions and file names that not every system can
make are made at run time too, and skip the scenario where they cannot be.
"""

import codecs
import os
import re
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

import pytest
from project_folders import every_folder

from characterization.charsnap import build, copy_project, scenario

#: Marks a scenario whose files only a POSIX system can make.
POSIX_ONLY = pytest.mark.skipif(os.name == "nt", reason="POSIX only")
#: Whether the tests run as root, who reads files whatever their permissions.
_AS_ROOT = getattr(os, "geteuid", lambda: -1)() == 0


# --- CH-FAULT-01: the test_data corpus -------------------------------------

_CORPUS_CONF = (
    'extensions = ["sphinxcontrib.matlab"]\n'
    'primary_domain = "mat"\n'
    'matlab_src_code_project_root = "."\n'
    'matlab_src_search_path = ["/", "/@NestedClassFolder/folder1/", "/submodule/"]\n'
)

_MEMBERS = "   :members:\n   :undoc-members:\n"

_CORPUS_PAGES = {
    "index.rst": (
        "Test data\n"
        "=========\n"
        "\n"
        ".. toctree::\n"
        "\n"
        "   root\n"
        "   classfolders\n"
        "   package\n"
        "   submodule\n"
    ),
    "root.rst": ("Root folder\n===========\n\n.. mat:autofolder:: ./\n" + _MEMBERS),
    "classfolders.rst": (
        "Class folders\n"
        "=============\n"
        "\n"
        ".. mat:autoclass:: ClassFolder\n" + _MEMBERS + "\n"
        ".. mat:autoclass:: ClassFolderUsingBuiltins\n" + _MEMBERS + "\n"
        ".. mat:autoclass:: NestedClassFolder\n" + _MEMBERS + "\n"
        ".. mat:autofunction:: /@NestedClassFolder/private/private_function.m\n"
        "\n"
        ".. mat:autofunction:: /@NestedClassFolder/folder1/func.m\n"
        "\n"
        ".. mat:autofunction:: /@ClassFolderWithoutClassDefinition/no_class.m\n"
    ),
    "package.rst": ("Package\n=======\n\n.. mat:autofolder:: /+package/\n" + _MEMBERS),
    "submodule.rst": (
        "Submodule\n=========\n\n.. mat:autofolder:: /submodule/\n" + _MEMBERS
    ),
}


@scenario(
    "CH-FAULT-01",
    fixture="test_data",
    intent="the whole tests/test_data corpus (92 .m files, class folders, "
    "+package, submodule, Application.mlapp) as project root and Sphinx source "
    "directory, one page per folder: every page, the inventory, and its only five "
    "warnings (a latin-1 file, a class-folder subfolder not callable, "
    "ClassWithErrors.m, a class with a syntax error, a classdef "
    "named unlike its file, a syntax error in f_inputargs_error.m)",
    defects=("CHF-11",),
    note="the one large snapshot; the fallback is <fallback>: ISO-8859-1, or "
    "Windows ANSI on Windows",
)
def test_ch_fault_01_test_data(tmp_path, snapshot):
    """``projects/test_data`` as the project root and Sphinx source directory.

    ``mat:autofolder`` with ``:members:`` and ``:undoc-members:`` of
    the root, ``+package/`` and ``submodule/``; ``mat:autoclass`` of the class
    folders and ``mat:autofunction`` by path of the files below them.
    """
    src = copy_project(
        "test_data", tmp_path, files={"conf.py": _CORPUS_CONF, **_CORPUS_PAGES}
    )
    result = build(src, tmp_path, pages=tuple(name[:-4] for name in _CORPUS_PAGES))
    warnings = re.sub(
        "decoded as (ISO-8859-1|Windows ANSI),",
        "decoded as <fallback>,",
        result.warnings(),
    )
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": warnings,
        }
    )


# --- the fault-files scenarios ---------------------------------------------


def _page(body: str) -> str:
    """Return the index page: a title, ``ft_ok`` and ``body``.

    ``mat:autofunction`` of ``ft_ok`` is left out when ``body`` documents the
    root folder, which lists it.
    """
    ok = "" if ".. mat:autofolder:: ./" in body else ".. mat:autofunction:: ft_ok\n\n"
    return f"Fault files\n===========\n\n{ok}{body}"


def _fault_build(
    tmp_path: Path,
    files: Mapping[str, str | bytes],
    body: str,
    setup: Callable[[Path], None] | None = None,
    apart: bool = False,
    links: Sequence[str] = (),
) -> dict[str, str]:
    """Build ``fault-files`` with ``files`` and an index of ``body``, with ``-n``.

    ``setup(root)`` is called on the project root before the build (links,
    permissions). ``links`` are the folders of the search path that `setup`
    makes. ``apart`` puts the project root (``ft_ok.m`` and ``files``)
    in ``<tmp>/code``, outside the Sphinx source directory ``<tmp>/src``: Sphinx
    itself follows links when it looks for pages. Return the page, the
    inventory and the warnings, for the snapshot.
    """
    page = {"index.rst": _page(body)}
    conf: dict[str, object] = {}
    if apart:
        source = copy_project("fault-files", tmp_path, files=page)
        (source / "ft_ok.m").unlink()
        root = copy_project("fault-files", tmp_path, dest="code", files=files)
        (root / "conf.py").unlink()
        conf["matlab_src_code_project_root"] = "../code"
    else:
        source = root = copy_project("fault-files", tmp_path, files={**files, **page})
    # Before `setup`, whose folder no one can read.
    conf["matlab_src_search_path"] = [*every_folder(root), *links]
    if setup is not None:
        setup(root)
    result = build(source, tmp_path, conf=conf, nitpicky=True)
    return {
        **result.pages(),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }


_MALFORMED = {
    "FtMissingEnd.m": (
        "classdef FtMissingEnd < handle\n"
        "% FTMISSINGEND A class whose classdef has no final end.\n"
        "properties\n"
        "    width = 1 % WIDTH help\n"
        "end\n"
        "methods\n"
        "    function r = grow(obj)\n"
        "    % GROW help of a method\n"
        "        r = obj.width + 1;\n"
        "    end\n"
        "end\n"
    ),
    "FtGarbage.m": (
        "classdef FtGarbage\n"
        "% FTGARBAGE A class with garbage in its methods block.\n"
        "methods\n"
        "    @@ ### !! }{ ->\n"
        "    function r = run(obj)\n"
        "    % RUN help of a method after the garbage\n"
        "        r = 1;\n"
        "    end\n"
        "end\n"
        "end\n"
    ),
    "FtParens.m": (
        "classdef FtParens\n"
        "% FTPARENS A class with unbalanced parentheses.\n"
        "properties\n"
        "    span = max((1, 2) % SPAN help\n"
        "end\n"
        "methods\n"
        "    function r = size(obj, (n)\n"
        "    % SIZE help of a method\n"
        "        r = ((n;\n"
        "    end\n"
        "end\n"
        "end\n"
    ),
}

_MALFORMED_BODY = (
    ".. mat:autoclass:: FtMissingEnd\n   :members:\n\n"
    ".. mat:autoclass:: FtGarbage\n   :members:\n\n"
    ".. mat:autoclass:: FtParens\n   :members:\n\n"
    "Links: :mat:class:`FtMissingEnd`, :mat:meth:`FtMissingEnd.grow`,\n"
    ":mat:class:`FtGarbage`, :mat:meth:`FtGarbage.run`, :mat:class:`FtParens`,\n"
    ":mat:meth:`FtParens.size`.\n"
)


@scenario(
    "CH-FAULT-02",
    fixture="fault-files",
    intent="malformed classdefs: the one missing its final end gives "
    "mat.invalid_matlab at the file and is documented as a class with its help "
    "and members, which a role to its method links; garbage in a methods block "
    "and unbalanced parentheses give mat.invalid_matlab at the line of the "
    "syntax error and keep their help and members; no mat.parse_error",
    defects=("CHF-22", "CHF-24"),
)
def test_ch_fault_02_malformed_classdefs(tmp_path, snapshot):
    """Three malformed classdef files next to ``ft_ok.m``.

    Each is documented with ``:members:`` and linked by class and method
    name, with ``-n``.
    """
    snapshot(_fault_build(tmp_path, _MALFORMED, _MALFORMED_BODY))


@scenario(
    "CH-FAULT-03",
    fixture="fault-files",
    intent="an empty .m file (0 bytes) and one of blank lines only: "
    "mat.empty_code_file at the file, 'documented as a script', for each; "
    "mat:autofunction of the blank one says it cannot document a script and "
    "writes nothing, so the mat:func and mat:scpt roles to it find nothing",
    defects=("CHF-22", "CHF-25", "FT1-R8"),
)
def test_ch_fault_03_empty_file(tmp_path, snapshot):
    """Two empty files, documented and linked.

    ``ft_zero.m`` has no bytes, ``ft_blank.m`` spaces, a tab and LF lines.
    """
    files = {"ft_zero.m": b"", "ft_blank.m": b"\n  \n\t\n\n"}
    body = (
        ".. mat:autoscript:: ft_zero\n\n"
        ".. mat:autofunction:: ft_blank\n\n"
        "Links: :mat:scpt:`ft_zero`, :mat:func:`ft_blank`,\n"
        ":mat:scpt:`/ft_blank.m`.\n"
    )
    snapshot(_fault_build(tmp_path, files, body))


def _function(name: str, help_text: str) -> str:
    return f"function y = {name}(x)\n% {help_text}\ny = x;\nend\n"


# Bytes 0xA0-0xFF only where the fallback decodes: ISO-8859-1 and Windows
# ANSI (cp1252) agree on them, so the snapshot is the same on Windows.
_ENCODED = {
    "ft_latin1.m": _function("ft_latin1", "FT_LATIN1 Café in latin-1.").encode(
        "latin-1"
    ),
    "ft_bom8.m": codecs.BOM_UTF8
    + _function("ft_bom8", "FT_BOM8 Café in UTF-8 with a BOM.").encode(),
    "ft_utf16le.m": codecs.BOM_UTF16_LE
    + _function("ft_utf16le", "FT_UTF16LE Café in UTF-16 LE.").encode("utf-16-le"),
    "ft_utf16be.m": codecs.BOM_UTF16_BE
    + _function("ft_utf16be", "FT_UTF16BE Café in UTF-16 BE.").encode("utf-16-be"),
    "ft_utf16raw.m": _function("ft_utf16raw", "FT_UTF16RAW no BOM.").encode(
        "utf-16-le"
    ),
    # UTF-8 "é" and a latin-1 "é" in one help line
    "ft_mixed.m": _function("ft_mixed", "FT_MIXED Café and caf@ in one file.")
    .encode()
    .replace(b"@", b"\xe9"),
    "ft_bombad.m": codecs.BOM_UTF8
    + _function("ft_bombad", "FT_BOMBAD Café then a bad @ byte.")
    .encode()
    .replace(b"@", b"\xe9"),
}


@scenario(
    "CH-FAULT-04",
    fixture="fault-files",
    intent="help text with 'Café' in seven byte forms: latin-1 and UTF-8 with "
    "a latin-1 byte give mat.encoding 'decoded as <fallback>' (the mixed one "
    "shows mojibake), BOM files (UTF-8, UTF-16 LE/BE) decode silently, "
    "UTF-16 without a BOM is mat.invalid_matlab (NUL bytes), a script that "
    "mat:autofunction cannot document, a UTF-8 BOM before an invalid byte is "
    "mat.encoding with U+FFFD",
    defects=("CHF-27", "FT1-R8"),
    note="the fallback is <fallback>: ISO-8859-1, or Windows ANSI on Windows",
)
def test_ch_fault_04_encodings(tmp_path, snapshot):
    """Seven functions written as bytes, each documented.

    Each has "Café" in its help and is documented with ``mat:autofunction``.
    """
    body = "".join(f".. mat:autofunction:: {name[:-2]}\n\n" for name in _ENCODED)
    files = _fault_build(tmp_path, _ENCODED, body)
    files["warnings.txt"] = re.sub(
        "decoded as (ISO-8859-1|Windows ANSI),",
        "decoded as <fallback>,",
        files["warnings.txt"],
    )
    snapshot(files)


@scenario(
    "CH-FAULT-05",
    fixture="fault-files",
    intent="a .m function with a NUL byte in its help: mat.invalid_matlab "
    "(may be a binary file) at the line; the help is shown with only the NUL "
    "removed",
    defects=("CHF-26",),
)
def test_ch_fault_05_nul_bytes(tmp_path, snapshot):
    """``ft_nul.m``: a function whose help line holds a NUL byte.

    It is documented and linked.
    """
    files = {
        "ft_nul.m": b"function y = ft_nul(x)\n% FT_NUL help\x00 here.\ny = x;\nend\n"
    }
    body = ".. mat:autofunction:: ft_nul\n\nLink: :mat:func:`ft_nul`.\n"
    snapshot(_fault_build(tmp_path, files, body))


_LOCKED_BODY = (
    ".. mat:autofunction:: ft_locked\n\n"
    ".. mat:autofolder:: /locked/\n   :members:\n\n"
    "Links: :mat:func:`ft_locked`, :mat:folder:`/locked/`,\n"
    ":mat:func:`/locked/ft_inner.m`.\n"
)


@POSIX_ONLY
@pytest.mark.skipif(_AS_ROOT, reason="root reads files whatever their permissions")
@scenario(
    "CH-FAULT-06",
    fixture="fault-files",
    intent="an unreadable file and an unreadable folder (chmod 000): "
    "mat.parse_error for each (Permission denied), both documented as empty "
    "placeholders that roles link to, a role to a file inside the folder "
    "unresolved; the build completes",
    note="POSIX only; skipped as root",
)
def test_ch_fault_06_unreadable(tmp_path, snapshot):
    """``ft_locked.m`` and ``locked/`` (holding ``ft_inner.m``) with no permissions.

    The permissions are restored after the build.
    """
    files = {
        "ft_locked.m": _function("ft_locked", "FT_LOCKED never read."),
        "locked/ft_inner.m": _function("ft_inner", "FT_INNER never read."),
    }
    locked: list[Path] = []

    def lock(root: Path) -> None:
        for path in (root / "ft_locked.m", root / "locked"):
            path.chmod(0)
            locked.append(path)

    try:
        found = _fault_build(tmp_path, files, _LOCKED_BODY, setup=lock)
    finally:
        for path in locked:
            path.chmod(0o755 if path.is_dir() else 0o644)
    snapshot(found)


def _link(root: Path) -> None:
    """Add three links below ``root``.

    ``sub/up`` to ``..`` (a folder above), ``out`` to ``../outside`` (out of
    the root) and ``ft_alias.m`` to ``ft_ok.m``.
    """
    outside = root.parent / "outside"
    outside.mkdir()
    (outside / "ft_far.m").write_text(
        _function("ft_far", "FT_FAR outside."), encoding="utf-8", newline=""
    )
    (root / "out").symlink_to(Path("..", "outside"), target_is_directory=True)
    (root / "sub" / "up").symlink_to(Path(".."), target_is_directory=True)
    (root / "ft_alias.m").symlink_to("ft_ok.m")


_LINK_BODY = (
    ".. mat:autofolder:: ./\n   :members:\n\n"
    ".. mat:autofolder:: /sub/\n   :members:\n\n"
    "Links: :mat:func:`ft_alias`, :mat:func:`/sub/ft_sub.m`,\n"
    ":mat:func:`/out/ft_far.m`, :mat:folder:`/sub/up/`.\n"
)


@POSIX_ONLY
@scenario(
    "CH-FAULT-07",
    fixture="fault-files",
    intent="symbolic links in a project root apart from the Sphinx source "
    "directory: sub/up to its parent (mat.link_cycle, not followed), out to a "
    "folder outside the root, which no list brings (no warning), ft_alias.m to "
    "ft_ok.m (its own function with ft_ok's help); roles into the first two "
    "unresolved",
    note="POSIX only",
)
def test_ch_fault_07_symlinks(tmp_path, snapshot):
    """``sub/ft_sub.m`` and the three links, written at run time.

    The root and ``sub/`` are documented with ``:members:``.
    """
    files = {"sub/ft_sub.m": _function("ft_sub", "FT_SUB in sub.")}
    snapshot(
        _fault_build(
            tmp_path,
            files,
            _LINK_BODY,
            setup=_link,
            apart=True,
            links=["/sub/up/"],
        )
    )


_NFC = unicodedata.normalize("NFC", "café.m")
_NFD = unicodedata.normalize("NFD", "café.m")


def _two_forms(root: Path) -> None:
    """Write ``café.m`` in NFC and NFD form below ``root``.

    Skip the test if the file system keeps one name for both.
    """
    for name, function, help_text in (
        (_NFC, "ft_nfc", "NFC_HELP the composed form."),
        (_NFD, "ft_nfd", "NFD_HELP the decomposed form."),
    ):
        (root / name).write_text(
            _function(function, help_text), encoding="utf-8", newline=""
        )
    if len([name for name in os.listdir(root) if name.endswith(".m")]) != 3:
        pytest.skip(  # pragma: no cover - a file system of one form (macOS)
            "the file system keeps one name for both Unicode forms"
        )


@scenario(
    "CH-FAULT-08",
    fixture="fault-files",
    intent="café.m twice in one folder, NFD and NFC: mat.parse_error names "
    "both and leaves out the one listed second (NFC); the NFD file is "
    "documented as café.m where the page names it (also mat.not_callable) and "
    "roles written in either form link to it",
    defects=("CHF-08",),
    note="skipped where the file system keeps one name for both forms (macOS)",
)
def test_ch_fault_08_unicode_forms(tmp_path, snapshot):
    """``café.m`` composed and decomposed beside ``ft_ok.m``.

    The root is documented with ``:members:`` that names both files, since
    ``café.m`` is not callable, and the path ``café.m`` linked in both forms.
    """
    body = (
        f".. mat:autofolder:: ./\n   :members: {_NFC}, ft_ok\n\n"
        f"Links: :mat:func:`/{_NFC}`, :mat:func:`/{_NFD}`.\n"
    )
    snapshot(_fault_build(tmp_path, {}, body, setup=_two_forms))


def _bad_name(root: Path) -> None:
    """Write a function named by the bytes ``ft_caf<E9>.m`` below ``root``.

    Skip the test if the file system refuses the name.
    """
    path = os.path.join(os.fsencode(root), b"ft_caf\xe9.m")
    try:
        with open(path, "wb") as file:
            file.write(_function("ft_cafe", "FT_CAFE never listed.").encode())
    except OSError:  # pragma: no cover - a file system that refuses the name
        pytest.skip("the file system refuses names that are not UTF-8")


@POSIX_ONLY
@scenario(
    "CH-FAULT-09",
    fixture="fault-files",
    intent="a file name that is not valid UTF-8 (the bytes ft_caf\\xe9.m): "
    "mat.parse_error on its folder ./, the file left out of mat:autofolder, "
    "the build completes",
    note="POSIX only; skipped where the file system refuses such names "
    "(macOS); split from CH-FAULT-05",
)
def test_ch_fault_09_undecodable_name(tmp_path, snapshot):
    """A file named by the bytes ``ft_caf<E9>.m`` beside ``ft_ok.m``.

    ``<E9>`` is a latin-1 "é". The root is documented with ``:members:``.
    """
    body = ".. mat:autofolder:: ./\n   :members:\n"
    snapshot(_fault_build(tmp_path, {}, body, setup=_bad_name))
