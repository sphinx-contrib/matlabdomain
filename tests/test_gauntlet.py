"""What the gauntlet (``test_slow/gauntlet``) counts as a problem of a run.

The gauntlet itself is run by hand; its rules are checked here on the Linux baseline,
a run without problems.
"""

import hashlib
import importlib
import json
import sys
from pathlib import Path

import pytest

from sphinxcontrib.matlab import file_type_list
from sphinxcontrib.matlab.walk import DEFAULT_EXCLUDE, ProjectSettings, code_folders

GAUNTLET = Path(__file__).parents[1] / "test_slow" / "gauntlet"


@pytest.fixture
def scripts(monkeypatch):
    """Import ``gauntlet`` and ``compare`` from their folder, as the scripts do."""
    monkeypatch.syspath_prepend(GAUNTLET)
    names = ("projects", "gauntlet", "compare", "synthetic")
    for name in names:
        monkeypatch.delitem(sys.modules, name, raising=False)
    yield importlib.import_module("gauntlet"), importlib.import_module("compare")
    for name in names:
        sys.modules.pop(name, None)


def baseline(name):
    """Return the row of the project ``name`` in the Linux baseline."""
    text = (GAUNTLET / "summaries" / "linux.json").read_text(encoding="utf-8")
    return json.loads(text)["projects"][name]


def test_the_folders_of_a_project(scripts, tmp_path):
    """The search path is the one ``genpath`` gives, and every file is read."""
    gauntlet, _ = scripts
    for name in (
        *("f.m", "b/f.m", "a/sub/f.m", "a b/f.m", "+p/f.m", "only/+q/@C/f.m"),
        *("app/x.mlapp", "private/f.m", "private/x/private/f.m", "b/@D/sub/f.m"),
        *("+p/plain/+r/f.m", "docs/readme.txt", ".git/f.m", "node_modules/f.m"),
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    on_path, off_path = gauntlet.code_folders(tmp_path)
    settings = ProjectSettings(tmp_path, exclude=DEFAULT_EXCLUDE)
    genpath = code_folders(settings, file_type_list.file_types())
    assert on_path == [str(folder) for folder in genpath]
    assert on_path == ["/", "/a/sub/", "/a b/", "/app/", "/b/", "/only/"]
    assert off_path == ["/+p/plain/", "/b/@D/sub/", "/private/x/"]
    text = gauntlet.conf_text(tmp_path)
    assert "matlab_src_off_path_folders = [\n    '/+p/plain/',\n" in text


def test_the_generated_project(scripts, tmp_path):
    """Its files are the same with every system and Python, so a baseline holds."""
    gauntlet, _ = scripts
    assert [p.name for p in gauntlet.P.load() if p.generated] == ["synthetic"]
    folder = tmp_path / "synthetic"
    folder.mkdir()
    (folder / "Old.m").touch()
    gauntlet.synthetic.write(folder)
    written = {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in folder.rglob("*.m")
    }
    digest = hashlib.sha256()
    for name in sorted(written):
        digest.update(name.encode() + b"\0" + written[name])
    assert len(written) == 430
    assert digest.hexdigest() == (
        "644fc9d884e61fd5adeccb55df28648fb8369163e51595c16c0fec6387f8b60e"
    )


# matpower has parallel_may_differ, matlab2tikz has not
@pytest.mark.parametrize(
    ("name", "step", "change", "expected"),
    [
        ("matpower", "conf_jobs", {}, []),
        ("matlab2tikz", "conf_jobs", {}, []),
        ("matpower", "conf_jobs", {"diff": "2 files differ: a.html, b.html"}, []),
        (
            "matlab2tikz",
            "conf_jobs",
            {"diff": "1 files differ: a.html"},
            ["conf -j: 1 files differ: a.html"],
        ),
        (
            "matpower",
            "conf_jobs",
            {"rc": 1, "diff": "exit 0 vs 1"},
            ["conf -j: exit 1, traceback False, duplicate objects 0"],
        ),
        (
            "matpower",
            "conf_jobs",
            {"traceback": True},
            ["conf -j: exit 0, traceback True, duplicate objects 0"],
        ),
        (
            "matpower",
            "conf_jobs",
            {"duplicate_objects": 3},
            ["conf -j: exit 0, traceback False, duplicate objects 3"],
        ),
        # exit 1 is right for api only with a report that has errors
        (
            "matpower",
            "api_jobs",
            {"api_check": {}},
            ["api -j: exit 1, traceback False, duplicate objects 0"],
        ),
        (
            "matlab2tikz",
            "conf",
            {"rc": 2},
            ["conf: exit 2, traceback False, duplicate objects 0"],
        ),
        (
            "matlab2tikz",
            "rerun",
            {"rc": 1, "summary": None},
            ["the -f rerun: exit 1, traceback False, summary None"],
        ),
        (
            "matlab2tikz",
            "rerun",
            {"rc": 1, "summary": ["1", "0", "0", "1"]},
            ["the -f rerun: exit 1, traceback False, summary ['1', '0', '0', '1']"],
        ),
        (
            "matlab2tikz",
            "rerun",
            {"traceback": True, "summary": ["1", "0", "0", "1"]},
            ["the -f rerun: exit 0, traceback True, summary ['1', '0', '0', '1']"],
        ),
        (
            "matlab2tikz",
            "rerun",
            {"summary": ["1", "0", "1", "0"]},
            ["the -f rerun created or updated pages: ['1', '0', '1', '0']"],
        ),
    ],
)
def test_problems(scripts, name, step, change, expected):
    gauntlet, _ = scripts
    project = next(p for p in gauntlet.P.load() if p.name == name)
    row = baseline(name)
    row[step] |= change
    assert gauntlet.problems(project, row) == expected


def test_compare_sees_the_exit_code_of_a_parallel_build(scripts):
    _, compare = scripts
    a, b = baseline("matpower"), baseline("matpower")
    no_folders = (None, None)
    assert compare.compare("matpower", a, b, no_folders, no_folders) == []
    b["conf_jobs"]["rc"] = 1
    assert compare.compare("matpower", a, b, no_folders, no_folders) == [
        "conf -j exit 0 vs 1"
    ]
