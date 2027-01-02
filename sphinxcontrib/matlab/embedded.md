# `embedded`

## Purpose

`embedded` parses text of a **project** file into the page that asks for it, as if the page held it: the **help text** that a documenter wrote into its lines, and a **sidecar doc**. The documenters call it for what every auto directive wrote, and `sidecars` for every sidecar doc.

It promises three things, and hides how docutils and Sphinx are made to keep them:

- **A relative path means the same on every page.** An image, an include, a download or a link in such text resolves from the folder of the file it is written in, not from the page's. The few targets it leaves as written are listed under Relative paths.
- **A warning names the file it is about.** A problem in help text, in a sidecar doc or in a file they include is reported at that file and its line, not at the page.
- **Nesting ends.** A text that is already being rendered on the page is refused with a warning.

Project files are trusted: the text may hold every directive a page may hold.

## Layer and imports

Layer 10.

- Imports: `domain`, `reporting`, `naming`; also docutils.
- Of Sphinx it uses five things: the node classes `pending_xref` and `download_reference` (`sphinx.addnodes`), the two helpers that parse nested text with section titles and with the lines' own sources (`sphinx.util.nodes`, `sphinx.util.docutils`), and the type `BuildEnvironment` (`sphinx.environment`).
- While it parses, it lends Sphinx one callable of its own: `env.relfn2path`, which Sphinx's `include` and `literalinclude`, and every directive that asks without a page name, call. It is put in place for the parse and taken away after, and it gives Sphinx's own answer unless the line being parsed is embedded text (below). That is an exception to "Sphinx comes in through `setup()` only" of the architecture page, which the design of this module had from the start; the PR that builds it raises it.
- Called by: `documenters` (the half of an auto directive's `run()` that parses what the documenter wrote; every auto directive goes through it), and `sidecars` (`render`), which notes each `Missing` in the page records for the API check.
- Calls at run time what it does not import: the `ProjectIndex` and the project settings, through `domain.of(env)`; `env.relfn2path` and `env.note_dependency`; the caller's `parse`.

## Public interface

A caller describes where its text comes from with an `Origin`, turns the lines into a docutils `StringList` with `lines_from` (or adds them to its own with the same sources and lines), and calls `parse_into`. It gets the nodes back, with the targets that do not exist and whether the text was refused. A caller with a syntax of its own, such as Markdown, passes its own `parse` and makes its links with `link_node`.

### Where text comes from

```python
@dataclass(frozen=True)
class Origin:
    path: Path
    line_of: Sequence[int | None] | None = None
    help_of: PathReference | None = None

    @property
    def source(self) -> str: ...
    def line(self, index: int) -> int: ...


def lines_from(lines: Sequence[str], origin: Origin) -> StringList: ...
```

One text of one project file.

- `path`: the absolute path of the file.
- `line_of`: for each line of the text, from 0, its line in the file, from 1. For help text it is `help_text.Rendered.line_of`. `None` means the text is the whole file: line `i` is file line `i + 1`.
- `help_of`: the **path reference** of the **object** whose help text it is. `None` for a whole file, which is a sidecar doc.
- `source`: what docutils gets as the source of each line: `domain.help_source(path, help_of)` for help text, and the path with `/` for a whole file. The pinned location of a warning in help text holds the object's reference (CH-HELP-11), so the origin must have it.
- `line(i)`: the file line of line `i`; `i + 1` where `line_of` has `None` or no entry.
- `lines_from`: the lines as a docutils `StringList` in which line `i` has `origin.source` and reports `origin.line(i)`. A documenter adds help text to its result with it, or gives `origin.source` and `origin.line(i) - 1` to `add_line`.

### Parsing

```python
LINK = "link"
IMAGE = "image"


@dataclass(frozen=True)
class Missing:
    what: str
    target: str
    path: Path
    line: int | None


@dataclass(frozen=True)
class Parsed:
    nodes: list[Node]
    missing: tuple[Missing, ...] = ()
    refused: bool = False


Parse = Callable[[StringList, Element], None]


def parse_into(
    state: RSTState,
    lines: StringList,
    origin: Origin,
    *,
    parse: Parse | None = None,
) -> Parsed: ...
```

`parse_into` parses `lines` in the document of `state` and returns the nodes in a `Parsed`, with the targets that do not exist, which the **API check**'s rule `sidecar-links` reports.

- `lines`: what to parse. Each line carries its own source and line. A sidecar doc is `lines_from(text, origin)`. A documenter's result mixes lines of several files (the help text of a class, of its members, of a superclass) with lines of the page (the content of the auto directive), so one origin could not describe it.
- `origin`: the text that was asked for: the sidecar doc, or the help text of the directive's object. For an object without a file (a **folder object**) it is the folder's path with the object's reference. It is the key of the refusal and names the document while a caller's `parse` runs.
- `parse`: what turns lines into nodes below an element. Without it the lines are reST and are parsed by `state`, with section titles allowed. `sidecars` passes the one for Markdown.
- `Parsed.refused`: the text was already being rendered, so nothing was parsed; the warning is given. A caller tells this from a text that is empty.
- `Missing`: `what` is `LINK` or `IMAGE`; `target` is the target as written; `path` and `line` are the file it is written in and its line there, also when that file is one the text includes (E2E-F5, ready). A node in the text of a paragraph, such as a link, or the node of a role, which Sphinx gives the line where that text starts, has the line of the paragraph, counted on to the line its own text stands on. Its text is looked for after that of each node before it in the paragraph, so the same text in a literal or in an earlier link is not its place. Any other node has the file and line of the nearest node with a source, from itself up, counted on the same way when that is a node above it.

**Embedded text** is what the rules below apply to: every line of `lines` that is help text (its source is one of `domain.help_source`, which names an object) or of the file of `origin`, and every line of a file that embedded text includes. Lines of the page itself, of files the page includes, and of any other file are parsed as Sphinx parses them and nothing below applies to them.

`parse_into` does this, in order:

1. **Refuses** a text that is being rendered. When a call with an equal `path` and `help_of` is running for this page, it gives `mat.directive` and returns no nodes.
2. **Parses.** Docutils' reporter takes the source and line of every line from the lines themselves, so a role, a directive and a warning each get the file and line they are written at, also in an included file and after one (LOC-1, ready). While a caller's `parse` runs, the document's source and current source are `origin.source`.
3. **Resolves the paths** of embedded text, as the next part says.
4. Puts back what it changed, also when parsing raises: the reporter and `env.relfn2path` as soon as the parse ends, before step 3, and the document's source after step 3.

### Relative paths

A relative path in embedded text resolves from the folder of the file it is written in. For a file that the text includes that is the included file's own folder (E2E-F4 and CHF-30, ready), also when docutils gives the lines of that file a source that is a path from the working folder, which this module reads from there. So in the help text of `/tools/f.m`, `.. image:: img/pic.png` shows `/tools/img/pic.png`, and an image `img/pic.png` in `/tools/parts/part.txt`, which that help text includes, shows `/tools/parts/img/pic.png`, on every page.

| What is written                                                                                     | How it resolves                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `image`, `figure`                                                                                   | The node's address becomes `/` and the file's path from the Sphinx source directory, which Sphinx reads as a path from that folder. Sphinx then copies the file and notes it as a dependency of the page. A name that ends in `.*` is matched in the file's folder. An image that does not exist is rewritten too, unless it is on another drive (below), so Sphinx's warning names where it was looked for, and is a `Missing(IMAGE)`.                                                                                               |
| `:download:`                                                                                        | The same rewrite of its target. A file that does not exist is a `Missing(LINK)`, unless it is on another drive.                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `include`, `literalinclude`, and every directive that asks `env.relfn2path` without a page name     | While the line being parsed (docutils' `document.current_source`) is embedded text, the name resolves from the folder of that line's file, and the file it names is embedded text too. The directive notes the file as a dependency itself. A file on another drive is given with its absolute path.                                                                                                                                                                                                                                  |
| a reference that holds an image: the `:target:` of an image or a figure                             | Left as written, as Sphinx leaves it on a page.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| a reST hyperlink with a relative target (`` `text <guide.rst>`_ ``)                                 | As `link_node`, below. A hyperlink by name (`guide_`) or anonymous (`guide__`) whose target (`.. _guide: guide.rst`, `__ guide.rst`) is in the same text gets that target's address here, while the text is parsed, where docutils would give it only after the page is parsed; it is at the line of the hyperlink. Anonymous ones pair in their order, and only when the text has as many anonymous hyperlinks as anonymous targets; the target of one that becomes a link is removed, so that docutils' count still pairs the rest. |
| a target with a URL scheme, one that starts with `/`, `\` or `#`, an absolute path, an empty target | Left as written.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |

Not handled: the `:file:` option of `csv-table` and `raw`, which docutils resolves without asking Sphinx. A file on another drive than the Sphinx source directory has no path from it; its images and downloads are left as written.

```python
def link_node(
    env: BuildEnvironment,
    target: str,
    path: Path,
    line: int | None,
    *,
    text: str | None = None,
) -> Element | None: ...
```

The node that a relative link written in the file `path` becomes, or `None` when the link is left as written. `text` is the link's own text, `None` when it has none. `parse_into` calls it for reST hyperlinks, with the link's text unless that is the target itself; a caller's `parse` calls it for the links of its own syntax. A fragment (`#section`) is split off first. A target left as written by the table of relative paths is left as written here too.

| The target is              | The node                                                                                                                                                                                                                                         |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| a sidecar doc of the index | a `mat` reference of the role `sidecar` to its path reference, with the fragment as `reftargetid`; `domain` links it to the page that renders it. Without `text` it is not explicit, so it shows the sidecar doc's title.                        |
| a file of the index        | a `mat` reference of the role `obj` to its path reference. Its text is the link's own, or the file's **MATLAB name** when the link has none, or its path reference when the file has no MATLAB name.                                             |
| a folder of the index      | a `mat` reference of the role `obj` to its path reference, for a class folder to that of the file that defines the class. Its text is the link's own, or the folder's path reference. As for a file, one that no page describes gives `ref.obj`. |
| another file that exists   | a download of that file, its target the file's path from the Sphinx source directory after `/`. Its text is the link's own, or the target as written without its fragment. A file on another drive is left as written, and is no `Missing`.      |
| nothing that exists        | `None`. The link stays as written and gives no warning (CHF-35, wontfix). It is a `Missing(LINK)` of the running `parse_into`, if one runs, and `env.note_dependency` notes the path, so Sphinx reads the page again until the file exists.      |

### Dependencies

Sphinx notes an included file, an image and a download as dependencies of the page when it meets them, at the paths this module resolved. This module notes only a link target that is missing. It does not note the origin's file: the caller notes that in the page records (`note_rendered`), which compare stamps.

### The location of a warning

| The warning                                                                                                                                    | Is worded by                            | Location                                 |
| ---------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- | ---------------------------------------- |
| of docutils or Sphinx, in help text                                                                                                            | `domain.help_source` and docutils' line | `<file>:docstring of <reference>:<line>` |
| of docutils or Sphinx, in a sidecar doc or an included file                                                                                    | docutils                                | `<file>:<line>`                          |
| a `mat.*` warning about embedded text: `mat.shadowed` or `mat.off_path` for a name in help text, a role's from `domain`, this module's refusal | `reporting`                             | `<file>:<line>`                          |

In a warning of the extension `<file>` is the absolute path with `/` on every system; Sphinx and docutils word their own, with `\` on Windows where they do. `<line>` is the line in that file. One exception is docutils' own: in a warning that docutils words about a file that `include` read, it names that file by its path from the working folder when the two share their first folder, as it does for a file that a page includes. Sphinx's warnings about the same file have the absolute path. The suite pins the first form for `help_text`'s `mat.ambiguous` too (CH-ANCHORS-05). `reporting` has only `<path>:<line>`, and `model.ProjectWarning` holds no source, so the third row differs from the pin. **Decided:** a `mat.*` warning in help text reads `<file>:<line>`, the one form `reporting` words, like every other `mat.*` warning (CHF-22, ready); only docutils' and Sphinx's own warnings keep `docstring of <reference>`. CH-ANCHORS-05 changes by that.

## Invariants

- A relative path in a project file resolves to the same file on every page that renders the text, and in a serial and a `-j` build. The exceptions are what is left as written: the `:target:` of an image, the `:file:` option of `csv-table` and `raw`, and a file on another drive.
- A node of the page's own lines is never changed, and a node that a call met is not met again by an outer call: the calls keep the nodes they met in `env.temp_data`, the nodes themselves and not only their ids, so no id is used again while the page is read.
- The `path` and `line` of a `Missing`, and the file and line of a warning, belong to the same file.
- After `parse_into` returns or raises, the reporter, the document's source and `env.relfn2path` are what they were; inside a nested call the outer call's rule is in force again once the inner one ends.
- A text is being rendered at most once at a time on a page, so the depth of nesting is at most the number of help texts and sidecar docs of the project. The module itself has no recursive function: a nested call comes through docutils, from a directive in the text, and the refusal bounds it (module-map notes, flag F4).
- What is being rendered is kept in `env.temp_data`, which Sphinx empties for each page. Nothing is in a module-level variable and nothing is stored between builds.
- The module writes no file and reads none but to see whether a target exists.
- Nothing in embedded text is refused for what it is: project files are trusted, as pages are.

## Errors and warnings

The module raises no exception of its own. An `OSError` or another exception of the caller's `parse` passes through, after step 4.

| Condition                                               | Subtype         | Message                                                                      | Location                                                                      |
| ------------------------------------------------------- | --------------- | ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `parse_into` is asked for a text that is being rendered | `mat.directive` | `<text> is already being rendered here and cannot be rendered inside itself` | the place docutils has for `state`: the last line of the directive that asked |

`<text>` is `the help text of <reference>`, or for a whole file its **path reference**, `/tools/part.rst`, or its absolute path with `/` when it is not below the root. It is made with `domain.warning_at` and given to `reporting.warn`. A missing image is Sphinx's `image.not_readable`, a missing download Sphinx's own warning, and a missing link gives none.

## Scenarios

| Scenario                     | What it shows of this module                                                                                                                 | Status                                                                                                                                                                                           |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| CH-HELP-11, CH-CLASSIFY-06   | A reST problem in help text is reported at `<file>:docstring of <reference>:<line>` with the line of the file.                               | As pinned.                                                                                                                                                                                       |
| CH-HELP-10                   | Help text that includes `parts/part.txt`, which has an image, a nested include, a broken link and a missing image.                           | Changes with E2E-F4 and CHF-30 (ready): `img/pic.png` and `nested.txt` are found in `parts/`, the image is copied and its `src` is right, and the missing image is looked for in `parts/img/`.   |
| CH-SIDECAR-01, CH-SIDECAR-02 | A sidecar doc rendered into a page, with its section title; a warning at the sidecar doc's line.                                             | As pinned.                                                                                                                                                                                       |
| CH-SIDECAR-03                | An `.rst` sidecar doc with an include: a problem in the included file and one after the include.                                             | Changes with LOC-1 (ready): each is reported at its own file and line.                                                                                                                           |
| CH-SIDECAR-04, CH-SIDECAR-05 | A Markdown sidecar doc with an include in an `{eval-rst}` block, and with MyST's `{include}`.                                                | Changes with LOC-2 and LOC-3 (ready): this module no longer answers every line with the sidecar doc's path; the lines MyST reports are `sidecars`'.                                              |
| CH-SIDECAR-07                | Images, a figure, a download and links to a sidecar doc, a code file, a data file and a missing file, in an `.rst` and an `.md` sidecar doc. | As pinned. The silent missing link stays (CHF-35, wontfix).                                                                                                                                      |
| CH-SIDECAR-08                | A missing link and a missing image in a file that a sidecar doc includes.                                                                    | Changes with E2E-F5 (ready): each `Missing` has the included file's path and line. Changes with E2E-F4 (ready): the included file's image is looked for in `parts/`, not beside the sidecar doc. |
| CH-ANCHORS-04                | A `mat.shadowed` of help text, located in the help text.                                                                                     | As pinned: `<file>:<line>`, the form of every `mat.*` warning (CHF-22, ready).                                                                                                                   |

No scenario has a text that renders itself, a project on another drive than the Sphinx source directory, or a path with backslashes. Unit tests parse small texts in a test document for the refusal (a sidecar doc that names itself, and help text whose auto directive comes round to its own object), for each row of the two tables of paths, and for what is put back when a `parse` raises.
