"""``folder_documenters``: ``mat:autofolder`` and ``mat:autonamespace``.

Each describes a folder or a namespace and, with ``:members:``, lists the
files of one folder, or of all folders of a namespace, and renders each with
the documenter of its object class. The module hides which files a listing
shows and in what order. It knows no documenter: `directives` is given them,
so a file type's documenter is used here without a change to this module.
"""

import unicodedata
from collections.abc import Callable, Iterable, Mapping
from typing import Any, ClassVar

from docutils.nodes import Node
from docutils.parsers.rst import directives as rst_directives
from docutils.statemachine import StringList
from sphinx.ext.autodoc import ALL
from sphinx.ext.autodoc.directive import DocumenterBridge, DummyOptionSpec
from sphinx.util.docutils import SphinxDirective

from sphinxcontrib.matlab import domain
from sphinxcontrib.matlab.documenters import (
    MEMBER_OPTIONS,
    MatDocumenter,
    Subject,
    directive_options,
    load,
    not_found,
    parse_result,
    run_inside,
    select_members,
    split_argument,
)
from sphinxcontrib.matlab.embedded import Origin
from sphinxcontrib.matlab.index import FileRecord, NamespaceRecord
from sphinxcontrib.matlab.model import Object
from sphinxcontrib.matlab.naming import FolderKind, PathReference, is_path, placement
from sphinxcontrib.matlab.reporting import warn


def _flag(argument: Any) -> bool:
    """Convert ``:deprecated:``: no value."""
    rst_directives.flag(argument)
    return True


LISTING_OPTIONS: Mapping[str, Callable[[Any], Any]] = {
    **MEMBER_OPTIONS,
    "synopsis": rst_directives.unchanged,
    "platform": rst_directives.unchanged,
    "deprecated": _flag,
}
"""The options of a listing: those of members, and those of ``mat:folder``."""

_NOT_A_NAME = (
    "{item!r} in :{option}: of {kind} {name} is no name of a file; write its file "
    "name without the folders, such as {file}"
)
_MISSING = "missing attribute mentioned in :members:: {kind} {name}, attribute {member}"
_SEVERAL = (
    "'{name}' matches several objects: {references}; each is documented; link to "
    "one by its path reference"
)

_Documenters = Mapping[type[Object], type[MatDocumenter]]


def _namespace(
    records: Iterable[NamespaceRecord], reference: PathReference
) -> NamespaceRecord:
    """Return the namespace of a namespace reference."""
    return next(record for record in records if record.reference == reference)


def _stem(record: FileRecord) -> str:
    reference = record.reference
    return reference.stem or reference.file or ""


class FolderDocumenter(MatDocumenter):
    """A folder: ``mat:autofolder``, with its files.

    Parameters
    ----------
    directive : DocumenterBridge
        The bridge whose ``result`` it writes into.
    reference : PathReference
        The folder's path reference; for a namespace, its namespace
        reference.
    documenters : mapping of type to type of MatDocumenter
        The documenter of each object class.
    place : tuple
        The source and line of the auto directive a person wrote.
    """

    option_spec = LISTING_OPTIONS  # pyright: ignore[reportAssignmentType] - a mapping, read only
    _kind: ClassVar[str] = "folder"

    def __init__(
        self,
        directive: DocumenterBridge,
        reference: PathReference,
        documenters: _Documenters,
        *,
        place: tuple[str | None, int | None],
    ) -> None:
        super().__init__(directive, None, None, place=place)
        self.reference = reference
        self._by_class = documenters
        self.objtype = self._kind

    # --- What a listing is of -----------------------------------------------

    def _shown(self) -> str:
        """Return the name a warning and the description give it."""
        return str(self.reference)

    def _folders(self) -> tuple[PathReference, ...]:
        """Return the folders whose files it lists."""
        return (self.reference,)

    def _described(self) -> bool:
        """Whether ``mat:folder`` describes it: a class folder it does not."""
        last = placement(self.reference).last
        return last is None or last.kind is not FolderKind.CLASS

    def _files(self) -> list[FileRecord]:
        """Return the files directly in its folders."""
        index = self.project.index
        return [file for folder in self._folders() for file in index.files_in(folder)]

    def _header(self) -> str:
        """Return the line of the description directive."""
        return f".. mat:folder:: {self.reference}"

    # --- Writing ------------------------------------------------------------

    def generate(
        self,
        more_content: StringList | None = None,
        *args: Any,  # noqa: ARG002 - Sphinx's
        **kwargs: Any,  # noqa: ARG002 - Sphinx's
    ) -> None:
        """Write the description, the content and, with ``members``, the listing.

        Parameters
        ----------
        more_content : StringList or None
            The content of the auto directive.
        *args, **kwargs
            Sphinx's other parameters, taken and not read.
        """
        options = self.options
        self.write("")
        self.write(self._header())
        if options.get("no-index") or options.get("noindex"):
            self.write("   :no-index:")
        for name in ("synopsis", "platform"):
            if name in options:
                self.write(f"   :{name}: {options[name]}")
        if "deprecated" in options:
            self.write("   :deprecated:")
        self.write("")
        self.add_content(more_content)
        if options.get("members") and self._described():
            self.document_members()

    def document_members(self, all_members: bool = False) -> None:  # noqa: ARG002 - Sphinx's
        """Write the selected files, each with the documenter of its class."""
        files = self._files()
        page = self.env.docname
        self._refuse_paths()
        for file in files:
            self.project.records.note_rendered(page, file.reference, file.stamp)
        selected = select_members(
            self,
            self._candidates(files),
            group=lambda subject: self._documenter(subject).member_order,
        )
        for name in selected.missing:
            message = _MISSING.format(kind=self._kind, name=self._shown(), member=name)
            self.warn("not_found", message)
        self._warn_several(selected.members)
        handed_on = {
            name: self.options[name] for name in MEMBER_OPTIONS if name in self.options
        }
        handed_on["members"] = ALL
        # A default the listing turned off stays off for its files.
        turned_off = [name for name in MEMBER_OPTIONS if name not in handed_on]
        for subject in selected.members:
            documenter = self._documenter(subject)
            run_inside(self, documenter, subject, handed_on, turned_off)

    # --- Helpers ------------------------------------------------------------

    def _refuse_paths(self) -> None:
        """Warn for each item of the member options with a ``/``, and drop it.

        An item is the name of a file of the listing, not a path.
        """
        for option in ("members", "exclude-members"):
            items = self.options.get(option)
            if not isinstance(items, list | set):
                continue
            paths = sorted(item for item in items if "/" in item)
            for item in paths:
                file = item.rstrip("/").rpartition("/")[2] or "scale.m"
                message = _NOT_A_NAME.format(
                    item=item,
                    option=option,
                    kind=self._kind,
                    name=self._shown(),
                    file=file,
                )
                self.warn("directive", message)
            self.options[option] = type(items)(
                item for item in items if item not in paths
            )

    def _documenter(self, subject: Subject) -> type[MatDocumenter]:
        return self._by_class[type(subject.object)]

    def _candidates(self, files: Iterable[FileRecord]) -> list[Subject]:
        """Return the files a listing may show, read, in the order of their texts."""
        file_types = self.project.file_types
        asked = self.options["members"]
        candidates = []
        for file in sorted(files, key=lambda each: str(each.reference)):
            if file.object_type is None:
                continue
            object_type = file_types.object_type(file.object_type)
            if object_type.object_class not in self._by_class:
                continue
            if asked is ALL:
                if not file.listed or not file.callable:
                    continue
            elif file.reference.file not in asked and (
                not file.listed or _stem(file) not in asked
            ):
                continue
            loaded = load(self.env, file.reference)
            found = loaded.object or object_type.empty()
            candidates.append(Subject(file.reference, found, file))
        return candidates

    def _warn_several(self, members: Iterable[Subject]) -> None:
        """Warn for a name in several folders; a folder listing has one folder."""


class NamespaceDocumenter(FolderDocumenter):
    """A namespace: ``mat:autonamespace``, with the files of all its folders."""

    _kind = "namespace"

    def _record(self) -> NamespaceRecord:
        return _namespace(self.project.index.namespaces.values(), self.reference)

    def _shown(self) -> str:
        """Return the namespace's MATLAB name."""
        return self._record().matlab_name

    def _folders(self) -> tuple[PathReference, ...]:
        """Return the folders of the namespace."""
        return self._record().folders

    def _described(self) -> bool:
        """Whether ``mat:namespace`` describes it: always."""
        return True

    def _files(self) -> list[FileRecord]:
        """Return the files of its folders and of the classes of their class folders."""
        index = self.project.index
        found = []
        for folder in self._folders():
            found.extend(index.files_in(folder))
            found.extend(
                index.files[inner.class_file]
                for inner in index.folders_in(folder)
                if inner.class_file is not None
            )
        return found

    def _header(self) -> str:
        """Return the line of the description directive."""
        return f".. mat:namespace:: {self._shown()}"

    def _warn_several(self, members: Iterable[Subject]) -> None:
        """Warn once for each name that callable files of several folders share."""
        by_name: dict[str, list[PathReference]] = {}
        for subject in members:
            if subject.record.callable:
                by_name.setdefault(_stem(subject.record), []).append(subject.reference)
        for name, references in by_name.items():
            folders = {reference.folder for reference in references}
            if len(folders) == 1:
                continue
            texts = ", ".join(sorted(str(reference) for reference in references))
            message = _SEVERAL.format(name=f"{self._shown()}.{name}", references=texts)
            self.warn("ambiguous", message)


# --- The directives ---------------------------------------------------------

_NOT_A_NAMESPACE = (
    "{name!r} is not a namespace of the project; write the MATLAB name of a "
    "namespace (a.b for /+a/+b/)"
)
_SIGNATURE = "signature arguments or return annotation given for {auto} {name}"
_FOLDER_ADVICE = (
    "use a path reference from the project root, such as /tools/, or the MATLAB "
    "name of a namespace of one folder"
)


def _warn_at(directive: SphinxDirective, subtype: str, message: str) -> None:
    warn(domain.warning_at(subtype, message, *directive.get_source_info()))


class _Listing(SphinxDirective):
    """What ``mat:autofolder`` and ``mat:autonamespace`` share."""

    documenters: ClassVar[_Documenters]
    documenter: ClassVar[type[FolderDocumenter]]
    option_spec = DummyOptionSpec()  # pyright: ignore[reportAssignmentType] - every option, as written
    has_content = True
    required_arguments = 1
    final_argument_whitespace = True

    def find(self, name: str) -> tuple[PathReference, str] | None:
        """Return the reference the argument names and its text, or warn."""
        raise NotImplementedError  # pragma: no cover - each directive has its own

    def path(self, reference: PathReference) -> PathReference:
        """Return the folder whose path is the origin of the text."""
        return reference

    def split(self, argument: str) -> tuple[str, str | None, str | None]:
        """Split the argument into a name and a signature."""
        syntax = domain.of(self.env).file_types.syntax()
        return split_argument(argument, syntax)

    def run(self) -> list[Node]:
        """Read the argument, write the description and its listing, parse them."""
        name, args, retann = self.split(self.arguments[0])
        options = directive_options(self, self.documenter)
        if options is None:
            return []
        project = domain.of(self.env)
        project.records.note_lookup(self.env.docname)
        found = self.find(name)
        if found is None:
            return []
        reference, shown = found
        if args is not None or retann is not None:
            auto = self.name.removeprefix("mat:")
            _warn_at(self, "directive", _SIGNATURE.format(auto=auto, name=shown))
        reporter = self.state.document.reporter
        bridge = DocumenterBridge(self.env, reporter, options, self.lineno, self.state)
        documenter = self.documenter(
            bridge, reference, self.documenters, place=self.get_source_info()
        )
        documenter.generate(more_content=self.content)
        folder = project.index.folders[self.path(reference)]
        origin = Origin(folder.path, help_of=reference)
        return parse_result(self, bridge.result, origin)


class _AutoFolder(_Listing):
    """``mat:autofolder``: a folder and, with ``:members:``, its files."""

    documenter = FolderDocumenter

    def split(self, argument: str) -> tuple[str, str | None, str | None]:
        """Keep a folder's path whole, ``/v(2)/`` too; split any other argument."""
        text = argument.strip()
        if is_path(text) and text.endswith("/"):
            return text, None, None
        return super().split(argument)

    def find(self, name: str) -> tuple[PathReference, str] | None:
        """Read the argument as ``mat:folder`` reads its own."""
        reference = domain.folder_argument(self.env, name, self.get_source_info())
        if reference is None:
            return None
        if reference not in domain.of(self.env).index.folders:
            not_found(self, name, _FOLDER_ADVICE)
            return None
        return reference, str(reference)


class _AutoNamespace(_Listing):
    """``mat:autonamespace``: a namespace and, with ``:members:``, its files."""

    documenter = NamespaceDocumenter

    def find(self, name: str) -> tuple[PathReference, str] | None:
        """Read the MATLAB name of a namespace."""
        name = unicodedata.normalize("NFC", name)
        record = domain.of(self.env).index.namespaces.get(name)
        if record is None:
            _warn_at(self, "not_found", _NOT_A_NAMESPACE.format(name=name))
            return None
        return record.reference, name

    def path(self, reference: PathReference) -> PathReference:
        """Return the namespace's first folder."""
        namespaces = domain.of(self.env).index.namespaces.values()
        return _namespace(namespaces, reference).folders[0]


def directives(
    documenters: Iterable[type[MatDocumenter]],
) -> tuple[type[SphinxDirective], type[SphinxDirective]]:
    """Return ``mat:autofolder`` and ``mat:autonamespace`` for these documenters.

    Parameters
    ----------
    documenters : iterable of type of MatDocumenter
        The documenters of every page part. One without an object class is
        left out.

    Returns
    -------
    tuple of type
        Two new directive classes that hold the documenters by object class.

    Raises
    ------
    ValueError
        For two documenters of one object class:
        ``<A> and <B> both render <Class>.``
    """
    by_class: dict[type[Object], type[MatDocumenter]] = {}
    for documenter in documenters:
        object_class = documenter.object_class
        if object_class is None:
            continue
        if object_class in by_class:
            raise ValueError(
                f"{by_class[object_class].__name__} and {documenter.__name__} "
                f"both render {object_class.__name__}."
            )
        by_class[object_class] = documenter
    held = {"documenters": dict(by_class)}
    folder = type("AutoFolder", (_AutoFolder,), held)
    namespace = type("AutoNamespace", (_AutoNamespace,), held)
    return folder, namespace
