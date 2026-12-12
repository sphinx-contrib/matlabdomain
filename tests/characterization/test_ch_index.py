"""The index of the characterization suite agrees with its scenarios and
snapshot folders: ``README.md`` is the text that ``render_index`` gives for
every ``@scenario`` of the ``test_ch_*.py`` modules, and every snapshot
folder belongs to a scenario. With ``SNAPSHOT_UPDATE=1`` the index is written
at the end of the run (``conftest.py``) instead of compared.
"""

import pytest

from characterization.charsnap import (
    INDEX,
    SNAPSHOTS,
    UPDATE,
    all_scenarios,
    render_index,
)


def test_index_lists_every_scenario():
    """``README.md`` is generated from the scenarios."""
    if UPDATE:
        pytest.skip("SNAPSHOT_UPDATE=1 writes the index at the end of the run")
    text = render_index(all_scenarios().values())
    assert INDEX.read_text(encoding="utf-8") == text


def test_every_snapshot_has_a_scenario():
    """No snapshot folder is left from a removed or renamed scenario, and every
    scenario has one.
    """
    scenarios = all_scenarios()
    folders = {path.name for path in SNAPSHOTS.glob("*") if path.is_dir()}
    assert sorted(folders - set(scenarios)) == []
    if not UPDATE:
        assert sorted(set(scenarios) - folders) == []
