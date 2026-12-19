"""Set-up shared by every test."""

import tempfile

import pytest

# Sphinx's test fixtures (make_app, ...) for every test file.
pytest_plugins = ["sphinx.testing.fixtures"]


@pytest.fixture(autouse=True)
def _shared_setup(monkeypatch, tmp_path):
    """Give every test plain output and a temporary folder of its own.

    ``NO_COLOR``: tests compare the output of ``sphinx-build`` and ``scmd`` as
    plain text, whatever the terminal or CI asks for (CI sets
    ``FORCE_COLOR``). ``tempfile.tempdir``: a temporary file that the code
    under test makes lands in the test's own folder, where the test can see
    it, and nothing is left in the system's temporary folder.
    """
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
