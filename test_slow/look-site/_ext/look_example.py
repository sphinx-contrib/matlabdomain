"""The ``look-example`` directive of the look site: source first, then the result.

::

    .. look-example:: /+shapes/Circle.m, /+shapes/Shape.m

       .. mat:autoclass:: shapes.Circle
          :members:

writes each file named, as a literal block with its path as the caption, then
the reST of the content, then the content rendered, in a frame. Several files
are separated by commas. The content is written once, so what the page shows
as source is what it renders.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import nested_parse_with_titles

if TYPE_CHECKING:
    from collections.abc import Callable

    from sphinx.application import Sphinx

_LANGUAGES = {".m": "matlab", ".rst": "rst", ".md": "markdown", ".txt": "text"}


class LookExample(SphinxDirective):
    """Show MATLAB files and reST, then what the reST renders."""

    optional_arguments = 1
    final_argument_whitespace = True
    has_content = True
    option_spec: ClassVar[dict[str, Callable[[str], Any]]] = {
        "title": directives.unchanged,
    }

    def run(self) -> list[nodes.Node]:
        """Return the frame with the files, the reST and the result."""
        root = Path(self.env.srcdir) / self.config.matlab_src_code_project_root
        box = nodes.container(classes=["look-example"])
        if "title" in self.options:
            box += nodes.rubric(text=self.options["title"])
        files = self.arguments[0].split(",") if self.arguments else []
        for argument in (file.strip() for file in files):
            path = root / argument.lstrip("/")
            self.env.note_dependency(str(path))
            caption = f"src{argument}"
            language = _LANGUAGES.get(path.suffix)
            if not path.is_file():
                box += nodes.paragraph(text=f"{caption}: no such file.")
                continue
            if language is None:
                box += nodes.paragraph(text=f"{caption}: a binary file, not shown.")
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            box += _captioned(text, language, caption)
        if self.content:
            box += _captioned("\n".join(self.content), "rst", "reST")
            result = nodes.container(classes=["look-result"])
            result += nodes.rubric(text="Result")
            nested_parse_with_titles(
                self.state, self.content, result, self.content_offset
            )
            box += result
        return [box]


def _captioned(text: str, language: str, caption: str) -> nodes.container:
    block = nodes.literal_block(text, text, language=language)
    wrapper = nodes.container("", literal_block=True, classes=["literal-block-wrapper"])
    wrapper += nodes.caption(caption, "", nodes.Text(caption))
    wrapper += block
    return wrapper


def setup(app: Sphinx) -> dict[str, bool]:
    """Register the directive."""
    app.add_directive("look-example", LookExample)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
