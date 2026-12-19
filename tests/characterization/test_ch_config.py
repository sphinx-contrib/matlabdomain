"""CH-CONFIG: config and its errors.

A bad ``matlab_*`` value stops ``sphinx-build`` with a ``ConfigError``. From
Sphinx 8.2 on it is printed in Sphinx's crash report, which these scenarios
snapshot cut down by ``charsnap.crash_report`` (CHF-01, wontfix).
"""

from pathlib import Path

from characterization.charsnap import (
    CRASH_REPORT,
    PROJECTS,
    copy_project,
    scenario,
    sphinx_build,
)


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
    """``matlab_show_property_specs`` and ``matlab_src_include_patterns``.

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
                tmp_path, "list-str", ("matlab_src_include_patterns = '**/*.m'",)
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
