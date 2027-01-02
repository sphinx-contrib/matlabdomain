"""``command``: what the ``scmd`` commands share, written once.

The exit codes, the error line, the ``-V`` flag, the two folders that
``sphinx-build`` takes, reading ``conf.py`` without a build, and printing and
counting the warnings of a run that has no Sphinx application. It hides how
``conf.py`` is run and how Sphinx's logger is taken over for the time of a
run. It knows no command: each command words its own
messages and decides which exit code a result gets.
"""

import argparse
import copy
import logging
import sys
from collections.abc import Collection, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from pathlib import Path

from sphinx.config import Config
from sphinx.errors import ConfigError
from sphinx.util.logging import is_suppressed_warning
from sphinx.util.tags import Tags

from sphinxcontrib.matlab.config import check_names, register, table
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.package_version import version

EXIT_OK = 0
"""The command did what it was asked. Warnings do not change it."""
EXIT_PROBLEMS = 1
"""The command ran, and the answer is no or the work failed."""
EXIT_USAGE = 2
"""The command cannot start as it was asked; argparse's own code."""

_SPHINX_LOGGER = "sphinx"


# --- The error line, counting, the version flag -----------------------------


def fail(prog: str, message: str, code: int = EXIT_USAGE) -> int:
    """Print ``<prog>: error: <message>`` on stderr and return ``code``.

    Parameters
    ----------
    prog : str
        The command as the user typed it: ``scmd apidoc``.
    message : str
        The message, printed as it is.
    code : int, optional
        The exit code to return; `EXIT_USAGE` unless the command says.

    Returns
    -------
    int
        ``code``; the function never exits.
    """
    print(f"{prog}: error: {message}", file=sys.stderr)
    return code


def counted(number: int, noun: str) -> str:
    """Return ``<number> <noun>``, with ``s`` after the noun unless it is 1.

    Parameters
    ----------
    number : int
        How many.
    noun : str
        One of them: ``page``, ``warning``.

    Returns
    -------
    str
        ``1 page``, ``0 pages``, ``2 warnings``.
    """
    return f"{number} {noun}{'' if number == 1 else 's'}"


class _Version(argparse.Action):
    """Print ``<prog> <version>`` on stdout and exit with 0."""

    def __init__(self, option_strings: Sequence[str], dest: str) -> None:
        super().__init__(
            option_strings,
            dest,
            nargs=0,
            default=argparse.SUPPRESS,
            help="show the version and exit",
        )

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,  # noqa: ARG002 - argparse's signature
        values: object,  # noqa: ARG002 - argparse's signature
        option_string: str | None = None,  # noqa: ARG002 - argparse's signature
    ) -> None:
        print(f"{parser.prog} {version()}", file=sys.stdout)
        parser.exit(EXIT_OK)


def add_version_flag(parser: argparse.ArgumentParser) -> None:
    """Add ``-V`` and ``--version`` to a parser.

    Either prints ``<prog> <version>`` on stdout, with the parser's ``prog``
    and `package_version.version`, and exits with 0. The line is printed as
    it is, so it has no colour code, whatever the terminal.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        The parser of ``scmd`` or of one of its commands.
    """
    parser.add_argument("-V", "--version", action=_Version)


# --- The two folders ---------------------------------------------------------


@dataclass(frozen=True)
class Directories:
    """The two folders of a command that reads ``conf.py``, as given.

    Attributes
    ----------
    source : Path
        The Sphinx source directory, where the pages are. The relative paths
        of ``matlab_src_code_project_root`` and of the ``matlab_apidoc_*``
        folders start there, as in a build.
    conf : Path
        The configuration directory, where ``conf.py`` is: ``--conf-dir``, or
        ``source`` without it.
    """

    source: Path
    conf: Path


def add_directory_arguments(parser: argparse.ArgumentParser) -> None:
    """Add ``SPHINX_SOURCE_DIRECTORY`` and ``-c``/``--conf-dir`` to a parser.

    They are the two folders of ``sphinx-build``: the positional is required,
    as ``sphinx-build``'s is, and ``--conf-dir`` defaults to it. Read them
    back with `directories`.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        The parser of a command that reads ``conf.py``.
    """
    parser.add_argument(
        "sphinx_source_directory",
        metavar="SPHINX_SOURCE_DIRECTORY",
        help="the Sphinx source directory, where the pages are",
    )
    parser.add_argument(
        "-c",
        "--conf-dir",
        metavar="CONFIGURATION_DIRECTORY",
        help="the configuration directory, where conf.py is (default: "
        "SPHINX_SOURCE_DIRECTORY)",
    )


def directories(args: argparse.Namespace) -> Directories:
    """Return the two folders of a command line that `add_directory_arguments` read.

    Parameters
    ----------
    args : argparse.Namespace
        The parsed command line.

    Returns
    -------
    Directories
        Both folders as given; the configuration directory is the Sphinx
        source directory when ``--conf-dir`` is not given or is empty, as
        for ``sphinx-build``.

    Raises
    ------
    ConfigError
        When the Sphinx source directory is not a folder.
    """
    source = Path(args.sphinx_source_directory)
    if not source.is_dir():
        raise ConfigError(
            f"the Sphinx source directory '{source.as_posix()}' is not a folder."
        )
    conf = Path(args.conf_dir) if args.conf_dir else source
    return Directories(source, conf)


# --- Reading conf.py ---------------------------------------------------------


def read_conf(folder: Path, file_types: FileTypes) -> Config:
    """Run ``folder/conf.py`` as ``sphinx-build`` does, without a build.

    ``conf.py`` runs through `Config.read`, which changes the working folder
    to ``folder`` while it runs, with no ``-D`` value and no tag. No Sphinx
    application is made and no extension is loaded. Every row of
    `config.table` is added to the `Config`, and `config.check_names` refuses
    an unknown or removed ``matlab_*`` name. The values are not checked.

    Parameters
    ----------
    folder : Path
        The configuration directory, as given on the command line.
    file_types : FileTypes
        The file types of the run; their settings bring rows.

    Returns
    -------
    Config
        Sphinx's config, with the ``matlab_*`` table added; a value is read as
        an attribute.

    Raises
    ------
    ConfigError
        When ``folder`` has no ``conf.py``; when ``conf.py`` has a syntax
        error, calls ``sys.exit()`` or raises (Sphinx's messages); for an
        unknown or removed ``matlab_*`` name; or when ``suppress_warnings``
        is no list, tuple or set.
    """
    if not (folder / "conf.py").is_file():
        raise ConfigError(
            f"the configuration directory '{folder.as_posix()}' has no conf.py."
        )
    config = Config.read(folder.absolute(), overrides={}, tags=Tags())
    rows = table(file_types)
    register(config.add, rows)
    check_names(config, rows)
    suppress = config.suppress_warnings
    if not isinstance(suppress, list | tuple | set):
        raise ConfigError(f"suppress_warnings must be a list, not {suppress!r}.")
    return config


# --- Warnings without an application -----------------------------------------


@dataclass
class WarningCount:
    """The warnings printed so far inside `count_warnings`.

    Attributes
    ----------
    count : int
        The number of records printed.
    """

    count: int = 0


class _Printer(logging.Handler):
    """Print each record as a build does, without colour, and count it."""

    def __init__(self, suppress: Collection[str], counter: WarningCount) -> None:
        super().__init__(logging.WARNING)
        self.suppress = tuple(suppress)
        self.counter = counter

    def emit(self, record: logging.LogRecord) -> None:
        kind = getattr(record, "type", None)
        subtype = getattr(record, "subtype", None)
        if kind and is_suppressed_warning(kind, subtype or "", self.suppress):
            return
        location = getattr(record, "location", None)
        where = f"{location}: " if location else ""
        level = "WARNING" if record.levelno == logging.WARNING else "ERROR"
        tag = (
            f" [{kind}.{subtype}]" if kind and subtype else f" [{kind}]" if kind else ""
        )
        # Sphinx puts the tag on the first line, before a traceback.
        shown = copy.copy(record)
        shown.msg = f"{record.getMessage()}{tag}"
        shown.args = None
        print(f"{where}{level}: {logging.Formatter().format(shown)}", file=sys.stderr)
        self.counter.count += 1


@contextmanager
def _counting(suppress: Collection[str]) -> Iterator[WarningCount]:
    logger = logging.getLogger(_SPHINX_LOGGER)
    handlers, level, propagate = logger.handlers[:], logger.level, logger.propagate
    counter = WarningCount()
    logger.handlers = [_Printer(suppress, counter)]
    logger.setLevel(logging.WARNING)
    logger.propagate = False
    try:
        yield counter
    finally:
        logger.handlers = handlers
        logger.setLevel(level)
        logger.propagate = propagate


def count_warnings(
    suppress: Collection[str] = (),
) -> AbstractContextManager[WarningCount]:
    """Print and count the warnings given to Sphinx's loggers in a block.

    For the time of the ``with`` block, every record at warning level or
    above that is given to a logger of Sphinx's namespace is printed on
    stderr as ``<location>: <LEVEL>: <message> [<type>.<subtype>]`` and
    counted. Records below warning level are dropped. Afterwards Sphinx's
    logger has the handlers, the level and the ``propagate`` flag it had.

    Parameters
    ----------
    suppress : collection of str, optional
        The ``suppress_warnings`` of ``conf.py``: a record that it names, by
        Sphinx's own rule, is neither printed nor counted.

    Returns
    -------
    AbstractContextManager of WarningCount
        Its ``count`` is the number of records printed so far.
    """
    return _counting(suppress)
