"""A small extension that calls ``embedded`` as the documenters and sidecars will.

``probe-help <file>`` parses its content as the help text of a project file,
or of its member ``:member:``, from the file line ``:line:``; ``probe-file
<file>`` parses a whole project file, as a sidecar doc. ``:parse: links``
gives a ``parse`` of its own, which makes a paragraph of each line and a link
of each line ``-> <target>``;
``:parse: raise`` gives one that raises, and the page shows what was put
back. The lines after a line ``--page--`` carry the page's own source. Each
``Missing`` becomes a paragraph ``missing <what> <target> <file>:<line>``, so
the tests read them from the page. ``probe-link <target>`` calls
``link_node`` outside ``parse_into``.
"""

import re
from pathlib import Path
from typing import ClassVar

from docutils import nodes
from docutils.nodes import Element, Node
from docutils.parsers.rst import directives
from docutils.statemachine import StringList
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective

from sphinxcontrib.matlab import domain, embedded
from sphinxcontrib.matlab.naming import ROOT, PathReference

PAGE = "--page--"
LINK = re.compile(r"-> (?P<target>\S+)(?: (?P<text>.+))?")


def _reference(text: str) -> PathReference:
    reference = ROOT
    *folders, file = text.split("/")
    for name in folders:
        reference = reference.with_folder(name)
    return reference.with_file(file)


def _links(env) -> embedded.Parse:
    def parse(lines: StringList, holder: Element) -> None:
        for index, line in enumerate(lines):
            source, offset = lines.info(index)
            paragraph = nodes.paragraph(line, "")
            paragraph.source, paragraph.line = source, (offset or 0) + 1
            match = LINK.fullmatch(line)
            path = domain.source_file(source)
            made = None
            if match is not None and path is not None:
                made = embedded.link_node(
                    env, match["target"], path, (offset or 0) + 1, text=match["text"]
                )
            paragraph += made if made is not None else nodes.Text(line)
            holder += paragraph

    return parse


def _raises(lines: StringList, holder: Element) -> None:
    raise OSError("the parse failed")


class Embed(SphinxDirective):
    """``probe-help <file>`` and ``probe-file <file>``."""

    required_arguments = 1
    has_content = True
    option_spec: ClassVar = {
        "line": directives.positive_int,
        "parse": directives.unchanged,
        "member": directives.unchanged,
    }

    def origin(self, path: Path) -> tuple[embedded.Origin, list[str]]:
        """Return the origin and the lines of the text."""
        if self.name == "probe-file":
            return embedded.Origin(path), path.read_text(encoding="utf-8").splitlines()
        first = self.options.get("line", 1)
        line_of = [first + index for index in range(len(self.content))]
        reference = _reference(self.arguments[0])
        if "member" in self.options:
            reference = reference.with_member(self.options["member"], ".")
        return embedded.Origin(path, line_of, reference), list(self.content)

    def run(self) -> list[Node]:
        reference = _reference(self.arguments[0])
        root = domain.of(self.env).settings.root
        assert root is not None
        path = root.joinpath(*reference.folders, reference.file or "")
        origin, text = self.origin(path)
        page = text.index(PAGE) if PAGE in text else len(text)
        lines = embedded.lines_from(text[:page], origin)
        source, line = self.get_source_info()
        for offset, rest in enumerate(text[page + 1 :]):
            lines.append(rest, source, (line or 0) + offset)
        parse = {"links": _links(self.env), "raise": _raises}.get(
            self.options.get("parse", "")
        )
        try:
            parsed = embedded.parse_into(self.state, lines, origin, parse=parse)
        except OSError as error:
            kept = "relfn2path" not in vars(self.env)
            page = Path(self.env.doc2path(self.env.docname))
            same = Path(self.state.document["source"]) == page
            return [nodes.paragraph(text=f"raised {error}; put back {kept} {same}")]
        found = [
            nodes.paragraph(text=f"missing {m.what} {m.target} {m.path.name}:{m.line}")
            for m in parsed.missing
        ]
        refused = [nodes.paragraph(text="refused")] if parsed.refused else []
        return [*parsed.nodes, *found, *refused]


class Link(SphinxDirective):
    """``probe-link <target>``: `embedded.link_node` outside `parse_into`."""

    required_arguments = 1

    def run(self) -> list[Node]:
        page = Path(self.env.doc2path(self.env.docname))
        made = embedded.link_node(self.env, self.arguments[0], page, self.lineno)
        return [nodes.paragraph(text=f"link {made}")]


def setup(app: Sphinx) -> dict[str, object]:
    """Add the directives of the probe."""
    app.add_directive("probe-help", Embed)
    app.add_directive("probe-file", Embed)
    app.add_directive("probe-link", Link)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
