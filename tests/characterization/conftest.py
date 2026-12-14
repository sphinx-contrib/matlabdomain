"""Fixtures of the characterization suite (see ``charsnap.py``)."""

from collections.abc import Callable, Mapping

import pytest

from characterization.charsnap import check_snapshot, scenario_of


@pytest.fixture
def snapshot(request) -> Callable[[Mapping[str, str]], None]:
    """Return ``check(files)`` for the scenario of the test.

    It compares ``{relative path: text}`` with the snapshot folder of the
    scenario, or writes it with ``SNAPSHOT_UPDATE=1``. Each test calls it once.
    """
    found = scenario_of(request.function.__name__)

    def check(files: Mapping[str, str]) -> None:
        check_snapshot(found.id, files)

    return check
