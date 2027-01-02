"""Hover tips for links to glossary terms.

A Sphinx extension of these docs only; it is not part of
sphinxcontrib-matlabdomain. Once the pages are read and before the HTML
builder writes any, it renders the definition of every glossary term as
text and writes them, sorted, into one ``_static/glossary-tips.js``, next
to ``_static/glossary-tips.css``. When the script changes, every page is
written again: a page loads the script by an address with its checksum, so
one that the build left alone would keep the old address, and a browser
the old script from its cache. It runs once, in the main process, so a
``-j`` build writes the same files as a serial one, and the same sources
give the same bytes. The tips need no network: the script is our own.
"""

import json
from collections import defaultdict
from pathlib import Path
from typing import TYPE_CHECKING, cast

from docutils import nodes
from sphinx import addnodes
from sphinx.util import logging

if TYPE_CHECKING:
    from sphinx.application import Sphinx
    from sphinx.builders.html import StandaloneHTMLBuilder
    from sphinx.domains.std import StandardDomain
    from sphinx.environment import BuildEnvironment
    from sphinx.util.typing import ExtensionMetadata

HERE = Path(__file__).parent
SCRIPT = "glossary-tips.js"
STYLE = "glossary-tips.css"
# Builders whose target URIs are page paths below the site root.
BUILDERS = {"html", "dirhtml"}
# Removed from a tip: they mark places, not text.
DROPPED = (addnodes.index, nodes.target, nodes.system_message, nodes.comment)
# Replaced by their text: a tip shows no links.
UNLINKED = (nodes.reference, addnodes.pending_xref, addnodes.download_reference)


def setup(app: "Sphinx") -> "ExtensionMetadata":
    """Add the tip assets to HTML pages and write the tips before the pages."""
    app.connect("builder-inited", _add_assets)
    app.connect("env-get-updated", _write_tips)
    return {"version": "1", "parallel_read_safe": True, "parallel_write_safe": True}


def _add_assets(app: "Sphinx") -> None:
    if app.builder.name in BUILDERS:
        app.add_css_file(STYLE)
        app.add_js_file(SCRIPT, loading_method="defer")


def _write_tips(app: "Sphinx", env: "BuildEnvironment") -> list[str]:
    """Write the tips before the pages, so their links carry a checksum.

    Return the pages to write again: all of them when the script changed.
    """
    builder = cast("StandaloneHTMLBuilder", app.builder)
    if builder.name not in BUILDERS:
        return []
    std = cast("StandardDomain", env.get_domain("std"))
    labels: dict[str, set[str]] = defaultdict(set)
    for (objtype, _name), (docname, labelid) in std.objects.items():
        if objtype == "term":
            labels[docname].add(labelid)
    tips: dict[str, str] = {}
    for docname, ids in labels.items():
        uri = builder.get_target_uri(docname)
        # A copy of the page, with its references resolved for their text.
        # Writing the page resolves them again and warns of a broken one.
        doctree = env.get_doctree(docname)
        with logging.suppress_logging():
            env.apply_post_transforms(doctree, docname)
        for term in doctree.findall(nodes.term):
            for labelid in ids.intersection(term["ids"]):
                tips[f"{uri}#{labelid}"] = _render(builder, term)
    static = Path(builder.outdir, "_static")
    static.mkdir(parents=True, exist_ok=True)
    data = json.dumps(tips, ensure_ascii=False, sort_keys=True)
    script = (HERE / "glossary_tips.js").read_text(encoding="utf-8")
    style = (HERE / "glossary_tips.css").read_text(encoding="utf-8")
    changed = [
        _write(static / SCRIPT, f"{script}\nglossaryTips({data});\n"),
        _write(static / STYLE, style),
    ]
    return sorted(env.found_docs) if any(changed) else []


def _write(path: Path, text: str) -> bool:
    """Write a file unless it holds the text; return whether it changed."""
    data = text.encode("utf-8")
    if path.is_file() and path.read_bytes() == data:
        return False
    path.write_bytes(data)
    return True


def _render(builder: "StandaloneHTMLBuilder", term: nodes.term) -> str:
    """Render a tip: the term, then its definition as text."""
    parts: list[nodes.Element] = [
        nodes.paragraph("", term.astext(), classes=["glossary-tip-term"])
    ]
    for item in term.parent.children:  # the term's definition_list_item
        if isinstance(item, nodes.definition):
            parts.extend(
                child.deepcopy()  # type: ignore[misc]
                for child in item.children
                if not isinstance(child, DROPPED)
            )
    html = []
    for part in parts:
        for node in list(part.findall(lambda n: isinstance(n, DROPPED))):
            node.parent.remove(node)
        for node in list(part.findall(lambda n: isinstance(n, UNLINKED))):
            link = cast("nodes.Element", node)
            link.replace_self(nodes.inline("", "", *link.children))
        for node in part.findall(nodes.Element):
            node["ids"] = []
        html.append(builder.render_partial(part)["fragment"])
    return "".join(html)
