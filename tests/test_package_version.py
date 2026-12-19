"""``package_version``: the version of the installed distribution."""

import tomllib
from importlib import metadata
from pathlib import Path

import pytest

import sphinxcontrib.matlab
from sphinxcontrib.matlab import package_version

ROOT = Path(__file__).resolve().parent.parent


def test_the_distribution_is_the_project_of_pyproject():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["project"]["name"] == package_version.DISTRIBUTION


def test_the_version_is_that_of_the_installed_distribution():
    assert package_version.version() == metadata.version(package_version.DISTRIBUTION)


def test_the_package_root_has_the_version():
    assert sphinxcontrib.matlab.__version__ == package_version.version()


@pytest.mark.parametrize(
    "failure",
    [
        pytest.param(
            metadata.PackageNotFoundError("sphinxcontrib-matlabdomain"),
            id="not-installed",
        ),
        pytest.param(ValueError("broken metadata"), id="broken"),
    ],
)
def test_a_version_that_cannot_be_read_is_0_0_0(monkeypatch, failure):
    def fail(name):
        raise failure

    monkeypatch.setattr(metadata, "version", fail)
    assert package_version.version() == "0.0.0"


@pytest.mark.parametrize("found", ["", None])
def test_an_empty_version_is_0_0_0(monkeypatch, found):
    monkeypatch.setattr(metadata, "version", lambda _name: found)
    assert package_version.version() == "0.0.0"
