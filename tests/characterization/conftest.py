"""Fixtures of the characterization suite (see ``charsnap.py``)."""

import pytest

from characterization.charsnap import (
    INDEX,
    UPDATE,
    all_scenarios,
    check_snapshot,
    render_index,
)


@pytest.fixture
def snapshot(request):
    """Return ``check(files)``, which compares ``{relative path: text}`` with
    the snapshot folder of the test's scenario (or writes it with
    ``SNAPSHOT_UPDATE=1``). Each test calls it once.
    """
    found = getattr(request.function, "scenario", None)
    if found is None:
        pytest.fail(f"{request.function.__name__} has no @scenario")

    def check(files):
        check_snapshot(found.id, files)

    return check


def pytest_sessionfinish(session):
    """With ``SNAPSHOT_UPDATE=1``, write ``README.md`` after every snapshot
    is written, so that its "Snapshot" column is current. A module that does
    not import leaves the index as it is (``test_ch_index`` then fails).
    """
    if not UPDATE or session.testsfailed:
        return
    try:
        scenarios = all_scenarios()
    except Exception as error:  # the run's own result is what counts
        print(f"README.md not written: {type(error).__name__}: {error}")
        return
    INDEX.write_text(render_index(scenarios.values()), encoding="utf-8", newline="\n")
