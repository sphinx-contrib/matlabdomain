"""``index``: the index stage.

Every file of the project with its classification and its MATLAB name. For
each file of the walk it asks the file's file type, through the guard of
`filetype`, and keeps a record. It also keeps the records of folders,
namespaces and sidecar docs, and gives the name table that `resolution` works
on.

A `ProjectIndex` is plain data: it holds an object type by its name, no text
and no parsed object, so a stored index loads whatever the file types are.
The module hides what is kept from the last build and when a file is read
again.
"""

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, TypeVar

from sphinxcontrib.matlab.filetype import (
    Classified,
    Failed,
    FileType,
    FileTypes,
    ParsedFile,
    ProjectFile,
    ReadSettings,
    classify_file,
    name_file,
    parse_file,
)
from sphinxcontrib.matlab.model import (
    FOLDER,
    NAMESPACE,
    ClassObject,
    FunctionObject,
    Object,
    ObjectType,
    ProjectWarning,
    Property,
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    FolderKind,
    PathReference,
    bringing_folder,
    folder_namespace,
    is_member_key,
    matlab_name,
    namespace_reference,
    not_callable_reason,
    parse_reference,
    placement,
)
from sphinxcontrib.matlab.resolution import Context, Entry, NameTable
from sphinxcontrib.matlab.walk import (
    MissingFolder,
    ProjectSettings,
    SearchPathChange,
    Selection,
    WalkedFile,
    WalkedFolder,
    walk,
)

_T = TypeVar("_T")
_R = TypeVar("_R")

# The reason of a file that its file type refused: it is no MATLAB object.
_REFUSED = "its file type gave it no object type"

# --- The records ------------------------------------------------------------


@dataclass(frozen=True)
class Stamp:
    """When a file was last changed and how long it is.

    Attributes
    ----------
    mtime_ns : int
        Its modification time in nanoseconds.
    size : int
        Its size in bytes.
    """

    mtime_ns: int
    size: int


@dataclass(frozen=True)
class FileRecord:
    """One project file: its classification and its names.

    Attributes
    ----------
    reference : PathReference
        Its path reference.
    path : Path
        Its absolute path.
    stamp : Stamp
        Its stamp, from the walk.
    siblings : tuple of str
        The other files of its folder with its stem, from the walk.
    member_separator : str
        The member separator of its file type.
    object_type : str or None
        The name of its object type; `None` without a classification.
    listed, folder_help, help_only : bool
        As in `filetype.Classified`; a file without a classification is not
        listed.
    unreadable : bool
        The file could not be read.
    refused : bool
        Its file type read it, gave no object type and did not call it
        invalid: it is not a file of that type, and has no MATLAB name.
    warnings : tuple of ProjectWarning
        Those of the classification, or the one of a `filetype.Failed`.
    matlab_name : str or None
        Its MATLAB name.
    callable : bool
        Whether it is callable at the MATLAB version.
    not_callable_reason : str
        If not, why.
    class_member : bool
        By the layout, it is a member of its class folder's class.
    method_of : PathReference or None
        For a method file of a class folder, the file that defines the class;
        `None` when its own name is wrong. The method file of a class that is
        not callable because of a folder above it keeps its class.
    private : bool
        A folder above the file is a private folder, and the folder that brings
        the file is not a folder of the search path below every such folder.
    reads_as_member : bool
        The text of its reference is that of a member of another file.
    name_warnings : tuple of ProjectWarning
        Those of its `filetype.FileName`.
    properties : tuple of str or None
        For the class of a class folder with method files, the keys of the
        properties that its file declares; `None` when they were not read.
    """

    reference: PathReference
    path: Path
    stamp: Stamp
    siblings: tuple[str, ...] = ()
    member_separator: str = ""
    object_type: str | None = None
    listed: bool = False
    folder_help: bool = False
    help_only: bool = False
    unreadable: bool = False
    refused: bool = False
    warnings: tuple[ProjectWarning, ...] = ()
    matlab_name: str | None = None
    callable: bool = False
    not_callable_reason: str = ""
    class_member: bool = False
    method_of: PathReference | None = None
    private: bool = False
    reads_as_member: bool = False
    name_warnings: tuple[ProjectWarning, ...] = ()
    properties: tuple[str, ...] | None = None

    def project_file(self) -> ProjectFile:
        """Return the file as its file type is given it."""
        return ProjectFile(
            self.path, self.reference, placement(self.reference), self.siblings
        )

    def classified(self, file_types: FileTypes) -> Classified:
        """Return the classification as its file type made it.

        Parameters
        ----------
        file_types : FileTypes
            The file types of the build; the object type is taken from them
            by name.

        Returns
        -------
        Classified
            The classification, with its `ObjectType`.

        Raises
        ------
        ValueError
            When the record has no classification.
        KeyError
            When no file type declares the object type.
        """
        if self.object_type is None:
            raise ValueError(f"{self.reference} has no classification.")
        return Classified(
            file_types.object_type(self.object_type),
            self.listed,
            self.folder_help,
            self.help_only,
            warnings=self.warnings,
        )


@dataclass(frozen=True)
class FolderRecord:
    """One folder of the walk, the project root included.

    Attributes
    ----------
    reference : PathReference
        Its path reference.
    path : Path
        Its absolute path.
    namespace : str or None
        The MATLAB name of the namespace it is a folder of.
    private : bool
        It is a private folder or below one, as in `FileRecord`.
    unreadable : bool
        Its entries could not be listed.
    sphinx_project : bool
        It is not the root and holds a ``conf.py``.
    class_file : PathReference or None
        For a class folder, the file directly in it that defines its class.
    help_file : PathReference or None
        The first file directly in it whose classification says
        ``folder_help``.
    """

    reference: PathReference
    path: Path
    namespace: str | None = None
    private: bool = False
    unreadable: bool = False
    sphinx_project: bool = False
    class_file: PathReference | None = None
    help_file: PathReference | None = None


@dataclass(frozen=True)
class NamespaceRecord:
    """One namespace.

    Attributes
    ----------
    reference : PathReference
        Its namespace reference.
    matlab_name : str
        Its MATLAB name.
    folders : tuple of PathReference
        Its namespace folders, sorted by text.
    """

    reference: PathReference
    matlab_name: str
    folders: tuple[PathReference, ...]


@dataclass(frozen=True)
class SidecarRecord:
    """One sidecar doc: not read, not named and not classified."""

    reference: PathReference
    path: Path
    stamp: Stamp


# --- The index --------------------------------------------------------------

# How the names of what a `ProjectIndex` keeps on the instance start: left out of
# the pickle and of comparison, and made again when it is first needed.
_KEPT = "_kept"


def _folder_of(reference: PathReference) -> PathReference | None:
    """Return the folder something is directly in; `None` for the root."""
    return reference.folder if reference.file is not None else reference.parent


@dataclass(frozen=True)
class _Contents:
    files: Mapping[PathReference, tuple[FileRecord, ...]]
    folders: Mapping[PathReference, tuple[FolderRecord, ...]]
    sidecars: Mapping[PathReference, tuple[SidecarRecord, ...]]


def _grouped(
    records: Iterable[_T], reference: Callable[[_T], PathReference]
) -> dict[PathReference, tuple[_T, ...]]:
    """Return the records by the folder they are directly in, in their order."""
    groups: dict[PathReference, list[_T]] = {}
    for record in records:
        folder = _folder_of(reference(record))
        if folder is not None:
            groups.setdefault(folder, []).append(record)
    return {folder: tuple(group) for folder, group in groups.items()}


@dataclass(frozen=True)
class ProjectIndex:
    """What the index stage found: the records of the project.

    The mappings are in walk order; `namespaces` is keyed by MATLAB name and
    sorted by it. Nothing changes an index after `build` returned it.

    Attributes
    ----------
    settings : ProjectSettings
        The settings it was built with.
    files : Mapping of PathReference to FileRecord
        The project files.
    folders : Mapping of PathReference to FolderRecord
        The folders, the project root included.
    namespaces : Mapping of str to NamespaceRecord
        The namespaces.
    sidecars : Mapping of PathReference to SidecarRecord
        The sidecar docs.
    walk_warnings : tuple of ProjectWarning
        The warnings of the walk, in walk order.
    missing : tuple of MissingFolder
        The listed folders that do not exist.
    """

    settings: ProjectSettings
    files: Mapping[PathReference, FileRecord]
    folders: Mapping[PathReference, FolderRecord]
    namespaces: Mapping[str, NamespaceRecord]
    sidecars: Mapping[PathReference, SidecarRecord]
    walk_warnings: tuple[ProjectWarning, ...] = ()
    missing: tuple[MissingFolder, ...] = ()

    def __getstate__(self) -> dict[str, Any]:
        """Return what is pickled: the fields, without what is kept aside."""
        return {
            name: value
            for name, value in self.__dict__.items()
            if not name.startswith(_KEPT)
        }

    def _kept(self, name: str, make: Callable[[], _T]) -> _T:
        """Return what is kept aside under ``name``, made when first needed."""
        if name not in self.__dict__:
            object.__setattr__(self, name, make())
        return self.__dict__[name]

    def _contents(self) -> _Contents:
        return self._kept(
            "_kept_contents",
            lambda: _Contents(
                _grouped(self.files.values(), lambda record: record.reference),
                _grouped(self.folders.values(), lambda record: record.reference),
                _grouped(self.sidecars.values(), lambda record: record.reference),
            ),
        )

    def parsed(self, reference: PathReference) -> ParsedFile | Failed | None:
        """Return what a file's parse gave when `build` needed its properties.

        So a file is parsed once in a build. It is not stored: `None` in every
        other process, and for every other file.
        """
        parsed: dict[PathReference, ParsedFile | Failed] = self._kept(
            "_kept_parsed", dict
        )
        return parsed.get(reference)

    def files_in(self, folder: PathReference) -> tuple[FileRecord, ...]:
        """Return every file directly in a folder, in walk order.

        Listed or not, classified or not; the caller filters.
        """
        return self._contents().files.get(folder, ())

    def folders_in(self, folder: PathReference) -> tuple[FolderRecord, ...]:
        """Return the folders directly in a folder, in walk order."""
        return self._contents().folders.get(folder, ())

    def sidecars_in(self, folder: PathReference) -> tuple[SidecarRecord, ...]:
        """Return the sidecar docs directly in a folder, in walk order."""
        return self._contents().sidecars.get(folder, ())

    def stamp(self, reference: PathReference) -> Stamp | None:
        """Return the stamp of a project file or a sidecar doc, or `None`."""
        record = self.files.get(reference) or self.sidecars.get(reference)
        return None if record is None else record.stamp

    def selection(self) -> Selection:
        """Return what the listed folders bring, without what the patterns exclude."""
        return self._kept("_kept_selection", lambda: Selection(self.settings))

    def warnings(self) -> tuple[ProjectWarning, ...]:
        """Return every warning of the index stage.

        The walk's, in walk order; then each file's classification warnings,
        in walk order; then each file's name warnings, in walk order.
        """
        records = tuple(self.files.values())
        return (
            *self.walk_warnings,
            *(warning for record in records for warning in record.warnings),
            *(warning for record in records for warning in record.name_warnings),
        )

    def names(self, file_types: FileTypes) -> NameTable:
        """Return the name table for `resolution`, with the search path.

        One row for each folder of the project, then one for each namespace
        and one for each file, in walk order. A folder without a file or a
        sidecar doc in or below it is none of the project, unless it is the
        root or cannot be read. The row of a method file has no MATLAB name:
        it is found by its reference, and as a member through its class. A
        file without a classification has no object type. The table is kept
        for these file types.

        Parameters
        ----------
        file_types : FileTypes
            The file types the index was built with.

        Returns
        -------
        NameTable
            The table.

        Raises
        ------
        KeyError
            When no file type declares the object type of a file.
        """
        kept: tuple[FileTypes, NameTable] | None = self.__dict__.get("_kept_names")
        if kept is not None and kept[0] is file_types:
            return kept[1]
        held: set[PathReference] = {ROOT}
        for reference in (*self.files, *self.sidecars):
            folder: PathReference | None = reference.folder
            while folder is not None and folder not in held:
                held.add(folder)
                folder = folder.parent
        folders = (
            Entry(record.reference, record.namespace, FOLDER)
            for record in self.folders.values()
            if record.unreadable or record.reference in held
        )
        namespaces = (
            Entry(record.reference, record.matlab_name, NAMESPACE)
            for record in self.namespaces.values()
        )
        precedences = {
            extension: file_type.precedence
            for file_type in file_types
            for extension in file_type.extensions
        }
        files = (
            Entry(
                record.reference,
                None if record.method_of is not None else record.matlab_name,
                None
                if record.object_type is None
                else file_types.object_type(record.object_type),
                record.member_separator,
                precedences[record.reference.extension or ""],
            )
            for record in self.files.values()
        )
        table = NameTable(
            (*folders, *namespaces, *files),
            file_types.syntax(),
            self.methods(),
            self.settings.search_path,
            self.beside_properties(),
        )
        object.__setattr__(self, "_kept_names", (file_types, table))
        return table

    def methods(self) -> dict[PathReference, PathReference]:
        """Return the reference of the method of each method file.

        Returns
        -------
        dict of PathReference to PathReference
            The file's reference, and that of the member of the class's file
            which it defines: ``/@Box/open.m`` and ``/@Box/Box.m.open``. When
            the class has a property of that key, the property has that
            reference, and the method that of its file (`beside_properties`).
            A file whose stem cannot be a member key is not in it.
        """

        def make() -> dict[PathReference, PathReference]:
            beside = self.beside_properties()
            return {file: beside.get(member, member) for file, member in self._keyed()}

        return self._kept("_kept_methods", make)

    def _keyed(self) -> Iterator[tuple[PathReference, PathReference]]:
        """Yield each method file with the member of its class that has its stem."""
        for reference, record in self.files.items():
            stem = reference.stem or ""
            if record.method_of is not None and is_member_key(stem):
                separator = self.files[record.method_of].member_separator
                yield (
                    reference,
                    record.method_of.with_member(stem, separator),
                )

    def beside_properties(self) -> dict[PathReference, PathReference]:
        """Return the method file that stands beside each property of its name.

        MATLAB has both members (``tests/matlab_runs/matlab-checks-24.md``).

        Returns
        -------
        dict of PathReference to PathReference
            The reference of the property, ``/@Box/Box.m.area``, and that of
            the method file, ``/@Box/area.m``, which is the method's too. Of
            two method files with one stem, the first.
        """

        def make() -> dict[PathReference, PathReference]:
            beside: dict[PathReference, PathReference] = {}
            for file, member in self._keyed():
                declared = self.files[member.parent or ROOT].properties or ()
                if member.member in declared:
                    beside.setdefault(member, file)
            return beside

        return self._kept("_kept_beside_properties", make)

    def member_of(self, reference: PathReference) -> tuple[PathReference, str] | None:
        """Return the file and the key of a member.

        Parameters
        ----------
        reference : PathReference
            Any path reference.

        Returns
        -------
        tuple or None
            For a member reference, its file and its key, whether or not the
            file has it. For the method file beside a property of its name,
            the class's file and the method's key. `None` for any other.
        """
        if reference.member is not None:
            return reference.parent or ROOT, reference.member
        if self.methods().get(reference) != reference:
            return None
        return self.files[reference].method_of or ROOT, reference.stem or ""

    def method_files(self) -> dict[PathReference, PathReference]:
        """Return the method file of each method that has one: `methods`, turned."""
        return self._kept(
            "_kept_method_files",
            lambda: {method: file for file, method in self.methods().items()},
        )

    def changes_key(self, file: PathReference) -> PathReference | None:
        """Return the key of the entry of the search path's changes for a file.

        Parameters
        ----------
        file : PathReference
            The path reference of a file.

        Returns
        -------
        PathReference or None
            The file, or the folder that brings it: the file's own entry
            replaces that of the folder. `None` without an entry.
        """
        keys = (file, bringing_folder(file))
        return next((key for key in keys if key in self._changes), None)

    @property
    def _changes(self) -> dict[PathReference, SearchPathChange]:
        return dict(self.settings.search_path_changes)

    def text_context(self, file: PathReference) -> Context:
        """Return where the text of a file stands: its help text and its content.

        Parameters
        ----------
        file : PathReference
            The path reference of a file.

        Returns
        -------
        Context
            With the file's own folder, its namespace, and the folders that
            its entry in ``matlab_src_search_path_changes`` gives. A file on
            the search path has only the current folder of its entry; for an
            off-path file without one it is the folder that brings it, from
            which MATLAB runs such a file
            (``tests/matlab_runs/matlab-checks-6.md``, check 1).
        """
        contexts: dict[PathReference, Context] = self._kept("_kept_contexts", dict)
        if file not in contexts:
            contexts[file] = self._text_context(file)
        return contexts[file]

    def _text_context(self, file: PathReference) -> Context:
        change = self._changes.get(self.changes_key(file) or file, SearchPathChange())
        current = change.current_folder
        home = bringing_folder(file)
        if current is None and home not in self.settings.search_path:
            current = home
        folder = file.folder
        while folder.folders and folder.folders[-1] == "private":
            folder = folder.parent or ROOT
        if folder.folders and folder.folders[-1].startswith("@"):
            folder = folder.parent or ROOT
        return Context(
            current_folder=current,
            own_folder=file.folder,
            top=change.top,
            bottom=change.bottom,
            namespace=folder_namespace(placement(folder), self.settings.version),
        )


# --- Building ---------------------------------------------------------------


@dataclass(frozen=True)
class _Classification:
    """The part of a file record that `classify` gives; kept between builds."""

    object_type: ObjectType | None = None
    listed: bool = False
    folder_help: bool = False
    help_only: bool = False
    unreadable: bool = False
    refused: bool = False
    warnings: tuple[ProjectWarning, ...] = ()
    properties: tuple[str, ...] | None = None

    def classified(self, object_type: ObjectType) -> Classified:
        return Classified(
            object_type,
            self.listed,
            self.folder_help,
            self.help_only,
            warnings=self.warnings,
        )

    def failed(self, failure: Failed) -> "_Classification":
        """Return no classification, with the warning of a failure added."""
        return _Classification(
            unreadable=failure.unreadable, warnings=(*self.warnings, failure.warning)
        )


def _object_class_is(object_type: ObjectType | None, base: type[Object]) -> bool:
    if object_type is None or object_type.object_class is None:
        return False
    return issubclass(object_type.object_class, base)


def _declared(file_type: FileType, name: str | None) -> ObjectType | None:
    """Return the file type's object type of a name; `None` for none."""
    for object_type in file_type.object_types:
        if object_type.name == name:
            return object_type
    return None


class _Build:
    """One run of `build`."""

    def __init__(
        self,
        settings: ProjectSettings,
        file_types: FileTypes,
        previous: ProjectIndex | None,
    ) -> None:
        self.settings = settings
        self.file_types = file_types
        same_root = previous is not None and previous.settings.root == settings.root
        self.previous = previous if same_root else None
        self.by_extension = {
            extension: file_type
            for file_type in file_types
            for extension in file_type.extensions
        }
        self.syntax = file_types.syntax()
        self.parsed: dict[PathReference, ParsedFile | Failed] = {}

    def kept(
        self, walked: WalkedFile, file_type: FileType, settings: ReadSettings
    ) -> _Classification | None:
        """Return the classification of the last build, when it still holds."""
        previous = self.previous
        if previous is None:
            return None
        record = previous.files.get(walked.file.reference)
        if (
            record is None
            or record.path != walked.file.path
            or record.stamp != Stamp(walked.mtime_ns, walked.size)
            or record.siblings != walked.file.siblings
            or previous.settings.read_settings(file_type) != settings
            or record.unreadable
        ):
            return None
        object_type = _declared(file_type, record.object_type)
        if record.object_type is not None and object_type is None:
            return None
        return _Classification(
            object_type,
            record.listed,
            record.folder_help,
            record.help_only,
            False,
            record.refused,
            record.warnings,
            record.properties,
        )

    def classification(
        self, walked: WalkedFile, file_type: FileType
    ) -> _Classification:
        """Return the classification: kept, or made by the file type."""
        settings = self.settings.read_settings(file_type)
        kept = self.kept(walked, file_type, settings)
        if kept is not None:
            return kept
        result = classify_file(file_type, walked.file, settings)
        if isinstance(result, Failed):
            return _Classification().failed(result)
        if result.object_type is None:
            return _Classification(refused=not result.invalid, warnings=result.warnings)
        return _Classification(
            _declared(file_type, result.object_type.name),
            result.listed,
            result.folder_help,
            result.help_only,
            False,
            False,
            result.warnings,
        )

    def file(self, walked: WalkedFile) -> tuple[FileRecord, ObjectType | None]:
        """Return the record of a file, and its object type."""
        file = walked.file
        reference = file.reference
        file_type = self.by_extension[reference.extension or ""]
        classification = self.classification(walked, file_type)
        object_type = classification.object_type
        version = self.settings.version
        names = None
        if object_type is not None:
            names = name_file(
                file_type, file, classification.classified(object_type), version
            )
            if isinstance(names, Failed):
                classification = classification.failed(names)
                object_type = names = None
        if names is None:
            stem = reference.stem or ""
            name = (
                None
                if classification.refused
                else (matlab_name(file.placement, stem, version))
            )
            reason = (
                _REFUSED
                if classification.refused
                else not_callable_reason(file.placement, stem, version) or ""
            )
            class_member = False
            name_warnings: tuple[ProjectWarning, ...] = ()
        else:
            name = names.matlab_name
            reason = names.not_callable_reason
            class_member = names.class_member
            name_warnings = names.warnings
        record = FileRecord(
            reference,
            file.path,
            Stamp(walked.mtime_ns, walked.size),
            file.siblings,
            file_type.member_separator,
            None if object_type is None else object_type.name,
            classification.listed,
            classification.folder_help,
            classification.help_only,
            classification.unreadable,
            classification.refused,
            classification.warnings,
            name,
            name is not None if names is None else names.callable,
            reason,
            class_member,
            None,
            self.private(reference),
            parse_reference(str(reference), self.syntax) != reference,
            name_warnings,
            classification.properties,
        )
        return record, object_type

    def private(self, reference: PathReference) -> bool:
        """Whether it is in a private folder, for MATLAB.

        A plain folder below a private folder that the search path lists is an
        ordinary folder, and so is what it brings; a folder that only the
        off-path folders list is not, wherever it is.
        """
        if not placement(reference).private:
            return False
        folder = bringing_folder(reference)
        return (
            folder not in self.settings.search_path
            or "private" in reference.folders[len(folder.folders) :]
        )

    def folder(
        self,
        walked: WalkedFolder,
        contents: Iterable[tuple[FileRecord, ObjectType | None]],
    ) -> FolderRecord:
        """Return the record of a folder, from the files directly in it."""
        reference = walked.reference
        placed = placement(reference)
        last = placed.last
        class_file = None
        if last is not None and last.kind is FolderKind.CLASS:
            class_file = next(
                (
                    record.reference
                    for record, object_type in contents
                    if record.reference.stem == last.name
                    and _object_class_is(object_type, ClassObject)
                ),
                None,
            )
        help_file = next(
            (record.reference for record, _ in contents if record.folder_help), None
        )
        return FolderRecord(
            reference,
            walked.path,
            folder_namespace(placed, self.settings.version),
            self.private(reference),
            walked.unreadable,
            walked.sphinx_project,
            class_file,
            help_file,
        )

    def with_properties(self, record: FileRecord) -> FileRecord:
        """Return the record of a class with the keys of its properties.

        The class's file is parsed for them, unless the last build did.
        """
        file_type = self.by_extension[record.reference.extension or ""]
        if record.properties is not None:
            return record
        result = parse_file(
            file_type,
            record.project_file(),
            record.classified(self.file_types),
            self.settings.read_settings(file_type),
        )
        self.parsed[record.reference] = result
        if isinstance(result, Failed):
            return record
        members = result.object.members
        keys = tuple(each.key for each in members if isinstance(each, Property))
        return replace(record, properties=keys)

    def run(self) -> ProjectIndex:
        """Walk, classify and name, and return the index."""
        walked = walk(self.settings, self.file_types)
        made = [self.file(walked_file) for walked_file in walked.files]
        contents: dict[PathReference, list[tuple[FileRecord, ObjectType | None]]] = {}
        for record, object_type in made:
            contents.setdefault(record.reference.folder, []).append(
                (record, object_type)
            )
        folders = {
            folder.reference: self.folder(folder, contents.get(folder.reference, ()))
            for folder in walked.folders
        }
        files: dict[PathReference, FileRecord] = {}
        for record, object_type in made:
            class_file = folders[record.reference.folder].class_file
            if (
                class_file is not None
                and class_file != record.reference
                and record.class_member
                and _object_class_is(object_type, FunctionObject)
            ):
                record = replace(record, method_of=class_file)
            files[record.reference] = record
        classes = {
            record.method_of: None
            for record in files.values()
            if record.method_of is not None
        }
        for class_file in classes:
            files[class_file] = self.with_properties(files[class_file])
        namespaces: dict[str, list[PathReference]] = {}
        for folder in folders.values():
            if folder.namespace is not None:
                namespaces.setdefault(folder.namespace, []).append(folder.reference)
        index = ProjectIndex(
            self.settings,
            files,
            folders,
            {
                # `folder_namespace` gives identifiers only, so the reference
                # is never `None`.
                name: NamespaceRecord(
                    namespace_reference(name) or ROOT,
                    name,
                    tuple(sorted(namespaces[name], key=str)),
                )
                for name in sorted(namespaces)
            },
            {
                sidecar.reference: SidecarRecord(
                    sidecar.reference,
                    sidecar.path,
                    Stamp(sidecar.mtime_ns, sidecar.size),
                )
                for sidecar in walked.sidecars
            },
            walked.warnings,
            walked.missing,
        )
        object.__setattr__(index, "_kept_parsed", self.parsed)
        return index


def build(
    settings: ProjectSettings,
    file_types: FileTypes,
    previous: ProjectIndex | None = None,
) -> ProjectIndex:
    """Walk the project, classify and name each file, and make the records.

    A file keeps its classification from ``previous``, and is not read, when
    the project root, its reference, path, stamp and siblings, the read
    settings of its file type are the same, it was readable and its object
    type is still one of its file type's. Every name, ``method_of``, the
    folder and namespace records and every warning are made again.

    Parameters
    ----------
    settings : ProjectSettings
        The settings of the project; without a project root the index has no
        records.
    file_types : FileTypes
        The file types of the build.
    previous : ProjectIndex or None, optional
        The index of the last build.

    Returns
    -------
    ProjectIndex
        The index. Nothing is given to a logger and nothing on disk makes it
        raise.
    """
    return _Build(settings, file_types, previous).run()


# --- Comparing --------------------------------------------------------------


@dataclass(frozen=True)
class Changes:
    """What differs between two indexes, by reference.

    Attributes
    ----------
    files_added, files_removed : frozenset of PathReference
        Files only the current, or only the previous, index has.
    files_changed : frozenset of PathReference
        Files in both, with another stamp.
    files_retyped : frozenset of PathReference
        Files in both, with another object type; having none counts as one. A
        method file counts too when its method has another reference: the class
        has a new property of its name, or lost it.
    folders_added, folders_removed : frozenset of PathReference
        The same for folders.
    sidecars_added, sidecars_removed, sidecars_changed : frozenset of PathReference
        The same for sidecar docs.
    """

    files_added: frozenset[PathReference] = frozenset()
    files_removed: frozenset[PathReference] = frozenset()
    files_changed: frozenset[PathReference] = frozenset()
    files_retyped: frozenset[PathReference] = frozenset()
    folders_added: frozenset[PathReference] = frozenset()
    folders_removed: frozenset[PathReference] = frozenset()
    sidecars_added: frozenset[PathReference] = frozenset()
    sidecars_removed: frozenset[PathReference] = frozenset()
    sidecars_changed: frozenset[PathReference] = frozenset()

    @property
    def affects_lookups(self) -> bool:
        """Whether a name can resolve differently: something added, removed or retyped.

        A changed stamp alone does not count.
        """
        return bool(
            self.files_added
            or self.files_removed
            or self.files_retyped
            or self.folders_added
            or self.folders_removed
            or self.sidecars_added
            or self.sidecars_removed
        )


def _changed(
    previous: Mapping[PathReference, _R], current: Mapping[PathReference, _R]
) -> tuple[frozenset[PathReference], frozenset[PathReference], list[PathReference]]:
    """Return what was added, what was removed, and what both have."""
    both = [reference for reference in current if reference in previous]
    return (
        frozenset(current.keys() - previous.keys()),
        frozenset(previous.keys() - current.keys()),
        both,
    )


def changes(previous: ProjectIndex | None, current: ProjectIndex) -> Changes:
    """Compare two indexes, for ``page_records.outdated``.

    Parameters
    ----------
    previous : ProjectIndex or None
        The index of the last build. With `None`, or one built for another
        project root, everything of ``current`` is added and everything of
        ``previous`` removed.
    current : ProjectIndex
        The index of this build.

    Returns
    -------
    Changes
        What differs.
    """
    if previous is None or previous.settings.root != current.settings.root:
        old = previous or ProjectIndex(current.settings, {}, {}, {}, {})
        return Changes(
            files_added=frozenset(current.files),
            files_removed=frozenset(old.files),
            folders_added=frozenset(current.folders),
            folders_removed=frozenset(old.folders),
            sidecars_added=frozenset(current.sidecars),
            sidecars_removed=frozenset(old.sidecars),
        )
    files_added, files_removed, files = _changed(previous.files, current.files)
    folders_added, folders_removed, _ = _changed(previous.folders, current.folders)
    sidecars_added, sidecars_removed, sidecars = _changed(
        previous.sidecars, current.sidecars
    )
    return Changes(
        files_added,
        files_removed,
        frozenset(
            reference
            for reference in files
            if previous.files[reference].stamp != current.files[reference].stamp
        ),
        frozenset(
            reference
            for reference in files
            if previous.files[reference].object_type
            != current.files[reference].object_type
            or previous.methods().get(reference) != current.methods().get(reference)
        ),
        folders_added,
        folders_removed,
        sidecars_added,
        sidecars_removed,
        frozenset(
            reference
            for reference in sidecars
            if previous.sidecars[reference].stamp != current.sidecars[reference].stamp
        ),
    )
