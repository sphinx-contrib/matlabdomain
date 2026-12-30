"""``domain``: the Sphinx domain ``mat``.

It turns the object types of the file types and of the core into directives
and roles, describes objects on pages, links a role to the object it names,
and runs the index stage and the callbacks that keep an incremental and a
``-j`` build right.

It is the one holder of a build's state: the project index and the page
records are in ``env.domaindata["mat"]``, the parsed objects are on the domain
instance, and nothing is in a module-level variable. The lookup order is
`resolution`'s and the rules on the records are `page_records`'; this module
calls them.
"""

import os
import re
import unicodedata
from collections.abc import Collection, Iterable, Iterator, Mapping, Set
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, ClassVar, NamedTuple, NoReturn, cast

from docutils import nodes, utils
from docutils.nodes import Element, Node, system_message
from docutils.parsers.rst import directives
from docutils.parsers.rst.states import Inliner
from sphinx import addnodes
from sphinx.addnodes import desc_signature, pending_xref
from sphinx.application import Sphinx
from sphinx.builders import Builder
from sphinx.directives import ObjectDescription
from sphinx.domains import Domain, Index, IndexEntry, ObjType
from sphinx.environment import BuildEnvironment
from sphinx.locale import _
from sphinx.roles import XRefRole
from sphinx.util.docfields import Field, GroupedField, TypedField
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import make_refnode
from sphinx.util.typing import OptionSpec, TextlikeNode

from sphinxcontrib.matlab import config
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.index import Changes, ProjectIndex, build, changes
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    DATA,
    FOLDER,
    METHOD,
    NAMESPACE,
    SCRIPT,
    SIDECAR,
    STATIC_METHOD,
    Object,
    ObjectType,
    ProjectWarning,
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    FolderKind,
    PathReference,
    ReferenceSyntax,
    anchor,
    bringing_folder,
    is_member_key,
    is_path,
    member_name,
    name_reference,
    namespace_reference,
    parse_reference,
    placement,
    resolve_relative,
    split_path,
)
from sphinxcontrib.matlab.objects import Inheritance, Loaded, ObjectStore
from sphinxcontrib.matlab.page_records import Described, PageRecords
from sphinxcontrib.matlab.reporting import warn, warn_all
from sphinxcontrib.matlab.resolution import (
    ANY_ROLE,
    Context,
    Entry,
    Found,
    InheritedMember,
    MemberKeys,
    Members,
    NameTable,
    NotFound,
    in_full,
    member_found,
    name_first,
    names_owner,
    near_folder,
    near_miss,
    off_path,
    off_path_class,
    resolve,
    role_accepts,
    shadowed,
    takes_no_member,
)
from sphinxcontrib.matlab.walk import (
    CHANGES_SETTING,
    OFF_PATH_SETTING,
    SEARCH_PATH_SETTING,
    Disk,
    ProjectSettings,
    is_within,
)

DATA_VERSION: int = 46
"""The version of what ``env.domaindata["mat"]`` holds; above 36, ``big-update``'s."""

_NAME = "mat"

# What `env.ref_context` holds, and so every role node and ``:any:`` node.
_CURRENT_FOLDER = "mat:currentfolder"
_NAMESPACE = "mat:namespace"
_FILE = "mat:file"
_CLASS = "mat:class"
_OWNER = "mat:owner"

# What a role node holds besides its context.
_SHORT = "mat:short"
"""Whether a role without a title starts with ``~``; not there with a title."""
_QUIET = "mat:quiet"
_QUIET_ROLES = "mat:quiet_roles"
"""In ``env.temp_data``: the quiet roles of help text, by source and text."""

_INHERITED = "mat:inherited"
"""The inherited member that the text finds, as an `_Inherited`; often not there."""

_WRITTEN_AT = "mat:written_at"
_DOCSTRING_OF = ":docstring of "
OWN_DIRECTIVES: tuple[str, ...] = ("folder", "namespace", "currentfolder")
"""The directives of the domain that no object type brings."""
OWN_ROLES: tuple[str, ...] = (ANY_ROLE, "const", "enum")
"""The roles of the domain that no object type brings."""
_ADDRESS_CHARACTERS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.+@-~"
)
_ADDRESS_SUFFIX_BYTES = 20
_STABLE_BUILDERS = frozenset({"html", "dirhtml"})


# --- The project of a build -------------------------------------------------


@dataclass(frozen=True)
class Project:
    """What the modules above need of a build: its project and its records.

    Attributes
    ----------
    file_types : FileTypes
        The file types of the build.
    settings : ProjectSettings
        The project settings; they equal ``index.settings``.
    index : ProjectIndex
        The project index of this build.
    objects : ObjectStore
        The parsed objects of this build and process.
    records : PageRecords
        The stored page records; a caller notes into them.
    """

    file_types: FileTypes
    settings: ProjectSettings
    index: ProjectIndex
    objects: ObjectStore
    records: PageRecords


@dataclass(frozen=True)
class _Stage:
    """What the index stage leaves on the domain instance."""

    project: Project
    changes: Changes
    links_moved: bool


#: The key of ``env.metadata[page]`` that holds the heading slugs of each
#: Markdown sidecar doc the page rendered, by the path of its file.
#: `sidecars.merge_slugs` writes it; the role ``:mat:sidecar:`` reads it.
SIDECAR_SLUGS = "mat_sidecar_slugs"


def _domain(env: BuildEnvironment) -> "_MatlabDomain":
    return cast(_MatlabDomain, env.domains[_NAME])


def of(env: BuildEnvironment) -> Project:
    """Return the project of the build that ``env`` belongs to.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, in the main process or in a worker.

    Returns
    -------
    Project
        The five things, read from the domain instance.

    Raises
    ------
    RuntimeError
        Before the index stage of the build.
    """
    return _stage(env).project


def _stage(env: BuildEnvironment) -> _Stage:
    stage = _domain(env).stage
    if stage is None:
        raise RuntimeError(
            "The MATLAB project is not indexed yet; domain.of(env) is valid from "
            "builder-inited on."
        )
    return stage


# --- Where a text stands ----------------------------------------------------


class _Inherited(NamedTuple):
    """An inherited member that a reference node finds, noted when it was read."""

    file: PathReference
    """The class that inherits it."""
    key: str
    member: InheritedMember


@dataclass(frozen=True)
class Lookup:
    """What a reference node asks.

    Attributes
    ----------
    text : str
        The text to look up, without ``~``.
    context : Context
        Where it stands, with the object types that its role finds.
    quiet : bool
        Finding nothing gives no warning: a type in a field, or a namespace
        that "See also" links.
    file : PathReference or None
        The file in whose help text or content it stands.
    in_help : bool
        It stands in help text, not in text of a page.
    inherited : tuple or None
        The class, the key and the origin of the inherited member that the text
        finds. It was noted when the page was read, since only the code says it.
    no_member : bool
        It finds no member: a name alone in a role that takes no members, or a
        type in a field that is a name alone. In MATLAB code a member is
        ``obj.name``, so a name alone is never one.
    """

    text: str
    context: Context
    quiet: bool
    file: PathReference | None = None
    in_help: bool = False
    inherited: _Inherited | None = None
    no_member: bool = False


def help_source(path: Path, reference: PathReference) -> str:
    """Return the docutils source of a line of help text.

    Parameters
    ----------
    path : Path
        The absolute path of the file.
    reference : PathReference
        The object whose help text it is.

    Returns
    -------
    str
        ``<path with />:docstring of <reference>``.
    """
    return f"{path.as_posix()}{_DOCSTRING_OF}{reference}"


def source_file(source: str | None) -> Path | None:
    """Return the file a docutils source names.

    Parameters
    ----------
    source : str or None
        A docutils source: a path, or a source of `help_source`.

    Returns
    -------
    Path or None
        The path, or the path part of a help-text source. A relative one, as
        docutils gives for an included file, is read from the working
        directory, as docutils does. `None` for no source and for one that is
        no absolute path and no file there.
    """
    if not source:
        return None
    path = Path(source.partition(_DOCSTRING_OF)[0])
    if path.is_absolute():
        return path
    path = Path(os.path.abspath(path))
    return path if path.is_file() else None


def _help_object(source: str | None, syntax: ReferenceSyntax) -> PathReference | None:
    """Return the object whose help text a source is; `None` for a namespace."""
    if source is None or _DOCSTRING_OF not in source:
        return None
    reference = parse_reference(source.partition(_DOCSTRING_OF)[2], syntax)
    return None if reference is None or reference.namespace else reference


def _file_of(reference: PathReference, index: ProjectIndex) -> PathReference:
    """Return the file whose text a file or a member has: a method its method file."""
    if reference.member is None:
        return reference
    return index.method_files().get(reference) or reference.parent or ROOT


def _page_context(values: Mapping[str, Any]) -> Context:
    """Return where text of the page stands: in its current folder or namespace."""
    folder = values.get(_CURRENT_FOLDER)
    namespace = values.get(_NAMESPACE) if folder is None else None
    return Context(current_folder=folder, namespace=namespace)


def _context(
    values: Mapping[str, Any],
    source: str | None,
    index: ProjectIndex,
    syntax: ReferenceSyntax,
    accepts: frozenset[ObjectType] | None = None,
) -> tuple[Context, PathReference | None]:
    """Return the context of a text, and the file whose text it is.

    ``values`` are those of `env.ref_context`. The text of a file is its help
    text, by the source, or the content of its description.
    """
    here = _help_object(source, syntax)
    file: PathReference | None = values.get(_FILE)
    if here is not None:
        file = None if here.is_folder else _file_of(here, index)
    if file is not None:
        found = index.text_context(file)
    else:
        found = _page_context(values) if here is None else Context(current_folder=here)
    current_class = values.get(_CLASS)
    return replace(found, current_class=current_class, accepts=accepts), file


def context(env: BuildEnvironment) -> tuple[Context, PathReference | None]:
    """Return where a directive's argument stands at this point of the page.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.

    Returns
    -------
    Context
        With ``accepts=None``.
    PathReference or None
        The file in whose text it stands: in the content of its description.
    """
    project = of(env)
    syntax = project.file_types.syntax()
    return _context(env.ref_context, None, project.index, syntax)


def lookup_of(env: BuildEnvironment, node: pending_xref) -> Lookup:
    """Return what a ``mat`` reference node or an ``:any:`` node asks.

    Parameters
    ----------
    env : BuildEnvironment
        The environment.
    node : pending_xref
        The node.

    Returns
    -------
    Lookup
        Its text without ``~``, its context and whether it is quiet.
    """
    domain = _domain(env)
    role = node.get("reftype")
    if node.get("refdomain") != _NAME:
        role = None
    accepts = None if role is None else role_accepts(role, domain.mat_types.values())
    text = str(node.get("reftarget", "")).removeprefix("~")
    syntax = domain.file_types.syntax()
    index = of(env).index
    here, file = _context(node.attributes, node.source, index, syntax, accepts)
    in_help = _DOCSTRING_OF in (node.source or "")
    quiet = bool(node.get(_QUIET))
    alone = not names_owner(text, syntax)
    no_member = alone and (quiet or takes_no_member(accepts))
    inherited: _Inherited | None = node.get(_INHERITED)
    return Lookup(text, here, quiet, file, in_help, inherited, no_member)


def warning_at(
    subtype: str, message: str, source: str | None, line: int | None
) -> ProjectWarning:
    """Return a warning at a place of a page.

    Parameters
    ----------
    subtype : str
        The part after ``mat.``.
    message : str
        The whole text.
    source : str or None
        The docutils source of the place.
    line : int or None
        Its line.

    Returns
    -------
    ProjectWarning
        With the file of ``source`` and the line.
    """
    return ProjectWarning(subtype, message, source_file(source), line)


def note_quiet_roles(env: BuildEnvironment, source: str, roles: Iterable[str]) -> None:
    """Note roles of help text that give no warning when they find nothing.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    source : str
        The docutils source of the help text, as `help_source` gives it.
    roles : iterable of str
        The roles as written, such as the namespace links of "See also"
        (`help_text.Rendered.quiet`).
    """
    quiet = cast(set[tuple[str, str]], env.temp_data.setdefault(_QUIET_ROLES, set()))
    quiet.update((source, role) for role in roles)


@contextmanager
def _written_at(
    env: BuildEnvironment, source: str | None, line: int | None
) -> Iterator[None]:
    outer = env.temp_data.get(_WRITTEN_AT)
    path = source_file(source)
    sidecars = {record.path for record in of(env).index.sidecars.values()}
    takes = outer is None or path in sidecars
    if takes:
        env.temp_data[_WRITTEN_AT] = (source, line)
    try:
        yield
    finally:
        if takes:
            env.temp_data[_WRITTEN_AT] = outer


def written_at(
    env: BuildEnvironment, source: str | None, line: int | None
) -> AbstractContextManager[None]:
    """Record the descriptions written until it ends as written at this place.

    It takes effect when none is in force, or when ``source`` is a sidecar doc
    of the index; otherwise the outer one stays.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    source : str or None
        The docutils source of the place.
    line : int or None
        Its line.

    Returns
    -------
    AbstractContextManager
        The context manager.
    """
    return _written_at(env, source, line)


def links_moved(env: BuildEnvironment) -> bool:
    """Return whether the files changed what a role finds or shows.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, after the index stage.

    Returns
    -------
    bool
        True when, since the build before, a method file was added or removed,
        a namespace got its only folder or lost it, or the files that share a
        name changed.
    """
    return _stage(env).links_moved


def writes_stable_addresses(builder: Builder) -> bool:
    """Return whether a build writes stable addresses.

    Parameters
    ----------
    builder : Builder
        The builder.

    Returns
    -------
    bool
        ``matlab_stable_urls`` is true, the build is an HTML run, the builder
        is named ``html`` or ``dirhtml``, and its ``out_suffix`` can name an
        address file.
    """
    suffix = str(getattr(builder, "out_suffix", ""))
    return (
        bool(builder.config.matlab_stable_urls)
        and config.Run.HTML in config.runs_of(builder)
        and builder.name in _STABLE_BUILDERS
        and len(suffix.encode()) <= _ADDRESS_SUFFIX_BYTES
        and _ADDRESS_CHARACTERS.issuperset(suffix)
        and not suffix.endswith(".")
    )


def name_objects(env: BuildEnvironment) -> dict[str, Described]:
    """Return the described object that each MATLAB name finds.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, after the index stage.

    Returns
    -------
    dict of str to Described
        For each MATLAB name of a described object, the chosen description of
        what the name finds outside every file, class, namespace and folder,
        when that is an object of this name: the file the search path chooses,
        a namespace, an object without a file.
    """
    return _domain(env).name_objects()


def descriptions(env: BuildEnvironment) -> dict[str, Described]:
    """Return the chosen description at each path that a page describes.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, after the pages are read.

    Returns
    -------
    dict of str to Described
        By the text of the path reference, without the sidecar docs. It is the
        same object until a page is read or removed.
    """
    return _domain(env).descriptions()


# --- Shown names -------------------------------------------------------------


def _shown_name(described: Described, index: ProjectIndex | None) -> str:
    """Return the shown name of a described object."""
    name = described.matlab_name
    if described.object_type == FOLDER.name:
        record = None if name is None or index is None else index.namespaces.get(name)
        if name is None or record is None or len(record.folders) != 1:
            return str(described.reference)
    return str(described.reference) if name is None else name


def _link_title(described: Described, index: ProjectIndex | None) -> str:
    title = _shown_name(described, index)
    if described.object_type in (FOLDER.name, NAMESPACE.name):
        if described.synopsis:
            title += f": {described.synopsis}"
        if described.deprecated:
            title += str(_(" (deprecated)"))
        if described.platform:
            title += f" ({described.platform})"
    return title


def _last_part(text: str, syntax: ReferenceSyntax) -> str:
    """Return the last part of a path or a MATLAB name, which ``~`` shows.

    A path may stand after the name of an inventory: ``lib:/tools/f.m``.
    """
    if text.endswith("()"):
        return f"{_last_part(text.removesuffix('()'), syntax)}()"
    after = text.partition(":")[2]
    if is_path(after):
        text = after
    if not is_path(text):
        # A MATLAB name holds a / only in front of a member key.
        return text.partition("/")[2] or text.rpartition(".")[2] or text
    relative = text
    while relative.startswith(("./", "../")):
        relative = relative.partition("/")[2]
    reference = parse_reference(f"/{relative.removeprefix('/')}", syntax)
    if reference is None:
        return relative.rpartition("/")[2] or text
    if reference == ROOT:
        return text
    return reference.member or reference.file or reference.folders[-1]


def _with_parentheses(title: str, parentheses: bool, env: BuildEnvironment) -> str:
    if parentheses and env.config.add_function_parentheses and not title.endswith("()"):
        return f"{title}()"
    return title


def role_text(
    env: BuildEnvironment,
    node: pending_xref,
    text: str,
    shown: str,
    object_type: ObjectType | None,
) -> str | None:
    """Return the text of a role's link to an object.

    Parameters
    ----------
    env : BuildEnvironment
        The environment.
    node : pending_xref
        The node of the role.
    text : str
        What the role looks up: its text, without the name of an inventory.
    shown : str
        The shown name of the object that the role found.
    object_type : ObjectType or None
        The object's type.

    Returns
    -------
    str or None
        For a path, the shown name; for a MATLAB name, the name as written;
        with ``~``, the last part of either. ``()`` follows for an object
        type that has them, but not in a role that finds every type. `None`
        for a role with a title, and for a node that no role made.
    """
    short = node.get(_SHORT)
    if short is None:
        return None
    name = shown if is_path(text) else text
    if short:
        name = _last_part(name, _domain(env).file_types.syntax())
    parentheses = object_type is not None and object_type.parentheses
    return _with_parentheses(name, parentheses and node["reftype"] != ANY_ROLE, env)


def _retitled(contnode: Element, text: str) -> Element:
    if contnode.astext() == text:
        return contnode
    made = cast(Any, type(contnode))(text, text, classes=list(contnode["classes"]))
    return cast(Element, made)


def load(env: BuildEnvironment, reference: PathReference) -> Loaded:
    """Return the object of a file, and note each file it was made from.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    reference : PathReference
        A file of the index.

    Returns
    -------
    Loaded
        What `objects.ObjectStore.get` gives. Each of its files is noted with
        `page_records.PageRecords.note_rendered`, with the warnings of that
        file; the warnings are not reported here. When one of the files could
        not be read, the page is read again in the next build.
    """
    return _noted(env, reference, warn=True)


def note_read(env: BuildEnvironment, reference: PathReference) -> None:
    """Note each file that an object was made from, as `load` does.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    reference : PathReference
        A file of the index. The page links to it and shows nothing of it, so its
        warnings are not noted: they are those of the pages that show it.
    """
    _noted(env, reference, warn=False)


def _noted(env: BuildEnvironment, reference: PathReference, *, warn: bool) -> Loaded:
    project = of(env)
    loaded = project.objects.get(reference)
    for file in loaded.files:
        stamp = project.index.stamp(file)
        if stamp is None:  # pragma: no cover - every file of Loaded is indexed
            continue
        path = project.index.files[file].path
        given = [warning for warning in loaded.warnings if warning.path == path]
        warnings = given if warn else []
        project.records.note_rendered(env.docname, file, stamp, warnings)
        # The stamp of a file that is only locked does not change, so the
        # records would not have the page read again.
        if given and project.objects.get(file).unreadable:
            env.note_reread()
    return loaded


def load_superclasses(env: BuildEnvironment, reference: PathReference) -> Inheritance:
    """Return what a class inherits, and note the files of its superclasses.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    reference : PathReference
        A file of the index.

    Returns
    -------
    Inheritance
        What `objects.ObjectStore.inherited` gives. Each superclass is noted as
        `load` does, so the page is read again when one changes.
    """
    inheritance = of(env).objects.inherited(reference)
    for superclass in inheritance.classes:
        load(env, superclass)
    return inheritance


def find_member(env: BuildEnvironment, reference: PathReference) -> Object | None:
    """Return a member that a file has, or that its class inherits.

    Each file that is read is noted as `load` does, the superclasses included.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    reference : PathReference
        A member reference.

    Returns
    -------
    Object or None
        The member, an inherited one as its own class declares it. `None` too
        for a member of an object without a file.
    """
    project = of(env)
    named = project.index.member_of(reference)
    if named is None or named[0] not in project.index.files:
        return None
    file, key = named
    load(env, file)
    found = project.objects.member(reference)
    if found is not None:
        return found
    inheritance = load_superclasses(env, file)
    # One that is not beside another member has the path under the class.
    return next(
        (
            each.member
            for each in inheritance.members
            if each.member.key == key and each not in inheritance.beside
        ),
        None,
    )


def has_member(env: BuildEnvironment, reference: PathReference) -> bool:
    """Whether `find_member` finds a member.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    reference : PathReference
        A member reference.

    Returns
    -------
    bool
        `False` too for a member of an object without a file.
    """
    return find_member(env, reference) is not None


def members_of(env: BuildEnvironment) -> Members:
    """Return what gives a lookup the members of the project's files.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.

    Returns
    -------
    callable
        Gives what `objects.ObjectStore.member_keys` gives for a file. Each file
        that is read is noted as `load` does, the superclasses included.
    """
    noted: set[PathReference] = set()

    def members(file: PathReference) -> MemberKeys | None:
        if file not in noted:
            noted.add(file)
            load(env, file)
            load_superclasses(env, file)
        return of(env).objects.member_keys(file)

    return members


def look_up(env: BuildEnvironment, text: str, here: Context) -> Found | NotFound:
    """Return what the argument of a directive finds in the project.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    text : str
        The text as written.
    here : Context
        Where the directive stands, and which object types it takes.

    Returns
    -------
    Found or NotFound
        As `resolution.resolve` gives it on the names of the project, with
        their members (`members_of`). A namespace object is described by its
        own directives only: after ``mat:namespace:: geom`` the argument
        ``geom`` of another one is a file ``/+geom/geom.m``, when there is one.
    """
    project = of(env)
    table = project.index.names(project.file_types)
    members = members_of(env)
    result = resolve(table, text, here, members)
    if (
        isinstance(result, NotFound)
        and result.other is not None
        and result.other.entry.object_type == NAMESPACE
        and here.namespace
    ):
        whole = replace(here, namespace=None, current_class=None)
        again = resolve(table, f"{here.namespace}.{text}", whole, members)
        return again if isinstance(again, Found) else result
    return result


# --- Names that files share, and off-path files -----------------------------

_SHADOWED = (
    "{name!r} is {chosen} here, which shadows {others}; write the path reference to "
    "name another one"
)
_OFF_PATH = (
    "{name!r} finds nothing from {file}, but {found}, which is not on the search "
    "path, has the name; if the code of {key} puts its folder on the path, add "
    "'{folder}' to {end} of the entry '{key}' in {setting}"
)
_ENDS = {
    "bottom": "'bottom'",
    "top": "'top'",
    "start of top": "the start of 'top'",
}
_UNDESCRIBED = (
    "{name!r} is {chosen} here, which no page describes, and stays text; a page "
    "describes {others}, which it shadows: describe {chosen}, or write the path "
    "reference of the other"
)


def _texts(references: Iterable[PathReference]) -> str:
    return ", ".join(str(reference) for reference in references)


def note_text_warning(
    env: BuildEnvironment,
    subtype: str,
    message: str,
    file: PathReference,
    line: int | None,
) -> None:
    """Note a warning about the text of a project file.

    `updated` reports it once, however many pages and descriptions show the
    text, as it does the parse-stage warnings of the file.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    subtype : str
        The part after ``mat.``.
    message : str
        The whole text.
    file : PathReference
        A file of the index.
    line : int or None
        A line of it.
    """
    project = of(env)
    record = project.index.files[file]
    warning = ProjectWarning(subtype, message, record.path, line)
    project.records.note_rendered(env.docname, file, record.stamp, [warning])


def shadowed_message(
    env: BuildEnvironment,
    text: str,
    found: Found,
    here: Context,
    file: PathReference | None = None,
) -> str | None:
    """Return the message of a ``mat.shadowed`` warning for a name, or `None`.

    Parameters
    ----------
    env : BuildEnvironment
        The environment.
    text : str
        The name as written.
    found : Found
        What it finds.
    here : Context
        Where it stands.
    file : PathReference, optional
        The file in whose text it stands.

    Returns
    -------
    str or None
        `None` unless ``matlab_warn_shadowed`` is on and the search path chose
        among several files, and in the text of a file with an entry in
        ``matlab_src_search_path_changes``.
    """
    if not env.config.matlab_warn_shadowed:
        return None
    project = of(env)
    if file is not None and project.index.changes_key(file) is not None:
        return None
    table = project.index.names(project.file_types)
    others = _texts(each.reference for each in shadowed(table, found, here))
    chosen = found.entry.reference
    return _SHADOWED.format(name=text, chosen=chosen, others=others) if others else None


def off_path_message(
    env: BuildEnvironment,
    text: str,
    here: Context,
    file: PathReference,
    members: Members | None = None,
    readings: Iterable[tuple[str, bool]] | None = None,
    *,
    superclass: bool = False,
) -> str | None:
    """Return the message of a ``mat.off_path`` warning for a name, or `None`.

    Parameters
    ----------
    env : BuildEnvironment
        The environment.
    text : str
        The name as written, which finds nothing.
    here : Context
        Where it stands.
    file : PathReference
        The file in whose text it stands.
    members : callable, optional
        As for `resolution.resolve`.
    readings : iterable of (str, bool), optional
        The names the text was looked up as, each with whether letter case was
        left out of account. The text alone without it.
    superclass : bool, optional
        Whether the name is one after ``<``, which finds a class only and no
        member; ``members`` and ``readings`` play no part then.

    Returns
    -------
    str or None
        `None` when no off-path file has the name, or adding its folder would
        not make the name find it.
    """
    project = of(env)
    table = project.index.names(project.file_types)
    if superclass:
        result = off_path_class(table, text, here)
    else:
        tries = ((text, False),) if readings is None else readings
        results = (off_path(table, name, here, members, fold=f) for name, f in tries)
        result = next(filter(None, results), None)
    if result is None:
        return None
    return _OFF_PATH.format(
        name=text,
        file=file,
        found=_texts(each.reference for each in result.found),
        key=project.index.changes_key(file) or file,
        folder=result.found[0].entry.folder,
        end=_ENDS[result.end],
        setting=CHANGES_SETTING,
    )


# --- What finds nothing -----------------------------------------------------


def sidecar_path(
    text: str, current_folder: PathReference, paths: Collection[str]
) -> str | None:
    """Return the path of the sidecar doc that a text without its start names.

    Parameters
    ----------
    text : str
        The text as written.
    current_folder : PathReference
        The project root or a folder.
    paths : collection of str
        The paths of the sidecar docs, from the project root.

    Returns
    -------
    str or None
        The path from the current folder, else the path from the root;
        `None` when neither is one of ``paths`` or the text is a path.
    """
    if is_path(text):
        return None
    if current_folder != ROOT and f"{current_folder}{text}" in paths:
        return f"./{text}"
    return f"/{text}" if f"/{text}" in paths else None


_NO_FILE = (
    "{name!r} finds nothing: it is a path, and the project has no such file; write "
    "the path of a file of the project, or a MATLAB name for an object without a file"
)
_NO_FOLDER = (
    "{name!r} finds nothing: the project has no folder of this path with a file or "
    "a sidecar doc in or below it"
)
_NO_ROOT = (
    "{name!r} finds nothing: matlab_src_code_project_root is not set, so the "
    "project has no files"
)
_UNDECLARED = "{name!r} finds nothing: {file} has no member {key}"
_IN_CONTENT = (
    "; to describe a member that the file does not declare, write {key} in the "
    "content of its class"
)
_BY_REFERENCE = (
    "; to describe it as an object without a file, give the directive "
    ":reference: {name}"
)


def _has_files(project: Project, folder: Path) -> bool:
    """Whether a folder directly has a project file; `False` if it is unreadable."""
    try:
        names = os.listdir(folder)
    except OSError:
        return False
    return any(project.file_types.for_file(name) for name in names)


def _can_list(project: Project, root: Path, folder: PathReference) -> bool:
    """Whether the files of a folder on disk can be in the project.

    Those of a folder outside the root, below a link to a folder that contains
    it, or with a name the walk refuses cannot.
    """
    here = root
    for name in folder.folders:
        above, here = here, here / name
        if (
            name.startswith(".")
            or project.file_types.for_file(name) is not None
            or is_within(above, here)
        ):
            return False
    return is_within(here, root)


def _left_out(project: Project, text: str, here: Context) -> str | None:
    """Return the message for what is on disk and not in the project.

    A file, or a folder that has a project file: one the patterns exclude, or
    one that no listed folder brings.
    """
    root = project.settings.root
    path = resolve_relative(text, here.folder or ROOT)
    syntax = project.file_types.syntax()
    reference = None if path is None else parse_reference(path, syntax)
    if root is None or reference is None or reference.member is not None:
        return None
    found = Disk(root).locate(reference)
    if not found.exists or found.other_case is not None:
        return None
    if reference.is_folder and not _has_files(project, found.path):
        return None
    if not _can_list(project, root, reference.folder):
        return None
    selection = project.index.selection()
    if selection.excludes(reference):
        return (
            f"{text!r} names {reference}, which matlab_src_exclude_patterns leaves "
            "out of the project"
        )
    folder = bringing_folder(reference)
    if selection.brings(reference.folder) or folder.folders[-1:] == ("resources",):
        return None
    return (
        f"{text!r} names {reference}, which no listed folder brings; add '{folder}' "
        f"to {SEARCH_PATH_SETTING} or {OFF_PATH_SETTING}"
    )


def _no_member(text: str, found: Found) -> str:
    """Return the message for a text that names a member its file does not have."""
    file, key = found.entry.reference, found.member or ""
    message = _UNDECLARED.format(name=text, file=file, key=key)
    object_type = found.entry.object_type
    if object_type is not None and object_type.has_members:
        message += _IN_CONTENT.format(key=key)
    return message


def name_of_declared(env: BuildEnvironment, found: Found, here: Context) -> str:
    """Return how a page names an inherited member by the class that declares it.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    found : Found
        The inherited member, with its `Found.inherited`.
    here : Context
        Where the name is written.

    Returns
    -------
    str
        The MATLAB name, ``Tank.drain``, when it finds that member there; else its
        path.
    """
    index = of(env).index
    declared = cast(InheritedMember, found.inherited).declared
    file, key = cast(tuple[PathReference, str], index.member_of(declared))
    owner = index.files[file]
    # A superclass is found by its MATLAB name, so it has one.
    name = member_name(cast(str, owner.matlab_name), key, owner.member_separator)
    by_name = _object_of(look_up(env, name, here))
    finds = by_name is not None and by_name.reference == declared
    return name if finds else str(declared)


def _object_of(result: Found | NotFound) -> Found | None:
    """Return the object that a text finds, also one of a type not accepted."""
    return result.other if isinstance(result, NotFound) else result


def _near_message(
    env: BuildEnvironment, text: str, here: Context, *, declared: bool = False
) -> str | None:
    """Return the message of a near miss that has something to write, or `None`.

    A member that its file does not have is nothing to write: a directive
    refuses it. When there is nothing else, the message says so.
    """
    project = of(env)
    table = project.index.names(project.file_types)
    near = near_miss(table, text, here)
    if near is None or not near.instead:
        return None
    finds = {each: look_up(env, each, here) for each in near.instead}
    lacking = {
        each: found.lacking
        for each, found in finds.items()
        if isinstance(found, NotFound) and found.lacking is not None
    }
    members = members_of(env)
    instead = tuple(
        name_of_declared(env, found, here)
        if declared
        and (found := _object_of(result)) is not None
        and found.inherited is not None
        else name_first(table, each, here, members)
        for each, result in finds.items()
        if each not in lacking
    )
    if instead:
        return replace(near, instead=instead).message
    return _no_member(text, lacking[near.instead[0]])


def hint(
    env: BuildEnvironment, text: str, here: Context, *, declared: bool = False
) -> str | None:
    """Return what to write for a directive's name that finds nothing.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    text : str
        The name, which `resolution.resolve` does not find.
    here : Context
        Where the directive stands.
    declared : bool
        The directive takes a member by the class that declares it only, as an
        auto directive does: write that one for an inherited member.

    Returns
    -------
    str or None
        The message of a ``mat.not_found`` warning, for a near miss of an
        object of the project and for a path on disk that the patterns or the
        listed folders leave out; `None` for any other name. A near miss of a
        member that its file does not have is told that.
    """
    return _near_message(env, text, here, declared=declared) or _left_out(
        of(env), text, here
    )


def refusal(env: BuildEnvironment, text: str, here: Context) -> str | None:
    """Return why a directive's name that finds nothing is refused.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    text : str
        The name, which `resolution.resolve` does not find.
    here : Context
        Where the directive stands.

    Returns
    -------
    str or None
        The message of a ``mat.not_found`` warning, for a path and for a near
        miss of `resolution.near_miss`. `None` for any other name, which is
        that of an object without a file.
    """
    if message := hint(env, text, here):
        return message
    project = of(env)
    near = near_miss(project.index.names(project.file_types), text, here)
    if near is None and is_path(text):
        unset = project.settings.root is None
        return (_NO_ROOT if unset else _NO_FILE).format(name=text)
    return None if near is None else near.message


def undeclared(env: BuildEnvironment, text: str, here: Context, found: Found) -> str:
    """Return why a name of a member that its file does not have is refused.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    text : str
        The name.
    here : Context
        Where the directive stands.
    found : Found
        The member that the name gives and its file does not have:
        `resolution.NotFound.lacking`.

    Returns
    -------
    str
        The message of a ``mat.not_found`` warning.
    """
    if message := _near_message(env, text, here):
        # f.m, which could be the member m of f.
        return message
    message = _no_member(text, found)
    entry = found.entry
    has_members = entry.object_type is not None and entry.object_type.has_members
    if not has_members and entry.matlab_name is not None and not is_path(text):
        # Such as a field of the structure that a function returns.
        key = found.member or ""
        name = member_name(entry.matlab_name, key, entry.member_separator)
        message += _BY_REFERENCE.format(name=name)
    return message


# --- The signature ----------------------------------------------------------

_NAME_AND_REST = re.compile(r"(?P<name>[^(]*?)\s*(?P<rest>(?:\(.*|->.*)?)", re.DOTALL)
_ARROW = "->"


_TRANSPOSED = re.compile(r"[\w)\]}.'\"]")
"""What a ``'`` that is MATLAB's transpose follows, and not a text's opening quote."""


def _pieces(text: str) -> Iterator[tuple[int, str]]:
    """Yield the index and the text of each piece: a MATLAB text or a character.

    A MATLAB text is ``"..."`` or ``'...'`` with its quote doubled inside, so a
    bracket or a comma in it is no piece. A ``'`` after a name, a closing
    bracket, ``.``, ``'`` or the closing quote of a text is the transpose. A
    text that does not close runs to the end.
    """
    index = 0
    while index < len(text):
        character = text[index]
        end = index + 1
        if character == '"' or (
            character == "'" and not _TRANSPOSED.match(text, max(index - 1, 0), index)
        ):
            close = text.find(character, end)
            while close != -1 and text.startswith(character, close + 1):
                close = text.find(character, close + 2)
            end = len(text) if close == -1 else close + 1
        yield index, text[index:end]
        index = end


def _closing(text: str) -> int | None:
    """Return the index of the ``)`` that closes the ``(`` ``text`` starts with."""
    depth = 0
    for index, piece in _pieces(text):
        if piece == "(":
            depth += 1
        elif piece == ")":
            depth -= 1
            if not depth:
                return index
    return None


@dataclass(frozen=True)
class SplitSignature:
    """A signature in its parts, as a ``function`` line has them.

    Attributes
    ----------
    name : str
        The path or the name, as written.
    arguments : str or None
        The text in the parentheses; `None` without them.
    outputs : str or None
        The outputs, as `read_outputs` gives them, so ``""`` for ``[]``; `None`
        for a signature without an ``=``.
    arrow : str or None
        The text after a ``->``, which MATLAB does not have; `None` without one.
    """

    name: str
    arguments: str | None = None
    outputs: str | None = None
    arrow: str | None = None


_BEFORE_NAME = re.compile(r"(?P<outputs>\[[^\]=]*\]|[^\W\d]\w*)\s*=(?!=)\s*(?=\S)")
_OUTPUT = re.compile(r"[^\W\d]\w*")
_IN_BRACKETS = re.compile(rf"{_OUTPUT.pattern}|~|\.\.\.")


def read_outputs(text: str) -> str | None:
    """Return outputs as MATLAB's ``help`` shows those of a ``function`` line.

    Parameters
    ----------
    text : str
        A name, or several between ``[`` and ``]`` with commas or spaces
        between them. Several names without the brackets are taken too. ``~``
        and ``...`` count only between them, as ``~`` does in MATLAB code that
        calls a function.

    Returns
    -------
    str or None
        ``r``, ``[r]`` or ``[total, count]``, and ``""`` for ``[]``. `None` for
        a text of another form.
    """
    text = text.strip()
    inside = text[1:-1] if text.startswith("[") and text.endswith("]") else None
    names = [name for name in re.split(r"[,\s]+", inside or "") if name]
    if inside is None:
        names = [name.strip() for name in text.split(",")]
    form = _OUTPUT if inside is None else _IN_BRACKETS
    if not all(map(form.fullmatch, names)):
        return None
    joined = ", ".join(names)
    return f"[{joined}]" if len(names) > 1 or (inside is not None and names) else joined


def split_signature(sig: str, syntax: ReferenceSyntax) -> SplitSignature | None:
    """Split a signature: ``[total, count] = name(arguments)``.

    Parameters
    ----------
    sig : str
        Optionally the outputs and ``=``, then a path or a MATLAB name, then
        optionally ``(arguments)``, whose parentheses pair up.
    syntax : ReferenceSyntax
        The reference syntax of the project's file types, which says where a
        path ends.

    Returns
    -------
    SplitSignature or None
        The parts. `None` for a text of another form.
    """
    return _split_whole(sig.strip(), syntax, None)


def _split_whole(
    sig: str, syntax: ReferenceSyntax, reference: str | None
) -> SplitSignature | None:
    """Split a signature, whose name may be a given text, whatever that holds."""
    split = _split_named(sig, syntax, reference)
    before = _BEFORE_NAME.match(sig)
    if before is None or (split is not None and split.name == reference):
        return split
    outputs = read_outputs(before["outputs"])
    split = _split_named(sig[before.end() :], syntax, reference)
    if outputs is None or split is None:
        return None
    return replace(split, outputs=outputs)


def _split_named(
    sig: str, syntax: ReferenceSyntax, reference: str | None
) -> SplitSignature | None:
    """Split a signature without outputs."""
    if reference and sig.startswith(reference):
        ending = _split_rest(sig[len(reference) :])
        if ending is not None:
            return SplitSignature(reference, ending[0], None, ending[1])
    split = split_path(sig, syntax) if is_path(sig) else None
    if split is None and is_path(sig) and sig.endswith("/"):
        split = sig, ""
    if split is None:
        parts = _NAME_AND_REST.fullmatch(sig)
        if parts is None or not parts["name"]:
            return None
        split = parts["name"], parts["rest"]
    name, rest = split
    ending = _split_rest(rest)
    return None if ending is None else SplitSignature(name, ending[0], None, ending[1])


def _split_rest(rest: str) -> tuple[str | None, str | None] | None:
    """Split what follows the name: the arguments, and the text after ``->``."""
    rest = rest.strip()
    arguments = None
    if rest.startswith("("):
        end = _closing(rest)
        if end is None:
            return None
        arguments, rest = rest[1:end], rest[end + 1 :].strip()
    if not rest:
        return arguments, None
    if not rest.startswith(_ARROW):
        return None
    return arguments, rest[len(_ARROW) :].strip()


_OUTPUTS_LEFT = re.compile(r"[\[\]=]")
"""What only outputs that cannot be read leave in a name: ``[a, b] f``.

A name that a file or a member has may hold them.
"""
_NO_ARROW = "{sig!r} has a '->', which is no MATLAB; the text after it is left out."
_OUTPUTS_FIRST = " Write the outputs as the function line has them: {written}"
_NO_OUTPUTS = "{sig!r}: only a function or a method has outputs; write the name alone"
_VALUE = ", and a value with :annotation:"


def signature_problem(split: SplitSignature, object_type: ObjectType) -> str | None:
    """Return why a part of a signature is not shown, or `None`.

    Parameters
    ----------
    split : SplitSignature
        The signature that a person wrote.
    object_type : ObjectType
        The type of the object that is described.

    Returns
    -------
    str or None
        The message of a ``mat.directive`` warning, for a ``->`` and for the
        outputs of an object that has none.
    """
    arguments = "" if split.arguments is None else f"({split.arguments})"
    call = f"{split.name}{arguments}"
    sig = call if split.outputs is None else f"{split.outputs or '[]'} = {call}"
    if split.arrow is not None:
        sig += f" -> {split.arrow}"
    if split.outputs is not None and not object_type.parentheses:
        message = _NO_OUTPUTS.format(sig=sig)
        return message + _VALUE if object_type == ATTRIBUTE else message
    if split.arrow is None:
        return None
    message = _NO_ARROW.format(sig=sig)
    outputs = read_outputs(split.arrow)
    if outputs and split.outputs is None and object_type.parentheses:
        message += _OUTPUTS_FIRST.format(written=f"{outputs} = {call}")
    return message


_CLOSES = {"(": ")", "[": "]", "{": "}"}
_VALUE_NEXT = re.compile(r"(?:[=+\-*/\\^<>&|:]|\S\s*~|@\([^()]*\))\s*\Z")
"""The end of an argument that a value must follow: ``x=``, ``f=@(t)``.

A ``~`` alone is an input that is not used, and no operator.
"""


def _parts(text: str) -> Iterator[str]:
    """Yield the parts of an argument list: ``,``, ``[``, ``]`` and the arguments.

    A comma or a bracket is a part of its own only outside the MATLAB texts and
    the ``()``, ``{}`` and ``[]`` of a value. A ``[`` starts a value where the
    argument before it needs one, as in ``x=[1,2]``; any other marks what
    follows as optional.
    """
    argument = ""
    closes: list[str] = []  # the brackets of a value that are open
    for _index, piece in _pieces(text):
        if closes:
            if piece == closes[-1]:
                closes.pop()
            elif piece in _CLOSES:
                closes.append(_CLOSES[piece])
        elif piece in {",", "]"} or (piece == "[" and not _VALUE_NEXT.search(argument)):
            yield argument
            yield piece
            argument = ""
            continue
        elif piece in _CLOSES:
            closes.append(_CLOSES[piece])
        argument += piece
    yield argument


def _code(node: type[nodes.TextElement], text: str) -> nodes.TextElement:
    """Return a node with MATLAB code, whose quotes Sphinx leaves as written."""
    return node(text, text, support_smartquotes=False)


def _arguments(signode: desc_signature, arguments: str) -> None:
    """Add a parameter list; ``[...]`` marks optional arguments.

    A ``]`` without its ``[`` is left out, and an open ``[`` ends with the list.
    """
    parameters = addnodes.desc_parameterlist()
    stack: list[Element] = [parameters]
    for part in _parts(arguments):
        if part == "[":
            optional = addnodes.desc_optional()
            stack[-1] += optional
            stack.append(optional)
        elif part == "]":
            stack[1:] = stack[1:-1]
        elif part != "," and part.strip():
            stack[-1] += _code(addnodes.desc_parameter, part.strip())
    signode += parameters


def _outputs(signode: desc_signature, outputs: str) -> None:
    """Add ``[total, count] = ``, as a ``function`` line has it before the name."""
    signode += _code(addnodes.desc_type, outputs)
    signode += addnodes.desc_sig_space()
    signode += addnodes.desc_sig_operator("", "=")
    signode += addnodes.desc_sig_space()


# --- The object of a directive ----------------------------------------------


@dataclass(frozen=True)
class _Owner:
    """The object whose content a member directive stands in."""

    reference: PathReference
    matlab_name: str | None
    separator: str


@dataclass(frozen=True)
class _Object:
    reference: PathReference
    matlab_name: str | None
    owner: _Owner | None = None
    """The owner whose content the directive stands in, for a member of it."""
    key: str | None = None
    """The member key, for a member of `owner`."""
    addressed: bool = True
    """Whether its description has an address: not that of the inherited one of a
    property and a method of one name whose path is the other's."""


_NO_OWNER = _Owner(ROOT, None, "")
"""The owner in the content of a refused class: a member there names nothing."""


def _separator(reference: PathReference, file_types: FileTypes) -> str:
    """Return the member separator of a file; ``.`` for a file of no file type."""
    file_type = file_types.for_file(reference.file or "")
    return file_type.member_separator if file_type is not None else "."


_NO_PATH = (
    "{name!r} names no object of the project and cannot be the path of one; write "
    "a MATLAB name or a path such as /tools/f.m"
)
_OUTPUTS_FORM = ", with outputs as in r = f(x) or [a, b] = f(x)"
_NO_MEMBER = (
    "{name!r} is no member of {owner}, in whose content it stands; write one of its "
    "members"
)
# The object types that a directive takes for one another: a method and a static
# method, a script and data.
_TAKEN_AS: dict[ObjectType, ObjectType] = {STATIC_METHOD: METHOD, DATA: SCRIPT}
_OTHER_TYPE = (
    "mat:{directive} cannot document {reference}, whose object type is {label}, "
    "not {labels}"
)
_OTHER_TYPE_ADVICE = "; for the member {key} of {owner}, write {write}"


def _taken_types(object_type: ObjectType) -> tuple[ObjectType, ...]:
    """Return the object types that a directive of this type describes.

    Parameters
    ----------
    object_type : ObjectType
        The object type of the directive.

    Returns
    -------
    tuple of ObjectType
        The type itself first, then those that it takes for one another: a
        method and a static method, a script and data.
    """
    taken = _TAKEN_AS.get(object_type, object_type)
    others = (each for each, taken_as in _TAKEN_AS.items() if taken_as == taken)
    return tuple(dict.fromkeys((object_type, taken, *others)))


def _other_type(
    directive: ObjectType, reference: PathReference, found: ObjectType
) -> str:
    """Return the message for a directive that finds another object type.

    Parameters
    ----------
    directive : ObjectType
        The object type of the directive.
    reference : PathReference
        The object found.
    found : ObjectType
        Its object type.

    Returns
    -------
    str
        ``mat:<directive> cannot document <reference>, whose object type is
        <label>, not <labels>``, the labels of `_taken_types`.
    """
    labels = " or ".join(each.label for each in _taken_types(directive))
    return _OTHER_TYPE.format(
        directive=directive.name, reference=reference, label=found.label, labels=labels
    )


def _member_type(env: BuildEnvironment, reference: PathReference) -> ObjectType | None:
    """Return the object type of a member that `find_member` finds.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    reference : PathReference
        A member reference.

    Returns
    -------
    ObjectType or None
        `None` for a member that no file declares, and for one whose type is
        not known.
    """
    member = find_member(env, reference)
    return None if member is None else member.object_type


def _type_advice(
    env: BuildEnvironment, directive: ObjectType, text: str, here: Context
) -> str:
    """Return what to write for the member that an object of another type hides.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    directive : ObjectType
        The object type of the directive.
    text : str
        Its argument, which found an object of another object type.
    here : Context
        Where the text stands.

    Returns
    -------
    str
        ``; for the member <key> of <class>, write <text>``, when the text
        before the last dot finds a class with a member of the key after it,
        of an object type that the directive takes (`_taken_types`). A name
        without a dot stands for the current namespace, then the name. Such as
        ``/Cls.m.f`` for the constant ``f`` of the class ``Cls`` beside a
        function ``f`` of the namespace ``Cls``. An inherited member whose
        path under the class is another member's is named by the class that
        declares it, as `name_of_declared` names it where the text stands.
        ``""`` for a path, and when there is none.
    """
    owner_text, dot, key = text.rpartition(".")
    if is_path(text) or not (dot or here.namespace):
        return ""
    # The current namespace, written in full; the name is still read from here.
    at = here
    if not dot:
        owner_text, at = here.namespace or "", replace(here, namespace=None)
    owner = _object_of(look_up(env, owner_text, at))
    entry = None if owner is None or owner.member is not None else owner.entry
    if (
        entry is None
        or entry.object_type is None
        or not entry.object_type.has_members
        or not entry.member_separator
    ):
        return ""
    project = of(env)
    table = project.index.names(project.file_types)
    known = members_of(env)(entry.reference)
    member = member_found(table, entry, key, known, method=directive != ATTRIBUTE)
    found_type = _member_type(env, member.reference)
    if found_type is None or found_type not in _taken_types(directive):
        return ""
    # A path finds its member from anywhere; name_of_declared gives a name
    # only when it finds the member.
    write = str(member.reference)
    if member.inherited is not None and member.inherited.beside:
        write = name_of_declared(env, member, here)
    return _OTHER_TYPE_ADVICE.format(key=key, owner=entry.matlab_name, write=write)


_LEADING_DOT = (
    "{name!r} is no reference: a leading dot is not supported; write the MATLAB "
    "name, or a path from the current folder that starts with ./"
)


def _outputs_left(name: str) -> bool:
    """Whether outputs that cannot be read stand before a MATLAB name."""
    return (
        not is_path(name) and _OUTPUTS_LEFT.search(name.partition("(")[0]) is not None
    )


def is_readable(name: str, syntax: ReferenceSyntax) -> bool:
    """Whether an argument without its signature can be a name or a path.

    Parameters
    ----------
    name : str
        `SplitSignature.name`.
    syntax : ReferenceSyntax
        The reference syntax of the project's file types.

    Returns
    -------
    bool
        `False` for a signature that cannot be read, such as ``f(x``, and for
        outputs that cannot, such as those of ``[a, b] f(x)``.
    """
    return split_signature(name, syntax) is not None and not _outputs_left(name)


def no_path(name: str, object_types: Collection[ObjectType]) -> str:
    """Return the ``mat.directive`` warning of a text that is no name and no path.

    Parameters
    ----------
    name : str
        A signature, a ``:reference:`` or a member key, as written.
    object_types : collection of ObjectType
        The object types that the directive describes.

    Returns
    -------
    str
        The message. When the text has an ``=`` or outputs that cannot be read,
        it says how outputs are written, or the value of a property.
    """
    message = _NO_PATH.format(name=name)
    if not _outputs_left(name):
        return message
    if any(object_type.parentheses for object_type in object_types):
        return message + _OUTPUTS_FORM
    return message + _VALUE if ATTRIBUTE in object_types else message


def _warn_at(subtype: str, message: str, location: tuple[str | None, int | None]):
    warn(warning_at(subtype, message, *location))


def _restore(values: dict[str, Any], saved: Mapping[str, Any]) -> None:
    for key, value in saved.items():
        if value is None:
            values.pop(key, None)
        else:
            values[key] = value


class _Description(ObjectDescription[tuple[PathReference, str]]):
    """What the object directives and the folder directives share."""

    #: What the content changes for itself only, of `env.ref_context`.
    _restored: ClassVar[tuple[str, ...]] = (
        _FILE,
        _CLASS,
        _OWNER,
        _CURRENT_FOLDER,
        _NAMESPACE,
    )

    def _project(self) -> Project:
        return of(self.env)

    def _type(self) -> ObjectType:
        return _domain(self.env).mat_types[self.objtype]

    def _location(self) -> tuple[str | None, int | None]:
        return self.get_source_info()

    def _note(self, described: Described, signode: desc_signature, entry: str) -> None:
        """Note a description; on the first of the page, its anchor and entry."""
        written = self.env.temp_data.get(_WRITTEN_AT) or self._location()
        source, line = written
        path = source_file(source) or Path(self.env.doc2path(self.env.docname))
        described = replace(described, path=path, line=line)
        if not self._project().records.note_described(described):
            return
        signode["ids"].append(described.anchor)
        self.state.document.note_explicit_target(signode)
        if entry:
            self.indexnode["entries"].append(
                ("single", entry, described.anchor, "", None)
            )

    def transform_content(self, content_node: addnodes.desc_content) -> None:
        """Give each node of a field without a place the place of its field.

        Sphinx's field transform, which runs next, moves the inline nodes of
        each field into nodes it makes without a line; so a problem docutils
        finds later in them, such as an unknown target, keeps the line of its
        own field (CHF-29).
        """
        super().transform_content(content_node)
        for field in content_node.findall(nodes.field):
            for node in field.findall(Element):
                if node.source is None:
                    node.source = field.source
                if node.line is None:
                    node.line = field.line

    def before_content(self) -> None:
        """Let the content stand in the file, and the class, of the object.

        An object without a file has none: its content stands where the
        directive does. That of a folder or a namespace stands on the page.
        """
        context = self.env.ref_context
        self._outer = {key: context.get(key) for key in self._restored}
        if self.names:
            reference = self.names[0][0]
            if reference.is_folder or reference.namespace:
                context[_FILE] = None
            elif reference.name is None:
                context[_FILE] = _file_of(reference, self._project().index)

    def after_content(self) -> None:
        """Bring back what the text around the directive stood in."""
        _restore(self.env.ref_context, self._outer)


def _quiet(made: Node, innernode: type[TextlikeNode]) -> Node:
    """Mark the cross-references of a type as quiet: finding nothing is silent."""
    if innernode is addnodes.literal_emphasis:
        for xref in made.findall(pending_xref):
            xref[_QUIET] = True
    return made


class _MatTypedField(TypedField):
    """A typed field whose types are quiet lookups."""

    def make_xref(  # noqa: PLR0913, PLR0917 - Sphinx's Field.make_xref
        self,
        rolename: str,
        domain: str,
        target: str,
        innernode: type[TextlikeNode] = addnodes.literal_emphasis,
        contnode: Node | None = None,
        env: BuildEnvironment | None = None,
        inliner: Inliner | None = None,
        location: Element | None = None,
    ) -> Node:
        """Make the cross-reference, and mark a type as quiet."""
        return _quiet(
            super().make_xref(
                rolename, domain, target, innernode, contnode, env, inliner, location
            ),
            innernode,
        )


class _MatTypeField(Field):
    """A field whose body is a type, a quiet lookup: the return type."""

    def make_xref(  # noqa: PLR0913, PLR0917 - Sphinx's Field.make_xref
        self,
        rolename: str,
        domain: str,
        target: str,
        innernode: type[TextlikeNode] = addnodes.literal_emphasis,
        contnode: Node | None = None,
        env: BuildEnvironment | None = None,
        inliner: Inliner | None = None,
        location: Element | None = None,
    ) -> Node:
        """Make the cross-reference, and mark the type as quiet."""
        return _quiet(
            super().make_xref(
                rolename, domain, target, innernode, contnode, env, inliner, location
            ),
            innernode,
        )


class ObjectDirective(_Description):
    """The directive that describes one object, by hand or by a documenter."""

    flags: ClassVar[tuple[str, ...]] = ()

    option_spec: ClassVar[OptionSpec] = {
        **ObjectDescription.option_spec,
        "annotation": directives.unchanged,
        "reference": directives.unchanged,
    }

    doc_field_types: list[Field] = [  # noqa: RUF012 - Sphinx declares a list
        _MatTypedField(
            "parameter",
            label=_("Parameters"),
            names=(
                "param",
                "parameter",
                "arg",
                "argument",
                "keyword",
                "kwarg",
                "kwparam",
            ),
            typerolename=ANY_ROLE,
            typenames=("paramtype", "type"),
            can_collapse=True,
        ),
        _MatTypedField(
            "variable",
            label=_("Variables"),
            rolename=ANY_ROLE,
            names=("var", "ivar", "cvar"),
            typerolename=ANY_ROLE,
            typenames=("vartype",),
            can_collapse=True,
        ),
        GroupedField(
            "exceptions",
            label=_("Raises"),
            rolename="class",
            names=("raises", "raise", "exception", "except"),
            can_collapse=True,
        ),
        Field(
            "returnvalue",
            label=_("Returns"),
            has_arg=False,
            names=("returns", "return"),
        ),
        _MatTypeField(
            "returntype",
            label=_("Return type"),
            has_arg=False,
            names=("rtype",),
            bodyrolename=ANY_ROLE,
        ),
    ]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Give a subclass one flag option for each name of its `flags`."""
        super().__init_subclass__(**kwargs)
        cls.option_spec = {
            **cls.option_spec,
            **dict.fromkeys(cls.flags, directives.flag),
        }

    def handle_signature(
        self, sig: str, signode: desc_signature
    ) -> tuple[PathReference, str]:
        """Show the signature, and decide the object's reference and name."""
        syntax = self._project().file_types.syntax()
        given = self.options.get("reference")
        signature = _split_whole(
            unicodedata.normalize("NFC", sig.strip()),
            syntax,
            None if given is None else unicodedata.normalize("NFC", given),
        )
        if signature is None:
            _warn_at(
                "directive", no_path(sig.strip(), (self._type(),)), self._location()
            )
            raise ValueError(sig)
        object_type = self._type()
        problem = signature_problem(signature, object_type)
        if signature.outputs is not None and not object_type.parentheses:
            # Such as ``level = 1`` for a property: what follows is no name.
            self._refuse(sig, problem, "directive")
        found = self._object(signature)
        if problem:
            _warn_at("directive", problem, self._location())
        words = [flag for flag in self.flags if flag in self.options]
        if object_type.prefix:
            words.append(object_type.prefix)
        if words:
            text = "".join(f"{word} " for word in words)
            signode += addnodes.desc_annotation(text, text)
        if signature.outputs:
            _outputs(signode, signature.outputs)
        before, shown = self._shown(found)
        if before:
            signode += addnodes.desc_addname(before, before)
        signode += addnodes.desc_name(shown, shown)
        if signature.arguments is not None:
            _arguments(signode, signature.arguments)
        elif object_type.parentheses:
            signode += addnodes.desc_parameterlist()
        if annotation := self.options.get("annotation"):
            signode += addnodes.desc_annotation(f" {annotation}", f" {annotation}")
        self._found = getattr(self, "_found", {})
        self._found[found.reference] = found
        return found.reference, shown

    def _shown(self, found: _Object) -> tuple[str, str]:
        """Return what stands before the name, and the name."""
        reference, name = found.reference, found.matlab_name
        if found.owner is not None and found.key is not None:
            return "", found.key
        if name is None:
            before = str(reference.folder)
            shown = str(reference)[len(before) :]
        elif reference.member is None:
            dot = name.rfind(".") + 1
            before, shown = name[:dot], name[dot:]
        else:
            key = reference.member
            before = name[: -len(key)] if name.endswith(key) else ""
            shown = key if before else name
        if not self.env.config.matlab_add_namespace_names:
            before = ""
        return before, shown

    def _object(self, signature: SplitSignature) -> _Object:
        """Return the object of a signature; `ValueError` when there is none."""
        owner: _Owner | None = self.env.ref_context.get(_OWNER)
        given = self.options.get("reference")
        if given is not None:
            reference = self._given_reference(given.strip())
            if owner == _NO_OWNER and self._of_refused(reference):
                raise ValueError(signature.name)
            name = None if is_path(signature.name) else signature.name
            member = self._project().index.member_of(reference)
            if owner is None or owner == _NO_OWNER or member is None:
                return _Object(reference, reference.name or name)
            return _Object(reference, name, owner, member[1])
        if owner == _NO_OWNER:
            # The refused class has the one warning.
            raise ValueError(signature.name)
        if owner is not None:
            return self._member(signature, owner)
        return self._looked_up(signature)

    def _of_refused(self, reference: PathReference) -> bool:
        """Whether a ``:reference:`` is that of a member of the refused class.

        One is, when it was written by hand. An auto directive writes one for
        what it found itself, also in the content of a refused class.
        """
        if reference.member is None and not self._type().member:
            return False
        by_hand = self.env.temp_data.get(_WRITTEN_AT) is None
        return by_hand or not has_member(self.env, reference)

    def _refuse(
        self, name: str, message: str | None = None, subtype: str = "not_found"
    ) -> NoReturn:
        """Warn that a name names no object, and describe nothing."""
        if message is None:
            subtype, message = "directive", no_path(name, (self._type(),))
        _warn_at(subtype, message, self._location())
        raise ValueError(name)

    def _here(self) -> Context:
        """Return where the name stands; it accepts what a file type declares."""
        return self._stands()[0]

    def _stands(self) -> tuple[Context, PathReference | None]:
        """Return where the name stands, and the file in whose text it does."""
        project = self._project()
        return _context(
            self.env.ref_context,
            self._location()[0],
            project.index,
            project.file_types.syntax(),
            accepts=self._accepts(),
        )

    def _accepts(self) -> frozenset[ObjectType]:
        """Return what a name may find: what the project's file types declare.

        For ``mat:attribute`` no method, so that of a property and a method
        file of one name it finds the property.
        """
        accepts = frozenset(self._project().file_types.object_types())
        if self._type() == ATTRIBUTE:
            return accepts - {METHOD, STATIC_METHOD}
        return accepts

    def _given_reference(self, given: str) -> PathReference:
        syntax = self._project().file_types.syntax()
        reference = parse_reference(given, syntax) or name_reference(given)
        if reference is None:
            self._refuse(given)
        return reference

    def _member(self, signature: SplitSignature, owner: _Owner) -> _Object:
        """Return a member of the class in whose content the directive stands."""
        project = self._project()
        syntax = project.file_types.syntax()
        if owner.reference in project.index.files:
            load(self.env, owner.reference)
        text = key = signature.name
        if is_path(text):
            project.records.note_lookup(self.env.docname)
            found = self._member_at(text, owner)
            if found is None:
                self._refuse_member(text, owner)
            self._check_type(found[0], self._member_type(found[0]))
            return self._member_of(owner, *found)
        if owner.matlab_name is not None:
            name = f"{owner.matlab_name}{owner.separator}"
            namespace = self.env.ref_context.get(_NAMESPACE) or ""
            starts = (name, name.removeprefix(f"{namespace}."))
            start = next((each for each in starts if key.startswith(each)), "")
            key = key.removeprefix(start)
        if not is_member_key(key):
            self._refuse_member(text, owner)
        reference = owner.reference.with_member(key, owner.separator)
        shown = str(reference)
        written = parse_reference(f"/{text}", syntax)
        if (
            # No page could write it.
            reference != (parse_reference(shown, syntax) or name_reference(shown))
            # A file's name with its extension, or a signature that cannot be read,
            # and no key that the file has.
            or (
                (
                    (written is not None and written.file is not None)
                    or _OUTPUTS_LEFT.search(key)
                )
                and not has_member(self.env, reference)
            )
        ):
            self._refuse_member(text, owner)
        known = (
            members_of(self.env)(owner.reference)
            if owner.reference in project.index.files
            else None
        )
        table = project.index.names(project.file_types)
        entry = table.by_reference(owner.reference)
        if entry is None or not entry.member_separator:
            return self._member_of(owner, reference, key)
        method = self._type() != ATTRIBUTE
        found = member_found(table, entry, key, known, method=method)
        self._check_type(found.reference, self._member_type(found.reference))
        if found.inherited is not None and found.inherited.beside:
            described = self._member_of(owner, reference, key)
            return replace(described, addressed=False)
        return self._member_of(owner, found.reference, key)

    def _member_at(self, text: str, owner: _Owner) -> tuple[PathReference, str] | None:
        """Return the reference and the key of the member of the owner at a path.

        `None` for a path that names something else.

        The file of the owner need not have it.
        """
        project = self._project()
        path = resolve_relative(text, self._here().folder or ROOT)
        syntax = project.file_types.syntax()
        reference = None if path is None else parse_reference(path, syntax)
        if reference is None:
            return None
        reference = project.index.names(project.file_types).meant(reference)
        named = project.index.member_of(reference)
        if named is None or named[0] != owner.reference:
            return None
        return reference, named[1]

    def _refuse_member(self, text: str, owner: _Owner) -> NoReturn:
        """Warn that a text names no member of the owner, and say what to write.

        The files that decide it are noted for the page.
        """
        project = self._project()
        project.records.note_lookup(self.env.docname)
        table, here = project.index.names(project.file_types), self._here()
        members = members_of(self.env)
        message = _NO_MEMBER.format(name=text, owner=owner.reference)
        found = look_up(self.env, text, here)
        instead: tuple[str, ...] = ()
        if isinstance(found, Found):
            instead = (str(found.reference),)
        elif near := near_miss(table, text, here):
            instead = near.instead
        own = [each for each in instead if self._member_at(each, owner) is not None]
        # Outside the content, a member that its file does not have is refused.
        instead = tuple(
            each
            for each in instead
            if isinstance(finds := look_up(self.env, each, here), Found)
            or finds.lacking is None
        )
        if own:
            message += f", such as {name_first(table, own[0], here, members)}"
        elif instead:
            # There the text stands on the page, and no longer in the file.
            folder = here.folder or ROOT
            paths = [resolve_relative(each, folder) or each for each in instead]
            page = _page_context(self.env.ref_context)
            names = [name_first(table, path, page, members) for path in paths]
            message += f", or write {' or '.join(names)} outside the content"
        self._refuse(text, message, "directive")

    @staticmethod
    def _member_of(owner: _Owner, reference: PathReference, key: str) -> _Object:
        name = (
            None
            if owner.matlab_name is None
            else member_name(owner.matlab_name, key, owner.separator)
        )
        return _Object(reference, name, owner, key)

    def _looked_up(self, signature: SplitSignature) -> _Object:
        """Return what the name finds, or the object without a file it names."""
        project = self._project()
        text = signature.name
        here, file = self._stands()
        project.records.note_lookup(self.env.docname)
        result = look_up(self.env, text, here)
        if (
            isinstance(result, NotFound)
            and result.other is not None
            and result.other.entry.reference.file is not None
        ):
            # An object of a file, of an object type that the lookup does not
            # take: a file whose object type is not known, or, for
            # mat:attribute, a method, which _check_type refuses.
            result = result.other
        if isinstance(result, Found):
            found_type = result.entry.object_type
            if result.member is not None:
                found_type = self._member_type(result.reference)
            self._check_type(result.reference, found_type, text, here)
            if message := shadowed_message(self.env, text, result, here, file):
                _warn_at("shadowed", message, self._location())
            entry = result.entry
            name = entry.matlab_name
            if name is not None and result.member is not None:
                name = member_name(name, result.member, entry.member_separator)
            if result.inherited is not None and result.member is not None:
                under = entry.reference.with_member(
                    result.member, entry.member_separator
                )
                return _Object(under, name, addressed=not result.inherited.beside)
            return _Object(result.reference, name)
        if result.lacking is not None:
            message = undeclared(self.env, text, here, result.lacking)
            if self._in_namespace(text, result.lacking.entry, here):
                # A near miss is one there too.
                message = refusal(self.env, text, here)
        else:
            message = refusal(self.env, text, here)
        if message:
            self._refuse(text, message)
        return self._without_file(text, here)

    def _member_type(self, reference: PathReference) -> ObjectType | None:
        return _member_type(self.env, reference)

    def _check_type(
        self,
        reference: PathReference,
        object_type: ObjectType | None,
        text: str | None = None,
        here: Context | None = None,
    ) -> None:
        """Refuse an object of an object type that the directive does not take.

        Any directive takes an object whose object type is not known. With the text
        and where it stands, the message says what to write for a member of
        an object type the directive takes that the class before the last dot
        has.
        """
        if object_type is None or object_type in _taken_types(self._type()):
            return
        message = _other_type(self._type(), reference, object_type)
        if text is not None and here is not None:
            message += _type_advice(self.env, self._type(), text, here)
        self._refuse(text or str(reference), message, "directive")

    def _in_namespace(self, text: str, entry: Entry, here: Context) -> bool:
        """Whether a text that finds no member of a file is a name in a namespace.

        A file and a namespace may share a MATLAB name: ``/geom.m`` and
        ``/+geom/``. The text is then a name in the namespace when an object of
        the file's type has no members, and when the text starts with the
        current namespace.
        """
        name, object_type = entry.matlab_name, entry.object_type
        current = here.namespace
        return (
            not is_path(text)
            and name in self._project().index.namespaces
            and (
                (current is not None and text.startswith(f"{current}."))
                or (object_type is not None and not object_type.has_members)
            )
        )

    def _without_file(self, text: str, here: Context) -> _Object:
        """Return the object without a file that a name stands for."""
        name = text
        if here.namespace is not None and not (
            "." in text and in_full(text, here.namespace)
        ):
            name = f"{here.namespace}.{text}"
        reference = name_reference(name)
        if (
            reference is None
            or name_reference(text) is None
            or _OUTPUTS_LEFT.search(text)
        ):
            self._refuse(text)
        return _Object(reference, reference.name)

    def add_target_and_index(
        self,
        name: tuple[PathReference, str],
        sig: str,  # noqa: ARG002 - Sphinx's signature; the name holds what is needed
        signode: desc_signature,
    ) -> None:
        """Note the description; write the anchor and the index entry when first."""
        if self._found[name[0]].addressed:
            self._note(self._described(name[0]), signode, self._entry(name[0]))

    def _described(self, reference: PathReference) -> Described:
        return Described(
            reference,
            self._found[reference].matlab_name,
            self._type().name,
            self.env.docname,
            anchor(reference),
            Path(),
        )

    def _entry(self, reference: PathReference) -> str:
        """Return the text of the index entry; empty for a type without one."""
        found = self._found[reference]
        object_type = self._type()
        text = str(_(object_type.index_text)) if object_type.index_text else ""
        project = self._project()
        if member := project.index.member_of(reference):
            parent, key = member
            owner_name = found.matlab_name
            end = f"{_separator(parent, project.file_types)}{key}"
            owner = (
                owner_name[: -len(end)]
                if owner_name is not None and owner_name.endswith(end)
                else str(parent)
            )
            values = (key, owner)
        elif reference.name is not None:
            before, _dot, last = reference.name.rpartition(".")
            if found.owner is not None and found.owner.matlab_name is not None:
                before = found.owner.matlab_name
            values = (found.key or last, before)
            # The texts of the object types name a folder or an owner.
            if text and not (object_type.member and before):
                label = str(_(object_type.label))
                parentheses = "()" if object_type.parentheses else ""
                return f"{reference.name}{parentheses} ({label})"
        else:
            values = (found.matlab_name or str(reference), str(reference.folder))
        return text % values[: text.count("%s")] if text else ""

    def before_content(self) -> None:
        """Let the content of an object with members stand in it as its class.

        In the content of one that was refused, a member names nothing.
        """
        super().before_content()
        if not self._type().has_members:
            return
        if not self.names:
            self.env.ref_context[_CLASS] = None
            self.env.ref_context[_OWNER] = _NO_OWNER
            return
        reference = self.names[0][0]
        if reference.member is None:
            separator = _separator(reference, self._project().file_types)
            owner = _Owner(reference, self._found[reference].matlab_name, separator)
            self.env.ref_context[_CLASS] = reference
            self.env.ref_context[_OWNER] = owner


# --- Folders and namespaces -------------------------------------------------

_NO_NAMESPACE = (
    "{name!r} is not a namespace of the project; write the MATLAB name of a "
    "namespace (a.b for /+a/+b/)"
)
_NAMESPACE_PATH = (
    "{name!r} finds nothing: a namespace is written by its MATLAB name; write "
    "{namespace}"
)


def no_namespace(env: BuildEnvironment, name: str) -> str:
    """Return the message for a namespace argument that is no namespace.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    name : str
        The argument, in NFC.

    Returns
    -------
    str
        For the path of a folder of a namespace, with or without its final
        ``/``, the MATLAB name to write.
    """
    project = of(env)
    if is_path(name):
        here = context(env)[0].folder or ROOT
        path = resolve_relative(f"{name.rstrip('/')}/", here)
        syntax = project.file_types.syntax()
        folder = None if path is None else parse_reference(path, syntax)
        record = None if folder is None else project.index.folders.get(folder)
        if record is not None and record.namespace in project.index.namespaces:
            return _NAMESPACE_PATH.format(name=name, namespace=record.namespace)
    return _NO_NAMESPACE.format(name=name)


def folder_argument(
    env: BuildEnvironment,
    text: str,
    location: tuple[str | None, int | None],
    *,
    class_folders: bool = False,
) -> PathReference | None:
    """Read a folder argument, with its warning.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    text : str
        The argument as written: the path of a folder.
    location : tuple
        The source and line of the directive, for the warning.
    class_folders : bool
        Whether the folder may be a class folder, which has no description:
        its class has one.

    Returns
    -------
    PathReference or None
        A folder of the project; `None` after a ``mat.not_found`` warning.
    """
    project = of(env)
    project.records.note_lookup(env.docname)
    text = unicodedata.normalize("NFC", text.strip())
    syntax = project.file_types.syntax()
    table = project.index.names(project.file_types)
    accepts = frozenset({FOLDER})
    here, _ = _context(env.ref_context, location[0], project.index, syntax, accepts)
    path = resolve_relative(text, here.folder or ROOT)
    folder = None if path is None else parse_reference(path, syntax)
    listed = folder is not None and table.by_reference(folder) is not None
    if folder is not None and folder.is_folder and listed:
        last = placement(folder).last
        if class_folders or last is None or last.kind is not FolderKind.CLASS:
            return folder
    if project.settings.root is None:
        message = _NO_ROOT.format(name=text)
    elif not listed and (
        folder.is_folder if folder else is_path(text) and text.endswith("/")
    ):
        message = _left_out(project, text, here) or _NO_FOLDER.format(name=text)
    else:
        near = near_folder(table, text, here, class_folders=class_folders)
        instead = tuple(name_first(table, each, here) for each in near.instead)
        message = replace(near, instead=instead).message
    _warn_at("not_found", message, location)
    return None


@contextmanager
def current_kept(env: BuildEnvironment) -> Iterator[None]:
    """Bring back the current folder and namespace after another file's text."""
    saved = {key: env.ref_context.get(key) for key in (_CURRENT_FOLDER, _NAMESPACE)}
    try:
        yield
    finally:
        _restore(env.ref_context, saved)


def _set_current(
    env: BuildEnvironment, folder: PathReference | None, namespace: str | None
) -> None:
    env.ref_context[_CURRENT_FOLDER] = folder
    env.ref_context[_NAMESPACE] = namespace


class _FolderDescription(_Description):
    option_spec: ClassVar[OptionSpec] = {
        **ObjectDescription.option_spec,
        "synopsis": directives.unchanged,
        "platform": directives.unchanged,
        "deprecated": directives.flag,
    }
    _restored = (_FILE, _CLASS, _OWNER)

    def run(self) -> list[Node]:
        """Describe the object, then let the text after it stand in it."""
        self._current: tuple[PathReference | None, str | None] | None = None
        return super().run()

    def before_content(self) -> None:
        """Set the current folder or namespace, then let the content stand in it."""
        if self._current is not None:
            _set_current(self.env, *self._current)
        super().before_content()

    def _describe(
        self,
        signode: desc_signature,
        reference: PathReference,
        matlab_name: str | None,
        word: str,
        shown: str,
    ) -> tuple[PathReference, str]:
        signode += addnodes.desc_annotation(f"{word} ", f"{word} ")
        signode += addnodes.desc_name(shown, shown)
        self._matlab_name = matlab_name
        return reference, shown

    def add_target_and_index(
        self,
        name: tuple[PathReference, str],
        sig: str,  # noqa: ARG002 - Sphinx's signature; the name holds what is needed
        signode: desc_signature,
    ) -> None:
        """Note the description; write the anchor and the index entry when first."""
        reference = name[0]
        object_type = self._type()
        shown = self._matlab_name if reference.namespace else str(reference)
        described = Described(
            reference,
            self._matlab_name,
            object_type.name,
            self.env.docname,
            anchor(reference),
            Path(),
            synopsis=self.options.get("synopsis", ""),
            platform=self.options.get("platform", ""),
            deprecated="deprecated" in self.options,
        )
        self._note(described, signode, str(_(object_type.index_text)) % shown)


class _FolderDirective(_FolderDescription):
    """``mat:folder``: describes a folder, and makes it the current folder."""

    def handle_signature(
        self, sig: str, signode: desc_signature
    ) -> tuple[PathReference, str]:
        """Show ``folder <reference>``, or ``namespace <name>`` for an only folder."""
        reference = folder_argument(self.env, sig, self._location())
        if reference is None:
            raise ValueError(sig)
        self._current = (reference, None)
        record = of(self.env).index.folders.get(reference)
        namespace = None if record is None else record.namespace
        if namespace is not None and (
            len(of(self.env).index.namespaces[namespace].folders) == 1
        ):
            return self._describe(signode, reference, namespace, "namespace", namespace)
        return self._describe(signode, reference, namespace, "folder", str(reference))


class _NamespaceDirective(_FolderDescription):
    """``mat:namespace``: describes a namespace, and makes it the current one."""

    def handle_signature(
        self, sig: str, signode: desc_signature
    ) -> tuple[PathReference, str]:
        """Show ``namespace <MATLAB name>``."""
        project = of(self.env)
        project.records.note_lookup(self.env.docname)
        name = unicodedata.normalize("NFC", sig.strip())
        self._current = (None, None)
        record = project.index.namespaces.get(name)
        if record is None:
            _warn_at("not_found", no_namespace(self.env, name), self._location())
            raise ValueError(sig)
        self._current = (None, name)
        reference = namespace_reference(name) or record.reference
        return self._describe(signode, reference, name, "namespace", name)


class _CurrentFolderDirective(SphinxDirective):
    """``mat:currentfolder``: sets the current folder; ``None`` clears it."""

    has_content = False
    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = True

    def run(self) -> list[Node]:
        """Set the current folder for the text after it."""
        text = self.arguments[0].strip()
        if text == "None":
            _set_current(self.env, None, None)
            return []
        folder = folder_argument(
            self.env, text, self.get_source_info(), class_folders=True
        )
        if folder is not None:
            _set_current(self.env, folder, None)
        return []


# --- Roles ------------------------------------------------------------------


_LINE_BREAK = re.compile(r"\s*[\r\n]\s*")
"""A line break in a role's text, which no name holds, with what surrounds it."""


class _MatXRefRole(XRefRole):
    """A role of the domain: it keeps white space and notes its context."""

    def process_link(
        self,
        env: BuildEnvironment,
        refnode: Element,
        has_explicit_title: bool,
        title: str,
        target: str,
    ) -> tuple[str, str]:
        """Read the target, store the context, and make the shown text."""
        target = _LINE_BREAK.sub(" ", target.removeprefix("~")).strip()
        refnode.attributes.update(env.ref_context)
        quiet: set[tuple[str, str]] = env.temp_data.get(_QUIET_ROLES) or set()
        if (refnode.source, self.rawtext) in quiet:
            refnode[_QUIET] = True
        if has_explicit_title:
            return title, target
        title = _LINE_BREAK.sub(" ", title)
        shown = self._shown(env, title)
        refnode[_SHORT] = title.startswith("~")
        return _with_parentheses(shown, self._parentheses(env), env), target

    def _shown(self, env: BuildEnvironment, title: str) -> str:
        """Return the text a role shows without an explicit text."""
        short = title.startswith("~")
        text = title.removeprefix("~")
        if not short:
            return text
        return _last_part(text, of(env).file_types.syntax())

    def _parentheses(self, env: BuildEnvironment) -> bool:
        accepts = role_accepts(self.reftype, _domain(env).mat_types.values())
        return accepts is not None and any(t.parentheses for t in accepts)

    def create_non_xref_node(self) -> tuple[list[Node], list[system_message]]:
        """Show the text of a role with ``!``, without a link."""
        text = utils.unescape(self.text[1:])
        if not self.has_explicit_title:
            shown = self._shown(self.env, text)
            text = _with_parentheses(shown, self._parentheses(self.env), self.env)
        node = self.innernodeclass(self.rawtext, text, classes=self.classes)
        return self.result_nodes(self.inliner.document, self.env, node, is_ref=False)


# --- The folder index -------------------------------------------------------


class _FolderIndex(Index):
    """The index of the described folders and namespaces."""

    name = "folderindex"
    localname = _("MATLAB Folder Index")
    shortname = _("folder index")

    def generate(
        self, docnames: Iterable[str] | None = None
    ) -> tuple[list[tuple[str, list[IndexEntry]]], bool]:
        """Return the rows, grouped by the first letter of the shown name."""
        domain = cast(_MatlabDomain, self.domain)
        index = domain.data["index"]
        pages = None if docnames is None else set(docnames)
        rows = sorted(
            (
                described
                for described in domain.data["records"].described_objects()
                if described.object_type in (FOLDER.name, NAMESPACE.name)
                and (pages is None or described.page in pages)
            ),
            key=lambda described: str(described.reference).lower(),
        )
        content: dict[str, list[IndexEntry]] = {}
        for described in rows:
            shown = _shown_name(described, index)
            qualifier = str(_("Deprecated")) if described.deprecated else ""
            # Every path starts with "/", so its first letter is the next one.
            letter = shown.lstrip("/")[:1].lower() or "/"
            content.setdefault(letter, []).append(
                IndexEntry(
                    shown,
                    0,
                    described.page,
                    described.anchor,
                    described.platform,
                    qualifier,
                    described.synopsis,
                )
            )
        return sorted(content.items()), False


# --- The domain -------------------------------------------------------------


def _leading_dot(text: str) -> bool:
    """Whether a text starts with a dot that is not of ``./`` or ``../``."""
    return text.startswith(".") and not is_path(text)


def _titled(made: nodes.reference | None, node: pending_xref) -> nodes.reference | None:
    """Give a link the title that its node has, as a Markdown link's own."""
    if isinstance(made, nodes.reference) and node.get("reftitle"):
        made["reftitle"] = node["reftitle"]
    return made


def _is_member(found: Found | None) -> bool:
    """Whether an object is a member: of a class, or written by hand as one."""
    if found is None:
        return False
    object_type = found.entry.object_type
    return found.member is not None or (object_type is not None and object_type.member)


def _of_role(table: NameTable, lookup: Lookup, members: Members) -> Found | NotFound:
    """Return what the text of a role finds.

    A name alone in a role that takes no members, such as those of classes and
    functions, and a type in a field find no member: what they find is what they
    find in a class without it. In MATLAB code a property is ``obj.Engine``, so
    ``Engine`` alone is never one.
    """
    if not lookup.no_member:
        return resolve(table, lookup.text, lookup.context, members)
    without = replace(lookup.context, current_class=None, no_member=True)
    result = resolve(table, lookup.text, without, _no_members)
    found = result if isinstance(result, Found) else result.other
    return NotFound() if _is_member(found) else result


def _no_members(_file: PathReference) -> Collection[str]:
    return ()


class _MatlabDomain(Domain):
    """The domain ``mat``; `domain_class` makes one subclass for each setup."""

    name = _NAME
    label = "MATLAB"
    data_version = DATA_VERSION
    file_types: ClassVar[FileTypes]
    mat_types: ClassVar[dict[str, ObjectType]]

    def __init__(self, env: BuildEnvironment) -> None:
        """Make the instance; it holds nothing of the project until indexed."""
        super().__init__(env)
        self.stage: _Stage | None = None
        self._made: tuple[NameTable, NameTable] | None = None
        self._chosen: dict[PathReference, Described] = {}
        self._members: dict[PathReference, set[str]] = {}
        self._names: dict[str, Described] | None = None
        self._paths: dict[str, Described] | None = None

    @property
    def records(self) -> PageRecords:
        """The stored page records."""
        return self.data["records"]

    def forget(self) -> None:
        """Drop what is made from the records: they changed."""
        self._made = None
        self._names = None
        self._paths = None

    def clear_doc(self, docname: str) -> None:
        """Remove what a page holds."""
        self.records.purge(docname)
        self.forget()

    def merge_domaindata(self, docnames: Set[str], otherdata: dict[str, Any]) -> None:
        """Take what a worker read of these pages."""
        self.records.merge(docnames, otherdata["records"])
        self.forget()

    def process_doc(
        self,
        env: BuildEnvironment,  # noqa: ARG002 - Sphinx's signature
        docname: str,
        document: nodes.document,
    ) -> None:
        """Note a page that links, and the inherited members that it links to."""
        for node in document.findall(pending_xref):
            if node.get("refdomain") == _NAME or node.get("reftype") == "any":
                self.records.note_link(docname)
                if node.get("reftype") != SIDECAR.role:
                    self._note_inherited(docname, node)
        self.forget()

    def _note_inherited(self, docname: str, node: pending_xref) -> None:
        """Note on a node the inherited member that its text finds.

        Only the code says what a class inherits, and it is read now: a link is
        made when the page is written, also in a build that reads no page. So the
        page is read again when a class that the text could name a member of
        changes, or one of its superclasses, and a text that could name a member at
        all when the project gets or loses a file.
        """
        project = of(self.env)
        lookup = lookup_of(self.env, node)
        if lookup.no_member:
            return
        asked: list[PathReference] = []

        def members(file: PathReference) -> MemberKeys | None:
            asked.append(file)
            return project.objects.member_keys(file)

        table = project.index.names(self.file_types)
        result = _of_role(table, lookup, members)
        found = result if isinstance(result, Found) else result.other
        if found is not None and found.inherited is not None:
            key = found.member or ""
            mark = _Inherited(found.entry.reference, key, found.inherited)
            node[_INHERITED] = mark
        if is_path(lookup.text):
            of_member = found is None or found.member is not None
        else:
            here = lookup.context
            of_member = (
                here.current_class is not None
                or here.namespace is not None
                or names_owner(lookup.text, table.syntax)
            )
        if of_member:
            self.records.note_lookup(docname)
        for file in dict.fromkeys(asked):
            object_type = self.mat_types.get(
                project.index.files[file].object_type or ""
            )
            if object_type is not None and object_type.has_members:
                for each in (file, *project.objects.inherited(file).classes):
                    note_read(self.env, each)

    # --- Resolving ----------------------------------------------------------

    def _described(self) -> NameTable:
        """Return the table of the described objects."""
        return self._tables()[0]

    def _tables(self) -> tuple[NameTable, NameTable]:
        """Return the table of the described objects, and the one roles search.

        A role finds what MATLAB finds, described or not, so its table has
        every file, folder and namespace of the project, and what only a page
        has.
        """
        if self._made is None:
            index: ProjectIndex = self.data["index"]
            syntax = self.file_types.syntax()
            described = self.records.names(self.mat_types.values(), index, syntax)
            project = index.names(self.file_types)
            by_hand = [entry for entry in described if entry.by_hand]
            if by_hand:
                project = NameTable(
                    (*project, *by_hand),
                    syntax,
                    index.methods(),
                    index.settings.search_path,
                    index.beside_properties(),
                )
            self._made = described, project
            self._chosen = {
                each.reference: each for each in self.records.described_objects()
            }
            self._members = {}
            for entry in described:
                if member := index.member_of(entry.reference):
                    self._members.setdefault(member[0], set()).add(member[1])
        return self._made

    def _members_of(self, file: PathReference) -> Collection[str]:
        """Return the member keys of a file that a role knows.

        They are those of the described members. Of a class beside a namespace
        of its name every member counts: ``Cls.sub`` is the static method
        before the namespace ``+Cls/+sub/``, described or not, and an address
        must not change with a description. `index_stage` read those.
        """
        described = self._members.get(file, set())
        read: MemberKeys | None = self.data["members"].get(file)
        if read is None:
            return described
        return replace(read, own=read.own | (described - read.keys))

    def descriptions(self) -> dict[str, Described]:
        """Return the described object of each path, without the sidecar docs."""
        self._tables()
        if self._paths is None:
            self._paths = {
                str(reference): described
                for reference, described in self._chosen.items()
                if described.object_type != SIDECAR.name
            }
        return self._paths

    def _look_up(self, text: str, here: Context) -> Found | NotFound:
        return resolve(self._tables()[1], text, here, self._members_of)

    def _members_for(self, lookup: Lookup) -> Members:
        """Return what gives the members that the text of a node can name."""
        inherited = lookup.inherited

        def members(file: PathReference) -> Collection[str]:
            known = self._members_of(file)
            if inherited is None or inherited.file != file:
                return known
            # One of a key: the node's text finds it, whatever its type.
            one = {inherited.key: inherited.member}
            return MemberKeys(frozenset(known) - {inherited.key}, one, one)

        return members

    def _description(self, found: Found) -> Described | None:
        """Return the description of what a role found, or `None`.

        For an inherited member that no page describes under the class it is
        that under the class that declares it.

        For a namespace whose namespace object no page describes it is that of
        its folder, when the pages describe one of its folders and no other.
        """
        described = self._chosen.get(found.reference)
        if described is None and found.inherited is not None:
            return self._chosen.get(found.inherited.declared)
        if described is None and found.entry.object_type == NAMESPACE:
            name = found.entry.matlab_name or ""
            folders = [row for row in self._described().named(name) if row.is_folder]
            if len(folders) == 1:
                return self._chosen[folders[0].reference]
        return described

    def name_objects(self) -> dict[str, Described]:
        """Return the described object that each MATLAB name finds."""
        self._tables()
        if self._names is None:
            self._names = {}
            for described in self._chosen.values():
                name = described.matlab_name
                if name is None or name in self._names:
                    continue
                found = self._look_up(name, Context())
                if isinstance(found, Found):
                    chosen = self._description(found)
                    if chosen is not None and chosen.matlab_name == name:
                        self._names[name] = chosen
        return self._names

    def _link(
        self,
        builder: Builder,
        fromdocname: str,
        described: Described,
        node: pending_xref,
        contnode: Element,
        lookup: Lookup,
    ) -> Element:
        shown = _shown_name(described, self.data["index"])
        object_type = self.mat_types.get(described.object_type)
        text = role_text(self.env, node, lookup.text, shown, object_type)
        if text is not None:
            contnode = _retitled(contnode, text)
        title_text = _link_title(described, self.data["index"])
        return make_refnode(
            builder, fromdocname, described.page, described.anchor, contnode, title_text
        )

    def _undescribed(
        self, found: Found, lookup: Lookup, contnode: Element
    ) -> str | None:
        """Return the message when a page describes only files the found one shadows.

        A link that help text made is a path with the name as its text: the
        name is what the help text has.
        """
        text = lookup.text
        project = self._tables()[1]
        if lookup.in_help and is_path(text):
            text = contnode.astext().removesuffix("()")
            written = text.replace("/", ".")
            again = resolve(project, written, lookup.context, fold=True)
            if not isinstance(again, Found) or again.entry != found.entry:
                return None
            found = again
        if found.entry.reference in self._chosen:
            return None
        others = [
            entry.reference
            for entry in shadowed(project, found, lookup.context)
            if entry.reference in self._chosen
        ]
        if not others:
            return None
        chosen = found.entry.reference
        return _UNDESCRIBED.format(name=text, chosen=chosen, others=_texts(others))

    def _resolved(
        self,
        builder: Builder,
        fromdocname: str,
        lookup: Lookup,
        node: pending_xref,
        contnode: Element,
        *,
        links_only: bool = False,
    ) -> tuple[Element, str] | None:
        """Return the node a lookup becomes, with the role of what it found.

        With ``links_only`` a name that stays text gives `None` and no warning.
        """
        table = self._tables()[1]
        result = _of_role(table, lookup, self._members_for(lookup))
        found = result
        if isinstance(found, NotFound):
            found = found.other or found.lacking
        if found is None:
            return None
        lacking = isinstance(result, NotFound) and result.other is None
        described = None if lacking else self._description(found)
        if described is None and links_only:
            return None
        if message := shadowed_message(
            self.env, lookup.text, found, lookup.context, lookup.file
        ):
            warn(warning_at("shadowed", message, node.source, node.line))
        if described is not None:
            made = self._link(builder, fromdocname, described, node, contnode, lookup)
        elif message := self._undescribed(found, lookup, contnode):
            warn(warning_at("undescribed", message, node.source, node.line))
            made = contnode
        else:
            return None
        return made, self._role_of(found if described is None else described)

    def _role_of(self, found: Found | Described) -> str:
        """Return the role of what was found, for ``:any:``."""
        if isinstance(found, Described):
            object_type = self.mat_types.get(found.object_type)
        else:
            object_type = found.entry.object_type
        return ANY_ROLE if object_type is None else object_type.role

    def resolve_xref(
        self,
        env: BuildEnvironment,
        fromdocname: str,
        builder: Builder,
        typ: str,
        target: str,  # noqa: ARG002 - Sphinx's signature; the node holds the target
        node: pending_xref,
        contnode: Element,
    ) -> nodes.reference | None:
        """Resolve a role of the domain against the described objects.

        A name that stays text returns ``contnode`` itself, so Sphinx gives no
        second warning; the type says `nodes.reference`, as Sphinx's does. A
        title on the node (a Markdown link's own) is the title of the link.
        """
        made = self._reference(env, fromdocname, builder, typ, node, contnode)
        return _titled(made, node)

    def _reference(
        self,
        env: BuildEnvironment,
        fromdocname: str,
        builder: Builder,
        typ: str,
        node: pending_xref,
        contnode: Element,
    ) -> nodes.reference | None:
        """Return what `resolve_xref` returns, before the node's own title."""
        if typ == SIDECAR.role:
            return self._sidecar(env, fromdocname, builder, node, contnode)
        lookup = lookup_of(env, node)
        if _leading_dot(lookup.text):
            message = _LEADING_DOT.format(name=lookup.text)
            warn(warning_at("not_found", message, node.source, node.line))
            return cast(nodes.reference, contnode)
        resolved = self._resolved(builder, fromdocname, lookup, node, contnode)
        return None if resolved is None else cast(nodes.reference, resolved[0])

    def resolve_any_xref(
        self,
        env: BuildEnvironment,
        fromdocname: str,
        builder: Builder,
        target: str,  # noqa: ARG002 - Sphinx's signature; the node holds the target
        node: pending_xref,
        contnode: Element,
    ) -> list[tuple[str, nodes.reference]]:
        """Resolve ``:any:`` against the described objects."""
        lookup = lookup_of(env, node)
        if _leading_dot(lookup.text):
            return []
        # A name that stays text may be one of another domain or project: when
        # it is none, `undescribed_any` says why it is text.
        resolved = self._resolved(
            builder, fromdocname, lookup, node, contnode, links_only=True
        )
        if resolved is None:
            return []
        made, role = resolved
        return [(f"{_NAME}:{role}", cast(nodes.reference, made))]

    def undescribed_any(self, builder: Builder, node: pending_xref) -> bool:
        """Warn for an ``:any:`` whose file no page describes; whether it did."""
        lookup = lookup_of(self.env, node)
        contnode = cast(Element, node[0])
        page = str(node["refdoc"])
        return self._resolved(builder, page, lookup, node, contnode) is not None

    def _sidecar(
        self,
        env: BuildEnvironment,
        fromdocname: str,
        builder: Builder,
        node: pending_xref,
        contnode: Element,
    ) -> nodes.reference | None:
        lookup = lookup_of(env, node)
        folder = lookup.context.folder or ROOT
        text = resolve_relative(unicodedata.normalize("NFC", lookup.text), folder)
        described = next(
            (
                chosen
                for chosen in self.records.described_objects()
                if chosen.object_type == SIDECAR.name and str(chosen.reference) == text
            ),
            None,
        )
        if described is None:
            return None
        target_id = str(node.get("reftargetid") or "")
        metadata = env.metadata.get(described.page, {})
        record = of(env).index.sidecars.get(described.reference)
        own = metadata.get(SIDECAR_SLUGS, {}).get(getattr(record, "path", None), {})
        slugs = {**metadata.get("myst_slugs", {}), **own}
        if target_id in slugs:
            target_id = slugs[target_id][1]
        if not target_id and described.page == fromdocname:
            target_id = described.anchor
        shown = contnode.astext() if node.get("refexplicit") else described.title
        inline = nodes.inline(shown, shown, classes=list(contnode["classes"]))
        return make_refnode(builder, fromdocname, described.page, target_id, inline)

    def hint(self, node: pending_xref) -> str | None:
        """Return what to write for a role that finds nothing, or `None`."""
        lookup = lookup_of(self.env, node)
        text = unicodedata.normalize("NFC", lookup.text.strip().removesuffix("()"))
        here = lookup.context
        if node.get("reftype") == SIDECAR.role:
            return self._sidecar_hint(text, here)
        near = near_miss(self._described(), text, here)
        if near is not None and near.instead:
            project = self._tables()[1]
            instead = tuple(
                name_first(project, each, here, self._members_of)
                if is_path(each)
                else self._finds(each, here)
                for each in near.instead
            )
            return replace(near, instead=instead).message
        return _left_out(of(self.env), text, here)

    def _finds(self, name: str, here: Context) -> str:
        """Return the name of a described object, as a role that finds it.

        A class that no page describes, or a member of one, may have the name
        of a described namespace.
        """
        found = self._look_up(name, here)
        if (
            isinstance(found, Found)
            and found.reference.file is not None
            and name in self.data["index"].namespaces
        ):
            return f":mat:namespace:`{name}`"
        return name

    def _sidecar_hint(self, text: str, here: Context) -> str | None:
        """Return the hint for the path of a sidecar doc without its start."""
        described = {
            str(chosen.reference)
            for chosen in self.records.described_objects()
            if chosen.object_type == SIDECAR.name
        }
        instead = sidecar_path(text, here.folder or ROOT, described)
        if instead is None:
            return None
        return (
            f"{text!r} finds nothing: a path starts with /, ./ or ../; write {instead}"
        )

    def _is_property(self, name: str, described: Described) -> bool:
        """Whether a description is the one that ``:mat:attr:`` finds by a name."""
        if described.object_type != ATTRIBUTE.name:
            return False
        found = self._look_up(name, Context(accepts=frozenset({ATTRIBUTE})))
        return isinstance(found, Found) and self._description(found) == described

    def get_objects(self) -> Iterator[tuple[str, str, str, str, str, int]]:
        """Give one entry for each described object that is no sidecar doc.

        Its shown name is its MATLAB name only when that name finds it, else
        its reference. A property beside a described method of its name has the
        name too: the roles of properties find it by that name, and `external`
        reads both entries. Without the method, `external` could not tell that
        the name finds another object in the other roles. The reference of an
        object without a file is its name, so one that has the name of a
        namespace is shown like it.
        """
        index = self.data["index"]
        names = self.name_objects()
        for described in self.records.described_objects():
            if described.object_type == SIDECAR.name:
                continue
            folder_like = described.object_type in (FOLDER.name, NAMESPACE.name)
            shown = _shown_name(described, index)
            name = described.matlab_name or ""
            if names.get(name) != described and not (
                name in names and self._is_property(name, described)
            ):
                shown = str(described.reference)
            yield (
                str(described.reference),
                shown,
                described.object_type,
                described.page,
                described.anchor,
                0 if folder_like else 1,
            )


def domain_class(file_types: FileTypes) -> type[Domain]:
    """Return a new domain class for one setup, with these file types.

    Parameters
    ----------
    file_types : FileTypes
        The file types of the build.

    Returns
    -------
    type of Domain
        The domain ``mat``, labelled ``MATLAB``, with `DATA_VERSION`. Its
        object types are those of the file types, then `model.FOLDER`,
        `model.NAMESPACE` and `model.SIDECAR` where no file type declares
        them. Two calls give two classes that share nothing.
    """
    declared = file_types.object_types()
    names = {object_type.name for object_type in declared}
    types = (
        *declared,
        *(core for core in (FOLDER, NAMESPACE, SIDECAR) if core.name not in names),
    )
    directives_of: dict[str, type[Any]] = {
        object_type.name: ObjectDirective
        for object_type in types
        if object_type.object_class is not None
    }
    directives_of.update(
        folder=_FolderDirective,
        namespace=_NamespaceDirective,
        currentfolder=_CurrentFolderDirective,
    )
    roles: dict[str, XRefRole] = {
        role: _MatXRefRole()
        for role in (
            *(object_type.role for object_type in types),
            *OWN_ROLES,
        )
    }
    attributes = {
        "object_types": {
            object_type.name: ObjType(_(object_type.label), object_type.role, ANY_ROLE)
            for object_type in types
        },
        "directives": directives_of,
        "roles": roles,
        "indices": [_FolderIndex],
        "initial_data": {"index": None, "members": {}, "records": PageRecords()},
        "data_version": DATA_VERSION,
        "file_types": file_types,
        "mat_types": {object_type.name: object_type for object_type in types},
    }
    return type("MatlabDomain", (_MatlabDomain,), attributes)


# --- The callbacks ----------------------------------------------------------


def _links(index: ProjectIndex) -> tuple[object, ...]:
    """Return what a role's link depends on in the index itself.

    The methods of the method files, the namespaces of one folder, and the files
    that share their name with another file, a namespace or a member that a class
    could have: which of them a name finds is the choice of the search path.
    """
    alone = {
        name for name, record in index.namespaces.items() if len(record.folders) == 1
    }
    named: dict[str, list[PathReference]] = {}
    for record in index.files.values():
        if record.matlab_name is not None:
            named.setdefault(record.matlab_name, []).append(record.reference)
    shared = {
        name: files
        for name, files in named.items()
        if len(files) > 1
        or name in index.namespaces
        or name.rpartition(".")[0] in named
    }
    return index.methods(), alone, shared


def index_stage(app: Sphinx) -> None:
    """``builder-inited``: index the project, report its warnings, store it."""
    env = app.env
    domain = _domain(env)
    file_types = domain.file_types
    settings = config.project_settings(env.config, Path(env.srcdir), file_types)
    previous: ProjectIndex | None = domain.data["index"]
    current = build(settings, file_types, previous)
    found = changes(previous, current)
    warn_all(current.warnings())
    domain.data["index"] = current
    project = Project(
        file_types, settings, current, ObjectStore(current, file_types), domain.records
    )
    moved = previous is not None and _links(previous) != _links(current)
    domain.stage = _Stage(project, found, moved)
    # Of a class beside a namespace of its name, a role finds every member.
    members = {
        record.reference: project.objects.member_keys(record.reference) or MemberKeys()
        for record in current.files.values()
        if record.matlab_name in current.namespaces
    }
    if previous is not None and members != domain.data["members"]:
        domain.stage = replace(domain.stage, links_moved=True)
    domain.data["members"] = members


def outdated(
    app: Sphinx,  # noqa: ARG001 - the arguments of the event
    env: BuildEnvironment,
    added: set[str],  # noqa: ARG001 - Sphinx reads these pages anyway
    changed: set[str],  # noqa: ARG001 - Sphinx reads these pages anyway
    removed: set[str],  # noqa: ARG001 - Sphinx reads these pages anyway
) -> list[str]:
    """``env-get-outdated``: the pages to read again for the project's changes."""
    stage = _stage(env)
    return sorted(stage.project.records.outdated(stage.changes, stage.project.index))


def updated(
    app: Sphinx,  # noqa: ARG001 - the arguments of the event
    env: BuildEnvironment,
) -> None:
    """``env-updated``: report the duplicates and the parse-stage warnings."""
    domain = _domain(env)
    domain.forget()
    warn_all(domain.records.reconcile())
    warn_all(domain.records.parse_warnings())


def missing_hint(
    app: Sphinx,
    domain: Domain | None,  # noqa: ARG001 - the event's; the node names its domain
    node: pending_xref,
) -> bool | None:
    """``warn-missing-reference``: say what a role that finds nothing means.

    A quiet node never gets here: `external`'s ``keep_quiet`` answers it at
    ``missing-reference``.

    Returns
    -------
    bool or None
        `True` for a ``mat`` node that gets ``mat.not_found``: its text is a
        near miss of an object that a page describes, or the path of a file
        that exists below the project root, and that the patterns leave out or
        no listed folder brings. `True` for an ``:any:`` that gets
        ``mat.undescribed``. Otherwise `None`.
    """
    if node.get("reftype") == "any":
        return _domain(app.env).undescribed_any(app.builder, node) or None
    if node.get("refdomain") != _NAME:
        return None
    message = _domain(app.env).hint(node)
    if message is None:
        return None
    warn(warning_at("not_found", message, node.source, node.line))
    return True


def off_path_warning(
    env: BuildEnvironment, node: pending_xref
) -> ProjectWarning | None:
    """Return the ``mat.off_path`` warning of a role in help text, or `None`.

    Parameters
    ----------
    env : BuildEnvironment
        The environment.
    node : pending_xref
        A ``mat`` role that found nothing, in no project.

    Returns
    -------
    ProjectWarning or None
        For a name that an off-path file has. `None` for a role on a page: that
        gets `missing_hint`.
    """
    lookup = lookup_of(env, node)
    if not lookup.in_help or lookup.file is None:
        return None

    members = _no_members if lookup.no_member else of(env).objects.member_keys
    text, here = lookup.text, lookup.context
    message = off_path_message(env, text, here, lookup.file, members)
    if message is None:
        return None
    return warning_at("off_path", message, node.source, node.line)
