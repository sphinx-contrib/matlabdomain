"""sphinxcontrib-matlabdomain: a Sphinx extension that documents MATLAB code."""

from typing import TYPE_CHECKING

from sphinxcontrib.matlab import package_version

if TYPE_CHECKING:
    from sphinx.application import Sphinx

__version__ = package_version.version()


def setup(app: "Sphinx") -> dict[str, object]:
    """Set up the extension: Sphinx calls this for ``sphinxcontrib.matlab``.

    The import of ``extension`` waits for this call, so importing the package
    or any module of it loads no Sphinx extension code.

    Parameters
    ----------
    app : Sphinx
        The application.

    Returns
    -------
    dict
        The extension's metadata, with the package's version.
    """
    from sphinxcontrib.matlab import extension

    return extension.setup(app)
