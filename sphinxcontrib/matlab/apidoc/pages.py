"""``apidoc.pages``: the page model of ``scmd apidoc``.

Which API pages a project gets, what each one lists and what each is called,
as data: each page with its name, the name of its template and the variables
that template gets. It hides the grouping by namespace or by folder, where a
class folder, a private folder and a sidecar doc go, which page lists which,
the split of a group that is too long for one page, whether a directive names
its file by MATLAB name or by path, and every order. It is pure: it reads no
file and imports no Sphinx, parses nothing, and returns its warnings as data.
"""

from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType

from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.index import FileRecord, ProjectIndex, SidecarRecord
from sphinxcontrib.matlab.model import (
    FOLDER,
    NAMESPACE,
    SIDECAR,
    ClassObject,
    ObjectType,
    ProjectWarning,
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    FolderKind,
    PathReference,
    placement,
)
from sphinxcontrib.matlab.output_names import (
    Collision,
    api_page_names,
    namespace_page_names,
    ranged_page_name,
)
from sphinxcontrib.matlab.resolution import Context, name_first

GROUPS: tuple[str, ...] = ("namespace", "folder")
"""The values of `ApidocOptions.group`; `config` writes the same two."""

NAMESPACE_TEMPLATE = "namespace.rst.jinja"
FOLDER_TEMPLATE = "folder.rst.jinja"
OBJECT_TEMPLATE = "object.rst.jinja"
SIDECAR_TEMPLATE = "sidecar.rst.jinja"
ROOT_TEMPLATE = "root.rst.jinja"

_GLOBAL_TITLE = "Global"
_ROOT_TITLE = "API reference"
_README = "readme"


# --- The options and the pages ----------------------------------------------


@dataclass(frozen=True)
class ApidocOptions:
    """What shapes the pages: one field for each ``matlab_apidoc_*`` value.

    Attributes
    ----------
    group : str
        ``"namespace"`` or ``"folder"``, one of `GROUPS`.
    separate : bool
        Every listed file also gets a page of its own.
    maxdepth : int
        The depth of the toctrees, 1 or more, or -1.
    tocfile : str
        The name of the root page.
    page_size : int
        The most items on one page, 1 or more. A group with more gets an
        overview page and ranged pages.
    private : bool
        The files below a private folder are listed.
    """

    group: str = "namespace"
    separate: bool = False
    maxdepth: int = 2
    tocfile: str = "index"
    page_size: int = 100
    private: bool = False


@dataclass(frozen=True)
class ListedFile:
    """One project file on a page; a template reads its fields by name.

    Attributes
    ----------
    ref : str
        The argument of the directive: its MATLAB name where the search path
        finds the file by it, else the text of its path reference.
    object_type : str
        The name of its object type.
    directive : str
        ``mat:auto`` and the name of its object type.
    options : Mapping of str to str
        The options of the directive, each with the value ``""``.
    title, display : str
        Its MATLAB name, or the text of its path reference without one. Of
        the files of one name on a page in namespace grouping, ``ref``.
    matlab_name : str or None
        Its MATLAB name.
    private : bool
        A folder above it is a private folder.
    docname : str or None
        The name of its own page, from the page that lists it; `None` without
        one.
    """

    ref: str
    object_type: str
    directive: str
    options: Mapping[str, str]
    title: str
    display: str
    matlab_name: str | None
    private: bool
    docname: str | None = None


@dataclass(frozen=True)
class ListedSidecar:
    """One sidecar doc on a page.

    Attributes
    ----------
    ref : str
        The text of its path reference.
    name : str
        Its file name.
    docname : str or None
        The name of its own page, from the page that lists it; `None` without
        one.
    """

    ref: str
    name: str
    docname: str | None = None


@dataclass(frozen=True)
class Page:
    """One page.

    Attributes
    ----------
    name : str
        Its Sphinx document name relative to the output folder, with ``/``
        and without a suffix.
    template : str
        One of the five template names.
    context : Mapping of str to object
        The variables of that template, by name.
    """

    name: str
    template: str
    context: Mapping[str, object]


@dataclass(frozen=True)
class PageModel:
    """The pages of a project, and the warnings of the page model.

    Attributes
    ----------
    pages : tuple of Page
        Sorted by name, by code point.
    warnings : tuple of ProjectWarning
        The ``mat.apidoc`` warnings, in the order of the spec's table.
    """

    pages: tuple[Page, ...]
    warnings: tuple[ProjectWarning, ...] = ()


# --- Files, sidecar docs and groups -----------------------------------------


@dataclass(frozen=True)
class _File:
    """A listed file, with what decides its place."""

    record: FileRecord
    object_type: ObjectType
    listed: ListedFile


@dataclass
class _Group:
    """The files and sidecar docs of one page group, before it is paged."""

    files: list[_File] = field(default_factory=list[_File])
    sidecars: list[SidecarRecord] = field(default_factory=list[SidecarRecord])


def _folder(folders: Sequence[str]) -> PathReference:
    """Return the folder reference of folder names from the project root."""
    reference = ROOT
    for name in folders:
        reference = reference.with_folder(name)
    return reference


def _page_folder(reference: PathReference) -> PathReference:
    """Return the folder of a reference, cut before the first class folder of its row.

    The row starts after the last plain folder, which ends it as it ends a
    MATLAB name: the code of ``/@C/sub/+ns/`` goes with ``/@C/sub/+ns/``, and
    a class folder below ``/@C/sub/`` with ``/@C/sub/``.
    """
    kinds = [folder.kind for folder in placement(reference).folders]
    start = next(
        (i + 1 for i in reversed(range(len(kinds))) if kinds[i] is FolderKind.PLAIN),
        0,
    )
    cut = next(
        (i for i in range(start, len(kinds)) if kinds[i] is FolderKind.CLASS),
        len(kinds),
    )
    return _folder(reference.folders[:cut])


def _namespace(index: ProjectIndex, page_folder: PathReference) -> str | None:
    """Return the namespace of a page folder; `None` for the global namespace.

    It is that of the folder without the private folders at its end.
    """
    folders = list(page_folder.folders)
    while folders and folders[-1] == "private":
        folders.pop()
    return index.folders[_folder(folders)].namespace


def _options(object_type: ObjectType) -> Mapping[str, str]:
    """Return the options of the directive of an object type."""
    options: dict[str, str] = {}
    if object_type.has_members:
        options.update({"members": "", "undoc-members": ""})
    if _is_class(object_type):
        options["show-inheritance"] = ""
    return MappingProxyType(options)


def _is_class(object_type: ObjectType) -> bool:
    """Return whether the objects of a type are classes."""
    cls = object_type.object_class
    return cls is not None and issubclass(cls, ClassObject)


def _page_context(index: ProjectIndex, folder: PathReference, group: str) -> Context:
    """Return where the directives of a group's own page stand.

    The page describes its namespace or folder first, which makes it the
    current one for the text after it.
    """
    if group == "namespace":
        return Context(namespace=_namespace(index, folder))
    return Context(current_folder=folder)


def _listed_files(
    index: ProjectIndex, file_types: FileTypes, options: ApidocOptions
) -> list[_File]:
    """Return the files of the index that a page lists, in walk order."""
    files = []
    table = index.names(file_types)
    for record in index.files.values():
        if record.object_type is None or not record.listed or not record.callable:
            continue
        if record.method_of is not None or (record.private and not options.private):
            continue
        object_type = file_types.object_type(record.object_type)
        if not object_type.section:
            continue
        text = str(record.reference)
        title = text if record.matlab_name is None else record.matlab_name
        folder = _page_folder(record.reference)
        listed = ListedFile(
            ref=name_first(table, text, _page_context(index, folder, options.group)),
            object_type=object_type.name,
            directive=f"mat:auto{object_type.name}",
            options=_options(object_type),
            title=title,
            display=title,
            matlab_name=record.matlab_name,
            private=record.private,
        )
        files.append(_File(record, object_type, listed))
    return files


def _by_ref(file: _File) -> _File:
    """Return a file titled by what its directive names it with."""
    ref = file.listed.ref
    return replace(file, listed=replace(file.listed, title=ref, display=ref))


def _sidecar_key(sidecar: SidecarRecord) -> tuple[str, str]:
    name = sidecar.reference.file or ""
    return (name.casefold(), str(sidecar.reference))


def _listed_sidecar(
    sidecar: SidecarRecord, docname: str | None = None
) -> ListedSidecar:
    return ListedSidecar(str(sidecar.reference), sidecar.reference.file or "", docname)


# --- Which page lists which -------------------------------------------------

_Place = tuple[str, ...]
"""The names of a namespace or folder, from the top; empty for the global
namespace and the project root."""


def _tree(places: Collection[_Place]) -> dict[_Place, list[_Place]]:
    """Return the places that get a page, each with those of its child pages.

    A page's parent is the nearest place above it that has a page. A place
    that is not in ``places`` has nothing of its own, and gets a page when two
    or more child pages would stand below it. The empty place is no parent:
    what it has here are the pages without one, which the root page lists.
    A class folder, a place whose last name starts with ``@``, is never in
    ``places`` and gets no page: its child pages go to the place above.
    """
    below: dict[_Place, list[_Place]] = {(): [], **{place: [] for place in places}}
    for place in places:
        for depth in range(len(place)):
            below.setdefault(place[:depth], [])
    for place in sorted(below, key=len, reverse=True):
        if not place:
            continue
        meets = len(below[place]) > 1 and not place[-1].startswith("@")
        if place in places or meets:
            below[place[:-1]].append(place)
        else:
            below[place[:-1]] += below.pop(place)
    return below


# --- Sections and ranged pages ----------------------------------------------


@dataclass(frozen=True)
class _Slice:
    """The items of one page of a group; ``part`` is a ranged page's number."""

    part: int | None = None
    first: int = 0
    last: int = 0
    sections: tuple[tuple[str, tuple[ListedFile, ...]], ...] = ()
    sidecars: tuple[SidecarRecord, ...] = ()


def _sections(
    files: Iterable[_File], file_types: FileTypes, classes_first: bool
) -> list[_File]:
    """Return files in the order of their sections, sorted in each."""
    order = list(file_types.object_types())
    if classes_first:
        order.sort(key=lambda object_type: not _is_class(object_type))
    rank = {object_type.name: number for number, object_type in enumerate(order)}
    return sorted(
        files,
        key=lambda file: (
            rank[file.object_type.name],
            file.listed.title.casefold(),
            str(file.record.reference),
        ),
    )


def _slices(
    files: Sequence[_File],
    sidecars: Sequence[SidecarRecord],
    page_size: int,
    docnames: Mapping[PathReference, str],
) -> list[_Slice]:
    """Return the items of each page of a group, its own page first.

    A group with more than ``page_size`` items has ranged pages, and its own
    page, the overview page, has none of the items. ``files`` are in section
    order and ``sidecars`` sorted. A file's ``docname`` is taken from
    ``docnames``, where it has one.
    """
    items: list[_File | SidecarRecord] = [*files, *sidecars]
    count = len(items)
    is_split = count > page_size
    slices = [_Slice()] if is_split else []
    for start in range(0, max(count, 1), page_size):
        on_page = items[start : start + page_size]
        sections: list[tuple[str, list[ListedFile]]] = []
        for item in on_page:
            if not isinstance(item, _File):
                continue
            listed = replace(item.listed, docname=docnames.get(item.record.reference))
            section = item.object_type.section
            if not sections or sections[-1][0] != section:
                sections.append((section, []))
            sections[-1][1].append(listed)
        slices.append(
            _Slice(
                len(slices) if is_split else None,
                min(start + 1, count),
                min(start + page_size, count),
                tuple((title, tuple(files)) for title, files in sections),
                tuple(item for item in on_page if isinstance(item, SidecarRecord)),
            )
        )
    return slices


def _relative(name: str, page: str) -> str:
    """Return a page name from the output folder of another page."""
    return name.removeprefix(page[: page.rfind("/") + 1])


# --- The warnings -----------------------------------------------------------


def _collision_warnings(collisions: Iterable[Collision]) -> list[ProjectWarning]:
    warnings = []
    for collision in collisions:
        folder = f"{collision.folder}/" if collision.folder else "the output folder"
        if len(collision.names) == 1:
            message = (
                f"the output name of {collision.names[0]} in {folder} is equal to "
                "that of the folder's own page or differs only by case; "
                "conflicting characters are escaped as ~XX."
            )
        else:
            message = (
                f"the output names of {', '.join(collision.names)} in {folder} are "
                "equal or differ only by case; conflicting characters are escaped "
                "as ~XX."
            )
        warnings.append(ProjectWarning("apidoc", message))
    return warnings


# --- The two groupings ------------------------------------------------------


@dataclass
class _Model:
    """The pages and warnings of one call, as they are made."""

    file_types: FileTypes
    options: ApidocOptions
    pages: list[Page] = field(default_factory=list[Page])
    warnings: list[ProjectWarning] = field(default_factory=list[ProjectWarning])

    def object_pages(
        self, files: Iterable[_File], names: Mapping[PathReference, str]
    ) -> None:
        """Add the page of each file of its own."""
        for file in files:
            name = names[file.record.reference]
            fields = {**vars(replace(file.listed, docname=name))}
            self.pages.append(Page(name, OBJECT_TEMPLATE, MappingProxyType(fields)))

    def add(self, template: str, context: Mapping[str, object]) -> None:
        """Add a page of a group; its name is its ``docname``."""
        name = str(context["docname"])
        self.pages.append(Page(name, template, MappingProxyType(context)))

    def root_page(self, pages: Iterable[str], *, folder_index: bool) -> None:
        """Add the root page, which lists the pages without a parent."""
        tocfile = self.options.tocfile
        context = {
            "docname": tocfile,
            "title": _ROOT_TITLE,
            "pages": tuple(pages),
            "folder_index": folder_index,
            "maxdepth": self.options.maxdepth,
        }
        self.pages.append(Page(tocfile, ROOT_TEMPLATE, MappingProxyType(context)))

    def group_pages(
        self, name: str, title: str, slices: Sequence[_Slice], children: Sequence[str]
    ) -> Iterator[tuple[_Slice, dict[str, object]]]:
        """Give each page of a group with its shared variables.

        These are the variables that a namespace and a folder page share.
        ``children`` are the names of the child pages.
        """
        parts = [ranged_page_name(name, each.part) for each in slices if each.part]
        for each in slices:
            docname, shown, below = name, title, children
            if each.part is not None:
                docname = ranged_page_name(name, each.part)
                shown, below = f"{title} ({each.first}-{each.last})", ()
            yield (
                each,
                {
                    "docname": docname,
                    "title": shown,
                    "children": tuple(_relative(child, name) for child in below),
                    "parts": tuple(_relative(part, name) for part in parts),
                    "part": each.part,
                    "first": each.first,
                    "last": each.last,
                    "sections": each.sections,
                    "sidecar_section": SIDECAR.section,
                    "separate": self.options.separate,
                    "maxdepth": self.options.maxdepth,
                },
            )

    def result(self) -> PageModel:
        """Return the pages, sorted by name, and the warnings."""
        pages = tuple(sorted(self.pages, key=lambda page: page.name))
        return PageModel(pages, tuple(self.warnings))


def _namespace_key(namespace: str | None) -> tuple[bool, str, str]:
    """Return the sort key of a namespace: the global one first, then by name."""
    name = namespace or ""
    return (namespace is not None, name.casefold(), name)


def _by_namespace(model: _Model, index: ProjectIndex, files: list[_File]) -> None:
    """Add the pages of namespace grouping."""
    options = model.options
    groups: dict[str | None, _Group] = {}
    for file in files:
        namespace = _namespace(index, _page_folder(file.record.reference))
        groups.setdefault(namespace, _Group()).files.append(file)
    for sidecar in index.sidecars.values():
        namespace = _namespace(index, _page_folder(sidecar.reference))
        groups.setdefault(namespace, _Group()).sidecars.append(sidecar)
    tree = {
        ".".join(place) or None: [".".join(each) for each in below]
        for place, below in _tree(
            [tuple(name.split(".")) if name else () for name in groups]
        ).items()
    }
    for namespace in tree.keys() - {None}:
        groups.setdefault(namespace, _Group())
    order = sorted(groups, key=_namespace_key)

    titled: list[ProjectWarning] = []
    for namespace in order:
        group = groups[namespace]
        by_title: dict[str, list[_File]] = {}
        for file in group.files:
            by_title.setdefault(file.listed.title, []).append(file)
        where = _GLOBAL_TITLE if namespace is None else f"{NAMESPACE.label} {namespace}"
        for title in sorted(by_title):
            if len(same := by_title[title]) == 1:
                continue
            references = ", ".join(sorted(str(f.record.reference) for f in same))
            found = [f.record.reference for f in same if f.listed.ref == title]
            titles = (
                f"the name finds {found[0]}, and each other one is titled by path"
                if found
                else "they are titled by path"
            )
            titled.append(
                ProjectWarning(
                    "apidoc",
                    f"{title} is defined by several files in {where}: "
                    f"{references}; {titles}.",
                )
            )
        retitle = {title for title, same in by_title.items() if len(same) > 1}
        group.files = [
            _by_ref(file) if file.listed.title in retitle else file
            for file in group.files
        ]

    own: Mapping[PathReference, str] = {}
    if options.separate:
        page_names = api_page_names(
            (file.record.reference for file in files), tocfile=options.tocfile
        )
        own = page_names.names
        model.warnings.extend(_collision_warnings(page_names.collisions))
    model.warnings.extend(_collision_warnings(_case_twins(order)))
    model.warnings.extend(titled)
    names = namespace_page_names(
        order, tocfile=options.tocfile, taken={name.lower() for name in own.values()}
    )
    for namespace in order:
        group = groups[namespace]
        ordered = _sections(group.files, model.file_types, classes_first=False)
        sidecars = sorted(group.sidecars, key=_sidecar_key)
        title = _GLOBAL_TITLE if namespace is None else f"{NAMESPACE.label} {namespace}"
        children = (
            ()
            if namespace is None
            else [names[each] for each in sorted(tree[namespace], key=_namespace_key)]
        )
        slices = _slices(ordered, sidecars, options.page_size, own)
        for part, context in model.group_pages(
            names[namespace], title, slices, children
        ):
            context.update(
                namespace=namespace,
                kind="global" if namespace is None else "namespace",
                sidecars=tuple(_listed_sidecar(s) for s in part.sidecars),
            )
            model.add(NAMESPACE_TEMPLATE, context)
        if options.separate:
            model.object_pages(group.files, own)
    top = [name for name in order if name is None or name in tree[None]]
    model.root_page([names[name] for name in top], folder_index=any(order))


def _case_twins(namespaces: Iterable[str | None]) -> list[Collision]:
    """Return the namespaces whose page names differ only by case.

    `output_names.namespace_page_names` escapes them, as `api_page_names`
    escapes folders, and reports nothing; this gives them the same warning.
    """
    by_lower: dict[str, list[str]] = {}
    for namespace in namespaces:
        if namespace is not None:
            by_lower.setdefault(namespace.lower(), []).append(namespace)
    return [
        Collision("", tuple(sorted(names)))
        for _, names in sorted(by_lower.items())
        if len(names) > 1
    ]


def _is_readme(sidecar: SidecarRecord, folder: PathReference) -> bool:
    reference = sidecar.reference
    return reference.folder == folder and (reference.stem or "").casefold() == _README


def _folder_key(folder: PathReference) -> tuple[tuple[str, ...], str]:
    """Return the sort key of a folder: folder by folder, then by path."""
    return (tuple(name.casefold() for name in folder.folders), str(folder))


def _by_folder(model: _Model, index: ProjectIndex, files: list[_File]) -> None:
    """Add the pages of folder grouping."""
    options = model.options
    groups: dict[PathReference, _Group] = {}
    for file in files:
        groups.setdefault(_page_folder(file.record.reference), _Group()).files.append(
            file
        )
    for sidecar in index.sidecars.values():
        folder = _page_folder(sidecar.reference)
        groups.setdefault(folder, _Group()).sidecars.append(sidecar)
    tree = {
        _folder(place): [_folder(each) for each in below]
        for place, below in _tree([folder.folders for folder in groups]).items()
    }
    for folder in tree.keys() - {ROOT}:
        groups.setdefault(folder, _Group())
    order = sorted(groups, key=_folder_key)

    readmes: dict[PathReference, SidecarRecord] = {}
    for folder in order:
        group = groups[folder]
        group.sidecars.sort(key=_sidecar_key)
        readme = next((s for s in group.sidecars if _is_readme(s, folder)), None)
        if readme is not None:
            readmes[folder] = readme
            group.sidecars.remove(readme)

    references = [*order]
    if options.separate:
        references.extend(file.record.reference for file in files)
    page_names = api_page_names(
        references,
        (s.reference for folder in order for s in groups[folder].sidecars),
        tocfile=options.tocfile,
    )
    names = page_names.names
    model.warnings.extend(_collision_warnings(page_names.collisions))

    for folder in order:
        group = groups[folder]
        own = names[folder]
        relative = (
            {
                file.record.reference: _relative(names[file.record.reference], own)
                for file in group.files
            }
            if options.separate
            else {}
        )
        ordered = _sections(group.files, model.file_types, classes_first=True)
        record = index.folders[folder]
        if folder == ROOT:
            kind = "root"
        elif record.namespace is not None:
            kind = "namespace"
        else:
            kind = "folder"
        readme = readmes.get(folder)
        title = f"{FOLDER.label} {folder}"
        children = (
            ()
            if folder == ROOT
            else [names[each] for each in sorted(tree[folder], key=_folder_key)]
        )
        slices = _slices(ordered, group.sidecars, options.page_size, relative)
        for part, context in model.group_pages(own, title, slices, children):
            context.update(
                ref=str(folder),
                kind=kind,
                is_root=folder == ROOT,
                readme=(
                    str(readme.reference)
                    if readme is not None and part.part is None
                    else None
                ),
                sidecars=tuple(
                    _listed_sidecar(s, _relative(names[s.reference], own))
                    for s in part.sidecars
                ),
            )
            model.add(FOLDER_TEMPLATE, context)
        if options.separate:
            model.object_pages(group.files, names)
        for sidecar in group.sidecars:
            name = names[sidecar.reference]
            listed = _listed_sidecar(sidecar, name)
            model.pages.append(
                Page(name, SIDECAR_TEMPLATE, MappingProxyType({**vars(listed)}))
            )
    top = [folder for folder in order if folder == ROOT or folder in tree[ROOT]]
    model.root_page([names[folder] for folder in top], folder_index=bool(order))


def build_pages(
    index: ProjectIndex, file_types: FileTypes, options: ApidocOptions
) -> PageModel:
    """Return the API pages of a project, and the warnings of the page model.

    Parameters
    ----------
    index : ProjectIndex
        The index of the project; no file is read.
    file_types : FileTypes
        The file types of the run; their object types give the sections.
    options : ApidocOptions
        What shapes the pages.

    Returns
    -------
    PageModel
        The pages, sorted by name, and the ``mat.apidoc`` warnings.

    Raises
    ------
    ValueError
        When ``options.group`` is not in `GROUPS`, or ``options.page_size``
        is less than 1.
    """
    if options.group not in GROUPS:
        raise ValueError(
            f"group must be 'namespace' or 'folder', not {options.group!r}."
        )
    if options.page_size < 1:
        raise ValueError(f"page_size must be 1 or more, not {options.page_size}.")
    model = _Model(file_types, options)
    files = _listed_files(index, file_types, options)
    if not files and not index.sidecars:
        model.warnings.append(
            ProjectWarning("apidoc", "no documentable files were found.")
        )
    if options.group == "namespace":
        _by_namespace(model, index, files)
    else:
        _by_folder(model, index, files)
    return model.result()
