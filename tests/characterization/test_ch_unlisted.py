"""CH-UNLISTED: scmd unlisted-folders.

Each run is ``scmd unlisted-folders docs`` in the folder ``src/``, a copy of
the fixture below ``tmp_path``, with lines added to its ``docs/conf.py``. The
copy becomes ``<cwd>`` in the output. Each run keeps its files in a case
folder named for the run.
"""

from characterization.charsnap import (
    copy_project,
    fixture_path,
    run_cli,
    scenario,
)

FIXTURE = "unlisted-folders"


def _run(tmp_path, case, *lines):
    """Run the command on a copy whose conf.py has ``lines`` added."""
    base = (fixture_path(FIXTURE) / "docs" / "conf.py").read_text(encoding="utf-8")
    conf = base + "".join(f"{line}\n" for line in lines)
    src = copy_project(FIXTURE, tmp_path / case, files={"docs/conf.py": conf})
    run = run_cli(["unlisted-folders", "docs"], src)
    return {f"{case}/{name}": text for name, text in run.files().items()}


@scenario(
    "CH-UNLISTED-01",
    fixture=FIXTURE,
    intent="the folders with MATLAB code in no list, as lines to paste: with an "
    "empty search path (the namespace, class and private folders of /tools/ are "
    "not named, nor node_modules, a folder without code and one of sidecar docs "
    "only; exit 1), with some listed, with the lines pasted (nothing printed, "
    "exit 0), with the sidecar suffix .md set (the folder of the sidecar doc), "
    "and a conf.py without matlab_src_search_path (exit 2)",
    note="each case folder is one run: empty, some, pasted, sidecar-docs, "
    "no-search-path",
)
def test_ch_unlisted_01_lines_to_paste(tmp_path, snapshot):
    """The fixture has code at the root and in four folders.

    /tools/ has +geom, @Shape and private; then /examples/basic/, /legacy/
    and node_modules; /notes/ has text only, and /guides/ a sidecar doc only.
    """
    pasted = (
        "matlab_src_search_path = ['/', '/tools/']",
        "matlab_src_off_path_folders = ['/examples/basic/', '/legacy/']",
    )
    snapshot(
        {
            **_run(tmp_path, "empty"),
            **_run(tmp_path, "some", "matlab_src_search_path = ['/', '/tools/']"),
            **_run(tmp_path, "pasted", *pasted),
            **_run(
                tmp_path,
                "sidecar-docs",
                *pasted,
                "matlab_src_sidecar_suffixes = ['.md']",
            ),
            **_run(tmp_path, "no-search-path", "del matlab_src_search_path"),
        }
    )
