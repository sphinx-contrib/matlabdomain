"""``unlisted_folders``: ``scmd unlisted-folders``, the folders that no list has.

It reads ``conf.py``, walks the project root and prints, as lines to paste
into ``matlab_src_search_path`` or ``matlab_src_off_path_folders``, each
folder that holds MATLAB code, or sidecar docs of the suffixes that
``matlab_src_sidecar_suffixes`` sets, and is in neither list. It writes nothing, needs
no MATLAB, and no build runs it. Its exit code tells a CI job whether the
lists are complete.
"""

import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from sphinx.config import Config
from sphinx.errors import ConfigError

from sphinxcontrib.matlab import config as matlab_config
from sphinxcontrib.matlab import reporting
from sphinxcontrib.matlab.command import (
    EXIT_OK,
    EXIT_PROBLEMS,
    add_version_flag,
    count_warnings,
    counted,
    fail,
    read_conf,
)
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes
from sphinxcontrib.matlab.model import ProjectWarning
from sphinxcontrib.matlab.naming import PathReference
from sphinxcontrib.matlab.walk import (
    OFF_PATH_SETTING,
    SEARCH_PATH_SETTING,
    ProjectSettings,
    unlisted_folders,
)

PREFIX = "[scmd unlisted-folders]"
"""What the messages of this command start with."""

_EXCLUDE = "matlab_src_exclude_patterns"

_RUNS = frozenset({matlab_config.Run.UNLISTED_FOLDERS})


def _parser(prog: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        allow_abbrev=False,
        description=(
            "Print each folder below matlab_src_code_project_root that holds "
            "MATLAB code, or sidecar docs of matlab_src_sidecar_suffixes, and is "
            "in neither matlab_src_search_path nor matlab_src_off_path_folders, "
            "as a line to paste into one of them. What "
            "matlab_src_exclude_patterns matches is not printed."
        ),
        epilog=(
            "Exit codes: 0 when every such folder is listed, 1 when the command "
            "prints some or a folder cannot be read, 2 for an error. Every "
            "setting comes from conf.py."
        ),
    )
    parser.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    add_version_flag(parser)
    parser.add_argument(
        "docs",
        help="the folder of conf.py, the Sphinx source folder",
    )
    return parser


def _settings(
    conf: Config, folder: Path, file_types: FileTypes
) -> tuple[tuple[ProjectWarning, ...], ProjectSettings]:
    """Check what the command uses; return its settings, or raise ConfigError.

    ``folder`` is the folder of ``conf.py`` as given.
    """
    rows = matlab_config.table(file_types)
    warnings = (
        *matlab_config.check_start(conf, rows, _RUNS),
        *matlab_config.check_builder(conf, rows, _RUNS),
    )
    if conf.matlab_src_code_project_root is None:
        raise ConfigError("matlab_src_code_project_root is required in conf.py.")
    if conf[SEARCH_PATH_SETTING] is None:
        # Not config's error, whose MATLAB code this command does not need.
        raise ConfigError(
            f"{SEARCH_PATH_SETTING} is required with matlab_src_code_project_root. "
            f"For the first lists, set {SEARCH_PATH_SETTING} = [] in "
            f"{(folder / 'conf.py').as_posix()} and run the command again."
        )
    source = Path(os.path.abspath(folder))
    return warnings, matlab_config.project_settings(conf, source, file_types)


def _accepted(folder: PathReference) -> bool:
    """Return whether a list of ``conf.py`` can hold the folder."""
    try:
        matlab_config.folder_list(OFF_PATH_SETTING, [str(folder)])
    except ValueError:  # a resources folder, a name with a backslash
        return False
    return True


def _say(line: str, stream: TextIO | None = None) -> None:
    """Print a line on stdout, or ``stream``; escape what it cannot hold.

    A line of a folder holds a Python string in quotes, so such an escape
    reads back as the same name.
    """
    stream = sys.stdout if stream is None else stream
    encoding = getattr(stream, "encoding", None) or "utf-8"
    print(line.encode(encoding, "backslashreplace").decode(encoding), file=stream)


def main(
    argv: Sequence[str], file_types: FileTypes, prog: str = "scmd unlisted-folders"
) -> int:
    """Run ``scmd unlisted-folders`` with the arguments ``argv``.

    Parameters
    ----------
    argv : sequence of str
        The command line after the command's name.
    file_types : FileTypes
        The file types of the run.
    prog : str, optional
        The name in usage and error lines.

    Returns
    -------
    int
        `EXIT_OK` when no folder is printed, `EXIT_PROBLEMS` when some are,
        `EXIT_USAGE` for an error of ``conf.py`` or of a value. ``-h``, ``-V``
        and a bad command line raise `SystemExit`, as argparse does.
    """
    args = _parser(prog).parse_args(argv)
    folder = Path(args.docs)
    source = Path(os.path.abspath(folder))
    try:
        if not (source / "conf.py").is_file():
            raise ConfigError(f"'{folder.as_posix()}' has no conf.py.")
        with count_warnings():
            conf = read_conf(folder, file_types)
        found, settings = _settings(conf, folder, file_types)
    except (ConfigError, FileTypeError) as error:
        return fail(prog, str(error))
    with count_warnings(conf.suppress_warnings):
        reporting.warn_all(found, prefix=PREFIX)
        unlisted = unlisted_folders(settings, file_types)
        reporting.warn_all(unlisted.warnings)
    # As the MATLAB code of the export prints them; JSON's escapes are Python's.
    lines = [
        f"    {json.dumps(str(each), ensure_ascii=False)},"
        for each in unlisted.folders
        if _accepted(each)
    ]
    for line in lines:
        _say(line)
    if lines:
        print(
            f"{prog}: {counted(len(lines), 'folder')} in no list; "
            f"paste the lines into {SEARCH_PATH_SETTING} or {OFF_PATH_SETTING} in "
            f"{(folder / 'conf.py').as_posix()}.",
            file=sys.stderr,
        )
    # What is below a folder that cannot be read is not known, so the lists
    # may lack a folder: the run fails, as the API check does.
    for each in unlisted.unreadable:
        _say(
            f"{prog}: {each} cannot be read, so the folders below it are not "
            f"known; make it readable, or exclude it in {_EXCLUDE}.",
            sys.stderr,
        )
    return EXIT_PROBLEMS if lines or unlisted.unreadable else EXIT_OK
