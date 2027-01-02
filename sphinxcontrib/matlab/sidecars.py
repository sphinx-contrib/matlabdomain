"""``sidecars``: a sidecar doc rendered into the page that names it.

``mat:autosidecar`` renders a reST or Markdown file that sits beside the code.
The module reads and decodes the file, has `embedded` parse it, gives it a
title and a section, and records it in the page records, so that
``:mat:sidecar:`` links to it, the page is read again when the file changes,
and the API check knows its missing targets. It also keeps sidecar docs out of
Sphinx's own documents.

It hides how a Markdown file is parsed with MyST into the middle of a page:
MyST is imported when the first Markdown sidecar doc is rendered, never when
the module is imported, so only a project with Markdown sidecar docs needs it.
"""

import os
import re
import unicodedata
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, cast

from docutils import nodes
from docutils.nodes import Element, Node
from docutils.parsers.rst import directives
from docutils.parsers.rst.states import RSTState
from docutils.statemachine import StringList
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import clean_astext

from sphinxcontrib.matlab import config as config_values
from sphinxcontrib.matlab.domain import (
    SIDECAR_SLUGS,
    Project,
    context,
    current_kept,
    of,
    sidecar_path,
    source_file,
    warning_at,
)
from sphinxcontrib.matlab.embedded import (
    IMAGE,
    Origin,
    Parse,
    lines_from,
    link_node,
    parse_into,
)
from sphinxcontrib.matlab.file_text import decode
from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.model import SIDECAR, ProjectWarning
from sphinxcontrib.matlab.naming import (
    ROOT,
    PathReference,
    bringing_folder,
    is_path,
    resolve_relative,
    sidecar_anchor,
)
from sphinxcontrib.matlab.page_records import Described, MissingTarget
from sphinxcontrib.matlab.reporting import warn
from sphinxcontrib.matlab.walk import (
    OFF_PATH_SETTING,
    SEARCH_PATH_SETTING,
    SIDECAR_SUFFIXES,
    Selection,
    is_within,
    walk,
)

if TYPE_CHECKING:
    from sphinx.application import Sphinx
    from sphinx.config import Config
    from sphinx.environment import BuildEnvironment

_SUFFIXES = "matlab_src_sidecar_suffixes"
_ROOT = "matlab_src_code_project_root"
_EXCLUDE = "matlab_src_exclude_patterns"
_MARKDOWN, _REST = SIDECAR_SUFFIXES
# The heading slugs of the Markdown sidecar docs a page rendered, by the path
# of each file, kept on the page's document until `merge_slugs`.
_SLUGS = "mat:sidecar-slugs"
_MYST_SLUGS = "myst_slugs"
# The oldest myst-parser that the `markdown` extra allows, as (major, minor).
_MYST_FLOOR = (5, 2)


# --- The directive ----------------------------------------------------------


class AutoSidecar(SphinxDirective):
    """``.. mat:autosidecar:: <path>``: render one sidecar doc."""

    required_arguments = 1
    final_argument_whitespace = True
    option_spec = {"no-title": directives.flag}  # noqa: RUF012 - docutils reads it from the class

    def run(self) -> list[Node]:
        """Render the sidecar doc, or warn that the argument names none."""
        project = of(self.env)
        project.records.note_lookup(self.env.docname)
        argument = self.arguments[0].strip()
        folder = context(self.env)[0].folder or ROOT
        text = unicodedata.normalize("NFC", argument)
        path = resolve_relative(text, folder)
        index = project.index
        reference = next(
            (found for found in index.sidecars if str(found) == path), None
        )
        if reference is None:
            source, line = self.get_source_info()
            warn(
                warning_at(
                    "sidecar", _not_found(argument, path, folder, project), source, line
                )
            )
            return []
        rendered = render(
            self.state, self.lineno, reference, no_title="no-title" in self.options
        )
        return rendered or []


def _not_found(
    argument: str, path: str | None, current_folder: PathReference, project: Project
) -> str:
    """Return the warning for an argument that is no sidecar doc."""
    if not is_path(argument):
        text = unicodedata.normalize("NFC", argument)
        paths = {str(reference) for reference in project.index.sidecars}
        instead = sidecar_path(text, current_folder, paths)
        path_of_it = "its path" if instead is None else instead
        return (
            f"{argument} is not a sidecar doc: write {path_of_it}; a path starts "
            "with /, ./ or ../."
        )
    nothing = (
        f"{argument} is not a sidecar doc: no file below {_ROOT} has this "
        "path reference."
    )
    if path is None:  # above the project root
        return nothing
    folders = [
        str(folder.reference)
        for folder in project.index.folders.values()
        if folder.sphinx_project and path.startswith(str(folder.reference))
    ]
    if folders:
        folder = max(folders, key=len)
        return (
            f"{argument} is not a sidecar doc: {folder} has a conf.py, so its "
            "files are the pages of another Sphinx project."
        )
    settings = project.settings
    if PurePosixPath(path).suffix not in settings.sidecar_suffixes:
        return f"{argument} is not a sidecar doc (see {_SUFFIXES})."
    reference = _reference_of(path)
    if reference is None:
        return nothing
    if not Selection(settings).brings(reference.folder):
        return (
            f"{argument} is not a sidecar doc: {bringing_folder(reference)} is in "
            f"neither {SEARCH_PATH_SETTING} nor {OFF_PATH_SETTING}."
        )
    pattern = next(
        (
            pattern
            for pattern in settings.exclude
            if Selection(replace(settings, exclude=(pattern,))).excludes(reference)
        ),
        None,
    )
    if pattern is not None:
        return f"{argument} is not a sidecar doc: {_EXCLUDE} has {pattern!r}."
    return nothing


def _reference_of(path: str) -> PathReference | None:
    """Return the reference of the file of a path; `None` for no name."""
    *folders, name = path.removeprefix("/").split("/")
    reference = ROOT
    try:
        for folder in folders:
            reference = reference.with_folder(folder)
        return reference.with_file(name)
    except ValueError:
        return None


# --- Rendering --------------------------------------------------------------


def render(
    state: RSTState, lineno: int, reference: PathReference, *, no_title: bool = False
) -> list[Node] | None:
    """Render a sidecar doc into the page being read.

    Parameters
    ----------
    state : RSTState
        The state of the directive that asks.
    lineno : int
        The line of that directive.
    reference : PathReference
        The sidecar doc's path reference.
    no_title : bool
        Leave the sidecar doc's own heading out.

    Returns
    -------
    list of Node or None
        The nodes; an empty list when the file cannot be read. `None` when the
        index has no such sidecar doc, and nothing is noted then; also when
        the sidecar doc is being rendered already, and then it is noted as
        rendered and nothing else.
    """
    env: BuildEnvironment = state.document.settings.env
    project = of(env)
    record = project.index.sidecars.get(reference)
    if record is None:
        return None
    page = env.docname
    records = project.records
    records.note_rendered(page, reference, record.stamp)
    path = record.path
    try:
        data = path.read_bytes()
    except OSError as error:
        reason = error.strerror or str(error)
        warn(
            ProjectWarning(
                "parse_error", f"{reference} cannot be read ({reason}).", path, 1
            )
        )
        env.note_reread()
        return []
    decoded = decode(data, "utf-8")
    if decoded.replaced:
        warn(
            ProjectWarning(
                "encoding",
                f"{reference} is not valid {decoded.encoding}; the invalid bytes "
                "are replaced.",
                path,
                decoded.line,
            )
        )
    origin = Origin(path)
    lines = lines_from(decoded.text.splitlines(), origin)
    markdown = path.suffix == _MARKDOWN
    with current_kept(env):
        parsed = parse_into(
            state, lines, origin, parse=_markdown(state, path) if markdown else None
        )
    if parsed.refused:
        return None
    for missing in parsed.missing:
        records.note_missing(
            page,
            MissingTarget(
                reference,
                missing.what == IMAGE,
                missing.target,
                missing.path,
                missing.line,
            ),
        )
    result, title, section = _titled(state, reference, path, parsed.nodes, no_title)
    source, line = state.state_machine.get_source_and_line(lineno)
    written = source_file(source) or Path(env.doc2path(page))
    anchor = sidecar_anchor(reference)
    if records.note_described(
        Described(
            reference, None, SIDECAR.name, page, anchor, written, line, title=title
        )
    ):
        if section is None:
            section = nodes.target("", "")
            result.insert(0, section)
        section["ids"].append(anchor)
        state.document.set_id(section)
    return result


def _titled(
    state: RSTState,
    reference: PathReference,
    path: Path,
    result: list[Node],
    no_title: bool,
) -> tuple[list[Node], str, Element | None]:
    """Return the nodes, the title, and the section that has it, if one is left."""
    first = next(
        (i for i, node in enumerate(result) if isinstance(node, nodes.section)), None
    )
    name = path.name
    if first is None:
        if no_title:
            return result, name, None
        warn(
            ProjectWarning(
                "sidecar",
                f"{reference} has no heading; its file name is its title.",
                path,
                1,
            )
        )
        section = nodes.section("", nodes.title(name, name), *result)
        section["names"].append(nodes.fully_normalize_name(name))
        state.document.note_implicit_target(section, section)
        return [section], name, section
    section = cast(nodes.section, result[first])
    title = clean_astext(cast(Element, section[0])).strip()
    if not title:
        title = name
        if not no_title:
            warn(
                ProjectWarning(
                    "sidecar",
                    f"{reference} has an empty first heading; its file name is "
                    "its title.",
                    path,
                    section.line or 1,
                )
            )
    if no_title:
        result[first : first + 1] = section.children[1:]
        return result, title, None
    return result, title, section


# --- Markdown ---------------------------------------------------------------


def _markdown(state: RSTState, path: Path) -> Parse:
    """Return what parses the lines of the Markdown sidecar doc ``path``."""
    document = state.document
    env = document.settings.env

    def parse(lines: StringList, holder: Element) -> None:
        from myst_parser.parsers.mdit import create_md_parser

        parser = create_md_parser(env.myst_config, _renderer_class(path))
        parser.options["document"] = document
        parser.options["current_node"] = holder
        parser.render("\n".join(lines), {})

    return parse


def _renderer_class(sidecar: Path) -> type:
    """Make MyST's Sphinx renderer, changed to render ``sidecar`` into a page."""
    from myst_parser.mdit_to_docutils.sphinx_ import SphinxRenderer
    from myst_parser.warnings_ import create_warning

    class SidecarRenderer(SphinxRenderer):
        """MyST's renderer for one sidecar doc below an element of a page."""

        def setup_render(self, options: dict[str, Any], env: Any) -> None:
            """Put the sections of the file below the element, not the document."""
            super().setup_render(options, env)
            self._level_to_section = cast(Any, {0: self.current_node})
            env["temp_root_node"] = self.current_node

        def create_warning(
            self,
            message: str,
            subtype: Any,
            *,
            wtype: str | None = None,
            line: int | None = None,
            append_to: Element | None = None,
        ) -> nodes.system_message | None:
            """Warn at the line of the file being rendered, not of the page."""
            where = nodes.Element()
            where.source, where.line = self.document["source"], line
            return create_warning(
                self.document,
                message,
                subtype,
                wtype=wtype,
                node=where,
                append_to=append_to,
            )

        def _render_finalise(self) -> None:
            """Keep the word count and the heading slugs off the page's own.

            A file rendered twice on the page keeps the slugs of its first
            rendering, where its links go.
            """
            self.md_env.pop("wordcount", None)
            kept = cast(dict[Path, Any], self.document.setdefault(_SLUGS, {}))
            own = kept.setdefault(Path(self.document["source"]), {})
            for slug, value in self._heading_slugs.items():
                own.setdefault(slug, value)
            page_slugs = getattr(self.document, _MYST_SLUGS, {})
            self._heading_slugs = {}
            super()._render_finalise()
            setattr(self.document, _MYST_SLUGS, page_slugs)

        def render_restructuredtext(self, token: Any) -> None:
            """Let an ``{eval-rst}`` block report its own lines.

            docutils binds the reporter's line lookup to the block's own state
            machine only when the reporter has none. myst-parser 5.2.1 drops it
            itself (MyST #1249); 5.2.0, which the ``markdown`` extra allows,
            does not. There a warning in the file that the block includes
            names the sidecar doc and a later line, and one after the
            ``include`` names the page.
            """
            outer = vars(self.reporter).pop("get_source_and_line")
            try:
                super().render_restructuredtext(token)
            finally:
                self.reporter.get_source_and_line = outer

        def render_link_anchor(self, token: Any, target: str) -> None:
            """Link ``#fragment`` to a heading of the sidecar doc being rendered.

            MyST would look the fragment up among the slugs of the whole page,
            where another sidecar doc may have one of that name first. A file
            that the sidecar doc includes is part of it, as of a page.
            """
            if "#" in sidecar.name:  # no link target can name it
                super().render_link_anchor(token, target)
                return
            fragment = self.md.normalizeLinkText(target)
            self._linked(token, f"{sidecar.name}{fragment}", sidecar)

        def render_link_unknown(self, token: Any) -> None:
            """Link a relative path of the project as `embedded.link_node` says."""
            target = self.md.normalizeLinkText(str(token.attrGet("href") or ""))
            if not self._linked(token, target, Path(self.document["source"])):
                super().render_link_unknown(token)

        def _linked(self, token: Any, target: str, file: Path) -> bool:
            """Append the node of `embedded.link_node`; `False` when it has none.

            ``target`` is a path from the folder of ``file``. The link's class,
            id and title go on the node, as MyST puts them on its own links.
            """
            explicit = token.info != "auto" and bool(token.children)
            line = token.map[0] if token.map else None
            made = link_node(
                self.sphinx_env, target, file, line, text="" if explicit else None
            )
            if made is None:
                return False
            self.add_line_and_source_path(made, token)
            self.copy_attributes(
                token, made, ("class", "id", "reftitle"), aliases={"title": "reftitle"}
            )
            self.current_node.append(made)
            if explicit:
                inner = cast(Element, made.children[0])
                with self.current_node_context(inner):
                    self.render_children(token)
            return True

    return SidecarRenderer


# --- Keeping sidecar docs out of Sphinx's documents -------------------------


def _pattern(path: str) -> str:
    """Return an ``exclude_patterns`` entry that matches ``path``.

    ``[`` is written ``[][]``, which matches ``[`` or ``]``: it is the form
    that Sphinx's pattern syntax turns into a valid expression.
    """
    written = {"*": "[*]", "?": "[?]", "[": "[][]"}
    return "".join(written.get(character, character) for character in path)


def _from_source(path: Path, srcdir: Path) -> str | None:
    """Return the path of a file from the Sphinx source directory, with ``/``.

    Sphinx finds its documents by the names below its source directory, also
    through a link, so a path that is below it as written counts first; one
    whose real path is below the folder's real path counts too. `None` for a
    path outside.
    """
    written = Path(os.path.abspath(path))
    if written.is_relative_to(os.path.abspath(srcdir)):
        return written.relative_to(os.path.abspath(srcdir)).as_posix()
    if is_within(path, srcdir):
        real = Path(os.path.realpath(path))
        return real.relative_to(os.path.realpath(srcdir)).as_posix()
    return None


def _same_drive(one: Path, other: Path) -> bool:
    return os.path.normcase(one.drive) == os.path.normcase(other.drive)


def _older_than_floor(version: str) -> bool:
    """Whether a myst-parser release is older than ``_MYST_FLOOR``.

    A version that does not start with two numbers, such as Sphinx's
    ``unknown version``, is not judged.
    """
    found = re.match(r"(\d+)\.(\d+)", version)
    return found is not None and (int(found[1]), int(found[2])) < _MYST_FLOOR


def exclusion(file_types: FileTypes) -> "Callable[[Sphinx, Config], None]":
    """Return the ``config-inited`` callback that keeps sidecar docs from Sphinx.

    Parameters
    ----------
    file_types : FileTypes
        The file types of the build.

    Returns
    -------
    callable
        It adds to ``exclude_patterns`` one pattern for each sidecar doc and
        each folder of another Sphinx project below the Sphinx source directory.
    """

    def excluded(app: "Sphinx", config: "Config") -> None:
        suffixes = config[_SUFFIXES]
        if not suffixes:
            return
        if _MARKDOWN in suffixes and "myst_parser" not in app.extensions:
            warn(
                config_values.bad_value(
                    config_values.table(file_types),
                    _SUFFIXES,
                    f"{_SUFFIXES} has '.md': add 'myst_parser' to extensions "
                    "(pip install sphinxcontrib-matlabdomain[markdown]).",
                    frozenset({config_values.Run.PAGES}),
                )
            )
        elif _MARKDOWN in suffixes and _older_than_floor(
            version := app.extensions["myst_parser"].version
        ):
            warn(
                config_values.bad_value(
                    config_values.table(file_types),
                    _SUFFIXES,
                    f"{_SUFFIXES} has '.md': it needs myst-parser 5.2 or a later "
                    f"5.x release, and {version} is loaded "
                    "(pip install sphinxcontrib-matlabdomain[markdown]).",
                    frozenset({config_values.Run.PAGES}),
                )
            )
        srcdir = Path(app.srcdir)
        settings = config_values.project_settings(config, srcdir, file_types)
        root = cast(Path, settings.root)
        if not _same_drive(root, srcdir):
            warn(
                ProjectWarning(
                    "sidecar",
                    f"{_ROOT} {root.as_posix()} is on another drive than the "
                    "Sphinx source directory: relative paths in sidecar docs "
                    "(images, downloads, includes) cannot be resolved.",
                )
            )
            return
        walked = walk(settings, file_types)
        paths = [
            *(sidecar.path for sidecar in walked.sidecars),
            *(folder.path for folder in walked.folders if folder.sphinx_project),
        ]
        config.exclude_patterns = [
            *config.exclude_patterns,
            *(
                _pattern(relative)
                for relative in (_from_source(path, srcdir) for path in paths)
                if relative is not None
            ),
        ]

    return excluded


# --- What the role gets -----------------------------------------------------


def merge_slugs(app: "Sphinx", doctree: nodes.document) -> None:
    """Give the page the heading slugs of the Markdown sidecar docs it rendered.

    The ``doctree-read`` callback. The slugs of each file go to
    `domain.SIDECAR_SLUGS`, for a link to that file; all of them go to
    ``myst_slugs`` too, where neither the page nor an earlier file has the
    slug.

    Parameters
    ----------
    app : Sphinx
        The application.
    doctree : nodes.document
        The page's document, just read.
    """
    kept = doctree.attributes.pop(_SLUGS, None)
    if not kept:
        return
    env = app.env
    metadata = env.metadata[env.docname]
    metadata[SIDECAR_SLUGS] = kept
    merged: dict[str, Any] = {}
    for slugs in kept.values():
        for slug, value in slugs.items():
            merged.setdefault(slug, value)
    metadata[_MYST_SLUGS] = {**merged, **metadata.get(_MYST_SLUGS, {})}
