"""The index of the characterization suite agrees with its scenarios.

``README.md`` is the text that ``render_index`` gives for every ``@scenario``
of the ``test_ch_*.py`` modules, every snapshot folder belongs to a scenario,
and every scenario has one. With ``SNAPSHOT_UPDATE=1`` the index is written
instead of compared.
"""

from characterization.charsnap import all_scenarios, check_index


def test_the_index_lists_every_scenario_and_snapshot():
    check_index(all_scenarios())
