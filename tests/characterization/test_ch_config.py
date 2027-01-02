"""CH-CONFIG: config and its errors.

A bad ``matlab_*`` value stops ``sphinx-build`` with a ``ConfigError``. From
Sphinx 8.2 on it is printed in Sphinx's crash report, which these scenarios
snapshot cut down by ``charsnap.crash_report`` (CHF-01, wontfix).
"""

import re
from pathlib import Path

from characterization.charsnap import (
    CRASH_REPORT,
    PROJECTS,
    build,
    copy_project,
    scenario,
    sphinx_build,
)
from sphinxcontrib.matlab import owned_files

_LATIN = "function latin\n% LATIN Café in latin-1.\nend\n".encode("latin-1")
_UTF8 = "function utf\n% UTF Café in UTF-8.\nend\n".encode()


def _conf(*lines: str) -> dict[str, str]:
    """Return ``{"conf.py": ...}``: the fixture's conf.py with ``lines`` added."""
    base = (PROJECTS / "config-min" / "conf.py").read_text(encoding="utf-8")
    return {"conf.py": base + "".join(f"{line}\n" for line in lines)}


def _sphinx_build(
    tmp_path: Path, case: str, lines: tuple[str, ...] = (), argv: tuple[str, ...] = ()
) -> dict[str, str]:
    """Build a copy of config-min and return the files to snapshot.

    ``sphinx-build -b html <argv> src out`` runs on a copy with ``lines``
    added to its conf.py, in ``tmp_path/case``. The files are below ``case/``
    unless ``case`` is empty.
    """
    folder = tmp_path / (case or "run")
    src = copy_project("config-min", folder, files=_conf(*lines))
    run = sphinx_build(
        ["-b", "html", *argv, "src", "out"],
        folder,
        [(src, "<src>"), (folder / "out", "<out>"), (folder, "<tmp>")],
    )
    prefix = f"{case}/" if case else ""
    return {prefix + name: text for name, text in run.files().items()}


@CRASH_REPORT
@scenario(
    "CH-CONFIG-01",
    fixture="config-min",
    intent="unknown matlab_* names in conf.py: one ConfigError naming each, with "
    "a close-match hint that names no removed value, in Sphinx's crash report, "
    "exit 2; the same name given with -D is that error too, after Sphinx's "
    "'unknown config value' warning",
    defects=("CHF-01", "CHF-02", "CHF-03"),
)
def test_ch_config_01_unknown_name(tmp_path, snapshot):
    """Unknown names in conf.py, then one given with ``-D``.

    ``matlab_srcdir`` (a typo), ``matlab_zzz_qqq`` (no close match) and
    ``_matlab_helper`` (allowed) in conf.py; then ``-D matlab_srcdir=code``.
    """
    snapshot(
        {
            **_sphinx_build(
                tmp_path,
                "conf-py",
                ("matlab_srcdir = 'code'", "matlab_zzz_qqq = 1", "_matlab_helper = 2"),
            ),
            **_sphinx_build(tmp_path, "override", argv=("-D", "matlab_srcdir=code")),
        }
    )


@CRASH_REPORT
@scenario(
    "CH-CONFIG-02",
    fixture="config-min",
    intent="removed matlab_src_dir in conf.py: ConfigError naming "
    "matlab_src_code_project_root and the patterns, in Sphinx's crash report, "
    "exit 2",
    defects=("CHF-01",),
)
def test_ch_config_02_removed_src_dir(tmp_path, snapshot):
    """``matlab_src_dir = "code"`` next to the project root."""
    snapshot(_sphinx_build(tmp_path, "", ("matlab_src_dir = 'code'",)))


@CRASH_REPORT
@scenario(
    "CH-CONFIG-03",
    fixture="config-min",
    intent="removed matlab_keep_package_prefix (set to False): ConfigError "
    "saying how objects are referenced now, in Sphinx's crash report, exit 2",
    defects=("CHF-01",),
)
def test_ch_config_03_removed_keep_package_prefix(tmp_path, snapshot):
    """``matlab_keep_package_prefix = False``: also a value that is set."""
    snapshot(_sphinx_build(tmp_path, "", ("matlab_keep_package_prefix = False",)))


@CRASH_REPORT
@scenario(
    "CH-CONFIG-04",
    fixture="config-min",
    intent="removed matlab_short_links: ConfigError saying signatures show "
    "MATLAB names by default, in Sphinx's crash report, exit 2",
    defects=("CHF-01",),
)
def test_ch_config_04_removed_short_links(tmp_path, snapshot):
    """``matlab_short_links = True``."""
    snapshot(_sphinx_build(tmp_path, "", ("matlab_short_links = True",)))


@CRASH_REPORT
@scenario(
    "CH-CONFIG-05",
    fixture="config-min",
    intent="wrong types: a bool value set to 'yes' or 0 in conf.py and 'yes' "
    "with -D, and a list value set to a str; each a ConfigError in Sphinx's "
    "crash report, exit 2",
    defects=("CHF-01",),
)
def test_ch_config_05_wrong_types(tmp_path, snapshot):
    """``matlab_show_property_specs`` and ``matlab_src_exclude_patterns``.

    The first as ``"yes"``, ``0`` and ``-D ...=yes``; the second as a str.
    """
    snapshot(
        {
            **_sphinx_build(
                tmp_path, "bool-yes", ("matlab_show_property_specs = 'yes'",)
            ),
            **_sphinx_build(tmp_path, "bool-zero", ("matlab_show_property_specs = 0",)),
            **_sphinx_build(
                tmp_path, "bool-override", argv=("-D", "matlab_show_property_specs=yes")
            ),
            **_sphinx_build(
                tmp_path, "list-str", ("matlab_src_exclude_patterns = '**/*.m'",)
            ),
        }
    )


@CRASH_REPORT
@scenario(
    "CH-CONFIG-06",
    fixture="config-min",
    intent="matlab_auto_link 'some', matlab_version 'R2023b' (too old) and "
    "'2026a' (no R): ConfigErrors naming the allowed values, in Sphinx's crash "
    "report, exit 2",
    defects=("CHF-01",),
)
def test_ch_config_06_bad_auto_link_and_version(tmp_path, snapshot):
    """One run for each bad value."""
    snapshot(
        {
            **_sphinx_build(tmp_path, "auto-link", ("matlab_auto_link = 'some'",)),
            **_sphinx_build(tmp_path, "version-old", ("matlab_version = 'R2023b'",)),
            **_sphinx_build(tmp_path, "version-form", ("matlab_version = '2026a'",)),
        }
    )


@CRASH_REPORT
@scenario(
    "CH-CONFIG-07",
    fixture="config-min",
    intent="matlab_src_code_project_root: a missing folder is a ConfigError with "
    "its absolute path; a relative root is relative to the Sphinx source directory, "
    "so a build from another working folder documents the code",
    defects=("CHF-01",),
)
def test_ch_config_07_project_root(tmp_path, snapshot, monkeypatch):
    """A missing project root, then a relative one built from elsewhere.

    ``nowhere`` as the root; then the fixture's ``code`` root, built while
    the working folder is an unrelated folder, which must give the same page
    as a build from the Sphinx source directory.
    """
    missing = _sphinx_build(
        tmp_path, "missing-root", ("matlab_src_code_project_root = 'nowhere'",)
    )
    source = copy_project("config-min", tmp_path)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    result = build(source, tmp_path)
    monkeypatch.chdir(source)
    same = build(source, tmp_path / "from-src")
    assert same.pages() == result.pages()
    snapshot(
        {
            **missing,
            **{f"other-cwd/{name}": text for name, text in result.pages().items()},
            "other-cwd/warnings.txt": result.warnings(),
        }
    )


_NO_ROOT_INDEX = """\
No project root
===============

.. mat:function:: manual(x)

   A function written by hand.

.. mat:class:: Manual

   A class written by hand.

.. mat:autofunction:: greet

.. mat:autofolder:: ./
   :members:

Roles: :mat:func:`manual`, :mat:class:`Manual`, :mat:func:`greet`,
:mat:func:`/tools/greet.m`, :mat:folder:`/tools/`.
"""


@scenario(
    "CH-CONFIG-08",
    fixture="roots/test_no_project_root",
    intent="no matlab_src_code_project_root (nitpicky): manual mat:function and "
    "mat:class and roles to them work; auto directives, path references and "
    "folders find nothing: their warnings, which say the root is not set",
    defects=("CHF-04",),
)
def test_ch_config_08_no_project_root(tmp_path, snapshot, monkeypatch):
    """The root's conf.py as it is, with a page of manual and auto directives.

    The page also has roles to names and paths. ``Manual`` and ``manual`` are
    case twins, whose stable addresses depend on the output folder: the build
    runs as on one that folds case, so the snapshot is the same on every system.
    """
    monkeypatch.setattr(owned_files, "folds_case", lambda *_: True)
    source = copy_project(
        "roots/test_no_project_root", tmp_path, files={"index.rst": _NO_ROOT_INDEX}
    )
    result = build(source, tmp_path)
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "warnings.txt": result.warnings(),
        }
    )


_PATTERNS_INDEX = """\
Patterns
========

.. mat:autofolder:: ./
   :members:

.. mat:autofolder:: /scratch/
   :members:

.. mat:autofolder:: /tests/
   :members:

Roles: :mat:func:`greet`, :mat:func:`/scratch/idea.m`,
:mat:func:`/scratch/draft.m`, :mat:func:`/tests/testGreet.m`.
"""


@scenario(
    "CH-CONFIG-09",
    fixture="config-min",
    intent="the root on the search path, scratch/ off it, tests/ in no list, and "
    "exclude ['scratch/draft.m']: the root files and scratch/idea.m are documented; "
    "folder listings, the folder index and roles to the excluded file and to the "
    "one no folder brings",
    defects=("CHF-05",),
)
def test_ch_config_09_search_path_exclude(tmp_path, snapshot):
    """``tests/`` is in no list and ``scratch/draft.m`` is excluded.

    The page lists the root, ``scratch/`` and ``tests/`` folders with
    ``:members:``.
    """
    source = copy_project("config-min", tmp_path, files={"index.rst": _PATTERNS_INDEX})
    result = build(
        source,
        tmp_path,
        conf={
            "matlab_src_search_path": ["/"],
            "matlab_src_off_path_folders": ["/scratch/"],
            "matlab_src_exclude_patterns": ["scratch/draft.m"],
        },
        nitpicky=True,
    )
    snapshot(
        {
            **result.pages(),
            "objects.inv.txt": result.inventory(),
            "html/mat-folderindex.html.txt": result.html("mat-folderindex.html"),
            "warnings.txt": result.warnings(),
        }
    )


@scenario(
    "CH-CONFIG-10",
    fixture="config-min",
    intent="an html build with bad values it does not use: matlab_apidoc_maxdepth "
    "0 and an unknown matlab_api_check_rules rule give mat.config warnings, a "
    "str matlab_apidoc_page_size Sphinx's type warning; the build succeeds",
)
def test_ch_config_10_values_of_other_runs(tmp_path, snapshot):
    """Three bad values that only ``scmd apidoc`` or the API check use.

    They are in ``conf.py``, in an html build.
    """
    lines = [
        "matlab_apidoc_maxdepth = 0",
        "matlab_api_check_rules = {'nope': 'warning'}",
        "matlab_apidoc_page_size = 'ten'",
    ]
    src = copy_project("config-min", tmp_path, files=_conf(*lines))
    result = build(src, tmp_path)
    snapshot({"exit.txt": f"{result.exit}\n", "warnings.txt": result.warnings()})


_ENCODING_INDEX = """\
Encoding
========

.. mat:autofunction:: latin

.. mat:autofunction:: utf
"""


def _encoding_build(
    tmp_path: Path, case: str, conf: dict[str, object]
) -> dict[str, str]:
    """Build config-min with a latin-1 ``latin.m`` and a UTF-8 ``utf.m``.

    Return the page and the warnings below ``case/``.
    """
    folder = tmp_path / case
    files = {"index.rst": _ENCODING_INDEX, "code/latin.m": _LATIN, "code/utf.m": _UTF8}
    result = build(copy_project("config-min", folder, files=files), folder, conf=conf)
    return {
        f"{case}/pages/index.txt": result.pages()["pages/index.txt"],
        f"{case}/warnings.txt": result.warnings(),
    }


@CRASH_REPORT
@scenario(
    "CH-CONFIG-11",
    fixture="config-min",
    intent="matlab_src_fallback_encoding: by default a latin-1 file gets a "
    "fallback warning and a UTF-8 file reads right; with 'latin-1' both read "
    "right without a warning; an unknown codec is a ConfigError, and so is the "
    "removed matlab_src_encoding",
    defects=("CHF-01",),
    note="the files are written at run time; normalization hides Windows' "
    "'Windows ANSI' fallback name",
)
def test_ch_config_11_encoding(tmp_path, snapshot):
    """Two files with ``Café`` in their help, under three fallback encodings.

    ``latin.m`` (latin-1 bytes) and ``utf.m`` (UTF-8 bytes); built with
    ``None``, with ``"latin-1"``, and with ``"no-such-codec"``; and with the
    setting of 0.x.
    """
    files = {
        **_encoding_build(tmp_path, "default", {}),
        **_encoding_build(
            tmp_path, "latin-1", {"matlab_src_fallback_encoding": "latin-1"}
        ),
        **_sphinx_build(
            tmp_path, "unknown", ("matlab_src_fallback_encoding = 'no-such-codec'",)
        ),
        **_sphinx_build(tmp_path, "removed", ("matlab_src_encoding = 'latin-1'",)),
    }
    files["default/warnings.txt"] = re.sub(
        "decoded as (ISO-8859-1|Windows ANSI),",
        "decoded as <fallback>,",
        files["default/warnings.txt"],
    )
    snapshot(files)
