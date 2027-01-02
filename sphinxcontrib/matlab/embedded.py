"""``embedded``: text of a project file rendered into the page that asks for it.

Help text that a documenter wrote, and a sidecar doc, are parsed into the
page's document as if the page held them. Two things hold for such text and
are hidden here: a relative path in it resolves from the folder of the file it
is written in, on whichever page renders it, and a warning about it names that
file and its line. A text that is already being rendered on the page is
refused, so nesting ends.

What is being rendered is kept in ``env.temp_data``, which Sphinx empties for
each page. Nothing is kept in a module-level variable.
"""

import glob
import os
import re
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from docutils import nodes
from docutils.nodes import Element, Node
from docutils.parsers.rst.states import RSTState
from docutils.statemachine import StringList
from sphinx.addnodes import download_reference, pending_xref
from sphinx.environment import BuildEnvironment
from sphinx.util.docutils import switch_source_input
from sphinx.util.nodes import nested_parse_with_titles

from sphinxcontrib.matlab.domain import help_source, of, source_file, warning_at
from sphinxcontrib.matlab.naming import PathReference
from sphinxcontrib.matlab.reporting import warn

# --- Where text comes from --------------------------------------------------


@dataclass(frozen=True)
class Origin:
    """One text of one project file.

    Attributes
    ----------
    path : Path
        The absolute path of the file.
    line_of : sequence of int or None, or None
        For each line of the text, from 0, its line in the file, from 1;
        `None` when the text is the whole file.
    help_of : PathReference or None
        The object whose help text it is; `None` for a whole file.
    """

    path: Path
    line_of: Sequence[int | None] | None = None
    help_of: PathReference | None = None

    @property
    def source(self) -> str:
        """The docutils source of each line of the text."""
        if self.help_of is None:
            return self.path.as_posix()
        return help_source(self.path, self.help_of)

    def line(self, index: int) -> int:
        """Return the file line of line ``index`` of the text."""
        if self.line_of is not None and index < len(self.line_of):
            line = self.line_of[index]
            if line is not None:
                return line
        return index + 1


def lines_from(lines: Sequence[str], origin: Origin) -> StringList:
    """Return lines that report the source and file lines of ``origin``.

    Parameters
    ----------
    lines : sequence of str
        The lines of the text.
    origin : Origin
        Where they come from.

    Returns
    -------
    StringList
        Line ``i`` has ``origin.source`` and reports ``origin.line(i)``.
    """
    items = [(origin.source, origin.line(index) - 1) for index in range(len(lines))]
    return StringList(list(lines), items=items)


# --- What parsing gives -----------------------------------------------------

LINK = "link"
IMAGE = "image"


@dataclass(frozen=True)
class Missing:
    """A target that does not exist.

    Attributes
    ----------
    what : str
        `LINK` or `IMAGE`.
    target : str
        The target as written.
    path : Path
        The file it is written in.
    line : int or None
        Its line there.
    """

    what: str
    target: str
    path: Path
    line: int | None


@dataclass(frozen=True)
class Parsed:
    """The nodes of a text, and the targets in it that do not exist.

    Attributes
    ----------
    nodes : list of Node
        The nodes.
    missing : tuple of Missing
        The targets that do not exist, in the order they were met.
    refused : bool
        The text was being rendered already: nothing was parsed.
    """

    nodes: list[Node]
    missing: tuple[Missing, ...] = ()
    refused: bool = False


Parse = Callable[[StringList, Element], None]

# --- The state of the running calls -----------------------------------------

_RUNS = "mat:embedded"
_SEEN = "mat:embedded-seen"


@dataclass
class _Run:
    """One running call of `parse_into`."""

    key: tuple[Path, PathReference | None]
    embedded: set[Path]
    missing: list[Missing] = field(default_factory=list)


def _runs(env: BuildEnvironment) -> list[_Run]:
    return cast(list[_Run], env.temp_data.setdefault(_RUNS, []))


def _text_of(root: Path | None, origin: Origin) -> str:
    """Return how the refusal names a text."""
    if origin.help_of is not None:
        return f"the help text of {origin.help_of}"
    if root is not None and origin.path.is_relative_to(root):
        return f"/{origin.path.relative_to(root).as_posix()}"
    return origin.path.as_posix()


# --- Relative paths ---------------------------------------------------------

_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")


def _left_as_written(target: str) -> bool:
    """Whether a target has a scheme, starts with ``/`` or ``#``, or is absolute."""
    return (
        not target
        or target.startswith(("/", "#", "\\"))
        or _SCHEME.match(target) is not None
        or Path(target).is_absolute()
    )


def _from_srcdir(env: BuildEnvironment, path: Path) -> str | None:
    """Return a path from the Sphinx source directory, with ``/``; `None` from none."""
    try:
        return Path(os.path.relpath(path, env.srcdir)).as_posix()
    except ValueError:  # another drive
        return None


def _joined(folder: Path, target: str) -> Path:
    return Path(os.path.normpath(folder / target))


def _exists(path: Path) -> bool:
    if path.name.endswith(".*"):
        stem = path.name.removesuffix(".*")
        return any(path.parent.glob(f"{glob.escape(stem)}.*"))
    return path.exists()


def _where(node: Element) -> tuple[Path | None, int | None]:
    """Return the file and line of a node.

    They are those of the node that holds it (`_holder`), and the line is
    counted on in that node's text, to the place of its own text there
    (`_place`).
    """
    holder = _holder(node)
    if holder is None:
        return None, None
    line = holder.line
    if line is not None and holder is not node and node.rawsource:
        found = _place(holder, node)
        line += holder.rawsource.count("\n", 0, max(found, 0))
    return source_file(holder.source), line


def _holder(node: Element) -> Element | None:
    """Return the node whose file and line hold those of ``node``.

    It is the nearest node with a source, from ``node`` up, but a node in the
    text of a paragraph or another text element with a source is held by that
    element: docutils gives such a node no line, or, as Sphinx gives the node
    of a role, the line where that text starts.
    """
    parent = node.parent
    if isinstance(parent, nodes.TextElement) and parent.source:
        return parent
    current: Element | None = node
    while current is not None and not current.source:
        current = current.parent
    return current


def _place(holder: Element, node: Element) -> int:
    """Return where the text of ``node`` stands in that of ``holder``, or -1.

    The nodes below ``holder`` stand in its text in their order, so each is
    looked for after the end of the one before it: the same text in a node
    before ``node``, such as a literal, is not its place. A node that holds
    ``node`` or stands in the text of another, such as the text of a role or
    the target of a link, is passed over.
    """
    below = list(holder.findall(nodes.Element, include_self=False))
    cursor = 0
    last: Element | None = None
    for other in below[: below.index(node)]:
        if (
            not other.rawsource
            or isinstance(other, nodes.Invisible)
            or _below(node, other)
            or (last is not None and _below(other, last))
        ):
            continue
        found = holder.rawsource.find(other.rawsource, cursor)
        if found >= 0:
            cursor, last = found + len(other.rawsource), other
    return holder.rawsource.find(node.rawsource, cursor)


def _below(node: Node, other: Node) -> bool:
    """Whether ``node`` stands below ``other`` in the tree."""
    parent = node.parent
    while parent is not None and parent is not other:
        parent = parent.parent
    return parent is other


@contextmanager
def _relfn2path(env: BuildEnvironment, state: RSTState, run: _Run) -> Iterator[None]:
    """Resolve a name that embedded text gives a directive from its own folder."""
    had = "relfn2path" in vars(env)
    outer = env.relfn2path
    document = state.document

    def relfn2path(filename: str | Path, docname: str | None = None) -> tuple[str, str]:
        current = source_file(document.current_source)
        name = os.fspath(filename)
        if docname is None and current in run.embedded and not _left_as_written(name):
            target = _joined(current.parent, name)
            run.embedded.add(target)
            relative = _from_srcdir(env, target) or target.as_posix()
            return relative, os.fspath(target)
        return outer(filename, docname)

    # An instance attribute in place of the method, for this parse only.
    env.relfn2path = relfn2path  # type: ignore[method-assign] - put back below
    try:
        yield
    finally:
        if had:
            env.relfn2path = outer  # type: ignore[method-assign] - what was there
        else:
            del env.relfn2path


def link_node(
    env: BuildEnvironment,
    target: str,
    path: Path,
    line: int | None,
    *,
    text: str | None = None,
) -> Element | None:
    """Return the node a relative link written in a project file becomes.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    target : str
        The target as written; a fragment after ``#`` is split off.
    path : Path
        The file it is written in.
    line : int or None
        Its line there.
    text : str or None
        The link's own text; `None` when it has none.

    Returns
    -------
    Element or None
        A reference of the role ``sidecar`` to a sidecar doc, of the role
        ``obj`` to a file or folder of the index, a download of another file that
        exists, or `None` when the link stays as written. A target that does
        not exist is a `Missing` of the running `parse_into`, and a dependency
        of the page.
    """
    uri, _, fragment = target.partition("#")
    if _left_as_written(uri):
        return None
    file = _joined(path.parent, uri)
    index = of(env).index
    sidecar = next(
        (record for record in index.sidecars.values() if record.path == file), None
    )
    if sidecar is not None:
        node = _reference(env, "sidecar", sidecar.reference, text, nodes.inline)
        node["reftargetid"] = fragment
        return node
    record = next(
        (record for record in index.files.values() if record.path == file), None
    )
    if record is not None:
        shown = (
            text if text is not None else record.matlab_name or str(record.reference)
        )
        node = _reference(env, "obj", record.reference, shown, nodes.literal)
        node["refexplicit"] = text is not None
        return node
    folder = next(
        (record for record in index.folders.values() if record.path == file), None
    )
    if folder is not None:
        # A class folder is described through its class.
        target_reference = folder.class_file or folder.reference
        shown = text if text is not None else str(folder.reference)
        node = _reference(env, "obj", target_reference, shown, nodes.literal)
        node["refexplicit"] = text is not None
        return node
    relative = _from_srcdir(env, file)
    if file.is_file():
        if relative is None:  # another drive: left as written
            return None
        shown = text if text is not None else uri
        node = download_reference(
            "",
            "",
            nodes.literal(shown, shown, classes=["xref", "download"]),
            refdoc=env.docname,
            refdomain="",
            reftype="download",
            refexplicit=True,
            refwarn=False,
            reftarget=f"/{relative}",
        )
        node.source, node.line = path.as_posix(), line
        return node
    runs = _runs(env)
    if runs:
        runs[-1].missing.append(Missing(LINK, target, path, line))
    env.note_dependency(file)
    return None


def _reference(
    env: BuildEnvironment,
    role: str,
    reference: PathReference,
    text: str | None,
    inner: type[nodes.TextElement],
) -> pending_xref:
    shown = text or ""
    return pending_xref(
        "",
        inner(shown, shown, classes=["xref", "mat", f"mat-{role}"]),
        refdoc=env.docname,
        refdomain="mat",
        reftype=role,
        refexplicit=text is not None,
        refwarn=True,
        reftarget=str(reference),
    )


def _resolve_paths(env: BuildEnvironment, holder: Element, run: _Run) -> None:
    """Resolve the relative paths of the embedded text below ``holder``.

    A node that a call met is not met again by an outer call. The nodes are
    kept, not only their ids, so no id is used again while the page is read.
    The ``:target:`` of an image is left as written, as on a page.
    """
    seen = cast(dict[int, Node], env.temp_data.setdefault(_SEEN, {}))
    targets = _named_targets(holder)
    for node in list(holder.findall(nodes.Element)):
        if id(node) in seen:
            continue
        seen[id(node)] = node
        if isinstance(node, nodes.reference) and node in targets:
            _resolve_link(env, node, run, targets[node])
        elif isinstance(node, nodes.image):
            _resolve_file(env, node, "uri", IMAGE, run)
        elif isinstance(node, download_reference):
            _resolve_file(env, node, "reftarget", LINK, run)
        elif (
            isinstance(node, nodes.reference)
            and "refuri" in node
            and node.next_node(nodes.image) is None
        ):
            _resolve_link(env, node, run)


def _resolve_file(
    env: BuildEnvironment, node: Element, attribute: str, what: str, run: _Run
) -> None:
    path, line = _where(node)
    target = str(node[attribute])
    if path is None or path not in run.embedded or _left_as_written(target):
        return
    file = _joined(path.parent, target)
    relative = _from_srcdir(env, file)
    if relative is None:
        return
    if not _exists(file):
        run.missing.append(Missing(what, target, path, line))
    node[attribute] = f"/{relative}"


def _named_targets(holder: Element) -> dict[Element, Element]:
    """Return the external target of each reference to one by name below ``holder``.

    docutils gives such a reference its target's address only after the page
    is parsed. A named reference (``notes_``) finds the target of its name
    below ``holder``; the anonymous ones (``notes__``) find the anonymous
    targets in their order, when there are as many of each. A target
    elsewhere on the page is the page's.
    """
    named: dict[str, Element] = {}
    anonymous: list[Element] = []
    for target in holder.findall(nodes.target):
        if target.get("anonymous"):
            anonymous.append(target)
        elif "refuri" in target:
            named.update(dict.fromkeys(target["names"], target))
    found: dict[Element, Element] = {}
    references = [
        node for node in holder.findall(nodes.reference) if "refuri" not in node
    ]
    by_order = [node for node in references if node.get("anonymous")]
    if len(by_order) == len(anonymous):
        found.update(zip(by_order, anonymous, strict=True))
    for node in references:
        target = named.get(node.get("refname", ""))
        if target is not None:
            found[node] = target
    return {node: target for node, target in found.items() if "refuri" in target}


def _resolve_link(
    env: BuildEnvironment, node: Element, run: _Run, target_node: Element | None = None
) -> None:
    """Resolve a reST hyperlink, by its own address or by that of its target.

    The link is at the reference's file and line: a target has no source.
    """
    path, line = _where(node)
    target = str((node if target_node is None else target_node)["refuri"])
    if path is None or path not in run.embedded:
        return
    own = node.astext()
    text = None if own in {target, ""} else own
    made = link_node(env, target, path, line, text=text)
    if made is not None:
        made.source, made.line = node.source or path.as_posix(), line
        node.replace_self(made)
        if target_node is not None and target_node.get("anonymous"):
            # docutils counts the anonymous references against these targets.
            target_node.parent.remove(target_node)


# --- Parsing ----------------------------------------------------------------


def _help_files(lines: StringList) -> Iterator[Path]:
    """Yield the file of each line of help text: its source names an object."""
    for source, _ in lines.items:
        file = source_file(source)
        # The source of a page's own lines, or of a file it includes, is a path.
        if file is not None and Path(os.path.abspath(source)) != file:
            yield file


def parse_into(
    state: RSTState,
    lines: StringList,
    origin: Origin,
    *,
    parse: Parse | None = None,
) -> Parsed:
    """Parse text of project files into the document of ``state``.

    Parameters
    ----------
    state : RSTState
        The state of the directive that asks.
    lines : StringList
        What to parse; each line carries its own source and line.
    origin : Origin
        The text that was asked for; the key of the refusal.
    parse : callable or None
        What turns lines into nodes below an element; without it the lines
        are reST, parsed with section titles allowed.

    Returns
    -------
    Parsed
        The nodes, the targets that do not exist, and whether the text was
        refused because it is being rendered already.
    """
    env: BuildEnvironment = state.document.settings.env
    runs = _runs(env)
    key = (origin.path, origin.help_of)
    if any(run.key == key for run in runs):
        source, line = state.state_machine.get_source_and_line()
        text = _text_of(of(env).settings.root, origin)
        message = (
            f"{text} is already being rendered here and cannot be rendered "
            "inside itself"
        )
        warn(warning_at("directive", message, source, line))
        return Parsed([], refused=True)
    run = _Run(key, {origin.path, *_help_files(lines)})
    holder = nodes.container()
    document = state.document
    saved: tuple[Any, Any] = (document.get("source"), document.current_source)
    runs.append(run)
    try:
        with _relfn2path(env, state, run), switch_source_input(state, lines):
            if parse is None:
                nested_parse_with_titles(state, lines, holder)
            else:
                document["source"] = document.current_source = origin.source
                parse(lines, holder)
        _resolve_paths(env, holder, run)
    finally:
        runs.pop()
        document["source"], document.current_source = saved
    return Parsed(list(holder.children), tuple(run.missing))
