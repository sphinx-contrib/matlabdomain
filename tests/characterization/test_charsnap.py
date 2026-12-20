"""The harness itself: what no scenario of the suite shows of it.

Its refusals, a snapshot or an index that differs, and the update mode, on
folders of the test's own.
"""

import os
import re
import zlib

import pytest

from characterization.charsnap import (
    Scenario,
    all_scenarios,
    check_index,
    check_snapshot,
    crash_report,
    html_main,
    inventory_text,
    normalize,
    scenario,
    scenario_of,
)


@pytest.mark.parametrize(
    ("scenario_id", "kwargs", "message"),
    [
        pytest.param(
            "CH-CONFIG-1",
            {},
            "'CH-CONFIG-1' is not a scenario ID (CH-<AREA>-NN)",
            id="id",
        ),
        pytest.param(
            "CH-NOPE-01",
            {},
            "'CH-NOPE-01' is not a scenario ID (CH-<AREA>-NN)",
            id="area",
        ),
        pytest.param(
            "CH-CONFIG-90",
            {"defects": ("CHF-1",)},
            "CH-CONFIG-90: 'CHF-1' is not a defect ID",
            id="defect",
        ),
        pytest.param(
            "CH-CONFIG-90",
            {"fixture": "nowhere"},
            "CH-CONFIG-90: fixture 'nowhere' does not exist",
            id="fixture",
        ),
        pytest.param(
            "CH-CONFIG-90",
            {"fixture": "config-min, nowhere"},
            "CH-CONFIG-90: fixture 'nowhere' does not exist",
            id="laid-over-fixture",
        ),
    ],
)
def test_a_bad_scenario_is_refused(scenario_id, kwargs, message):
    arguments = {"fixture": "config-min", "intent": "x", **kwargs}
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        scenario(scenario_id, **arguments)


def test_a_test_named_for_another_scenario_is_refused():
    def test_ch_config_02_other():
        """Not named for CH-CONFIG-90."""

    mark = scenario("CH-CONFIG-90", fixture="config-min", intent="x")
    with pytest.raises(ValueError, match=r"^test_ch_config_02_other must start with"):
        mark(test_ch_config_02_other)


def test_an_id_is_used_once():
    known = all_scenarios()["CH-CONFIG-02"]

    def test_ch_config_02_again():
        """Named for CH-CONFIG-02, which another scenario is."""

    mark = scenario("CH-CONFIG-02", fixture=known.fixture, intent="another")
    with pytest.raises(ValueError, match=r"^CH-CONFIG-02 is used twice$"):
        mark(test_ch_config_02_again)


def test_a_test_without_a_scenario_fails():
    with pytest.raises(pytest.fail.Exception, match=r"^test_ch_none has no @scenario$"):
        scenario_of("test_ch_none")


def test_the_update_mode_writes_exactly_the_files(tmp_path):
    check_snapshot(
        "CH-X", {"a.txt": "a", "c/b.txt": "b\n"}, snapshots=tmp_path, update=True
    )
    check_snapshot("CH-X", {"a.txt": "new"}, snapshots=tmp_path, update=True)
    assert [path.name for path in (tmp_path / "CH-X").rglob("*")] == ["a.txt"]
    assert (tmp_path / "CH-X" / "a.txt").read_text(encoding="utf-8") == "new\n"
    check_snapshot("CH-X", {"a.txt": "new\n"}, snapshots=tmp_path, update=False)


def test_a_missing_snapshot_fails(tmp_path):
    missing = r"^no snapshot .*SNAPSHOT_UPDATE=1"
    with pytest.raises(pytest.fail.Exception, match=missing):
        check_snapshot("CH-X", {}, snapshots=tmp_path, update=False)


def test_a_snapshot_that_differs_fails_with_each_difference(tmp_path):
    stored = {"kept.txt": "one\n", "gone.txt": "", "same.txt": "same"}
    check_snapshot("CH-X", stored, snapshots=tmp_path, update=True)
    with pytest.raises(pytest.fail.Exception) as info:
        check_snapshot(
            "CH-X",
            {"kept.txt": "two", "new.txt": "", "same.txt": "same"},
            snapshots=tmp_path,
            update=False,
        )
    assert str(info.value).splitlines() == [
        "CH-X differs from its snapshot:",
        "gone.txt: in the snapshot, not produced",
        "--- snapshot/kept.txt",
        "+++ actual/kept.txt",
        "@@ -1 +1 @@",
        "-one",
        "+two",
        "new.txt: produced, not in the snapshot",
    ]


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("WARNING: one\n", id="no-report"),
        pytest.param(
            "\nError!\n\nTraceback\n=========\n\nno exception line\n",
            id="no-error-line",
        ),
    ],
)
def test_a_text_without_what_the_report_cut_needs_is_kept(text):
    assert crash_report(text) == text


SCENARIOS = {
    "CH-CONFIG-01": Scenario("CH-CONFIG-01", "config-min", "one | two"),
    "CH-NAMES-01": Scenario("CH-NAMES-01", "names", "names", ("CHF-10",), "a note"),
}


def test_the_update_mode_writes_the_index(tmp_path):
    snapshots, index = tmp_path / "snapshots", tmp_path / "README.md"
    check_snapshot(
        "CH-CONFIG-01",
        {"case/exit.txt": "0", "case/odd": ""},
        snapshots=snapshots,
        update=True,
    )
    check_index(SCENARIOS, index=index, snapshots=snapshots, update=True)
    rows = index.read_text(encoding="utf-8").splitlines()[-2:]
    assert rows == [
        "| CH-NAMES-01 | MATLAB names and path references | names | names | (none) "
        "| CHF-10 | a note |",
        "| CH-CONFIG-01 | Config and its errors | config-min | one \\| two "
        "| 1 cases (case): exit, odd |  |  |",
    ]
    with pytest.raises(pytest.fail.Exception) as info:
        check_index(SCENARIOS, index=index, snapshots=snapshots, update=False)
    assert str(info.value) == "CH-NAMES-01: a scenario without a snapshot"


def test_an_index_that_differs_fails(tmp_path):
    snapshots, index = tmp_path / "snapshots", tmp_path / "README.md"
    check_snapshot("CH-OLD-01", {"exit.txt": "0"}, snapshots=snapshots, update=True)
    index.write_text("old\n", encoding="utf-8")
    with pytest.raises(pytest.fail.Exception) as info:
        check_index(SCENARIOS, index=index, snapshots=snapshots, update=False)
    assert str(info.value).splitlines() == [
        "CH-OLD-01: a snapshot without a scenario",
        "CH-CONFIG-01: a scenario without a snapshot",
        "CH-NAMES-01: a scenario without a snapshot",
        "README.md is not the index; run with SNAPSHOT_UPDATE=1",
    ]


def test_html_main_keeps_the_main_element_as_written(tmp_path):
    page = tmp_path / "page.html"
    page.write_text(
        '<html><body><div class="nav">menu</div>\n'
        '<div role="main"><p>Th&#233; &amp; tea<br>  \n\n  next</p></div>\n'
        "<p>footer</p></body></html>",
        encoding="utf-8",
    )
    assert html_main(page) == (
        '<div role="main"><p>Th&#233; &amp; tea<br>\n  next</p></div>\n'
    )  # blank lines and trailing white space go
    plain = tmp_path / "plain.html"
    plain.write_text("<p>no main</p>\n\n", encoding="utf-8")
    assert html_main(plain) == "<p>no main</p>\n"


def test_inventory_text_writes_out_the_dollar_of_an_address(tmp_path):
    inventory = tmp_path / "objects.inv"
    body = "a/f.m mat:function 1 api.html#mat-$ f\nindex std:doc -1 index.html Title\n"
    inventory.write_bytes(
        b"# Sphinx inventory version 2\n# Project: x\n# Version: \n"
        b"# The remainder of this file is compressed using zlib.\n"
        + zlib.compress(body.encode())
    )
    assert inventory_text(inventory) == (
        "mat:function a/f.m 1 api.html#mat-a/f.m f\nstd:doc index -1 index.html Title\n"
    )


@pytest.mark.parametrize(
    ("text", "expected", "drive"),
    [
        pytest.param(
            "{src}/a/inc.rst:3: ERROR: x",
            "<src>/a/inc.rst:3: ERROR: x",
            "",
            id="absolute",
        ),
        pytest.param(
            "w/src/a/inc.rst:3: ERROR: x",
            "<src>/a/inc.rst:3: ERROR: x",
            "",
            id="from-the-working-folder",
        ),
        pytest.param(
            "w\\src\\a\\inc.rst:3: ERROR: x",
            "<src>/a/inc.rst:3: ERROR: x",
            "",
            id="from-the-working-folder-backslash",
            marks=pytest.mark.skipif(os.name != "nt", reason="a separator of Windows"),
        ),
        pytest.param(
            "see w/src/a/inc.rst", "see w/src/a/inc.rst", "", id="not-at-a-line-start"
        ),
        pytest.param("w/srcs/a.rst:1: x", "w/srcs/a.rst:1: x", "", id="another-folder"),
        pytest.param(
            "a/inc.rst:3: x", "a/inc.rst:3: x", "", id="the-working-folder-itself"
        ),
        pytest.param(
            "w/src/a/inc.rst:3: x",
            "w/src/a/inc.rst:3: x",
            "another drive",
            id="on-another-drive",
        ),
    ],
)
def test_normalize_gives_a_place_from_the_working_folder_its_mark(
    tmp_path, monkeypatch, text, expected, drive
):
    # docutils gives an included file from the working folder when the two
    # share their first folder (on Windows, the drive).
    monkeypatch.chdir(tmp_path)
    if drive:  # as os.path.relpath on Windows, for a path on another drive

        def relpath(*_: object) -> str:
            raise ValueError(drive)

        monkeypatch.setattr(os.path, "relpath", relpath)
    src = tmp_path / "w" / "src"
    places = [(src, "<src>"), (tmp_path, "<cwd>")]
    assert normalize(text.format(src=src), places) == expected
