"""``external``: links into other projects, through intersphinx's inventories.

A ``mat`` reference that no described object of this project answers is
looked up in the inventories that ``sphinx.ext.intersphinx`` loaded, by the
lookup order of the project: `resolution.resolve`, on one name table for each
inventory. The module also keeps a build with ``-n`` quiet about names that
match ``matlab_external_names`` and about types written in a field.
"""

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from docutils import nodes
from docutils.nodes import Element, TextElement
from sphinx.addnodes import pending_xref
from sphinx.application import Sphinx
from sphinx.environment import BuildEnvironment
from sphinx.ext.intersphinx import InventoryAdapter
from sphinx.transforms.post_transforms import SphinxPostTransform

from sphinxcontrib.matlab import domain
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    FOLDER,
    NAMESPACE,
    SIDECAR,
    Method,
    ObjectType,
)
from sphinxcontrib.matlab.naming import (
    ROOT,
    MatlabVersion,
    PathReference,
    ReferenceSyntax,
    folder_namespace,
    is_path,
    name_reference,
    parse_reference,
    placement,
)
from sphinxcontrib.matlab.reporting import warn
from sphinxcontrib.matlab.resolution import (
    Context,
    Entry,
    Found,
    NameTable,
    NotFound,
    resolve,
    role_accepts,
    takes_property,
)

MissingReference = Callable[
    [Sphinx, BuildEnvironment, pending_xref, TextElement], Element | None
]

_DOMAIN = "mat"
_TYPE_PREFIX = f"{_DOMAIN}:"
_SAME = "-"  # the shown name of an item whose shown name is its name
_SEVERAL = "{!r} matches several objects: {}; write one of them"
_OTHER = 2  # the rank of an object that the role does not take
_ALL_DISABLED = frozenset({"*", f"{_DOMAIN}:*"})


@dataclass(frozen=True)
class _Item:
    """One item of an inventory, as intersphinx holds it."""

    project: str
    version: str
    uri: str
    shown: str


def _item(value: Any) -> _Item:
    """Read an item in either form: the object of Sphinx 8.2, or a 4-tuple."""
    if isinstance(value, tuple):
        project, version, uri, shown = value
    else:
        project = value.project_name
        version = value.project_version
        uri = value.uri
        shown = value.display_name
    return _Item(str(project), str(version or ""), str(uri), str(shown))


@dataclass(frozen=True)
class _Inventory:
    """The name tables of one inventory, with what their rows link to.

    Two items share a MATLAB name when one is a property and the other a method
    of that name. The name finds the property in ``properties``, for the roles
    that take properties and no methods, and the method in ``table``.
    """

    name: str
    table: NameTable
    properties: NameTable
    items: Mapping[PathReference, _Item]


@dataclass(frozen=True)
class _Project:
    """What this project gives a lookup in another one."""

    syntax: ReferenceSyntax
    object_types: tuple[ObjectType, ...]
    version: MatlabVersion


def _this_project(env: BuildEnvironment) -> _Project:
    project = domain.of(env)
    file_types = project.file_types
    object_types = (*file_types.object_types(), FOLDER, NAMESPACE)
    return _Project(file_types.syntax(), object_types, project.settings.version)


def _reference(name: str, syntax: ReferenceSyntax) -> PathReference | None:
    """Return the reference of an item: a path, or a MATLAB name of a 0.x project."""
    if not is_path(name):
        return name_reference(name)
    reference = parse_reference(name, syntax)
    if reference is not None:
        return reference
    # A file of a file type that only the other project has.
    *folders, file = name.split("/")[1:]
    made = ROOT
    try:
        for folder in folders:
            made = made.with_folder(folder)
        return made.with_file(file)
    except ValueError:
        return None


def _is_method(object_type: ObjectType | None) -> bool:
    """Whether an item is a method, static or not."""
    return object_type is not None and object_type.object_class is Method


def _table(
    name: str,
    inventory: Mapping[str, Any],
    project: _Project,
    disabled: frozenset[str],
) -> _Inventory:
    """Make the name tables of one inventory: one row for each object item.

    The items of a type that ``disabled`` names are left out, whether or not
    this project has an object type of that name. A property or a method that is
    left out still keeps its name from the other.
    """
    types = {object_type.name: object_type for object_type in project.object_types}
    methods: set[str | None] = set()
    properties: set[str | None] = set()
    entries: list[Entry] = []
    items: dict[PathReference, _Item] = {}
    type_keys = (k for k in inventory if k.startswith(_TYPE_PREFIX))
    for type_key in sorted(type_keys):
        type_name = type_key.removeprefix(_TYPE_PREFIX)
        for item_name in sorted(inventory[type_key]):
            item = _item(inventory[type_key][item_name])
            reference = _reference(item_name, project.syntax)
            if reference is None or reference in items:
                continue
            if reference.is_folder:
                matlab_name = folder_namespace(placement(reference), project.version)
            elif reference.namespace:
                matlab_name = ".".join(name[1:] for name in reference.folders)
            else:
                matlab_name = reference.name if item.shown == _SAME else item.shown
            object_type = types.get(type_name)
            if _is_method(object_type):
                methods.add(matlab_name)
            elif object_type == ATTRIBUTE:
                properties.add(matlab_name)
            if type_key in disabled:
                continue
            entries.append(
                Entry(
                    reference,
                    matlab_name,
                    object_type,
                    by_hand=reference.name is not None,
                )
            )
            items[reference] = item
    shared = (methods & properties) - {None}

    def table(*, of_properties: bool) -> NameTable:
        """Return the table where a shared name finds the property, or the method."""
        return NameTable(
            (
                replace(entry, matlab_name=None)
                if entry.matlab_name in shared
                and (
                    _is_method(entry.object_type)
                    if of_properties
                    else entry.object_type == ATTRIBUTE
                )
                else entry
                for entry in entries
            ),
            project.syntax,
        )

    return _Inventory(
        name, table(of_properties=False), table(of_properties=True), items
    )


class _Tables:
    """The name tables of the inventories, made when first searched."""

    def __init__(self) -> None:
        self._kept: dict[tuple[str, frozenset[str]], tuple[object, _Inventory]] = {}

    def of(
        self,
        env: BuildEnvironment,
        names: Iterable[str],
        disabled: frozenset[str],
    ) -> list[_Inventory]:
        """Return the tables of the named inventories, in the order given.

        The tables leave out the items of the types that ``disabled`` names.
        A table is made again when intersphinx holds another inventory under
        its name.
        """
        held = InventoryAdapter(env).named_inventory
        found: list[_Inventory] = []
        for name in names:
            inventory = held[name]
            kept = self._kept.get((name, disabled))
            if kept is None or kept[0] is not inventory:
                table = _table(name, inventory, _this_project(env), disabled)
                kept = (inventory, table)
                self._kept[name, disabled] = kept
            found.append(kept[1])
        return found


@dataclass(frozen=True)
class _Candidate:
    inventory: _Inventory
    found: Found

    @property
    def item(self) -> _Item:
        return self.inventory.items[self.found.entry.reference]


def _name_in(text: str) -> str:
    """Return the name a role's text gives: without a final ``()``."""
    return text.strip().removesuffix("()")


def _title(item: _Item) -> str:
    if not item.version:
        return f"(in {item.project})"
    version = f"v{item.version}" if item.version[0].isdigit() else item.version
    return f"(in {item.project} {version})"


def _content(contnode: TextElement, text: str) -> TextElement:
    """Return a node of the class and classes of ``contnode`` with this text."""
    return type(contnode)(text, text, classes=list(contnode["classes"]))


def _link(
    node: pending_xref, contnode: TextElement, item: _Item, shown: str | None
) -> Element:
    uri = item.uri
    if "://" not in uri:
        uri = "../" * str(node.get("refdoc", "")).count("/") + uri
    link = nodes.reference("", "", internal=False, refuri=uri, reftitle=_title(item))
    if shown is not None:
        contnode = _content(contnode, shown)
    link += contnode
    return link


def _without_prefix(contnode: TextElement, prefix: str | None) -> TextElement:
    """Drop a leading ``<inventory>:`` from the role's content."""
    text = contnode.astext()
    if prefix is None or not text.startswith(f"{prefix}:"):
        return contnode
    return _content(contnode, text.removeprefix(f"{prefix}:"))


def _disabled(env: BuildEnvironment) -> frozenset[str] | None:
    """Return the types of items that an implicit lookup leaves out.

    They are what ``intersphinx_disabled_reftypes`` names; `None` when it
    leaves out every type, with ``*`` or ``mat:*``.
    """
    disabled = frozenset(getattr(env.config, "intersphinx_disabled_reftypes", ()))
    return None if not disabled.isdisjoint(_ALL_DISABLED) else disabled


def _rank(
    result: Found | NotFound, found: Found, accepts: frozenset[ObjectType] | None
) -> int:
    """How near an object is to what a role takes, `_OTHER` for one of another type.

    The only folder of a namespace is the namespace, after a namespace object.
    """
    if found is result:
        return 0
    entry = found.entry
    is_namespace = entry.object_type == FOLDER and entry.matlab_name is not None
    return 1 if is_namespace and NAMESPACE in (accepts or ()) else _OTHER


def _nearest(
    ranked: list[tuple[int, _Candidate]], *, taken_only: bool
) -> list[_Candidate]:
    """Return the candidates of the lowest rank, one for each address.

    The type a role names does not choose, but between projects.
    """
    best = min((rank for rank, _ in ranked), default=_OTHER)
    if taken_only and best == _OTHER:
        return []
    unique: dict[str, _Candidate] = {}
    for rank, candidate in ranked:
        if rank == best:
            unique.setdefault(candidate.item.uri, candidate)
    return list(unique.values())


def _resolved(
    env: BuildEnvironment,
    tables: _Tables,
    node: pending_xref,
    contnode: TextElement,
    inventory: str | None,
    *,
    implicit: bool,
    taken_only: bool = False,
) -> Element | None:
    """Look a node up in the inventories; the node it becomes, or `None`.

    With ``taken_only`` an item of a type that the role does not take is none.

    An implicit lookup, a plain role without ``<inventory>:``, keeps the
    opt-out of ``intersphinx_disabled_reftypes``, as intersphinx does: ``*``
    and ``mat:*`` search nothing, and ``mat:<type>`` leaves the items of that
    type out of the tables.
    """
    lookup = domain.lookup_of(env, node)
    text, role = lookup.text, str(node["reftype"])
    held = InventoryAdapter(env).named_inventory
    prefix = None
    if inventory is not None:
        names = [inventory]
    else:
        before, colon, after = text.partition(":")
        if colon and before in held:
            prefix, text, names = before, after, [before]
        else:
            names = sorted(held)
    if text.startswith(".") or role == SIDECAR.role:
        # Another project has no current folder to read a path from, and no
        # inventory has a sidecar doc.
        return None
    disabled = _disabled(env) if implicit and prefix is None else frozenset()
    if disabled is None:
        return None
    inventories = tables.of(env, names, disabled)
    accepts = role_accepts(role, _this_project(env).object_types)
    context = Context(accepts=accepts)
    ranked: list[tuple[int, _Candidate]] = []
    only_member = False
    for searched in inventories:
        table = searched.properties if takes_property(accepts) else searched.table
        result = resolve(table, text, context)
        found = result if isinstance(result, Found) else result.other
        if found is None:
            continue
        object_type = found.entry.object_type
        if lookup.memberless and object_type is not None and object_type.member:
            only_member = True
            continue
        candidate = _Candidate(searched, found)
        if (
            object_type == NAMESPACE
            and candidate.item.shown == _SAME
            and NAMESPACE not in (accepts or ())
        ):
            # The name finds something else there: a class that no page describes.
            continue
        ranked.append((_rank(result, found, accepts), candidate))
    unique = _nearest(ranked, taken_only=taken_only)
    if not node.get("refexplicit"):
        contnode = _without_prefix(contnode, prefix)
    if not unique:
        # The type of a field is no member: text, or intersphinx would link it.
        # Another type in another project may come later; an :external: role
        # leaves the name to intersphinx.
        return contnode if only_member and implicit and not ranked else None
    if len(unique) == 1:
        (found,) = unique
        item, entry = found.item, found.found.entry
        name = str(entry.reference) if item.shown == _SAME else item.shown
        shown = domain.role_text(env, node, text, name, entry.object_type)
        return _link(node, contnode, item, shown)
    if not lookup.quiet:
        labels = sorted(
            f"{candidate.inventory.name}:{candidate.found.reference}"
            for candidate in unique
        )
        message = _SEVERAL.format(_name_in(text), ", ".join(labels))
        warn(domain.warning_at("ambiguous", message, node.source, node.line))
    return contnode


def _is_quiet_name(env: BuildEnvironment, node: pending_xref) -> bool:
    """Whether ``matlab_external_names`` has the text of a node."""
    text = _name_in(domain.lookup_of(env, node).text)
    patterns = map(re.compile, env.config.matlab_external_names)
    return any(pattern.fullmatch(text) for pattern in patterns)


@dataclass(frozen=True)
class Resolvers:
    """The three things Sphinx calls, for one ``setup()`` call.

    Attributes
    ----------
    resolve_missing : MissingReference
        ``missing-reference`` before intersphinx: the link into another
        project, the text after a ``mat.ambiguous`` warning, the link to a member
        of this project that the role does not take, when no other project has
        what it takes, or `None`.
    keep_quiet : MissingReference
        ``missing-reference`` after intersphinx: the text without a warning
        for a quiet reference or a name of ``matlab_external_names``, and after
        a ``mat.off_path`` warning for a role in help text.
    role_resolver : type of SphinxPostTransform
        Resolves the ``mat`` references of intersphinx's ``:external:`` roles.
    """

    resolve_missing: MissingReference
    keep_quiet: MissingReference
    role_resolver: type[SphinxPostTransform]


def resolvers() -> Resolvers:
    """Return the callbacks and the post-transform, sharing one set of tables.

    Returns
    -------
    Resolvers
        The tables of the inventories are kept by this result alone.
    """
    tables = _Tables()

    def resolve_missing(
        app: Sphinx,
        env: BuildEnvironment,
        node: pending_xref,
        contnode: TextElement,
    ) -> Element | None:
        if node.get("refdomain") != _DOMAIN or "intersphinx" in node:
            return None
        # What the role takes, then a member of this project, then any type.
        made = _resolved(
            env, tables, node, contnode, None, implicit=True, taken_only=True
        )
        if made is None:
            made = domain.member_xref(env, app.builder, node, contnode)
        if made is None:
            made = _resolved(env, tables, node, contnode, None, implicit=True)
        return made

    def keep_quiet(
        app: Sphinx,  # noqa: ARG001 - the event's signature
        env: BuildEnvironment,
        node: pending_xref,
        contnode: TextElement,
    ) -> Element | None:
        if node.get("refdomain") != _DOMAIN:
            return None
        if domain.lookup_of(env, node).quiet or _is_quiet_name(env, node):
            return contnode
        warning = domain.off_path_warning(env, node)
        if warning is None:
            return None
        warn(warning)
        return contnode

    class RoleResolver(SphinxPostTransform):
        """Resolve the ``mat`` references of the ``:external:`` roles."""

        default_priority = 8

        def run(self, **kwargs: Any) -> None:  # noqa: ARG002 - Sphinx's signature
            for node in list(self.document.findall(pending_xref)):
                if "intersphinx" not in node or node.get("refdomain") != _DOMAIN:
                    continue
                contnode = node[0].deepcopy()
                assert isinstance(contnode, TextElement)
                inventory = node["inventory"]
                made = _resolved(
                    self.env, tables, node, contnode, inventory, implicit=False
                )
                if made is not None:
                    node.replace_self(made)

    return Resolvers(resolve_missing, keep_quiet, RoleResolver)
