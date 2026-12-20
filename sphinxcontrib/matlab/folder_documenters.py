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
from sphinxcontrib.matlab.model import FOLDER, Object
from sphinxcontrib.matlab.naming import (
    ROOT,
    FolderKind,
    PathReference,
    placement,
    quote,
)
from sphinxcontrib.matlab.reporting import warn
from sphinxcontrib.matlab.resolution import (
    Ambiguous,
    Context,
    Found,
    advice,
    resolve,
)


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

_MISSING = "missing attribute mentioned in :members:: {kind} {name}, attribute {member}"
_SEVERAL = (
    "'{name}' matches several objects: {references}; each is documented; link to "
    "one by its path reference"
)

Documenters = Mapping[type[Object], type[MatDocumenter]]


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
    kind: ClassVar[str] = "folder"

    def __init__(
        self,
        directive: DocumenterBridge,
        reference: PathReference,
        documenters: Documenters,
        *,
        place: tuple[str | None, int | None],
    ) -> None:
        super().__init__(directive, None, None, place=place)
        self.reference = reference
        self.by_class = documenters
        self.objtype = self.kind

    # --- What a listing is of -----------------------------------------------

    def shown(self) -> str:
        """Return the name a warning and the description give it."""
        return str(self.reference)

    def folders(self) -> tuple[PathReference, ...]:
        """Return the folders whose files it lists."""
        return (self.reference,)

    def described(self) -> bool:
        """Whether ``mat:folder`` describes it: a class folder it does not."""
        last = placement(self.reference).last
        return last is None or last.kind is not FolderKind.CLASS

    def files(self) -> list[FileRecord]:
        """Return the files directly in its folders."""
        index = self.project.index
        return [file for folder in self.folders() for file in index.files_in(folder)]

    def header(self) -> str:
        """Return the line of the description directive."""
        return f".. mat:folder:: {quote(str(self.reference))}"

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
        self.write(self.header())
        if options.get("no-index") or options.get("noindex"):
            self.write("   :no-index:")
        for name in ("synopsis", "platform"):
            if name in options:
                self.write(f"   :{name}: {options[name]}")
        if "deprecated" in options:
            self.write("   :deprecated:")
        self.write("")
        self.add_content(more_content)
        if options.get("members") and self.described():
            self.document_members()

    def document_members(self, all_members: bool = False) -> None:  # noqa: ARG002 - Sphinx's
        """Write the selected files, each with the documenter of its class."""
        files = self.files()
        page = self.env.docname
        for file in files:
            self.project.records.note_rendered(page, file.reference, file.stamp)
        selected = select_members(
            self,
            self._candidates(files),
            group=lambda subject: self._documenter(subject).member_order,
        )
        for name in selected.missing:
            message = _MISSING.format(kind=self.kind, name=self.shown(), member=name)
            self.warn("not_found", message)
        self._warn_several(selected.members)
        handed_on = {
            name: self.options[name] for name in MEMBER_OPTIONS if name in self.options
        }
        handed_on["members"] = ALL
        for subject in selected.members:
            run_inside(self, self._documenter(subject), subject, handed_on)

    # --- Helpers ------------------------------------------------------------

    def _documenter(self, subject: Subject) -> type[MatDocumenter]:
        return self.by_class[type(subject.object)]

    def _candidates(self, files: Iterable[FileRecord]) -> list[Subject]:
        """Return the files a listing may show, read, in the order of their texts."""
        file_types = self.project.file_types
        asked = self.options["members"]
        candidates = []
        for file in sorted(files, key=lambda each: str(each.reference)):
            if file.object_type is None:
                continue
            object_type = file_types.object_type(file.object_type)
            if object_type.object_class not in self.by_class:
                continue
            if asked is ALL:
                if not file.listed:
                    continue
            elif not ({_stem(file), file.reference.file} & set(asked)):
                continue
            loaded = load(self.env, file.reference)
            found = loaded.object or object_type.empty()
            candidates.append(Subject(file.reference, found, file))
        return candidates

    def _warn_several(self, members: Iterable[Subject]) -> None:
        """Warn once for each name that files of several folders share."""


class NamespaceDocumenter(FolderDocumenter):
    """A namespace: ``mat:autonamespace``, with the files of all its folders."""

    kind = "namespace"

    def _record(self) -> NamespaceRecord:
        return _namespace(self.project.index.namespaces.values(), self.reference)

    def shown(self) -> str:
        """Return the namespace's MATLAB name."""
        return self._record().matlab_name

    def folders(self) -> tuple[PathReference, ...]:
        """Return the folders of the namespace."""
        return self._record().folders

    def described(self) -> bool:
        """Whether ``mat:namespace`` describes it: always."""
        return True

    def files(self) -> list[FileRecord]:
        """Return the files of its folders and of the classes of their class folders."""
        index = self.project.index
        found = []
        for folder in self.folders():
            found.extend(index.files_in(folder))
            found.extend(
                index.files[inner.class_file]
                for inner in index.folders_in(folder)
                if inner.class_file is not None
            )
        return found

    def header(self) -> str:
        """Return the line of the description directive."""
        return f".. mat:namespace:: {self.shown()}"

    def _warn_several(self, members: Iterable[Subject]) -> None:
        """Warn once for each name that files of several folders share."""
        by_name: dict[str, list[PathReference]] = {}
        for subject in members:
            by_name.setdefault(_stem(subject.record), []).append(subject.reference)
        for name, references in by_name.items():
            folders = {reference.folder for reference in references}
            if len(folders) == 1:
                continue
            texts = ", ".join(sorted(str(reference) for reference in references))
            message = _SEVERAL.format(name=f"{self.shown()}.{name}", references=texts)
            self.warn("ambiguous", message)


# --- The directives ---------------------------------------------------------

_NOT_A_NAMESPACE = (
    "{name!r} is not a namespace of the project; write the MATLAB name of a "
    "namespace (a.b for +a/+b/)"
)
_SIGNATURE = "signature arguments or return annotation given for {auto} {name}"


def _warn_at(directive: SphinxDirective, subtype: str, message: str) -> None:
    warn(domain.warning_at(subtype, message, *directive.get_source_info()))


class _Listing(SphinxDirective):
    """What ``mat:autofolder`` and ``mat:autonamespace`` share."""

    documenters: ClassVar[Documenters]
    documenter: ClassVar[type[FolderDocumenter]]
    option_spec = DummyOptionSpec()  # pyright: ignore[reportAssignmentType] - every option, as written
    has_content = True
    required_arguments = 1
    final_argument_whitespace = True

    def find(self, name: str) -> PathReference | None:
        """Return the reference the argument names, or warn and give `None`."""
        raise NotImplementedError  # pragma: no cover - each directive has its own

    def path(self, reference: PathReference) -> PathReference:
        """Return the folder whose path is the origin of the text."""
        return reference

    def run(self) -> list[Node]:
        """Read the argument, write the description and its listing, parse them."""
        name, args, retann = split_argument(self.arguments[0])
        options = directive_options(self, self.documenter)
        if options is None:
            return []
        project = domain.of(self.env)
        project.records.note_lookup(self.env.docname)
        reference = self.find(name)
        if reference is None:
            return []
        reporter = self.state.document.reporter
        bridge = DocumenterBridge(self.env, reporter, options, self.lineno, self.state)
        documenter = self.documenter(
            bridge, reference, self.documenters, place=self.get_source_info()
        )
        if args is not None or retann is not None:
            auto = f"auto{documenter.kind}"
            message = _SIGNATURE.format(auto=auto, name=documenter.shown())
            _warn_at(self, "directive", message)
        documenter.generate(more_content=self.content)
        folder = project.index.folders[self.path(reference)]
        origin = Origin(folder.path, help_of=reference)
        return parse_result(self, bridge.result, origin)


class _AutoFolder(_Listing):
    """``mat:autofolder``: a folder and, with ``:members:``, its files."""

    documenter = FolderDocumenter

    def find(self, name: str) -> PathReference | None:
        """Read the argument as ``mat:folder`` reads its own."""
        if name in (".", "./"):
            return ROOT
        project = domain.of(self.env)
        table = project.index.names(project.file_types)
        result = resolve(table, name, Context(accepts=frozenset({FOLDER})))
        if isinstance(result, Found):
            return result.reference
        if isinstance(result, Ambiguous):
            _warn_at(self, "ambiguous", advice(result))
            return None
        not_found(self, name)
        return None


class _AutoNamespace(_Listing):
    """``mat:autonamespace``: a namespace and, with ``:members:``, its files."""

    documenter = NamespaceDocumenter

    def find(self, name: str) -> PathReference | None:
        """Read the MATLAB name of a namespace."""
        name = unicodedata.normalize("NFC", name)
        record = domain.of(self.env).index.namespaces.get(name)
        if record is None:
            _warn_at(self, "not_found", _NOT_A_NAMESPACE.format(name=name))
            return None
        return record.reference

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
