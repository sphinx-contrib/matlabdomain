"""``external``: links into other projects, through intersphinx's inventories.

A ``mat`` reference that no described object of this project answers is
looked up in the inventories that ``sphinx.ext.intersphinx`` loaded, by the
lookup order of the project: `resolution.resolve`, on one name table for each
inventory. The module also keeps a build with ``-n`` quiet about names that
match ``matlab_external_names`` and about types written in a field.
"""

import re
import unicodedata
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from docutils import nodes
from docutils.nodes import Element, TextElement
from sphinx.addnodes import pending_xref
from sphinx.application import Sphinx
from sphinx.environment import BuildEnvironment
from sphinx.ext.intersphinx import InventoryAdapter
from sphinx.transforms.post_transforms import SphinxPostTransform

from sphinxcontrib.matlab import domain, output_names
from sphinxcontrib.matlab.model import FOLDER, NAMESPACE, ObjectType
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
    Ambiguous,
    Context,
    Entry,
    Found,
    NameTable,
    NotFound,
    advice,
    resolve,
    role_accepts,
)

MissingReference = Callable[
    [Sphinx, BuildEnvironment, pending_xref, TextElement], Element | None
]

_DOMAIN = "mat"
_TYPE_PREFIX = f"{_DOMAIN}:"
_SAME = "-"  # the shown name of an item whose shown name is its name
_HINT_FOLDERS = "use a path reference for one folder"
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
    """The name table of one inventory, with what its rows link to."""

    name: str
    table: NameTable
    items: Mapping[PathReference, _Item]
    choosers: Mapping[tuple[str, str], _Item]  # by name and type name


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


def _location(uri: str, base: str) -> str:
    """Return an item's address as the other project's ``objects.inv`` holds it.

    Intersphinx joins each address to the target URI of ``intersphinx_mapping``
    with `posixpath.join`; this takes that URI, and the ``/`` after it, off.
    """
    return uri.removeprefix(base).removeprefix("/")


def _table(
    name: str,
    inventory: Mapping[str, Any],
    base: str,
    project: _Project,
    disabled: frozenset[str],
) -> _Inventory:
    """Make the name table of one inventory: one row for each object item.

    The items of a type that ``disabled`` names are left out, whether or not
    this project has an object type of that name.
    """
    types = {object_type.name: object_type for object_type in project.object_types}
    entries: list[Entry] = []
    items: dict[PathReference, _Item] = {}
    at_name: dict[tuple[str, str], _Item] = {}
    type_keys = (k for k in inventory if k.startswith(_TYPE_PREFIX))
    for type_key in sorted(k for k in type_keys if k not in disabled):
        type_name = type_key.removeprefix(_TYPE_PREFIX)
        for item_name in sorted(inventory[type_key]):
            item = _item(inventory[type_key][item_name])
            if output_names.is_name_address(_location(item.uri, base)):
                at_name[item_name, type_name] = item
                continue
            reference = _reference(item_name, project.syntax)
            if reference is None or reference in items:
                continue
            if reference.is_folder:
                matlab_name = folder_namespace(placement(reference), project.version)
            else:
                matlab_name = reference.name if item.shown == _SAME else item.shown
            entries.append(Entry(reference, matlab_name, types.get(type_name)))
            items[reference] = item
    # Of the items at the address of a name, a chooser item stands beside the
    # objects of that name; any other is an object without a file. A private
    # file is on no chooser page.
    names = {
        entry.matlab_name for entry in entries if not placement(entry.reference).private
    }
    choosers = {key: item for key, item in at_name.items() if key[0] in names}
    for (item_name, type_name), item in at_name.items():
        reference = name_reference(item_name)
        if item_name not in names and reference and reference not in items:
            entries.append(Entry(reference, item_name, types.get(type_name)))
            items[reference] = item
    return _Inventory(name, NameTable(entries, project.syntax), items, choosers)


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
                _, (base, _) = env.config.intersphinx_mapping[name]
                project = _this_project(env)
                table = _table(name, inventory, base, project, disabled)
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


def _namespace_folder(
    inventories: list[_Inventory], text: str, accepts: frozenset[ObjectType] | None
) -> list[_Candidate]:
    """Step 5: the one public folder of a namespace that has no namespace object.

    The name is the text as `resolution.resolve` cleans it: without a
    final ``()``, in NFC. Folders with one address count once, as in step 6.
    """
    if accepts is not None and NAMESPACE not in accepts:
        return []
    name = unicodedata.normalize("NFC", _name_in(text))
    folders = [
        _Candidate(inventory, Found(entry))
        for inventory in inventories
        for entry in inventory.table.named(name)
        if entry.is_folder and not entry.private
    ]
    unique: dict[str, _Candidate] = {}
    for folder in folders:
        unique.setdefault(folder.item.uri, folder)
    return list(unique.values()) if len(unique) == 1 else []


def _several(
    node: pending_xref,
    contnode: TextElement,
    text: str,
    results: list[tuple[_Inventory, Ambiguous | Found]],
    candidates: list[_Candidate],
    accepts: frozenset[ObjectType] | None,
    env: BuildEnvironment,
) -> tuple[Element, str | None]:
    """Return what several candidates give: a chooser link, or the text."""
    if len({id(candidate.inventory) for candidate in candidates}) > 1:
        labels = sorted(
            f"{candidate.inventory.name}:{candidate.found.reference}"
            for candidate in candidates
        )
        message = f"{_name_in(text)!r} matches several objects: {', '.join(labels)}"
        return contnode, f"{message}; write one of them"
    inventory, ambiguous = next(
        (inventory, result)
        for inventory, result in results
        if isinstance(result, Ambiguous)
    )
    name = ambiguous.matlab_name
    if env.config.matlab_link_shadowed_files_to_chooser_pages and name is not None:
        accepted = None if accepts is None else {each.name for each in accepts}
        for (item_name, type_name), item in inventory.choosers.items():
            if item_name == name and (accepted is None or type_name in accepted):
                return _link(node, contnode, item, None), None
    return contnode, _advice(ambiguous)


def _advice(ambiguous: Ambiguous) -> str:
    """Return `resolution.advice`, with a hint that holds in another project.

    For folders of a namespace that the other project does not describe, the
    hint of `resolution.advice` offers what only this project could do.
    """
    message = advice(ambiguous)
    candidates = ambiguous.candidates
    folders = all(each.member is None and each.entry.is_folder for each in candidates)
    if folders and not ambiguous.namespace_listed:
        message = f"{message.rpartition('; ')[0]}; {_HINT_FOLDERS}"
    return message


def _disabled(env: BuildEnvironment) -> frozenset[str] | None:
    """Return the types of items that an implicit lookup leaves out.

    They are what ``intersphinx_disabled_reftypes`` names; `None` when it
    leaves out every type, with ``*`` or ``mat:*``.
    """
    disabled = frozenset(getattr(env.config, "intersphinx_disabled_reftypes", ()))
    return None if not disabled.isdisjoint(_ALL_DISABLED) else disabled


def _resolved(
    env: BuildEnvironment,
    tables: _Tables,
    node: pending_xref,
    contnode: TextElement,
    inventory: str | None,
    *,
    implicit: bool,
) -> Element | None:
    """Look a node up in the inventories; the node it becomes, or `None`.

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
    if text.startswith("."):
        # Another project has no current folder to read a path from.
        return None
    disabled = _disabled(env) if implicit and prefix is None else frozenset()
    if disabled is None:
        return None
    inventories = tables.of(env, names, disabled)
    accepts = role_accepts(role, _this_project(env).object_types)
    context = Context(role=role, accepts=accepts)
    results: list[tuple[_Inventory, Ambiguous | Found]] = []
    for searched in inventories:
        result = resolve(searched.table, text, context)
        if not isinstance(result, NotFound):
            results.append((searched, result))
    candidates: list[_Candidate] = []
    for searched, result in results:
        found = (result,) if isinstance(result, Found) else result.candidates
        candidates.extend(_Candidate(searched, each) for each in found)
    if not candidates:
        candidates = _namespace_folder(inventories, text, accepts)
    unique: dict[str, _Candidate] = {}
    for candidate in candidates:
        unique.setdefault(candidate.item.uri, candidate)
    if not node.get("refexplicit"):
        contnode = _without_prefix(contnode, prefix)
    if not unique:
        return None
    if len(unique) == 1:
        found = next(iter(unique.values()))
        item, entry = found.item, found.found.entry
        name = str(entry.reference) if item.shown == _SAME else item.shown
        shown = domain.role_text(env, node, text, name, entry.object_type)
        return _link(node, contnode, item, shown)
    several = list(unique.values())
    made, message = _several(node, contnode, text, results, several, accepts, env)
    if message is not None and not lookup.quiet:
        warn(domain.warning_at("ambiguous", message, node.source, node.line))
    return made


def _quiet_names(env: BuildEnvironment) -> list[re.Pattern[str]]:
    return [re.compile(pattern) for pattern in env.config.matlab_external_names]


@dataclass(frozen=True)
class Resolvers:
    """The three things Sphinx calls, for one ``setup()`` call.

    Attributes
    ----------
    resolve_missing : MissingReference
        ``missing-reference`` before intersphinx: the link into another
        project, the text after a ``mat.ambiguous`` warning, or `None`.
    keep_quiet : MissingReference
        ``missing-reference`` after intersphinx: the text without a warning
        for a quiet reference or a name of ``matlab_external_names``.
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
        app: Sphinx,  # noqa: ARG001 - the event's signature
        env: BuildEnvironment,
        node: pending_xref,
        contnode: TextElement,
    ) -> Element | None:
        if node.get("refdomain") != _DOMAIN or "intersphinx" in node:
            return None
        return _resolved(env, tables, node, contnode, None, implicit=True)

    def keep_quiet(
        app: Sphinx,  # noqa: ARG001 - the event's signature
        env: BuildEnvironment,
        node: pending_xref,
        contnode: TextElement,
    ) -> Element | None:
        if node.get("refdomain") != _DOMAIN:
            return None
        lookup = domain.lookup_of(env, node)
        text = _name_in(lookup.text)
        if lookup.quiet or any(p.fullmatch(text) for p in _quiet_names(env)):
            return contnode
        return None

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
