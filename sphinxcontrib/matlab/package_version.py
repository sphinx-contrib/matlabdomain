"""The version of the installed distribution, found in one place."""

from importlib import metadata

DISTRIBUTION = "sphinxcontrib-matlabdomain"

_UNKNOWN = "0.0.0"


def version() -> str:
    """Return the version of the installed distribution.

    The version is read from the distribution's metadata on each call:
    ``1.0.0``, or a development version from ``setuptools_scm``. It is
    ``"0.0.0"`` when the metadata cannot be read, as when the package is
    imported from a source tree that is not installed.

    Returns
    -------
    str
        The version, never empty.
    """
    try:
        found = metadata.version(DISTRIBUTION)
    except Exception:
        # A version that cannot be found must not stop a build or a command.
        return _UNKNOWN
    return found or _UNKNOWN
