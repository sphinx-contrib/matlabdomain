"""A small extension that stands in for the modules above ``domain``.

The tests of ``domain`` load it beside the package. Its directives do what
``embedded``, ``sidecars`` and the documenters will do with the interface of
``domain``: write help text with its own source, describe a sidecar doc, note
a rendered file with its parse-stage warnings, and show what ``of(env)`` and
``context(env)`` give, in the main process or in a worker.
"""

import os
from pathlib import Path
from typing import ClassVar

from docutils import nodes
from docutils.statemachine import StringList
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective, switch_source_input

from sphinxcontrib.matlab import domain
from sphinxcontrib.matlab.index import Stamp
from sphinxcontrib.matlab.model import SIDECAR, ProjectWarning
from sphinxcontrib.matlab.naming import ROOT, anchor
from sphinxcontrib.matlab.page_records import Described


def _parse(
    directive: SphinxDirective, lines: list[str], source: str
) -> list[nodes.Node]:
    """Parse lines as if they were written in ``source``, from its line 1."""
    content = StringList(
        lines, items=[(source, number) for number in range(len(lines))]
    )
    holder = nodes.container()
    with switch_source_input(directive.state, content):
        directive.state.nested_parse(content, 0, holder)
    return list(holder.children)


class HelpText(SphinxDirective):
    """``probe-help <file reference>``: the content as that file's help text."""

    required_arguments = 1
    has_content = True

    def run(self) -> list[nodes.Node]:
        project = domain.of(self.env)
        reference = ROOT
        for name in filter(None, self.arguments[0].split("/")[:-1]):
            reference = reference.with_folder(name)
        reference = reference.with_file(self.arguments[0].split("/")[-1])
        assert project.settings.root is not None
        path = project.settings.root.joinpath(*reference.folders, reference.file or "")
        return _parse(self, list(self.content), domain.help_source(path, reference))


class WrittenAt(SphinxDirective):
    """``probe-written <source>``: the content as written at ``<source>:7``.

    ``<source>`` is a path below the Sphinx source directory; ``page`` means the
    page itself. The content is parsed inside `domain.written_at`.
    """

    required_arguments = 1
    has_content = True

    def run(self) -> list[nodes.Node]:
        argument = self.arguments[0]
        source = (
            self.env.doc2path(self.env.docname)
            if argument == "page"
            else Path(self.env.srcdir, argument)
        )
        with domain.written_at(self.env, str(source), 7):
            return _parse(self, list(self.content), self.get_source_info()[0] or "")


class Sidecar(SphinxDirective):
    """``probe-sidecar <reference>``: describes a sidecar doc with a section."""

    required_arguments = 1
    option_spec: ClassVar = {"title": str}

    def run(self) -> list[nodes.Node]:
        parts = self.arguments[0].split("/")
        sidecar = ROOT
        for name in filter(None, parts[:-1]):
            sidecar = sidecar.with_folder(name)
        sidecar = sidecar.with_file(parts[-1])
        section_id = f"section-{parts[-1].replace('.', '-')}"
        domain.of(self.env).records.note_described(
            Described(
                sidecar,
                None,
                SIDECAR.name,
                self.env.docname,
                section_id,
                Path(self.env.doc2path(self.env.docname)),
                self.lineno,
                title=self.options.get("title", "The title"),
            )
        )
        target = nodes.target("", "", ids=[section_id])
        heading = nodes.paragraph(text=f"Sidecar {anchor(sidecar)}")
        return [target, heading]


class Rendered(SphinxDirective):
    """``probe-rendered <file reference>``: notes the file as rendered here.

    With the current stamp of the index and one parse-stage warning.
    """

    required_arguments = 1

    def run(self) -> list[nodes.Node]:
        project = domain.of(self.env)
        record = next(
            record
            for record in project.index.files.values()
            if str(record.reference) == self.arguments[0]
        )
        warning = ProjectWarning(
            "probe", f"{record.reference} was rendered", record.path, 1
        )
        stamp = project.index.stamp(record.reference)
        assert isinstance(stamp, Stamp)
        project.records.note_rendered(
            self.env.docname, record.reference, stamp, (warning,)
        )
        return []


class Probe(SphinxDirective):
    """``probe``: a paragraph with the process, and what ``of`` and ``context`` give."""

    def run(self) -> list[nodes.Node]:
        project = domain.of(self.env)
        same = (
            project.settings == project.index.settings
            and project.index is self.env.domaindata["mat"]["index"]
            and project.records is self.env.domaindata["mat"]["records"]
        )
        here = domain.context(self.env)[0]
        text = (
            f"pid={os.getpid()} same={same} folder={here.current_folder} "
            f"namespace={here.namespace} class={here.current_class}"
        )
        return [nodes.paragraph(text=text)]


def setup(app: Sphinx) -> dict[str, object]:
    """Add the directives of the probe."""
    app.add_directive("probe-help", HelpText)
    app.add_directive("probe-written", WrittenAt)
    app.add_directive("probe-sidecar", Sidecar)
    app.add_directive("probe-rendered", Rendered)
    app.add_directive("probe", Probe)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
