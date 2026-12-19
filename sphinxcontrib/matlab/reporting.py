"""``reporting``: the one place a ``mat.*`` warning is given to Sphinx's logger.

It turns a `ProjectWarning` into one log record with Sphinx's type ``mat``,
the warning's subtype, a location and a prefix that names the package. It
hides how Sphinx reads a location, how ``suppress_warnings`` matches a record,
and what makes a record one that ``suppress_warnings`` cannot hide. It words
no warning: the text is its producer's.
"""

import logging
from collections.abc import Iterable

from sphinx.util.logging import getLogger

from sphinxcontrib.matlab.model import ProjectWarning

PREFIX = "[sphinxcontrib-matlabdomain]"
"""What a message starts with unless the caller names another prefix."""

ERROR_SUBTYPES: frozenset[str] = frozenset({"folder_name"})
"""The subtypes that are errors, not warnings, and that cannot be hidden."""

_logger = getLogger(__name__)


def _location(warning: ProjectWarning) -> str | None:
    """Return ``<path>:<line>`` with ``/`` separators, or `None` without a path."""
    line = 1 if warning.line is None else warning.line
    if line < 1:
        raise ValueError(f"The line of a warning must be 1 or more: {line}.")
    if warning.path is None:
        return None
    path = warning.path.as_posix()
    if not warning.path.is_absolute():
        raise ValueError(f"The path of a warning must be absolute: {path}.")
    return f"{path}:{line}"


def warn(warning: ProjectWarning, *, prefix: str = PREFIX, error: bool = False) -> None:
    """Give one record to Sphinx's logger.

    Parameters
    ----------
    warning : ProjectWarning
        The warning, as its producer words it.
    prefix : str, optional
        What the message starts with, followed by one space.
    error : bool, optional
        Give the record at error level. It does not make the warning one
        that ``suppress_warnings`` cannot hide.

    Raises
    ------
    ValueError
        When ``warning.path`` is not absolute or ``warning.line`` is below 1.

    Notes
    -----
    The record has the type ``mat`` and the warning's subtype, and its
    location is ``<path>:<line>``, ``<path>:1`` without a line, or none
    without a path. A subtype in `ERROR_SUBTYPES` gives an error-level record
    without type and subtype, and its message ends in ``[mat.<subtype>]``.
    """
    location = _location(warning)
    text = f"{prefix} {warning.message}"
    if warning.subtype in ERROR_SUBTYPES:
        # No type and subtype: Sphinx's suppress_warnings cannot match it.
        text = f"{text} [mat.{warning.subtype}]"
        _logger.log(logging.ERROR, "%s", text, location=location)
        return
    level = logging.ERROR if error else logging.WARNING
    _logger.log(
        level, "%s", text, type="mat", subtype=warning.subtype, location=location
    )


def warn_all(warnings: Iterable[ProjectWarning], *, prefix: str = PREFIX) -> None:
    """Call `warn` for each warning, in the order given.

    Parameters
    ----------
    warnings : iterable of ProjectWarning
        The warnings.
    prefix : str, optional
        What each message starts with, followed by one space.
    """
    for warning in warnings:
        warn(warning, prefix=prefix)
