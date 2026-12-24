"""``html_output``: what an HTML build writes or removes besides Sphinx's pages.

Every described object gets a stable address: a small file below ``mat/``
that leads to the page the object is on now. A MATLAB name of several objects
gets a chooser page that lists them. The inventory and the "¶" links point to
these addresses, and a script serves a page address that was kept from an
earlier build. The module also names the pages to write again because what
they link to moved, and removes the HTML of an API page whose source is gone.

It hides the formats of these files, what is kept in the output folder
between builds, and the rule of ownership: the build writes over and removes
only files that carry its marker. It keeps no state of its own; `callbacks`
returns six functions that share what one build remembers.
"""

import hashlib
import html
import json
import os
import re
import stat
import zlib
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast
from urllib.parse import quote

import sphinx
from docutils import nodes
from sphinx.application import Sphinx
from sphinx.builders import Builder
from sphinx.builders.html import StandaloneHTMLBuilder
from sphinx.environment import BuildEnvironment
from sphinx.util.logging import getLogger
from sphinx.util.osutil import relative_uri

from sphinxcontrib.matlab import (
    config,
    domain,
    naming,
    output_names,
    owned_files,
    package_version,
    reporting,
)
from sphinxcontrib.matlab.model import SIDECAR
from sphinxcontrib.matlab.naming import PathReference
from sphinxcontrib.matlab.page_records import Described, Output

MARKER = owned_files.Marker("sphinxcontrib-matlabdomain stable address", anywhere=True)
"""What every file of this module carries."""

_HTML_MARKER = f"<!-- {MARKER.text} -->"
_SCRIPT_MARKER = f"/* {MARKER.text} */"
_FOLDER = output_names.STABLE_FOLDER
_SCRIPT = "mat_urls.js"
_SCRIPT_PATH = f"_static/{_SCRIPT}"
_REFS = f"{_FOLDER}/refs.js"
_STATE = f"{_FOLDER}/choosers.json"
_NOT_FOUND = "404.html"
_INVENTORY = "objects.inv"
_PROBE = f"{_FOLDER}/name/x"
_FRAGMENT_SAFE = "/+-._~:@!$()*,="
_REF_PREFIX = f"{_FOLDER}/ref"
_NAME_PREFIX = f"{_FOLDER}/name/"
_HOME = "sphinxcontrib-matlabdomain-home"
_HEADERLINK = re.compile(r'(<a class="headerlink" href=")#(mat-[^"]*)(")')
# A line of the inventory: name, domain and type, priority, address, shown name.
_ITEM = re.compile(r"(.+?) mat:(\S+) (-?\d+) (\S+) (.*)")
_STYLE = (
    "<style>body{font-family:system-ui,sans-serif;max-width:50rem;"
    "margin:2rem auto;padding:0 1rem;line-height:1.5}"
    "code{font-size:.95em}li{margin:.25rem 0}li p{margin:0}</style>"
)
_IN_THE_WAY = (
    "matlab_stable_urls: '{}' is in the way of a file of the stable addresses, "
    "and the build does not overwrite a file it did not write. Remove or rename "
    "it (html_extra_path or html_static_path may copy it there), or set "
    "matlab_stable_urls = False."
)
_BAD_SUFFIX = (
    "no stable addresses: html_file_suffix {!r} must be at most 20 bytes of "
    "A-Z a-z 0-9 _ . + @ - ~ and not end in ."
)
_STABLE_BUILDERS = ("html", "dirhtml")
_TWINS = (
    "case twins share one stable address, as the output folder takes names "
    "that differ only in case as one: {}"
)
_LOGGER = getLogger(__name__)

# The script: finds the site's root (the page's, then each folder above it)
# by loading mat/refs.js there, points the 404 page's start link to it, and
# opens the stable address of an anchor that is not on the page.
_JS = """\
/* sphinxcontrib-matlabdomain: open an object that moved to another page. */
(function () {
  "use strict";
  var suffix = @SUFFIX@;
  var anchor = "";
  try { anchor = decodeURIComponent(location.hash.slice(1)); } catch (e) {}
  var key = anchor.slice(0, 4) === "mat-" ? anchor.slice(4) : "";
  function roots() {
    var out = [];
    var root = document.documentElement.getAttribute("data-content_root");
    if (root) { out.push(new URL(root, location.href).href); }
    var depth = location.pathname.split("/").length - 1;
    for (var up = "./"; depth-- > 0; up += "../") {
      var url = new URL(up, location.href).href;
      if (out.indexOf(url) < 0) { out.push(url); }
    }
    return out;
  }
  var guard = "sphinxcontrib-matlabdomain:" + anchor;
  function moved(root, refs) {
    if (!key || !Object.prototype.hasOwnProperty.call(refs, key)) { return; }
    try {
      var last = Number(sessionStorage.getItem(guard));
      if (Date.now() - last < 10000) { sessionStorage.removeItem(guard); return; }
      sessionStorage.setItem(guard, String(Date.now()));
    } catch (e) {}
    var folder = key.charAt(0) === "/" ? "mat/ref" : "mat/name/";
    location.replace(root + folder + (refs[key] || key) + suffix);
  }
  function find(list) {
    if (!list.length) { return; }
    window.matStableRefs = undefined;
    var script = document.createElement("script");
    script.src = list[0] + "mat/refs.js";
    script.charset = "utf-8";
    script.onload = function () {
      var refs = window.matStableRefs;
      if (!refs) { find(list.slice(1)); return; }
      var home = document.getElementById("@HOME@");
      if (home) { home.href = list[0] + home.getAttribute("data-page"); }
      moved(list[0], refs);
    };
    script.onerror = function () { find(list.slice(1)); };
    document.head.appendChild(script);
  }
  function run() {
    var home = document.getElementById("@HOME@");
    var here = key && document.getElementById(anchor);
    if (here) { try { sessionStorage.removeItem(guard); } catch (e) {} }
    if (home || (key && !here)) { find(roots()); }
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
""".replace("@HOME@", _HOME)


# --- The public interface ---------------------------------------------------


@dataclass(frozen=True)
class Callbacks:
    """The six functions of one `setup()` call, for six events of Sphinx.

    Attributes
    ----------
    builder_inited : callable
        ``builder-inited``: the script, and the first checks of paths.
    outdated : callable
        ``env-get-outdated``: remembers what the build had before reading.
    updated : callable
        ``env-get-updated``: removes stale files and names the pages to write.
    page_context : callable
        ``html-page-context``: points the "¶" links to stable addresses.
    collect_pages : callable
        ``html-collect-pages``: the chooser pages in the site's theme.
    finished : callable
        ``build-finished``: the address files and the inventory.
    """

    builder_inited: Callable[[Sphinx], None]
    outdated: Callable[
        [Sphinx, BuildEnvironment, set[str], set[str], set[str]], list[str]
    ]
    updated: Callable[[Sphinx, BuildEnvironment], list[str]]
    page_context: Callable[
        [Sphinx, str, str, dict[str, Any], nodes.document | None], None
    ]
    collect_pages: Callable[[Sphinx], list[tuple[str, dict[str, Any], str]]]
    finished: Callable[[Sphinx, Exception | None], None]


# --- What one build works out -----------------------------------------------


@dataclass(frozen=True)
class _Chooser:
    """A chooser page: its objects as (reference, type, target).

    ``names`` are the MATLAB names of the page, more than one for case twins
    that share it; or, with ``references``, the references of case twins.
    """

    names: tuple[str, ...]
    address: str
    objects: tuple[tuple[str, str, str], ...]
    references: bool = False

    @property
    def title(self) -> str:
        """The page's title: its names."""
        return ", ".join(self.names)


@dataclass(frozen=True)
class _Plan:
    """The addresses of one build, worked out from the page records.

    ``files`` holds the text of every file that `finished` writes, by its
    path below the output folder, but for ``404.html``; ``choosers`` the
    chooser pages, which are themed or among ``files``.
    """

    outdir: Path
    suffix: str
    link_suffix: str
    themed: bool
    headerlinks: dict[str, str]
    anchor_pages: dict[str, str]
    files: dict[str, str]
    choosers: tuple[_Chooser, ...]
    state: str
    ref_uris: dict[str, tuple[str, str]]
    name_uris: dict[str, tuple[str, tuple[str, ...]]]

    def chooser_path(self, chooser: _Chooser) -> str:
        """Return the path of a chooser page below the output folder."""
        return chooser.address + self.suffix

    def writes(self) -> list[str]:
        """Return every path below ``mat/`` that this build writes."""
        return [
            *(path for path in self.files if path.startswith(f"{_FOLDER}/")),
            *(self.chooser_path(chooser) for chooser in self.choosers if self.themed),
            *([_STATE] if self.themed else []),
        ]


def _html_builder(builder: Builder) -> StandaloneHTMLBuilder:
    return cast(StandaloneHTMLBuilder, builder)


def _target(builder: Builder, base: str, described: Described) -> str:
    """Return the address of a description as seen from the URL ``base``."""
    fragment = quote(described.anchor, safe=_FRAGMENT_SAFE)
    return f"{relative_uri(base, builder.get_target_uri(described.page))}#{fragment}"


def _redirect(title: str, target: str) -> str:
    """Return a redirect file."""
    url = html.escape(target)
    script = json.dumps(target).replace("</", "<\\/")
    shown = html.escape(title)
    return (
        f'<!DOCTYPE html>\n{_HTML_MARKER}\n<html><head><meta charset="utf-8">\n'
        f"<title>{shown}</title>\n"
        f'<meta http-equiv="refresh" content="0; url={url}">\n'
        f"<script>location.replace({script})</script>\n"
        f'</head><body><p><a href="{url}">{shown}</a></p></body></html>\n'
    )


def _chooser_body(chooser: _Chooser) -> str:
    """Return the body of a chooser page."""
    items = "".join(
        f'<li><p><a class="reference internal" href="{html.escape(target)}">'
        '<code class="xref mat docutils literal notranslate">'
        f'<span class="pre">{html.escape(reference)}</span></code></a> '
        f"({html.escape(object_type)})</p></li>\n"
        for reference, object_type, target in chooser.objects
    )
    codes = [
        '<code class="docutils literal notranslate">'
        f'<span class="pre">{html.escape(name)}</span></code>'
        for name in chooser.names
    ]
    shown = " or ".join([", ".join(codes[:-1]), codes[-1]] if codes[:-1] else codes)
    lead = "have the reference" if chooser.references else "are named"
    return (
        f'{_HTML_MARKER}\n<section id="objects">\n'
        f"<h1>{html.escape(chooser.title)}</h1>\n"
        f"<p>Several objects {lead} {shown}:</p>\n"
        f'<ul class="simple">\n{items}</ul>\n</section>\n'
    )


def _plain_chooser(chooser: _Chooser) -> str:
    """Return a chooser page that is not themed."""
    return (
        f'<!DOCTYPE html>\n{_HTML_MARKER}\n<html><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{html.escape(chooser.title)}</title>\n{_STYLE}\n"
        f"</head><body>\n{_chooser_body(chooser)}</body></html>\n"
    )


def _script(link_suffix: str) -> str:
    """Return the script, with the link suffix of the build."""
    return f"{_SCRIPT_MARKER}\n" + _JS.replace("@SUFFIX@", json.dumps(link_suffix))


def _not_found(home: str, link_suffix: str) -> str:
    """Return the 404 page; ``home`` is the address of the root page."""
    return (
        f'<!DOCTYPE html>\n{_HTML_MARKER}\n<html><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>Page not found</title>\n{_STYLE}\n"
        f"<script>\n{_script(link_suffix)}</script>\n</head><body>\n"
        "<h1>Page not found</h1>\n"
        f'<p>This page does not exist. <a id="{_HOME}" '
        f'data-page="{html.escape(home)}" href="/">Start page</a></p>\n'
        "</body></html>\n"
    )


def _themed(builder: StandaloneHTMLBuilder) -> bool:
    """Return whether Sphinx writes the page ``mat/name/x`` where its address is."""
    outfile = os.path.join(builder.outdir, *_PROBE.split("/")) + builder.out_suffix
    return builder.get_target_uri(_PROBE) == _PROBE + builder.link_suffix and (
        os.path.normcase(builder.get_outfilename(_PROBE)) == os.path.normcase(outfile)
    )


@dataclass(frozen=True)
class _Addresses:
    """The addresses of the described objects as the page records hold them."""

    addressed: tuple[Described, ...]
    shown: dict[str, str]
    refs: dict[PathReference, str]
    names: dict[str, tuple[Described, ...]]
    by_name: dict[str, str]

    def headerlink(self, described: Described) -> str | None:
        """Return the address the "¶" link of a described object leads to.

        `None` for an object without a file whose MATLAB name is not its own:
        its anchor on the page is all it has.
        """
        alone = self.names.get(described.matlab_name or "", ())
        if len(alone) == 1 and alone[0].reference == described.reference:
            return self.by_name[cast(str, described.matlab_name)]
        return self.refs.get(described.reference)


def _addresses(
    builder: Builder, env: BuildEnvironment, folds_case: Callable[[str], bool]
) -> _Addresses:
    """Work out the addresses from the page records as they are now.

    Case twins share one address where the output folder takes them as one,
    as ``folds_case`` says.
    """
    suffix = _html_builder(builder).out_suffix
    records = domain.of(env).records
    chosen = {
        str(item.reference): item
        for item in records.described_objects()
        if item.object_type != SIDECAR.name
    }
    shown = {entry[0]: entry[1] for entry in env.get_domain("mat").get_objects()}
    addressed = tuple(chosen[reference] for reference in sorted(shown))
    refs = output_names.ref_addresses(
        (item.reference for item in addressed if item.reference.name is None),
        suffix=suffix,
        folds_case=folds_case,
    )
    names = domain.name_objects(records)
    by_name = output_names.name_addresses(names, suffix=suffix, folds_case=folds_case)
    return _Addresses(addressed, shown, refs, names, by_name)


def _headerlinks(builder: Builder, found: _Addresses) -> dict[str, str]:
    """Return the URL of the "¶" link of each addressed object, by anchor."""
    link_suffix = _html_builder(builder).link_suffix
    return {
        item.anchor: output_names.address_uri(address, link_suffix=link_suffix)
        for item in found.addressed
        if (address := found.headerlink(item)) is not None
    }


def _make_plan(
    builder: Builder, env: BuildEnvironment, folds_case: Callable[[str], bool]
) -> _Plan:
    """Work out the addresses and the files of a build with stable addresses."""
    html_builder = _html_builder(builder)
    suffix = html_builder.out_suffix
    link_suffix = html_builder.link_suffix
    found = _addresses(builder, env, folds_case)
    shown, refs, names, by_name = found.shown, found.refs, found.names, found.by_name

    def uri(address: str) -> str:
        return output_names.address_uri(address, link_suffix=link_suffix)

    def make_chooser(
        titles: list[str], address: str, objects: Iterable[Described], **kind: bool
    ) -> _Chooser:
        return _Chooser(
            tuple(titles),
            address,
            tuple(
                (
                    str(described.reference),
                    described.object_type,
                    _target(builder, uri(address), described),
                )
                for described in objects
            ),
            **kind,
        )

    files: dict[str, str] = {}
    script: dict[str, str] = {}
    ref_uris: dict[str, tuple[str, str]] = {}
    by_ref: dict[str, list[Described]] = {}
    for described in found.addressed:
        reference = str(described.reference)
        key = described.anchor.removeprefix(naming.ANCHOR_PREFIX)
        if described.reference.name is not None:
            # An object without a file always has a MATLAB name.
            name_address = by_name[cast(str, described.matlab_name)]
            value = name_address.removeprefix(_NAME_PREFIX)
            script[key] = "" if value == key else value
            if len(names[cast(str, described.matlab_name)]) == 1:
                ref_uris[reference] = (name_address + suffix, uri(name_address))
            continue
        address = refs[described.reference]
        by_ref.setdefault(address, []).append(described)
        value = address.removeprefix(_REF_PREFIX)
        script[key] = "" if value == key else value
        ref_uris[reference] = (address + suffix, uri(address))
    by_address: dict[str, list[str]] = {}
    for name in sorted(names):
        by_address.setdefault(by_name[name], []).append(name)
    themed = _themed(html_builder)
    choosers: list[_Chooser] = []
    name_uris: dict[str, tuple[str, tuple[str, ...]]] = {}
    for address, group in by_address.items():
        objects = [described for name in group for described in names[name]]
        if len(objects) == 1:
            files[address + suffix] = _redirect(
                group[0], _target(builder, uri(address), objects[0])
            )
            continue
        choosers.append(make_chooser(group, address, objects))
        for name in group:
            types = {described.object_type for described in names[name]}
            if len(names[name]) > 1:
                name_uris[name] = (address + suffix, tuple(sorted(types)))
    for address, objects in by_ref.items():
        if len(objects) == 1:
            reference = str(objects[0].reference)
            files[address + suffix] = _redirect(
                shown[reference], _target(builder, uri(address), objects[0])
            )
            continue
        twins = [str(described.reference) for described in objects]
        choosers.append(make_chooser(twins, address, objects, references=True))
    merged = [c for c in choosers if c.references or len(c.names) > 1]
    if merged:
        listed = "; ".join(f"{c.address}{suffix} ({c.title})" for c in merged)
        _LOGGER.verbose("%s %s", reporting.PREFIX, _TWINS.format(listed))
    if not themed:
        files.update((c.address + suffix, _plain_chooser(c)) for c in choosers)
    files[_REFS] = (
        f"{_SCRIPT_MARKER}\nwindow.matStableRefs = "
        f"{json.dumps(script, sort_keys=True)};\n"
    )
    data = json.dumps(
        [
            [chooser.title, chooser.address, [list(entry) for entry in chooser.objects]]
            for chooser in choosers
        ],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    state = {
        "builder": builder.name,
        "marker": _HTML_MARKER,
        "matlabdomain": package_version.version(),
        "pages": len(choosers),
        "sha256": hashlib.sha256(data.encode("utf-8")).hexdigest(),
        "sphinx": sphinx.__display_version__,
    }
    return _Plan(
        outdir=Path(builder.outdir),
        suffix=suffix,
        link_suffix=link_suffix,
        themed=themed,
        headerlinks=_headerlinks(builder, found),
        anchor_pages={item.anchor: item.page for item in found.addressed},
        files=files,
        choosers=tuple(choosers),
        state=json.dumps(state, indent=1, sort_keys=True) + "\n",
        ref_uris=ref_uris,
        name_uris=name_uris,
    )


# --- Ownership ----------------------------------------------------------------


def _path(outdir: Path, relative: str) -> Path:
    return outdir.joinpath(*relative.split("/"))


def _on_the_way(outdir: Path, relative: str) -> Path | None:
    """Return the first link from below ``outdir`` to the path, by lstat.

    A file that is not this module's where a folder of the path must be is
    in the way too.
    """
    current = outdir
    parts = relative.split("/")
    for number, part in enumerate(parts, 1):
        current = current / part
        try:
            status = os.lstat(current)
        except OSError:
            return None
        if owned_files.is_link(status):
            return current
        if (
            number < len(parts)
            and not stat.S_ISDIR(status.st_mode)
            and not _owned(current, outdir)
        ):
            return current
    return None


def _is_state(path: Path, outdir: Path) -> bool:
    """Return whether ``path`` is ``mat/choosers.json`` that is no JSON."""
    if path != _path(outdir, _STATE):
        return False
    try:
        data = path.read_bytes()
    except OSError:
        return False
    try:
        json.loads(data)
    except ValueError:
        return True
    return False


def _owned(path: Path, outdir: Path) -> bool:
    """Return whether a file is this module's."""
    return owned_files.is_owned(path, MARKER) or _is_state(path, outdir)


def _blocker(outdir: Path, relative: str, *, folders: bool) -> Path | None:
    """Return what is in the way of writing a file at ``relative``, if anything.

    A link on the way, or at the path, is in the way; so is a file that is
    not this module's and, when ``folders``, a folder.
    """
    found = _on_the_way(outdir, relative)
    if found is not None:
        return found
    path = _path(outdir, relative)
    try:
        status = os.lstat(path)
    except OSError:
        return None
    if stat.S_ISDIR(status.st_mode):
        return path if folders else None
    return None if _owned(path, outdir) else path


def _check(
    env: BuildEnvironment, builder: Builder, paths: Iterable[str], *, folders: bool
) -> None:
    """Raise the error of a path in the way for the first of ``paths`` that is."""
    outdir = Path(builder.outdir)
    for relative in paths:
        blocker = _blocker(outdir, relative, folders=folders)
        if blocker is not None:
            message = _IN_THE_WAY.format(Path(os.path.abspath(blocker)).as_posix())
            table = config.table(domain.of(env).file_types)
            reporting.warn(
                config.bad_value(
                    table, "matlab_stable_urls", message, config.runs_of(builder)
                )
            )


def _walk(folder: Path) -> list[Path]:
    """Return the files below ``folder``, entering no link."""
    try:
        if owned_files.is_link(os.lstat(folder)):
            return []
    except OSError:
        return []
    found: list[Path] = []
    for current, folders, files in os.walk(folder):
        here = Path(current)
        folders[:] = sorted(
            name for name in folders if not owned_files.is_link(os.lstat(here / name))
        )
        found.extend(here / name for name in sorted(files))
    return found


def _warn_unwritten(path: Path, message: str) -> None:
    reporting.warn(
        domain.warning_at(
            "stable_url",
            f"cannot write {Path(os.path.abspath(path)).as_posix()}: {message}",
            None,
            None,
        )
    )


def _write(
    path: Path, text: str | bytes, marker: owned_files.Marker | None = MARKER
) -> bool:
    """Write a file; return whether it is written, or warn.

    A file of the module carries ``MARKER``; only ``objects.inv`` is written
    with ``marker=None``.
    """
    try:
        owned_files.write_if_changed(path, text, marker)
    except OSError as error:
        _warn_unwritten(path, str(error.strerror or error))
        return False
    return True


def _remove_state(outdir: Path) -> None:
    """Remove ``mat/choosers.json``, which says that the chooser pages are current."""
    path = _path(outdir, _STATE)
    if path.is_file() and _owned(path, outdir):
        path.unlink()


# --- The inventory ------------------------------------------------------------


def _inventory(plan: _Plan, failed: set[str]) -> None:
    """Point the ``mat`` items of ``objects.inv`` to the stable addresses."""
    path = plan.outdir / _INVENTORY
    try:
        if owned_files.is_link(os.lstat(path)):
            return
        data = path.read_bytes()
    except OSError:
        return
    *header, body = data.split(b"\n", 4)
    text = zlib.decompress(body).decode("utf-8")
    lines = text.splitlines()
    uris = {
        reference: address_uri
        for reference, (file, address_uri) in plan.ref_uris.items()
        if file not in failed
    }
    taken: set[tuple[str, str]] = set()
    for number, line in enumerate(lines):
        match = _ITEM.fullmatch(line)
        if match is None:
            continue
        taken.add((match[1], match[2]))
        if match[1] in uris:
            lines[number] = (
                f"{match[1]} mat:{match[2]} {match[3]} {uris[match[1]]} {match[5]}"
            )
    for name, (file, types) in sorted(plan.name_uris.items()):
        address = file.removesuffix(plan.suffix)
        uri = output_names.address_uri(address, link_suffix=plan.link_suffix)
        lines.extend(
            f"{name} mat:{object_type} -1 {uri} -"
            for object_type in types
            if file not in failed and (name, object_type) not in taken
        )
    new = "".join(f"{line}\n" for line in lines)
    if new != text:
        data = b"\n".join([*header, zlib.compress(new.encode("utf-8"), 9)])
        _write(path, data, None)


# --- API pages that are gone --------------------------------------------------


def _api_pages(app: Sphinx, env: BuildEnvironment) -> set[str]:
    """Return the pages of this build that are API pages."""
    setting = getattr(app.config, "matlab_apidoc_output_dir", None)
    if setting is None:
        return set()
    source = Path(app.srcdir).resolve()
    folder = (source / str(setting)).resolve()
    if folder != source and source not in folder.parents:
        return set()
    found = set()
    for page in env.found_docs:
        path = Path(env.doc2path(page))
        if folder in path.resolve().parents and owned_files.is_owned(
            path, owned_files.API_PAGE_MARKER
        ):
            found.add(page)
    return found


def _remove_page_file(outdir: Path, path: Path) -> None:
    """Remove a file below ``outdir`` that no link leads to, and empty folders above."""
    relative = Path(os.path.relpath(path, outdir)).as_posix()
    if _on_the_way(outdir, relative) is not None or not path.is_file():
        return
    path.unlink()
    folder = path.parent
    while folder != outdir and not any(folder.iterdir()):
        folder.rmdir()
        folder = folder.parent


def _remove_gone_api_pages(app: Sphinx, env: BuildEnvironment, output: Output) -> None:
    """Remove the HTML and the source copy of each API page that is gone."""
    builder = app.builder
    outdir = Path(builder.outdir)
    gone = domain.of(env).records.replace_output_pages(output, _api_pages(app, env))
    link_suffix = str(app.config.html_sourcelink_suffix)
    for page in sorted(gone - env.found_docs):
        paths = [Path(_html_builder(builder).get_outfilename(page))]
        for suffix in app.config.source_suffix:
            name = page + suffix
            if suffix != link_suffix:
                name += link_suffix
            paths.append(_path(outdir / "_sources", name))
        for path in paths:
            _remove_page_file(outdir, path)


# --- The callbacks ------------------------------------------------------------


def _current(plan: _Plan) -> bool:
    """Return whether the themed chooser pages on disk are those of this build."""
    try:
        data = _path(plan.outdir, _STATE).read_bytes()
    except OSError:
        return False
    return data == plan.state.encode("utf-8") and all(
        _path(plan.outdir, plan.chooser_path(chooser)).is_file()
        for chooser in plan.choosers
    )


def _output(builder: Builder) -> Output:
    folder = os.path.normcase(os.path.abspath(builder.outdir))
    return Output(builder.name, folder.replace(os.sep, "/"))


def _not_found_is_ours(outdir: Path) -> bool:
    """Return whether ``404.html`` is missing or this module's; a link is not."""
    path = outdir / _NOT_FOUND
    try:
        return not owned_files.is_link(os.lstat(path)) and _owned(path, outdir)
    except OSError:
        return True


def _remove_all(outdir: Path) -> None:
    """Remove every file of the module from the output folder."""
    state = _path(outdir, _STATE)
    if _on_the_way(outdir, _STATE) is None and _is_state(state, outdir):
        state.unlink()
    # A folder of the project's at either path stays, and is not read.
    single = [outdir / _NOT_FOUND, _path(outdir, _SCRIPT_PATH)]
    owned_files.remove_owned(
        [*_walk(outdir / _FOLDER), *(path for path in single if not path.is_dir())],
        MARKER,
        root=outdir,
    )


@dataclass
class _Build:
    """What one build remembers from one event to the next, and the callbacks.

    `outdated` sets all of it anew: the described objects and the read times
    of the pages before reading, whether a page of a document was written,
    the themed chooser pages, the addresses worked out, and the answers of
    `owned_files.folds_case`, so that each folder is probed once a build.
    """

    before: tuple[Described, ...] = ()
    docs: dict[str, Any] = field(default_factory=dict)
    wrote_page: bool = False
    themed_pages: tuple[str, ...] | None = None
    plan: _Plan | None = None
    headerlinks: dict[str, str] = field(default_factory=dict)
    answers: dict[str, bool] = field(default_factory=dict)

    def folds_case(self, builder: Builder) -> Callable[[str], bool]:
        """Return `owned_files.folds_case` for the output folder, kept a build."""
        outdir = Path(builder.outdir)

        def folds(folder: str) -> bool:
            if folder not in self.answers:
                answer = owned_files.folds_case(outdir, folder, MARKER)
                self.answers[folder] = answer
            return self.answers[folder]

        return folds

    def plan_of(self, builder: Builder, env: BuildEnvironment) -> _Plan:
        if self.plan is None:
            self.plan = _make_plan(builder, env, self.folds_case(builder))
        return self.plan

    def builder_inited(self, app: Sphinx) -> None:
        builder = app.builder
        if not domain.writes_stable_addresses(builder):
            if (
                app.config.matlab_stable_urls
                and config.Run.HTML in config.runs_of(builder)
                and builder.name in _STABLE_BUILDERS
            ):
                suffix = _html_builder(builder).out_suffix
                message = _BAD_SUFFIX.format(suffix)
                reporting.warn(domain.warning_at("stable_url", message, None, None))
            return
        _check(app.env, builder, [_FOLDER], folders=False)
        _check(app.env, builder, [_SCRIPT_PATH, _REFS, _STATE], folders=True)
        app.add_js_file(_SCRIPT)
        script = _script(_html_builder(builder).link_suffix)
        _write(_path(Path(builder.outdir), _SCRIPT_PATH), script)

    def outdated(
        self,
        app: Sphinx,
        env: BuildEnvironment,
        added: set[str],  # noqa: ARG002 - the arguments of the event
        changed: set[str],  # noqa: ARG002 - the arguments of the event
        removed: set[str],  # noqa: ARG002 - the arguments of the event
    ) -> list[str]:
        self.before = domain.of(env).records.described_objects()
        self.docs = dict(env.all_docs)
        self.headerlinks = {}
        self.answers = {}
        if domain.writes_stable_addresses(app.builder):
            found = _addresses(app.builder, env, self.folds_case(app.builder))
            self.headerlinks = _headerlinks(app.builder, found)
        self.wrote_page = False
        self.themed_pages = None
        self.plan = None
        return []

    def updated(self, app: Sphinx, env: BuildEnvironment) -> list[str]:
        builder = app.builder
        output = _output(builder)
        if config.Run.HTML in config.runs_of(builder):
            _remove_gone_api_pages(app, env, output)
        root = []
        if domain.writes_stable_addresses(builder):
            # The domain links to chooser pages with the same answers.
            domain.use_folds_case(env, self.folds_case(builder))
            plan = self.plan_of(builder, env)
            writes = plan.writes()
            _check(env, builder, writes, folders=False)
            outdir = plan.outdir
            owned_files.remove_owned(
                _walk(outdir / _FOLDER),
                MARKER,
                keep=[_path(outdir, path) for path in writes],
                root=outdir,
            )
            if (outdir / _FOLDER).is_dir():
                owned_files.remove_empty_folders(outdir / _FOLDER, root=outdir)
            if plan.themed and not _current(plan):
                root = [str(app.config.root_doc)]
            # A page that only describes objects is read again by no rule of
            # page_records, but its "¶" links change with the other objects.
            root += [
                plan.anchor_pages[anchor]
                for anchor, address in plan.headerlinks.items()
                if self.headerlinks.get(anchor) != address
            ]
        records = domain.of(env).records
        changed = dict(env.all_docs) != self.docs
        moved = domain.links_moved(env)
        pages = records.pages_to_write(
            output, env.found_docs, self.before, changed, moved
        )
        return sorted({*pages, *root})

    def page_context(
        self,
        app: Sphinx,
        pagename: str,
        templatename: str,  # noqa: ARG002 - the arguments of the event
        context: dict[str, Any],
        doctree: nodes.document | None,
    ) -> None:
        builder = app.builder
        if not domain.writes_stable_addresses(builder):
            return
        plan = self.plan_of(builder, app.env)
        if doctree is not None and not self.wrote_page:
            self.wrote_page = True
            _remove_state(plan.outdir)
        body = context.get("body")
        if not body:
            return
        page = builder.get_target_uri(pagename)

        def replace(match: re.Match[str]) -> str:
            address = plan.headerlinks.get(match[2])
            if address is None:
                return match[0]
            return f"{match[1]}{html.escape(relative_uri(page, address))}{match[3]}"

        context["body"] = _HEADERLINK.sub(replace, body)

    def collect_pages(self, app: Sphinx) -> list[tuple[str, dict[str, Any], str]]:
        builder = app.builder
        if not domain.writes_stable_addresses(builder):
            return []
        plan = self.plan_of(builder, app.env)
        if not plan.themed:
            return []
        self.themed_pages = tuple(plan.chooser_path(c) for c in plan.choosers)
        if not self.wrote_page and _current(plan):
            return []
        _remove_state(plan.outdir)
        html_builder = _html_builder(builder)
        outfiles = [
            Path(os.path.relpath(html_builder.get_outfilename(c.address), plan.outdir))
            for c in plan.choosers
        ]
        _check(app.env, builder, [p.as_posix() for p in outfiles], folders=True)
        return [
            (c.address, {"title": c.title, "body": _chooser_body(c)}, "page.html")
            for c in plan.choosers
        ]

    def finished(self, app: Sphinx, exception: Exception | None) -> None:
        builder = app.builder
        if exception is not None or config.Run.HTML not in config.runs_of(builder):
            return
        outdir = Path(builder.outdir)
        if not domain.writes_stable_addresses(builder):
            _remove_all(outdir)
            return
        plan = self.plan_of(builder, app.env)
        files = dict(plan.files)
        themed = self.themed_pages
        if plan.themed and themed is None and _current(plan):
            themed = tuple(plan.chooser_path(c) for c in plan.choosers)
        if plan.themed and themed is None:
            files.update(
                (plan.chooser_path(c), _plain_chooser(c)) for c in plan.choosers
            )
        if plan.themed and themed is not None:
            files[_STATE] = plan.state
        if _not_found_is_ours(outdir):
            home = builder.get_target_uri(app.config.root_doc)
            files[_NOT_FOUND] = _not_found(home, plan.link_suffix)
        # A script that html_static_path copied over the module's is in the
        # way too, though the build does not write it again.
        _check(app.env, builder, [*files, _SCRIPT_PATH], folders=True)
        every = [*files, *(themed or ())]
        renames = owned_files.rename_case(outdir, every, MARKER)
        failed = {path for path, _ in renames.kept}
        for path, message in renames.failed:
            failed.add(path)
            _warn_unwritten(_path(outdir, path), message)
        for path, text in files.items():
            if path not in failed and not _write(_path(outdir, path), text):
                failed.add(path)
        keep = [_path(outdir, path) for path in every]
        owned_files.remove_owned(
            _walk(outdir / _FOLDER), MARKER, keep=keep, root=outdir
        )
        _inventory(plan, failed)


def callbacks() -> Callbacks:
    """Return the six callbacks of one `setup()` call.

    Returns
    -------
    Callbacks
        Functions that share what one build remembers, and nothing with the
        functions of another call.
    """
    build = _Build()
    return Callbacks(
        builder_inited=build.builder_inited,
        outdated=build.outdated,
        updated=build.updated,
        page_context=build.page_context,
        collect_pages=build.collect_pages,
        finished=build.finished,
    )
