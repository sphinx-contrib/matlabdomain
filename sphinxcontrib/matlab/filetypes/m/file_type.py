"""``filetypes.m.file_type``: the ``.m`` file type, the project part.

`MFileType` gives a ``.m`` file its classification from the first line of
code, its names from the folder layout, and its object from
`filetypes.m.parser`. It holds every rule that is about ``.m`` files alone:
what the first line of code decides, what a help-only file is, the MEX rule,
the files MATLAB reads by name, and the words of every warning about a ``.m``
file except the three of the parser.
"""

import re

from sphinxcontrib.matlab.file_text import Decoded, decode
from sphinxcontrib.matlab.filetype import (
    Classified,
    FileName,
    FileType,
    ParsedFile,
    ProjectFile,
    ReadSettings,
)
from sphinxcontrib.matlab.filetypes.m.parser import Parsed
from sphinxcontrib.matlab.filetypes.m.parser import parse as parse_text
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    DATA,
    EVENT,
    FUNCTION,
    METHOD,
    SCRIPT,
    STATIC_METHOD,
    ObjectType,
    ProjectWarning,
)
from sphinxcontrib.matlab.naming import (
    FolderKind,
    MatlabVersion,
    matlab_name,
    not_callable_reason,
)

# MATLAB ends a line at LF, CRLF or a lone CR.
_LINE_END = re.compile(r"\r\n?|\n")

# A form feed and a vertical tab end a line of code too, but do not count as one.
_CODE_LINE_END = re.compile(r"\r\n?|[\n\f\v]")

# MATLAB's white space beside the line ends. Other Unicode spaces (U+00A0, U+2028,
# ...) are "invalid text characters" in MATLAB R2026b, so they are code.
_WHITE_SPACE = " \t\f\v"

# The keyword must be a whole word: ``functions = 1;`` is a script.
_DECLARATION = re.compile(r"(function|classdef)\b")

# The MEX files of current and earlier platforms.
_MEX_EXTENSIONS = (
    ".mexw64",
    ".mexa64",
    ".mexmaci64",
    ".mexmaca64",
    ".mexw32",
    ".mexglx",
    ".mexmaci",
    ".mexmac",
)

# The stems, in lower case, of the files MATLAB and Simulink read by name:
# folder help, block libraries, customizations, search path, startup, code
# generation.
_READ_BY_NAME = frozenset(
    {"contents", "slblocks", "sl_customization", "pathdef", "matlabrc", "rtwmakecfg"}
)
_FOLDER_HELP = "contents"

_ENCODING = "encoding"
_INVALID = "invalid_matlab"
_EMPTY = "empty_code_file"
_NOT_CALLABLE = "not_callable"


def _stem(file: ProjectFile) -> str:
    # The reference of a project file always names a file.
    return file.reference.stem or ""


def _line_of(text: str, index: int) -> int:
    """Return the line, from 1, of the character at ``index``."""
    return len(_LINE_END.findall(text, 0, index)) + 1


def _first_line_of_code(text: str) -> str | None:
    """Return the first line of code, without white space at its ends.

    Empty lines, lines that start with ``%`` and block comments are skipped;
    block comments nest, as in MATLAB. `None` when no line is left.
    """
    depth = 0
    for line in _CODE_LINE_END.split(text):
        line = line.strip(" \t")
        if line == "%{":
            depth += 1
        elif depth:
            if line == "%}":
                depth -= 1
        elif line and not line.startswith("%"):
            return line
    return None


def _warning(
    file: ProjectFile, subtype: str, text: str, line: int | None = None
) -> ProjectWarning:
    return ProjectWarning(subtype, f"{file.reference}{text}", file.path, line)


def _encoding_warnings(
    file: ProjectFile, decoded: Decoded
) -> tuple[ProjectWarning, ...]:
    if decoded.line is None:
        return ()
    where = f"(line {decoded.line}: {decoded.reason})"
    if decoded.replaced:
        text = (
            f" is not valid {decoded.encoding} {where}; undecodable bytes are shown "
            "as U+FFFD."
        )
    else:
        text = (
            f" is not valid UTF-8 {where}; decoded as {decoded.fallback} like MATLAB."
        )
    return (_warning(file, _ENCODING, text, decoded.line),)


def _object_type(code: str | None, help_only: bool, file: ProjectFile) -> ObjectType:
    if code is not None:
        match = _DECLARATION.match(code)
        if match is None:
            return SCRIPT
        return FUNCTION if match[1] == "function" else CLASS
    stem = _stem(file)
    if help_only and any(stem + mex in file.siblings for mex in _MEX_EXTENSIONS):
        return FUNCTION
    return SCRIPT


def _whole_file_warning(
    file: ProjectFile, object_type: ObjectType, parsed: Parsed
) -> tuple[ProjectWarning, ...]:
    """Return the one warning of a file that is not valid MATLAB as a whole."""
    found = parsed.found
    line = parsed.error_line
    if found is not None and found is not object_type:
        label = object_type.label
        text = (
            f": its first line of code makes it a {label}, but the file reads as a "
            f"{found.label}; the file may be invalid MATLAB. It is documented as a "
            f"{label}."
        )
        return (_warning(file, _INVALID, text, line),)
    if not parsed.syntax_error:
        return ()
    at = "" if line is None else f" at line {line}"
    text = f" has a syntax error{at}; it is documented as far as it could be read."
    return (_warning(file, _INVALID, text, line),)


class MFileType(FileType):
    """The ``.m`` file type: MATLAB functions, classes and scripts.

    It takes no argument and holds nothing: two instances cannot be told
    apart by what they return.
    """

    extensions = (".m",)
    object_types = (
        FUNCTION,
        CLASS,
        SCRIPT,
        DATA,
        METHOD,
        STATIC_METHOD,
        ATTRIBUTE,
        EVENT,
    )
    member_separator = "."
    settings = ()

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified:
        """Return the classification of a file from its first line of code.

        Parameters
        ----------
        file : ProjectFile
            The file.
        settings : ReadSettings
            Its encoding is the one used to decode the file.

        Returns
        -------
        Classified
            `FUNCTION`, `CLASS` or `SCRIPT`, with ``mat.encoding``,
            ``mat.invalid_matlab`` for a NUL character and
            ``mat.empty_code_file``.

        Raises
        ------
        OSError
            When the file cannot be read.
        """
        decoded = decode(file.path.read_bytes(), settings.encoding)
        text = decoded.text
        stem = _stem(file).lower()
        listed = stem not in _READ_BY_NAME
        code = _first_line_of_code(text)
        empty = not text.strip(_WHITE_SPACE + "\r\n")
        help_only = code is None and not empty
        warnings = _encoding_warnings(file, decoded)
        nul = text.find("\0")
        if listed and nul >= 0:
            words = " contains NUL bytes; it may be a binary file, not MATLAB code."
            warnings += (_warning(file, _INVALID, words, _line_of(text, nul)),)
        if listed and empty:
            words = " is empty; it is documented as a script."
            warnings += (_warning(file, _EMPTY, words),)
        return Classified(
            _object_type(code, help_only, file),
            listed=listed,
            folder_help=stem == _FOLDER_HELP,
            help_only=help_only,
            warnings=warnings,
        )

    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName:
        """Return the names of a file by the ``.m`` naming rule. It reads no file.

        Parameters
        ----------
        file : ProjectFile
            The file.
        classified : Classified
            Its classification.
        version : MatlabVersion
            The MATLAB version.

        Returns
        -------
        FileName
            Its names, with ``mat.not_callable`` for a listed file that is not
            callable and is not below a private folder.
        """
        stem = _stem(file)
        placement = file.placement
        is_class = classified.object_type is CLASS
        name = matlab_name(placement, stem, version, is_class=is_class)
        reason = not_callable_reason(placement, stem, version, is_class=is_class)
        last = placement.last
        class_member = (
            classified.object_type is FUNCTION
            and last is not None
            and last.kind is FolderKind.CLASS
            and stem != last.name
        )
        warnings: tuple[ProjectWarning, ...] = ()
        if reason is not None and classified.listed and not placement.private:
            text = (
                f" is not callable in MATLAB {version} ({reason}); it is documented "
                "by its path reference."
            )
            warnings = (_warning(file, _NOT_CALLABLE, text),)
        return FileName(
            name,
            callable=name is not None,
            not_callable_reason=reason or "",
            class_member=class_member,
            warnings=warnings,
        )

    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile:
        """Return the object of a file, of its classification's object type.

        Parameters
        ----------
        file : ProjectFile
            The file.
        classified : Classified
            Its classification, with an object type.
        settings : ReadSettings
            Its encoding is the one used to decode the file.

        Returns
        -------
        ParsedFile
            The parser's object and warnings, with one ``mat.invalid_matlab``
            when the file is not valid MATLAB as a whole; no warning for a
            file that is not listed or holds a NUL character.

        Raises
        ------
        OSError
            When the file cannot be read.
        ValueError
            When ``classified`` has no object type.
        """
        object_type = classified.object_type
        if object_type is None:
            raise ValueError(
                f"{file.reference}: the .m file type parses a classified file, and "
                "this one has no object type."
            )
        text = decode(file.path.read_bytes(), settings.encoding).text
        parsed = parse_text(text, object_type, file.reference, file.path)
        if not classified.listed or "\0" in text:
            return ParsedFile(parsed.object)
        warnings = parsed.warnings + _whole_file_warning(file, object_type, parsed)
        return ParsedFile(parsed.object, warnings)
