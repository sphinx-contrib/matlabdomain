"""``page_records``: what the pages hold between builds.

Plain data that Sphinx keeps in ``env.domaindata["mat"]``: the objects each
page describes, the project files each page rendered with their stamps and
parse-stage warnings, the pages that looked a name up, the pages that link to
MATLAB objects, and the outputs that are in step with the doctrees.

From that data it answers with pure rules: which pages must be read again,
which description of an object the links go to, which descriptions are
duplicates, which parse-stage warnings a build reports, and which pages an
output must write again. It reads no file, gives no warning to Sphinx and
knows no file type.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sphinxcontrib.matlab.index import Changes, ProjectIndex, Stamp
from sphinxcontrib.matlab.model import (
    FOLDER,
    NAMESPACE,
    SIDECAR,
    ObjectType,
    ProjectWarning,
)
from sphinxcontrib.matlab.naming import PathReference, ReferenceSyntax
from sphinxcontrib.matlab.resolution import Entry, NameTable

# Object types that may be described on several pages without a duplicate.
_SHARED = frozenset({FOLDER.name, NAMESPACE.name, SIDECAR.name})

# --- What is stored ---------------------------------------------------------


@dataclass(frozen=True)
class Described:
    """One description of one object on one page.

    Attributes
    ----------
    reference : PathReference
        The object's path reference.
    matlab_name : str or None
        Its MATLAB name; `None` for an object without one.
    object_type : str
        The name of its object type, never the `ObjectType`.
    page : str
        The page it is described on.
    anchor : str
        The id on the page that a link goes to.
    path : Path
        The absolute path of the file the description is written in.
    line : int or None
        The line of the directive; `None` when it is not known.
    title : str
        The title of a sidecar doc; empty for other objects.
    synopsis, platform : str
        Options of a folder object or a namespace object; empty otherwise.
    deprecated : bool
        Option of a folder object or a namespace object; false otherwise.
    inherited : bool
        Whether the class of a member inherits it, and does not declare it.
    """

    reference: PathReference
    matlab_name: str | None
    object_type: str
    page: str
    anchor: str
    path: Path
    line: int | None = None
    title: str = ""
    synopsis: str = ""
    platform: str = ""
    deprecated: bool = False
    inherited: bool = False


@dataclass(frozen=True)
class RenderedFile:
    """A file a page rendered: its stamp then, and its parse-stage warnings.

    Attributes
    ----------
    stamp : Stamp
        The `index.Stamp` the file had when the page was read.
    warnings : tuple of ProjectWarning
        The parse-stage warnings of that file.
    """

    stamp: Stamp
    warnings: tuple[ProjectWarning, ...] = ()


@dataclass(frozen=True)
class Output:
    """One builder writing into one folder.

    Attributes
    ----------
    builder : str
        The name of the builder.
    folder : str
        The absolute path of the output folder, with ``/``, case-folded as
        the system does (``os.path.normcase``).
    """

    builder: str
    folder: str


@dataclass(frozen=True)
class MissingTarget:
    """A link or an image of a rendered sidecar doc without a target.

    Attributes
    ----------
    sidecar : PathReference
        The sidecar doc.
    image : bool
        Whether it is an image.
    target : str
        The target as written.
    path : Path
        The file it is written in: the sidecar doc or a file it includes.
    line : int or None
        Its line; `None` when it is not known.
    """

    sidecar: PathReference
    image: bool
    target: str
    path: Path
    line: int | None = None


# --- Sorting ----------------------------------------------------------------


def _reference_key(reference: PathReference) -> tuple[object, ...]:
    """Sort by the text of a reference; equal texts by their parts.

    Two references with one text differ in their folders or their file: the
    method ``run`` of ``/f.m`` and the file ``/f.m.run``.
    """
    return (str(reference), reference.folders, reference.file or "")


def _object(description: Described) -> tuple[str, bool]:
    """Return what tells one object from another.

    It is the text of the reference and whether the object is a sidecar doc:
    ``/Cls.m.md`` is the sidecar doc of ``Cls.m`` and also its member ``md``.
    """
    return (str(description.reference), description.object_type == SIDECAR.name)


def _place_key(path: Path, line: int | None) -> tuple[str, int]:
    """Sort by path, then by line; no line comes first."""
    return (path.as_posix(), -1 if line is None else line)


def _place(description: Described) -> str:
    """Return where a description is written, as a location is worded."""
    place = description.path.as_posix()
    return place if description.line is None else f"{place}:{description.line}"


def _duplicate(later: Described, other: Described) -> ProjectWarning:
    # mat:autosidecar has no :no-index:; a sidecar doc is described where it
    # is rendered.
    advice = (
        "remove one of them"
        if later.object_type == SIDECAR.name
        else "use :no-index: for one of them"
    )
    return ProjectWarning(
        "duplicate",
        f"duplicate object description of {later.reference}, other instance in "
        f"{_place(other)}, {advice}",
        later.path,
        later.line,
    )


def _link_fields(described: Iterable[Described]) -> list[tuple[object, ...]]:
    """Return what a link depends on, for `PageRecords.pages_to_write`."""
    return [
        (
            description.reference,
            description.page,
            description.anchor,
            description.object_type,
            description.matlab_name,
            description.title,
            description.synopsis,
            description.platform,
            description.deprecated,
            description.inherited,
        )
        for description in described
    ]


# --- The records ------------------------------------------------------------


@dataclass
class PageRecords:
    """What the pages hold between builds, and the rules that read it.

    Callers change the data only through the methods. The first five fields
    are per page, the last two per output.

    Attributes
    ----------
    described : dict of str to tuple of Described
        The descriptions of each page, in the order they were noted.
    rendered : dict of str to dict of PathReference to RenderedFile
        The files each page rendered.
    lookups : set of str
        The pages that looked a name up.
    linking : set of str
        The pages that link to MATLAB objects.
    missing : dict of str to tuple of MissingTarget
        The missing targets of the sidecar docs each page rendered.
    in_step : set of Output
        The outputs that are in step with the doctrees.
    output_pages : dict of Output to frozenset of str
        The pages stored for each output by `replace_output_pages`.
    """

    described: dict[str, tuple[Described, ...]] = field(default_factory=dict)
    rendered: dict[str, dict[PathReference, RenderedFile]] = field(default_factory=dict)
    lookups: set[str] = field(default_factory=set)
    linking: set[str] = field(default_factory=set)
    missing: dict[str, tuple[MissingTarget, ...]] = field(default_factory=dict)
    in_step: set[Output] = field(default_factory=set)
    output_pages: dict[Output, frozenset[str]] = field(default_factory=dict)
    _noted: dict[str, set[tuple[str, bool]]] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )
    """What `note_described` compares a description with: made from `described`."""

    def __getstate__(self) -> dict[str, Any]:
        """Return what is stored: everything but what is made from it."""
        return {**self.__dict__, "_noted": {}}

    # --- While a page is read -----------------------------------------------

    def note_described(self, description: Described) -> bool:
        """Add a description to its page.

        Returns
        -------
        bool
            `True` when the page had no description of that object yet: the
            caller then writes the anchor and the index entry.
        """
        page, wanted = description.page, _object(description)
        earlier = self.described.get(page, ())
        noted = self._noted.get(page)
        if noted is None:
            noted = self._noted[page] = {_object(each) for each in earlier}
        self.described[page] = (*earlier, description)
        first = wanted not in noted
        noted.add(wanted)
        return first

    def note_rendered(
        self,
        page: str,
        reference: PathReference,
        stamp: Stamp,
        warnings: Iterable[ProjectWarning] = (),
    ) -> None:
        """Note that a page shows something of a project file or sidecar doc.

        A second note for the same page and file replaces the stamp and adds
        the warnings it does not have yet.
        """
        files = self.rendered.setdefault(page, {})
        kept = files[reference].warnings if reference in files else ()
        files[reference] = RenderedFile(stamp, _unique((*kept, *warnings)))

    def note_lookup(self, page: str) -> None:
        """Note that a page asked the project index for something."""
        self.lookups.add(page)

    def note_link(self, page: str) -> None:
        """Note that a page has a role of the ``mat`` domain or ``:any:``."""
        self.linking.add(page)

    def note_missing(self, page: str, missing: MissingTarget) -> None:
        """Note a link or an image without a target in a rendered sidecar doc."""
        self.missing[page] = (*self.missing.get(page, ()), missing)

    def missing_targets(self) -> tuple[MissingTarget, ...]:
        """Return every missing target of every page, each once.

        Sorted by the text of the sidecar doc's reference, then by path and
        line, then by target and image.
        """
        every = {target for targets in self.missing.values() for target in targets}
        return tuple(
            sorted(
                every,
                key=lambda target: (
                    _reference_key(target.sidecar),
                    _place_key(target.path, target.line),
                    target.target,
                    target.image,
                ),
            )
        )

    # --- Between pages and processes ----------------------------------------

    def purge(self, page: str) -> None:
        """Remove everything the five per-page parts hold of a page."""
        self.described.pop(page, None)
        self._noted.pop(page, None)
        self.rendered.pop(page, None)
        self.lookups.discard(page)
        self.linking.discard(page)
        self.missing.pop(page, None)

    def merge(self, pages: Iterable[str], other: "PageRecords") -> None:
        """Replace the per-page parts of each page with those of ``other``.

        A page that ``other`` has nothing of ends with nothing. `in_step` and
        `output_pages` are not touched.
        """
        for page in pages:
            self.purge(page)
            if page in other.described:
                self.described[page] = other.described[page]
            if page in other.rendered:
                self.rendered[page] = dict(other.rendered[page])
            if page in other.lookups:
                self.lookups.add(page)
            if page in other.linking:
                self.linking.add(page)
            if page in other.missing:
                self.missing[page] = other.missing[page]

    # --- The described objects ----------------------------------------------

    def _by_object(self) -> list[list[tuple[Described, ...]]]:
        """Group the descriptions by object, then by page.

        The objects come sorted by reference text; for each object, the
        descriptions of each page that describes it, the pages in the order
        of their names.
        """
        grouped: dict[tuple[str, bool], dict[str, list[Described]]] = {}
        for page in sorted(self.described):
            for description in self.described[page]:
                pages = grouped.setdefault(_object(description), {})
                pages.setdefault(page, []).append(description)
        return [
            [tuple(on_page) for on_page in grouped[key].values()]
            for key in sorted(grouped)
        ]

    def described_objects(self) -> tuple[Described, ...]:
        """Return the chosen description of every object, by reference text.

        The chosen description is the first one noted on the last page, in
        the order of the page names; for an object whose first description
        is of a sidecar doc, the first one on the first page.
        """
        return tuple(_chosen(pages) for pages in self._by_object())

    def description(
        self, reference: PathReference, *, sidecar: bool = False
    ) -> Described | None:
        """Return the chosen description of the object with that reference text.

        With ``sidecar``, of the sidecar doc with it; else of any other object.
        """
        wanted = (str(reference), sidecar)
        pages = [
            matching
            for page in sorted(self.described)
            if (
                matching := tuple(
                    description
                    for description in self.described[page]
                    if _object(description) == wanted
                )
            )
        ]
        return _chosen(pages) if pages else None

    def names(
        self,
        object_types: Iterable[ObjectType],
        index: ProjectIndex,
        syntax: ReferenceSyntax,
    ) -> NameTable:
        """Return the name table of the objects the pages describe.

        Parameters
        ----------
        object_types : iterable of ObjectType
            Every object type of the build; a stored type name that none of
            them has gives an entry without an object type.
        index : ProjectIndex
            The index of the build, for its search path and its files.
        syntax : ReferenceSyntax
            The reference syntax of the project's file types.

        Returns
        -------
        NameTable
            One `Entry` for each chosen description but those of sidecar docs,
            in the order of `described_objects`, each with an empty member
            separator. One is ``by_hand`` when the index has no file for it.
        """
        by_name: dict[str, ObjectType] = {}
        for object_type in object_types:
            by_name.setdefault(object_type.name, object_type)

        def by_hand(reference: PathReference) -> bool:
            file = reference if reference.member is None else reference.parent
            of_folder = reference.is_folder or reference.namespace
            return not of_folder and file not in index.files

        return NameTable(
            (
                Entry(
                    chosen.reference,
                    chosen.matlab_name,
                    by_name.get(chosen.object_type),
                    by_hand=by_hand(chosen.reference),
                )
                for chosen in self.described_objects()
                if chosen.object_type != SIDECAR.name
            ),
            syntax,
            index.methods(),
            index.settings.search_path,
            index.beside_properties(),
        )

    # --- The rules ----------------------------------------------------------

    def outdated(self, changes: Changes, index: ProjectIndex) -> set[str]:
        """Return the pages to read again.

        A page is read again when it rendered a file whose stored stamp is
        not the one of ``index`` (a file that is gone has none), or a file
        whose record is unreadable, or when it looked a name up and
        ``changes.affects_lookups`` is true.
        """
        pages = set(self.lookups) if changes.affects_lookups else set()
        for page, files in self.rendered.items():
            for reference, rendered in files.items():
                record = index.files.get(reference)
                if index.stamp(reference) != rendered.stamp or (
                    record is not None and record.unreadable
                ):
                    pages.add(page)
                    break
        return pages

    def reconcile(self) -> list[ProjectWarning]:
        """Return a ``mat.duplicate`` for each description not first of its object.

        A later description on a page names the first on that page. The
        first on a page names the first on the page before it, among the
        pages that describe the object; folder objects, namespace objects
        and sidecar docs are left out of that. Sorted by path, line and
        reference text.
        """
        warnings: list[tuple[Described, ProjectWarning]] = []
        for pages in self._by_object():
            for number, on_page in enumerate(pages):
                first = on_page[0]
                if number and first.object_type not in _SHARED:
                    warnings.append((first, _duplicate(first, pages[number - 1][0])))
                warnings.extend(
                    (later, _duplicate(later, first)) for later in on_page[1:]
                )
        warnings.sort(
            key=lambda pair: (
                _place_key(pair[0].path, pair[0].line),
                _reference_key(pair[0].reference),
            )
        )
        return [warning for _, warning in warnings]

    def parse_warnings(self) -> list[ProjectWarning]:
        """Return the parse-stage warnings of every rendered file, each file once.

        The files are sorted by the text of their references; a file's
        warnings are those its pages hold, each once, in the order of the
        page names.
        """
        by_file: dict[PathReference, list[ProjectWarning]] = {}
        for page in sorted(self.rendered):
            for reference, rendered in self.rendered[page].items():
                by_file.setdefault(reference, []).extend(rendered.warnings)
        return [
            warning
            for reference in sorted(by_file, key=_reference_key)
            for warning in _unique(by_file[reference])
        ]

    def pages_to_write(
        self,
        output: Output,
        pages: Iterable[str],
        before: tuple[Described, ...],
        changed: bool,
        moved: bool = False,
    ) -> set[str]:
        """Return the pages an output must write again besides Sphinx's own.

        Parameters
        ----------
        output : Output
            The builder and its output folder.
        pages : iterable of str
            Every page of the project.
        before : tuple of Described
            What `described_objects` gave before reading.
        changed : bool
            A page was read or removed in this build.
        moved : bool
            The files of the project changed what a link finds or shows.

        Returns
        -------
        set of str
            Every page when ``output`` is not in step with the doctrees;
            otherwise the pages in `linking` when ``moved``, or when the
            described objects differ from ``before`` in what a link uses;
            otherwise none. `in_step` is emptied when ``changed`` or
            ``moved``, then holds ``output``.
        """
        if output not in self.in_step:
            result = set(pages)
        elif moved or (_link_fields(self.described_objects()) != _link_fields(before)):
            result = set(self.linking)
        else:
            result = set()
        if changed or moved:
            self.in_step.clear()
        self.in_step.add(output)
        return result

    def replace_output_pages(
        self, output: Output, pages: Iterable[str]
    ) -> frozenset[str]:
        """Store the pages of an output; return those stored before that are gone."""
        before = self.output_pages.get(output, frozenset())
        self.output_pages[output] = frozenset(pages)
        return before - self.output_pages[output]


def _chosen(pages: list[tuple[Described, ...]]) -> Described:
    """Return the chosen description among the descriptions of one object."""
    first = pages[0][0]
    return first if first.object_type == SIDECAR.name else pages[-1][0]


def _unique(warnings: Iterable[ProjectWarning]) -> tuple[ProjectWarning, ...]:
    """Return the warnings in order, each once."""
    return tuple(dict.fromkeys(warnings))
