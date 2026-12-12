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
    is written, so that its "Snapshot" column is current.
    """
    if UPDATE and session.testsfailed == 0:
        INDEX.write_text(
            render_index(all_scenarios().values()), encoding="utf-8", newline="\n"
        )
