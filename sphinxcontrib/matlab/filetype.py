"""``filetype``: the project part of the file-type contract, and its guard.

A file type reads its own files. The core never names one: it gets the file
types of a build as one `FileTypes` value and calls each only through
`classify_file`, `name_file` and `parse_file`, which turn every failure of a
file type into one ``mat.parse_error`` warning. This module holds everything
the core derives from the file types' declarations, names no file type and no
extension, and registers nothing.
"""

import re
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar

from sphinxcontrib.matlab.model import Object, ObjectType, ProjectWarning
from sphinxcontrib.matlab.naming import (
    MatlabVersion,
    PathReference,
    Placement,
    ReferenceSyntax,
)

# --- The data ---------------------------------------------------------------


@dataclass(frozen=True)
class Setting:
    """One row of the config table that a file type brings.

    A change of the value makes Sphinx read every page again.

    Attributes
    ----------
    name : str
        The setting's name; it starts with ``matlab_``.
    default : object
        The value when the project gives none.
    types : tuple of type
        The types a value may have; empty means any.
    check : callable or None
        Gets a value of the right type and returns the message for a bad
        one, without the setting's name, or `None` for a good one.
    """

    name: str
    default: object
    types: tuple[type, ...]
    check: Callable[[object], str | None] | None = None


@dataclass(frozen=True)
class ReadSettings:
    """What a file type may know of the config.

    Two equal values read a file the same way.

    Attributes
    ----------
    fallback_encoding : str or None
        The encoding of project files that are not valid UTF-8; `None` when
        none is configured.
    version : MatlabVersion
        The MATLAB version.
    own : tuple of (str, object)
        The values of the file type's own settings, by name.
    """

    fallback_encoding: str | None
    version: MatlabVersion
    own: tuple[tuple[str, object], ...] = ()

    def value(self, name: str) -> object:
        """Return the value of one of the file type's own settings.

        Parameters
        ----------
        name : str
            The setting's name.

        Returns
        -------
        object
            Its value.

        Raises
        ------
        KeyError
            For a name the file type did not declare.
        """
        for known, value in self.own:
            if known == name:
                return value
        raise KeyError(name)


@dataclass(frozen=True)
class ProjectFile:
    """One file of the project.

    Attributes
    ----------
    path : Path
        Its absolute path.
    reference : PathReference
        Its path reference.
    placement : Placement
        The folders from the project root to its folder.
    siblings : tuple of str
        The names of the other files of its folder that have its stem,
        sorted; a folder of that name is not among them.
    """

    path: Path
    reference: PathReference
    placement: Placement
    siblings: tuple[str, ...] = ()


@dataclass(frozen=True)
class Classified:
    """The classification of a file and what else the cheap stage finds.

    Attributes
    ----------
    object_type : ObjectType or None
        `None` when the file is not of this file type after all, or when it
        is ``invalid``.
    listed : bool
        Folder listings and API pages show the file.
    folder_help : bool
        The file holds the help text of its folder.
    help_only : bool
        The file is a help-only file.
    invalid : bool
        The file is of this file type and what it holds is not valid: it has
        no object type, and keeps the MATLAB name that its place gives it.
    warnings : tuple of ProjectWarning
        What the stage found wrong.
    """

    object_type: ObjectType | None = None
    listed: bool = True
    folder_help: bool = False
    help_only: bool = False
    invalid: bool = False
    warnings: tuple[ProjectWarning, ...] = ()


@dataclass(frozen=True)
class FileName:
    """The names of a file.

    Attributes
    ----------
    matlab_name : str or None
        `None` when no MATLAB code can name the file.
    callable : bool
        Whether the file is callable at the MATLAB version.
    not_callable_reason : str
        If not, why, in words for a warning.
    class_member : bool
        By the layout alone, the file is a member of its class folder's
        class.
    warnings : tuple of ProjectWarning
        ``mat.not_callable``, when the file type reports it.
    """

    matlab_name: str | None
    callable: bool = True
    not_callable_reason: str = ""
    class_member: bool = False
    warnings: tuple[ProjectWarning, ...] = ()


@dataclass(frozen=True)
class ParsedFile:
    """What a file type's parse returns.

    Attributes
    ----------
    object : Object
        The object the file defines, with its members.
    warnings : tuple of ProjectWarning
        What the parse found wrong.
    """

    object: Object
    warnings: tuple[ProjectWarning, ...] = ()


@dataclass(frozen=True)
class Failed:
    """What a guarded call returns in place of a file type's result.

    Attributes
    ----------
    warning : ProjectWarning
        The one ``mat.parse_error`` of the failure.
    unreadable : bool
        True when the file could not be read (`OSError`); false when the file
        type raised another exception or returned a wrong value.
    """

    warning: ProjectWarning
    unreadable: bool


# --- What a file type declares ----------------------------------------------


class FileType(ABC):
    """The project part of a file type.

    A file type keeps no state between calls: the same arguments and the
    same file content give the same result. Only the guarded calls of this
    module call its methods.

    Attributes
    ----------
    extensions : tuple of str
        The file names it takes, each a dot and lower-case letters or digits.
    object_types : tuple of ObjectType
        Every object type its files and their members can have.
    member_separator : str
        What follows the file's name before a member key.
    precedence : int
        Which of two files of one MATLAB name in one folder MATLAB runs: the one
        of the file type with the higher number.
    settings : tuple of Setting
        Its own config values.
    """

    extensions: tuple[str, ...]
    object_types: tuple[ObjectType, ...]
    member_separator: str
    precedence: int = 0
    settings: tuple[Setting, ...] = ()

    @abstractmethod
    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified:
        """Return the classification of a file.

        It is called for every new and changed file before any page is read,
        so it does no more than the classification needs.

        Parameters
        ----------
        file : ProjectFile
            The file.
        settings : ReadSettings
            What the file type may know of the config.

        Returns
        -------
        Classified
            No object type for a file that is not of this type after all or
            is not valid, with a warning that says why, unless the file type
            never warns about the file.
        """

    @abstractmethod
    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName:
        """Return the names of a file. It reads no file.

        Parameters
        ----------
        file : ProjectFile
            The file.
        classified : Classified
            Its classification, with an object type.
        version : MatlabVersion
            The MATLAB version.

        Returns
        -------
        FileName
            Its names.
        """

    @abstractmethod
    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile:
        """Return the object a file defines, with its members.

        Parameters
        ----------
        file : ProjectFile
            The file.
        classified : Classified
            Its classification, with an object type.
        settings : ReadSettings
            What the file type may know of the config.

        Returns
        -------
        ParsedFile
            One object whose object type is ``classified.object_type``.
        """


# --- The file types of one build --------------------------------------------

_EXTENSION = re.compile(r"\.[a-z0-9]+")


class FileTypeError(ValueError):
    """A set of file types that cannot work together."""


def _labels(file_types: tuple[FileType, ...]) -> dict[type, str]:
    """Return the name that messages give each class of the file types."""
    classes = list(dict.fromkeys(type(file_type) for file_type in file_types))
    names = [cls.__name__ for cls in classes]
    return {
        cls: (
            f"{cls.__module__}.{cls.__qualname__}"
            if names.count(cls.__name__) > 1
            else cls.__name__
        )
        for cls in classes
    }


def _clash(
    labels: dict[type, str], first: type, second: type, twice: str, both: str
) -> FileTypeError:
    """Return the error of a declaration that ``first`` made before ``second``."""
    if first is second:
        return FileTypeError(twice.format(labels[first]))
    return FileTypeError(both.format(labels[first], labels[second]))


def _check_declarations(file_type: FileType, label: str) -> None:
    """Check what one file type declares, apart from the other file types."""
    for extension in file_type.extensions:
        if not _EXTENSION.fullmatch(extension):
            raise FileTypeError(
                f"{label}: the extension '{extension}' must be a dot and lower-case "
                "letters or digits."
            )
    separator = file_type.member_separator
    if not separator or any(character.isspace() for character in separator):
        raise FileTypeError(
            f"{label}: the member separator must be one or more characters without "
            "white space."
        )
    for setting in file_type.settings:
        if not setting.name.startswith("matlab_"):
            raise FileTypeError(
                f"{label}: the setting '{setting.name}' must start with 'matlab_'."
            )
        try:
            hash(setting.default)
        except TypeError:
            raise FileTypeError(
                f"{label}: the default of the setting '{setting.name}' must be "
                "hashable."
            ) from None


class FileTypes:
    """The file types of one build, checked and in order.

    It is not changed after it is built, and building it registers nothing.
    A message names a file type by its class's name, or by its module and
    qualified name when two classes of the set have one name.

    Parameters
    ----------
    file_types : iterable of FileType
        The file types, in the order kept.

    Raises
    ------
    FileTypeError
        When an extension is not a dot and lower-case letters or digits, two
        file types or one twice take one extension, two object types that are
        not equal have one name, a setting's name does not start with
        ``matlab_``, a setting's default is not hashable, two file types or
        one twice declare one setting name, or a member separator is empty or
        has white space.
    """

    def __init__(self, file_types: Iterable[FileType]) -> None:
        self._file_types = tuple(file_types)
        labels = _labels(self._file_types)
        by_extension: dict[str, FileType] = {}
        by_type: dict[str, tuple[ObjectType, type]] = {}
        by_setting: dict[str, type] = {}
        for file_type in self._file_types:
            owner = type(file_type)
            _check_declarations(file_type, labels[owner])
            for extension in file_type.extensions:
                if extension in by_extension:
                    first = type(by_extension[extension])
                    raise _clash(
                        labels,
                        first,
                        owner,
                        f"{{}} takes '{extension}' files twice.",
                        f"{{}} and {{}} both take '{extension}' files.",
                    )
                by_extension[extension] = file_type
            for object_type in file_type.object_types:
                known, first = by_type.setdefault(
                    object_type.name, (object_type, owner)
                )
                if known != object_type:
                    raise _clash(
                        labels,
                        first,
                        owner,
                        f"{{}} declares two different object types named "
                        f"'{object_type.name}'.",
                        f"{{}} and {{}} declare different object types named "
                        f"'{object_type.name}'.",
                    )
            for setting in file_type.settings:
                if setting.name in by_setting:
                    raise _clash(
                        labels,
                        by_setting[setting.name],
                        owner,
                        f"{{}} declares the setting '{setting.name}' twice.",
                        f"{{}} and {{}} both declare the setting '{setting.name}'.",
                    )
                by_setting[setting.name] = owner
        self._by_extension = by_extension
        self._object_types = tuple(known for known, _ in by_type.values())
        self._syntax = ReferenceSyntax(
            tuple(
                (extension, file_type.member_separator)
                for extension, file_type in by_extension.items()
            )
        )
        self._settings = tuple(
            setting for file_type in self._file_types for setting in file_type.settings
        )

    def __iter__(self) -> Iterator[FileType]:
        """Return the file types, in order."""
        return iter(self._file_types)

    def __len__(self) -> int:
        """Return the number of file types."""
        return len(self._file_types)

    def for_file(self, name: str) -> FileType | None:
        """Return the file type of a file name, by its extension.

        Parameters
        ----------
        name : str
            The file's name; its end is compared exactly, so ``Foo.M`` is no
            file of a type that takes ``.m``.

        Returns
        -------
        FileType or None
            The file type; `None` for any other name.
        """
        dot = name.rfind(".")
        return self._by_extension.get(name[dot:]) if dot >= 0 else None

    def extensions(self) -> tuple[str, ...]:
        """Return all extensions, in order."""
        return tuple(self._by_extension)

    def syntax(self) -> ReferenceSyntax:
        """Return each extension with its member separator, for `naming`."""
        return self._syntax

    def object_types(self) -> tuple[ObjectType, ...]:
        """Return every object type of every file type, each once, in order."""
        return self._object_types

    def object_type(self, name: str) -> ObjectType:
        """Return the object type of a name.

        Parameters
        ----------
        name : str
            The object type's name.

        Returns
        -------
        ObjectType
            The object type that a file type declares with that name.

        Raises
        ------
        KeyError
            For a name that no file type declares.
        """
        for object_type in self._object_types:
            if object_type.name == name:
                return object_type
        raise KeyError(name)

    def settings(self) -> tuple[Setting, ...]:
        """Return the settings of every file type, in order."""
        return self._settings


# --- The guard --------------------------------------------------------------

_LEFT_OUT = "it is left out of folder listings and API pages."
_WITHOUT_CONTENT = "it is documented without content."

_Result = TypeVar("_Result")


def _failed(
    file: ProjectFile, problem: str, follows: str, *, unreadable: bool
) -> Failed:
    message = f"{file.reference} {problem}; {follows}"
    return Failed(ProjectWarning("parse_error", message, file.path), unreadable)


def _text(error: BaseException) -> str:
    """Return the text of an exception; ``""`` when its ``str`` raises."""
    try:
        return str(error)
    except Exception:
        return ""


def _strerror(error: OSError) -> str:
    """Return the ``strerror`` of an error; ``""`` when it is not text or raises."""
    try:
        strerror = error.strerror
    except Exception:
        return ""
    return strerror if isinstance(strerror, str) else ""


def _raised(error: Exception, file: ProjectFile, follows: str) -> Failed:
    """Return the failure of a file type's method that raised ``error``."""
    name = type(error).__name__
    if isinstance(error, OSError):
        reason = _strerror(error) or _text(error) or name
        return _failed(file, f"cannot be read ({reason})", follows, unreadable=True)
    text = _text(error)
    exception = f"{name}: {text}" if text else name
    return _failed(file, f"cannot be parsed ({exception})", follows, unreadable=False)


def _guarded(
    call: Callable[[], _Result],
    problem: Callable[[object], str | None],
    file: ProjectFile,
    follows: str,
) -> _Result | Failed:
    """Return what ``call`` returns, or the failure.

    ``problem`` checks the result inside the same ``try`` as the call, because
    it reads values that the file type made.
    """
    try:
        result = call()
        wrong = problem(result)
    except Exception as error:
        return _raised(error, file, follows)
    if wrong is not None:
        return _failed(file, f"cannot be parsed ({wrong})", follows, unreadable=False)
    return result


def _type_name(value: object) -> str:
    return repr(type(value).__name__)


def _named(object_type: object) -> str:
    """Return an object type, or another value, as a message shows it."""
    if isinstance(object_type, ObjectType):
        return repr(object_type.name)
    return repr(object_type)


def _not_a(method: str, result: object, wanted: type) -> str:
    return (
        f"{method} returned a value of the type {_type_name(result)}, "
        f"not a {wanted.__name__}"
    )


def _bad_warnings(method: str, warnings: object) -> str | None:
    if isinstance(warnings, tuple) and all(
        isinstance(warning, ProjectWarning) for warning in warnings
    ):
        return None
    return f"{method} returned warnings that are not a tuple of ProjectWarning"


def _undeclared(file_type: FileType, object_type: object) -> bool:
    """Whether ``file_type`` does not declare ``object_type``."""
    return not isinstance(object_type, ObjectType) or (
        object_type not in file_type.object_types
    )


def _classify_problem(file_type: FileType, result: object) -> str | None:
    """Return what is wrong with the result of ``classify``; `None` for nothing."""
    if not isinstance(result, Classified):
        return _not_a("classify", result, Classified)
    if problem := _bad_warnings("classify", result.warnings):
        return problem
    object_type: object = result.object_type
    if object_type is None:
        return None
    if not isinstance(object_type, ObjectType):
        return (
            f"classify returned a value of the type {_type_name(object_type)} as "
            "its object type"
        )
    if _undeclared(file_type, object_type):
        return (
            f"classify returned the object type {_named(object_type)}, which "
            f"{type(file_type).__name__} does not declare"
        )
    return None


def _name_problem(result: object) -> str | None:
    """Return what is wrong with the result of ``name``; `None` for nothing."""
    if not isinstance(result, FileName):
        return _not_a("name", result, FileName)
    return _bad_warnings("name", result.warnings)


def _parse_problem(
    file_type: FileType, classified: Classified, result: object
) -> str | None:
    """Return what is wrong with the result of ``parse``; `None` for nothing."""
    if not isinstance(result, ParsedFile):
        return _not_a("parse", result, ParsedFile)
    if problem := _bad_warnings("parse", result.warnings):
        return problem
    parsed: object = result.object
    if not isinstance(parsed, Object):
        return f"parse returned a value of the type {_type_name(parsed)} as its object"
    object_type: object = parsed.object_type
    if not isinstance(object_type, ObjectType) or object_type != classified.object_type:
        return (
            f"parse returned an object of the object type {_named(object_type)}, "
            f"not {_named(classified.object_type)}"
        )
    if parsed.key:
        return f"parse returned an object with the key {parsed.key!r}"
    for member in parsed.members:
        if _undeclared(file_type, member.object_type):
            return (
                f"parse returned the member {member.key!r} of the object type "
                f"{_named(member.object_type)}, which {type(file_type).__name__} "
                "does not declare"
            )
    return None


def classify_file(
    file_type: FileType, file: ProjectFile, settings: ReadSettings
) -> Classified | Failed:
    """Call ``file_type.classify`` and return its result, or the failure.

    Parameters
    ----------
    file_type : FileType
        The file's file type.
    file : ProjectFile
        The file.
    settings : ReadSettings
        What the file type may know of the config.

    Returns
    -------
    Classified or Failed
        The file type's result, or `Failed` when it raised an `Exception`,
        returned a value of another type, or an object type it does not
        declare.
    """
    return _guarded(
        lambda: file_type.classify(file, settings),
        lambda result: _classify_problem(file_type, result),
        file,
        _LEFT_OUT,
    )


def name_file(
    file_type: FileType,
    file: ProjectFile,
    classified: Classified,
    version: MatlabVersion,
) -> FileName | Failed:
    """Call ``file_type.name`` and return its result, or the failure.

    Parameters
    ----------
    file_type : FileType
        The file's file type.
    file : ProjectFile
        The file.
    classified : Classified
        Its classification, with an object type.
    version : MatlabVersion
        The MATLAB version.

    Returns
    -------
    FileName or Failed
        The file type's result, or `Failed` when it raised an `Exception` or
        returned a value of another type.
    """
    return _guarded(
        lambda: file_type.name(file, classified, version),
        _name_problem,
        file,
        _LEFT_OUT,
    )


def parse_file(
    file_type: FileType,
    file: ProjectFile,
    classified: Classified,
    settings: ReadSettings,
) -> ParsedFile | Failed:
    """Call ``file_type.parse`` and return its result, or the failure.

    Parameters
    ----------
    file_type : FileType
        The file's file type.
    file : ProjectFile
        The file.
    classified : Classified
        Its classification, with an object type.
    settings : ReadSettings
        What the file type may know of the config.

    Returns
    -------
    ParsedFile or Failed
        The file type's result, or `Failed` when it raised an `Exception`,
        returned a value of another type, an object whose object type is not
        ``classified.object_type`` or that has a key, or a member of an object
        type it does not declare.
    """
    return _guarded(
        lambda: file_type.parse(file, classified, settings),
        lambda result: _parse_problem(file_type, classified, result),
        file,
        _WITHOUT_CONTENT,
    )
