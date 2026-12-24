"""``filetypes.m.file_type``: the ``.m`` file type, the project part.

`MFileType` gives a ``.m`` file its classification from the first line of
code and, where that cannot settle it, from what the whole text reads as; its
names from the folder layout; and its object from `filetypes.m.parser`. It
holds every rule that is about ``.m`` files alone: what the code of a file
makes it, what a help-only file is, the rule on MEX files and P-files, the
files MATLAB reads by name, and the words of every warning about a ``.m`` file
except the three of the parser.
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
from sphinxcontrib.matlab.filetypes.m.parser import (
    Parsed,
    code_beside_function,
    reads_as,
)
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
    Definition,
    FolderKind,
    MatlabVersion,
    matlab_name,
    not_callable_reason,
    valid_stem,
)

# MATLAB ends a line at LF, CRLF or a lone CR.
_LINE_END = re.compile(r"\r\n?|\n")

# A form feed and a vertical tab end a line of code too, but do not count as one.
_CODE_LINE = re.compile(r"([^\r\n\f\v]*)(?:\r\n?|[\n\f\v]|\Z)")
_CODE_LINE_ENDS = str.maketrans("\r\f\v", "\n\n\n")

# MATLAB's white space beside the line ends. Other Unicode spaces (U+00A0, U+2028,
# ...) are "invalid text characters" in MATLAB R2026b, so they are code.
_WHITE_SPACE = " \t\f\v"

# The keyword must be a whole word: ``functions = 1;`` is a script.
_DECLARATION = re.compile(r"(function|classdef)\b")

# A line that declares a function or a class for certain. ``function = 1;`` does
# not; of a declaration that goes on after ``...`` only the parser can tell.
_DECLARES = re.compile(
    r"function[ \t]*[\[A-Za-z]|classdef[ \t]*(?:\([^()]*\)[ \t]*)?[A-Za-z]"
)

# What `_may_be_a_script` counts: the marks of a block comment, the words that
# open a block at the start of a line, and every ``end``. A comment line is
# taken whole, so that no word in it counts.
_BLOCK_WORDS = re.compile(
    r"""
    ^[ \t]*(?:
        (?P<open>%\{[ \t]*$)
      | (?P<close>%\}[ \t]*$)
      | (?P<comment>%.*)
      | (?P<function>function\b)
      | (?P<block>(?:if|for|parfor|while|switch|try|spmd)\b)
      | (?P<arguments>arguments[ \t]*(?:\([^()\n]*\)[ \t]*)?(?:%.*)?$)
    )
    | (?P<end>\bend\b)
    """,
    re.MULTILINE | re.VERBOSE,
)

# What may stand between the start of a function, or the end of an ``arguments``
# block, and the next ``arguments`` block. After any code the word is a command.
_NO_CODE_YET = re.compile(
    r"""
    (?:[ \t]*function[ \t]*
        (?:(?:\[[^\[\]]*\]|\w+)[ \t]*=[ \t]*)?[\w.]+[ \t]*
        (?:\([^()]*\))?[ \t]*(?:%.*)?\n
    )?
    (?:[ \t\n;,]|%.*)*+
    """,
    re.VERBOSE,
)

# The mark of a comment, for certain: no text stands before it on its line.
_COMMENT = re.compile(r"[^\n%'\"]*%")

# What may follow the last ``end`` of a function in a function file: nothing but
# comments, separators and the next function.
_NO_CODE = re.compile(
    r"(?:[ \t\n;,]|%(?!\{[ \t]*$).*)*+(?:function\b|\Z)", re.MULTILINE
)

# The files that MATLAB runs in place of a ``.m`` file of their name: a P-file,
# and the MEX files of current and earlier platforms.
_RUN_INSTEAD = (
    ".p",
    ".mexw64",
    ".mexa64",
    ".mexmaci64",
    ".mexmaca64",
    ".mexw32",
    ".mexglx",
    ".mexmaci",
    ".mexmac",
)

# The files MATLAB and Simulink read by name, compared with their case, and the
# folders where they do: startup, search path, block libraries, customizations,
# code generation; and the folder's or the namespace's help. Elsewhere they are
# ordinary files. startup, finish and Contents are tried in
# tests/matlab_runs/matlab-checks-17.md, sections 4 and 5.
_FOLDER_HELP = "Contents"
_READ_BY_NAME = {
    FolderKind.PLAIN: frozenset(
        {
            _FOLDER_HELP,
            "startup",
            "finish",
            "pathdef",
            "matlabrc",
            "slblocks",
            "sl_customization",
            "rtwmakecfg",
        }
    ),
    FolderKind.NAMESPACE: frozenset({_FOLDER_HELP}),
}
_READ_BY_NAME_REASON = "MATLAB reads a file of this name in this folder by its name"

# What the naming rules ask of a classification.
_DEFINES: dict[ObjectType | None, Definition] = {
    FUNCTION: Definition.FUNCTION,
    CLASS: Definition.CLASS,
    SCRIPT: Definition.SCRIPT,
}

_ENCODING = "encoding"
_INVALID = "invalid_matlab"
_EMPTY = "empty_code_file"
_NOT_CALLABLE = "not_callable"


def _stem(file: ProjectFile) -> str:
    # The reference of a project file always names a file.
    return file.reference.stem or ""


def _read_by_name(file: ProjectFile) -> bool:
    last = file.placement.last
    kind = FolderKind.PLAIN if last is None else last.kind
    return _stem(file) in _READ_BY_NAME.get(kind, ())


def _line_of(text: str, index: int) -> int:
    """Return the line, from 1, of the character at ``index``."""
    return len(_LINE_END.findall(text, 0, index)) + 1


def _first_line_of_code(text: str) -> tuple[str, int] | None:
    """Return the first line of code and where it starts.

    The line is given without white space at its ends. Empty lines, lines
    that start with ``%`` or ``...`` and block comments are skipped; block
    comments nest, as in MATLAB. `None` when no line is left.
    """
    depth = 0
    for match in _CODE_LINE.finditer(text):
        line = match[1].strip(" \t")
        if line == "%{":
            depth += 1
        elif depth:
            if line == "%}":
                depth -= 1
        elif line and not line.startswith(("%", "...")):
            return line, match.start()
    return None


def _is_an_index(code: str, line: int, match: re.Match[str]) -> bool:
    """Return whether an ``end`` is an index: ``x(end)``, ``x(1, end - 1)``.

    ``line`` is where its line starts. Only the characters near the ``end`` are
    looked at; one that is not certain is no index, and so closes a block.
    """
    before = code[max(line, match.start() - 20) : match.start()].rstrip(" \t")[-1:]
    after = code[match.end() : match.end() + 20].lstrip(" \t")[:1]
    return bool((before and before in "([{:.+-*/") or (after and after in ")]}:+-*/"))


def _may_be_a_script(text: str) -> bool:
    """Return whether code may follow the functions of a function file.

    The answer is for the text of a file that starts with ``function``. It
    counts words, which is far cheaper than parsing, and errs on one side:
    blocks are opened by a word at the start of a line only and closed by
    every ``end`` that may close one, so the count is never above the true
    depth. False means that no line of code stands outside a function.
    """
    code = text.replace("\r\n", "\n").translate(_CODE_LINE_ENDS)
    commented = depth = arguments = 0
    # Where the function starts, or its last block of arguments ended; `None`
    # after its first code. Then, for the line of the last ``end``, where it
    # starts and where its comment does. Each is found once, so that the time
    # stays linear in a line of many words.
    head: int | None = 0
    line = comment = seen = 0
    for match in _BLOCK_WORDS.finditer(code):
        kind = match.lastgroup
        if kind == "open":
            commented += 1
        elif commented:
            commented -= kind == "close"
        elif kind == "function":
            depth = max(depth, 0) + 1
            head = match.start()
        elif kind == "block":
            depth += 1
        elif kind == "arguments":
            if head is None:
                continue
            if _NO_CODE_YET.fullmatch(code, head, match.start()):
                depth += 1
                arguments = depth
            else:
                head = None
        elif kind == "end":
            start = code.rfind("\n", seen, match.start()) + 1
            if start or not seen:
                line = start
                found = _COMMENT.match(code, line)
                comment = found.end() if found else len(code)
            seen = match.end()
            if comment <= match.start() or _is_an_index(code, line, match):
                continue
            if depth == arguments:
                head, arguments = match.end(), 0
            depth -= 1
            if depth <= 0 and not _NO_CODE.match(code, match.end()):
                return True
    return False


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
            f" is not valid UTF-8 {where}; decoded as {decoded.fallback}, which "
            "MATLAB mostly uses."
        )
    return (_warning(file, _ENCODING, text, decoded.line),)


def _object_type(text: str, line: str) -> ObjectType | None:
    """Return the object type of a text whose first line of code is ``line``.

    The parser is asked only where the rest of the text can change what the
    line says. `None` when the line starts with ``function`` or ``classdef``
    and the text declares neither.
    """
    keyword = _DECLARATION.match(line)
    if keyword is None:
        return SCRIPT
    if _DECLARES.match(line) is None:
        return reads_as(text)
    if keyword[1] == "classdef":
        return CLASS
    return reads_as(text) if _may_be_a_script(text) else FUNCTION


def _syntax_warning(file: ProjectFile, parsed: Parsed) -> tuple[ProjectWarning, ...]:
    """Return the one warning of a file that is not valid MATLAB as a whole."""
    if not parsed.syntax_error:
        return ()
    line = parsed.error_line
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
        """Return the classification of a file from its code.

        Parameters
        ----------
        file : ProjectFile
            The file.
        settings : ReadSettings
            Its fallback encoding decodes a file that is not valid UTF-8.

        Returns
        -------
        Classified
            `FUNCTION`, `CLASS` or `SCRIPT`, or no object type for a file
            that starts with ``function`` or ``classdef`` and declares
            neither; with ``mat.encoding``, ``mat.invalid_matlab`` for such a
            file, for code beside a function of the file's name and for a NUL
            character, and ``mat.empty_code_file``. A file
            MATLAB reads by name is not listed and has no warning.

        Raises
        ------
        OSError
            When the file cannot be read.
        """
        decoded = decode(file.path.read_bytes(), settings.fallback_encoding)
        text = decoded.text
        first = _first_line_of_code(text)
        help_only = first is None and bool(text.strip(_WHITE_SPACE + "\r\n"))
        beside: int | None = None
        if first is not None:
            object_type = _object_type(text, first[0])
            if object_type is SCRIPT and _DECLARATION.match(first[0]):
                # MATLAB refuses the file: tests/matlab_runs/matlab-checks-17.md,
                # section 7.
                beside = code_beside_function(text, _stem(file))
                if beside is not None:
                    object_type = FUNCTION
        elif help_only and any(
            _stem(file) + extension in file.siblings for extension in _RUN_INSTEAD
        ):
            object_type = FUNCTION
        else:
            object_type = SCRIPT
        if _read_by_name(file):
            return Classified(
                object_type,
                listed=False,
                folder_help=_stem(file) == _FOLDER_HELP,
                help_only=help_only,
            )
        warnings = _encoding_warnings(file, decoded)
        nul = text.find("\0")
        if nul >= 0:
            words = " contains NUL bytes; it may be a binary file, not MATLAB code."
            warnings += (_warning(file, _INVALID, words, _line_of(text, nul)),)
        elif first is None and not help_only:
            words = " is empty; it is documented as a script."
            warnings += (_warning(file, _EMPTY, words),)
        elif beside is not None:
            words = (
                f" has code outside its functions, and its function {_stem(file)} has "
                "the name of the file; MATLAB does not run such a file. It is "
                "documented as a function."
            )
            warnings += (_warning(file, _INVALID, words, beside),)
        elif first is not None and object_type is None:
            line, start = first
            keyword = line[: len("function")]
            label = "class" if keyword == "classdef" else "function"
            words = (
                f": its first line of code starts with '{keyword}', but the code "
                f"declares no {label}; the file may be invalid MATLAB. It is left "
                f"out of folder listings and API pages, and mat:auto{label} "
                "documents it without content."
            )
            warnings += (_warning(file, _INVALID, words, _line_of(text, start)),)
        return Classified(
            object_type,
            help_only=help_only,
            invalid=object_type is None,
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
            Its names, with ``mat.not_callable`` for a file that is not
            callable. A function or script below a private folder gets the
            warning only for its own name, or when its folder is a ``+`` or
            ``@`` folder in the private folder. A file MATLAB reads by name has
            no MATLAB name and no warning.
        """
        if not classified.listed:
            return FileName(
                None, callable=False, not_callable_reason=_READ_BY_NAME_REASON
            )
        stem = _stem(file)
        placement = file.placement
        defines = _DEFINES.get(classified.object_type)
        name = matlab_name(placement, stem, version, defines=defines)
        reason = not_callable_reason(placement, stem, version, defines=defines)
        last = placement.last
        own_name = valid_stem(placement, stem, version, defines=defines)
        class_member = (
            classified.object_type is FUNCTION
            and own_name
            and last is not None
            and last.kind is FolderKind.CLASS
            and stem != last.name
        )
        # A private function or script with a valid name is never warned about,
        # but one in a ``+`` or ``@`` folder there is: no code can call it.
        silent = (
            placement.private
            and not placement.folder_in_private
            and defines is not Definition.CLASS
            and own_name
        )
        warnings: tuple[ProjectWarning, ...] = ()
        if reason is not None and not silent:
            text = (
                f" is not callable in MATLAB {version} ({reason}); it is left out of "
                "folder listings and API pages, and a page can document it by its "
                "path reference."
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
            Its fallback encoding decodes a file that is not valid UTF-8.

        Returns
        -------
        ParsedFile
            The parser's object and warnings, with one ``mat.invalid_matlab``
            when the file has a syntax error; no warning for a file that is
            not listed or holds a NUL character.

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
        text = decode(file.path.read_bytes(), settings.fallback_encoding).text
        parsed = parse_text(text, object_type, file.reference, file.path)
        if not classified.listed or "\0" in text:
            return ParsedFile(parsed.object)
        warnings = parsed.warnings + _syntax_warning(file, parsed)
        return ParsedFile(parsed.object, warnings)
