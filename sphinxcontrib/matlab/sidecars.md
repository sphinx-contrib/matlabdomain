# `sidecars`

## Purpose

`sidecars` brings `mat:autosidecar`, which renders a **sidecar doc**, a reST or Markdown file that sits beside the code, into the page that names it. It reads and decodes the file, has `embedded` parse it, gives it a title and a section, and records it in the page records. So `:mat:sidecar:` links to it, the page is read again when the file changes, and the **API check** knows where it is rendered and which of its targets are missing.

It also keeps sidecar docs out of Sphinx's own documents. It hides how MyST parses a Markdown file into the middle of a page, and that MyST is needed only by a project that has Markdown sidecar docs.

## Layer and imports

Layer 11.

- Imports: `embedded`, `domain`, `page_records`, `config`, `walk`, `reporting`, `filetype`, `file_text`, `model`, `naming`; also docutils, and `myst_parser` on first use.
- Of Sphinx it uses `SphinxDirective`, `ConfigError` through `config.bad_value`, and `clean_astext` (`sphinx.util.nodes`). Of MyST it uses `myst_parser.mdit_to_docutils.sphinx_.SphinxRenderer`, `myst_parser.parsers.mdit.create_md_parser`, `myst_parser.warnings_.create_warning` and `env.myst_config`, imported when the first Markdown sidecar doc is rendered and never when the module is imported.
- It makes a `page_records.Described` and a `page_records.MissingTarget`, and reads `model.SIDECAR.name`.
- Called by: `extension.setup_with`, which adds `AutoSidecar` as `mat:autosidecar`, connects `exclusion(file_types)` to `config-inited` after `config`'s callback, and connects `merge_slugs` to `doctree-read`; and Sphinx, which runs the directive and the two callbacks. No documenter calls `render`: a documenter's result is lines, so one that wants the sidecar doc beside its file writes a `mat:autosidecar` line (`documenters`), and a folder listing shows no sidecar doc (CH-SIDECAR-01).
- Calls at run time what it does not import: the `ProjectIndex` and the `PageRecords`, through `domain.of(env)`; `env.note_reread`; MyST, as above.

## Public interface

A person writes `.. mat:autosidecar:: <path reference>`, and the sidecar doc is rendered where the directive stands. The module promises three things:

- every rendering is recorded, so the page is read again when the sidecar doc changes, and the API check sees where it is rendered and its missing targets also in a build that does not read the page; the directive also notes a lookup, so its page is read again when a sidecar doc is added or removed;
- a warning in a sidecar doc names its own file and line, in reST and in Markdown, also in an included file;
- Sphinx does not read a sidecar doc below its Sphinx source directory as a document of its own.

It has four entry points: the directive, `render`, the `config-inited` callback `exclusion`, and the `doctree-read` callback `merge_slugs`.

### The directive

```python
class AutoSidecar(SphinxDirective):
    required_arguments = 1
    final_argument_whitespace = True
    option_spec = {"no-title": directives.flag}

    def run(self) -> list[Node]: ...
```

The directive has no content. Its argument is the path of a sidecar doc, such as `/util/notes.rst`, `/+demo/guide.md` or, from the **current folder**, `./notes.rst`. It may hold spaces. Any other text, such as `util/notes.rst`, names no sidecar doc: a sidecar doc has no MATLAB name.

1. **It notes a lookup** first, `records.note_lookup(page)`, found or not (CHF-34, ready). The page asked the index, so it is read again when a sidecar doc is added or removed.
2. **It reads the argument.** The argument is stripped at its ends and put in Unicode NFC. `naming.resolve_relative` makes a path from the root of it: `/` starts at the root, `./` and `../` at the current folder, or at the root when there is none. White space inside the path is kept. It is not looked up by the lookup order.
3. **It finds the sidecar doc** of `ProjectIndex.sidecars` whose reference has exactly this text. The text is compared with the references' texts and is not parsed: elsewhere `/Cls.m.md` is the member `md` of `/Cls.m`, and here it is the file.
4. **Found:** it returns the result of `render(self.state, self.lineno, reference, no_title=...)`, or no nodes when that is `None`. **Not found:** one `mat.sidecar` warning at the directive, and no nodes.

`:no-title:` leaves the sidecar doc's own heading out, for a page that writes its own heading above the directive.

### Rendering

```python
def render(
    state: RSTState, lineno: int, reference: PathReference, *, no_title: bool = False
) -> list[Node] | None: ...
```

`render` gives the sidecar doc `reference` as nodes for the page being read, and notes everything the page records need. It returns `None` when the index has no sidecar doc with this reference: it notes nothing and warns nothing then, and the caller says what it wants to say. The directive is its one caller in 1.0; it is a function of its own so that a page module above this layer can render a sidecar doc as nodes.

It does this, in order:

1. **Notes the file:** `records.note_rendered(page, reference, index.stamp(reference))`. The page is then read again when the stamp of the sidecar doc changes.
2. **Reads it:** the bytes of `SidecarRecord.path`. On an `OSError` it gives one `mat.parse_error` at the file, calls `env.note_reread()` so the page is read again in the next build, and returns an empty list. Nothing is described.
3. **Decodes it** with `file_text.decode(data, "utf-8")`. A sidecar doc is UTF-8, as a page of Sphinx is; `matlab_src_fallback_encoding` is for code. A byte-order mark decides and is removed. Bytes that cannot be decoded are replaced, with one `mat.encoding` warning at the first such line.
4. **Parses it** in `domain.current_kept`, so a current folder that it sets ends with it, with `embedded.parse_into(state, embedded.lines_from(lines, origin), origin, parse=...)`, where `origin` is `embedded.Origin(path)`. A file whose name ends in `.rst` is parsed without `parse`, so with the parser of the directive's own state: as reST on a reST page, and in an `{eval-rst}` block of a MyST page. A `mat:autosidecar` written directly in a MyST page has MyST's state, which reads the `.rst` file as Markdown; the user docs say to put it in an `{eval-rst}` block. One that ends in `.md` gets the Markdown `parse` below, on a page of either kind. So relative paths resolve from the sidecar doc's folder and a warning names the sidecar doc and its line: those are `embedded`'s rules.
5. **Notes the missing targets.** For each `embedded.Missing` of `Parsed.missing`: `records.note_missing(page, MissingTarget(reference, missing.what == embedded.IMAGE, missing.target, missing.path, missing.line))`. The API check's rule `sidecar-links` reads them from the page records, so a later build that does not read the page, and a `-j` build, report the same findings.
6. **Gives it a title and a section,** by the table below.
7. **Describes it:** `records.note_described(Described(reference, None, model.SIDECAR.name, page, anchor, path, line, title=title))`. `path` and `line` are the place of the directive that asked, as `SphinxDirective.get_source_info` gives it from `state`'s state machine and `lineno`; that place may be in another sidecar doc. Where the state machine names no file, `path` is the page's own file. The **chosen description** of a sidecar doc is the first one on the first page, which is `page_records`' rule.

The title and the section:

| The nodes                                                             | `no_title` | Title                                                  | What is returned                                                                                                   |
| --------------------------------------------------------------------- | ---------- | ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ |
| a section is among them                                               | false      | the text of the first section's title (`clean_astext`) | the nodes as parsed                                                                                                |
| a section is among them                                               | true       | the same                                               | the nodes, with the first section replaced by what it holds without its title                                      |
| a section is among them, and its title has no text (`# ` in Markdown) | false      | the file's name                                        | the nodes as parsed, with one `mat.sidecar` warning                                                                |
| the same                                                              | true       | the file's name                                        | as for a section, without its title, and no warning                                                                |
| no section                                                            | false      | the file's name (`plain.rst`)                          | one new section that has the file's name as its title and the nodes as its content, with one `mat.sidecar` warning |
| no section                                                            | true       | the file's name                                        | the nodes as parsed                                                                                                |

"Among them" means directly in the result, not inside another node. The new section is noted in the document as an implicit target, as a section of the page is, and the table of contents shows it.

**The anchor** is `naming.sidecar_anchor(reference)`, such as `mat-sidecar-/util/notes.md`, whatever the headings are. It is one more id of the section in the table; with `:no-title:`, where no section is left, it is the id of an empty target before the nodes. So a link stays right when a heading is reworded. Only the first rendering on a page gets it.

**Heading levels.** The top heading of a sidecar doc becomes a section directly below the section the directive stands in, and its lower headings follow below that, in reST and in Markdown alike. A sidecar doc with two top headings gives two sections side by side; the first is the title.

**Twice, and inside itself.** A second rendering of one sidecar doc on one page renders it again; `note_described` then returns `False`, and links go to the first. `page_records.reconcile` gives the second one `mat.duplicate`, whose advice for a sidecar doc is to remove one of them, since the directive has no `:no-index:`. `render` does not use `domain.written_at`: a description written in a sidecar doc is recorded at its own line there. When `embedded.Parsed.refused` is true, the sidecar doc is already being rendered, because it renders itself: `render` returns `None` for the inner call, describes nothing and gives no warning of its own, since `embedded` has given the refusal.

### Markdown

The `parse` that `render` passes for a `.md` file renders the lines with MyST's Sphinx renderer and the project's MyST settings (`env.myst_config`), below the element it is given. The renderer is a subclass of `SphinxRenderer`, made inside the function that renders, and differs from MyST's in these points only:

- The sections of the file go below the element, not below the document's top.
- A warning of MyST names the file being rendered and the line in it.
- A warning in an `{eval-rst}` block, in a file such a block includes, and in a file included with MyST's `{include}` names its own file and its own line (LOC-2 and LOC-3, ready). For the `{eval-rst}` block the renderer takes the reporter's line lookup away while the block is parsed, so docutils binds the block's own; myst-parser 5.2.1 does that itself (MyST #1249), 5.2.0, which the `markdown` extra allows, does not. The line in a file included with `{include}` is MyST's own, right from 5.2.0 (MyST #1165).
- A link MyST does not know (`[text](other.md)`, `[](../scale.m)`) is given to `embedded.link_node(env, target, path, line)`. A node from there is used, with the link's own text when it has one. With `None`, MyST handles the link as it does on a page, and warns `myst.xref_missing` for a target that does not exist. The link's class, id and title (`{.c #i}` with `attrs_inline`, `"title"`) go on the node, as MyST puts them on its own links: the id is a target of the page, and the title is the link's, also when `domain` resolves it.
- A link that is a fragment alone (`[usage](#usage)`) is of the sidecar doc being rendered, also in a file it includes: it is given to `embedded.link_node` as the sidecar doc's file name and the fragment, from its folder, so it reaches that file's heading and not a heading of that slug in another sidecar doc on the page. MyST would look the slug up on the whole page. In a sidecar doc whose name holds `#`, which no link target can name, MyST's link stays.
- The word count that MyST keeps for a page is not stored for the sidecar doc.
- The heading slugs of the file are not stored as the page's. They are kept on the page's document, by the path of the file, for `merge_slugs`. A file rendered twice on a page keeps the slugs of its first rendering, where its links go.

MyST roles and directives work as on a Markdown page (`` {mat:func}`demo.run` ``, `{eval-rst}`). The host page may be reST or Markdown. A `.rst` sidecar doc on a Markdown page needs the directive in an `{eval-rst}` block (Rendering, step 4).

### Keeping sidecar docs out of Sphinx's documents

```python
def exclusion(file_types: FileTypes) -> Callable[[Sphinx, Config], None]: ...
```

`exclusion` returns the `config-inited` callback, with the file types of this `setup()` call. It runs after `config`'s callback, so the values it reads are checked. It does nothing when `matlab_src_sidecar_suffixes` is empty. Otherwise, in order:

1. With `".md"` among the suffixes and `myst_parser` not among `app.extensions`, or among them with a `version` whose first two numbers are below 5.2, the floor of the `markdown` extra: the error below, through `config.bad_value(config.table(file_types), "matlab_src_sidecar_suffixes", message, {config.Run.PAGES})`, which raises it because a build of pages uses the setting. A version that does not start with two numbers, such as Sphinx's `unknown version`, passes.
2. With the project root on another drive than the Sphinx source directory: one `mat.sidecar` warning, and nothing more.
3. It walks the project: `walk.walk(config.project_settings(config, app.srcdir, file_types), file_types)`. The walk's warnings are dropped; the index stage reports them.
4. To `config.exclude_patterns` it adds, after the patterns that are there, one pattern for each sidecar doc of the walk and one for each folder with `WalkedFolder.sphinx_project`, when the path is below the Sphinx source directory. A path is below it as written, which is how Sphinx finds its documents, also through a link; or else its real path is below the folder's real path (`walk.is_within`). That is every one of them when the project root is below the Sphinx source directory, and none otherwise.

A pattern is the path from the Sphinx source directory with `/`, with `*`, `?` and `[` written as `[*]`, `[?]` and `[][]`, so it matches that path. The last form matches `[` or `]`; it is the form that Sphinx's pattern syntax turns into a valid expression. The sidecar docs come first, then the folders, each in walk order, which is the same for the same files. Sphinx compares the stored config with the new one before `builder-inited`, so the patterns are added here and nowhere later, and an unchanged project gives an unchanged list: Sphinx does not read every page again.

A folder of another Sphinx project is excluded whole, because its `.rst` files are that project's pages and no sidecar docs (walk rule 5), and Sphinx would read them as pages of this project.

### What the role gets

```python
def merge_slugs(app: Sphinx, doctree: nodes.document) -> None: ...
```

The `doctree-read` callback. It puts the heading slugs of the Markdown sidecar docs that the page rendered into `env.metadata[page]`, in two keys. `domain.SIDECAR_SLUGS` holds the slugs of each file, by its path; `:mat:sidecar:` with a fragment (`[x](guide.md#usage)`) reads the slugs of the sidecar doc it names there, so two sidecar docs on one page with a heading of one name each keep their own. `myst_slugs` gets every slug where neither the page nor a file rendered before has it. It must run after the page is parsed: MyST replaces that value when it finishes a Markdown page, which is after the directive ran.

`domain` resolves `:mat:sidecar:` and needs three things of this module, and nothing else:

- the description: reference, page, anchor and `title`, which a role without text shows. A role on the page of the description links to the anchor; one on another page links to that page, at the top, unless it has a fragment;
- the slugs, above;
- that a sidecar doc is described only where it is rendered, so a role to one that no page renders is not found (`ref.sidecar` under `-n`).

## Invariants

- Importing the module does not import `myst_parser`. A project whose sidecar docs are all `.rst` builds without MyST installed.
- A sidecar doc is rendered only if it is in the index: the directive reads no file that the walk did not take.
- Every rendering notes the sidecar doc as rendered with the stamp of the index, and notes each `Missing` of that rendering. A page that is not read again keeps both.
- `mat:autosidecar` notes a lookup for every argument, found or not.
- The title of a described sidecar doc is never empty, and its anchor is an id on its page.
- A build with the same files adds the same patterns in the same order. A pattern holds no wildcard, so it matches its own path, and beside it only a path with `]` where this one has `[`.
- The exclusion reports no warning of the walk and writes no file. The module writes no file at all.
- A rendering changes `env.metadata` of the page in two keys, `myst_slugs` and `domain.SIDECAR_SLUGS`, and only through `merge_slugs`.
- The module names no file type. The two suffixes it tells apart, `.rst` and `.md`, are `walk.SIDECAR_SUFFIXES`.
- Nothing is kept in a module-level variable: the renderer class is made inside the function that renders Markdown, and `exclusion` holds its file types in the callback it returns.
- No function recurses. A sidecar doc that names another comes back through docutils, and `embedded` ends nesting.

## Errors and warnings

| Condition                                                                                | Type          | Message                                                                                                                                                               |
| ---------------------------------------------------------------------------------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `matlab_src_sidecar_suffixes` has `".md"` and `myst_parser` is not a loaded extension    | `ConfigError` | `matlab_src_sidecar_suffixes has '.md': add 'myst_parser' to extensions (pip install sphinxcontrib-matlabdomain[markdown]).`                                          |
| `matlab_src_sidecar_suffixes` has `".md"` and the loaded `myst_parser` is older than 5.2 | `ConfigError` | `matlab_src_sidecar_suffixes has '.md': it needs myst-parser 5.2 or a later 5.x release, and <version> is loaded (pip install sphinxcontrib-matlabdomain[markdown]).` |

An `OSError` while a sidecar doc is read is a warning, below. An exception of MyST passes through `embedded.parse_into`.

Every warning is given to `reporting.warn` where it happens: a warning at the directive is made with `domain.warning_at`, one at a file or without a location is a `model.ProjectWarning` made here.

| Condition                                                                                                                              | Subtype           | Message                                                                                                                                                                                                 | Location                                                                   |
| -------------------------------------------------------------------------------------------------------------------------------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| the argument of `mat:autosidecar` does not start with `/`, `./` or `../`                                                               | `mat.sidecar`     | `<argument> is not a sidecar doc: write <path>; a path starts with /, ./ or ../.`, where `<path>` is what `domain.sidecar_path` gives (`/docs/notes.md` for `docs/notes.md`), else the words `its path` | the directive                                                              |
| otherwise, when it is no sidecar doc of the index and its path starts with the text of a folder of the index that has `sphinx_project` | `mat.sidecar`     | `<argument> is not a sidecar doc: <folder> has a conf.py, so its files are the pages of another Sphinx project.`                                                                                        | the directive                                                              |
| otherwise, when it does not end in a suffix of `matlab_src_sidecar_suffixes`                                                           | `mat.sidecar`     | `<argument> is not a sidecar doc (see matlab_src_sidecar_suffixes).`                                                                                                                                    | the directive                                                              |
| otherwise, when no listed folder brings its folder                                                                                     | `mat.sidecar`     | `<argument> is not a sidecar doc: <folder that would bring it> is in neither matlab_src_search_path nor matlab_src_off_path_folders.`                                                                   | the directive                                                              |
| otherwise, when an exclude pattern leaves it or a folder above it out                                                                  | `mat.sidecar`     | `<argument> is not a sidecar doc: matlab_src_exclude_patterns has '<pattern>'.`                                                                                                                         | the directive                                                              |
| otherwise, and above the root                                                                                                          | `mat.sidecar`     | `<argument> is not a sidecar doc: no file below matlab_src_code_project_root has this path reference.`                                                                                                  | the directive                                                              |
| a rendered sidecar doc has no heading, without `:no-title:`                                                                            | `mat.sidecar`     | `<reference> has no heading; its file name is its title.`                                                                                                                                               | `<path>:1`                                                                 |
| its first section's title has no text, without `:no-title:`                                                                            | `mat.sidecar`     | `<reference> has an empty first heading; its file name is its title.`                                                                                                                                   | `<path>:<line of the heading>`, or `<path>:1` when the section has no line |
| the sidecar doc cannot be read                                                                                                         | `mat.parse_error` | `<reference> cannot be read (<the system's message>).`                                                                                                                                                  | `<path>:1`                                                                 |
| bytes of it are not valid in its encoding                                                                                              | `mat.encoding`    | `<reference> is not valid <encoding>; the invalid bytes are replaced.`                                                                                                                                  | `<path>:<line of the first such byte>`                                     |
| the project root is on another drive than the Sphinx source directory, at `config-inited`                                              | `mat.sidecar`     | `matlab_src_code_project_root <root> is on another drive than the Sphinx source directory: relative paths in sidecar docs (images, downloads, includes) cannot be resolved.`                            | none                                                                       |

- `<argument>` is the argument as written, stripped. `<folder>` is the longest such folder's reference. The text of the second row is proposed here (CHF-33, ready), which gives none.
- The rows are asked in their order: the `conf.py` row first, then the suffix. The listed folders and the patterns are asked with `walk.Selection` of the project settings, as the walk asks them, on the reference that the text names when it is split at `/`; a text that names none (`./a.md`, `a//b.md`) gets the last row. `<pattern>` is the first exclude pattern that leaves it out, as `ProjectSettings.exclude` gives it.
- `<encoding>` is `Decoded.encoding`, which is `UTF-8` unless the file has another byte-order mark.
- `<root>` is printed with `/` on every system.
- Warnings of docutils, Sphinx and MyST about the content are theirs, at the file and line that `embedded` and the renderer give them.

## Scenarios

| Scenario                  | What it shows of this module                                                                                                                                                                                                     | Status                                                                                                                                                      |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-SIDECAR-01             | An `.rst` sidecar doc rendered below the page's section; its title is the text of `:mat:sidecar:`; `mat:autofolder` lists nothing of it; it has no inventory item.                                                               | As pinned here. Changes with CHF-17 (ready) in the role's text, which is `domain`'s.                                                                        |
| CH-SIDECAR-02             | A Markdown sidecar doc: MyST roles, an `{eval-rst}` block, `{mat:sidecar}` to itself, a warning at the sidecar doc's line.                                                                                                       | As pinned.                                                                                                                                                  |
| CH-SIDECAR-03             | An `.rst` sidecar doc with an include.                                                                                                                                                                                           | Changes with LOC-1 (ready): each warning is at its own file and line, which is `embedded`'s.                                                                |
| CH-SIDECAR-04             | A Markdown sidecar doc whose `{eval-rst}` block includes a file.                                                                                                                                                                 | Changes with LOC-2 (ready): the warning in the included file is at `inc.rst:3`, and the one after the include at its own line.                              |
| CH-SIDECAR-05             | A Markdown sidecar doc with MyST's `{include}`.                                                                                                                                                                                  | Changes with LOC-3 (ready): the warning in `part.md` names `part.md` and its line 3.                                                                        |
| CH-SIDECAR-06             | No heading: the file name is the title and the section id is `plain-rst`. A missing file, a code file and a MATLAB name as arguments. No suffix configured: every `mat:autosidecar` warns, and the files are Sphinx's documents. | As pinned, but for the warning for the missing file, which says that no file below the project root has its path reference, from the agent review of PR 10. |
| CH-SIDECAR-07             | Images, a download and links in an `.rst` and an `.md` sidecar doc; `myst.xref_missing` for a Markdown link without a target.                                                                                                    | As pinned, with the links that `embedded.link_node` makes in both formats. The silent missing reST link stays (CHF-35, wontfix).                            |
| CH-SIDECAR-08             | The missing targets of a sidecar doc reach the API check.                                                                                                                                                                        | Changes with E2E-F5 (ready): each `MissingTarget` has the path and line of the file it is written in. This scenario passes with the API check's PR.         |
| CH-REFS-01, CH-ANCHORS-01 | A sidecar doc is described with its title and its anchor, `mat-sidecar-` and its path.                                                                                                                                           | As pinned here.                                                                                                                                             |
| CH-INCR-01                | A sidecar page is not read again when a code file it names changes.                                                                                                                                                              | As pinned.                                                                                                                                                  |
| CH-INCR-02, CH-INCR-03    | A `.m` file is added; one is removed and one moved.                                                                                                                                                                              | Changes with CHF-34 (ready): the page with `mat:autosidecar` is read again, because the directive notes a lookup.                                           |
| CH-INCR-05                | A `conf.py` appears beside a rendered sidecar doc.                                                                                                                                                                               | Changes with E2E-F6 (ready): the page is read again and the build equals a clean one. Changes with CHF-33 (ready): the warning names the `conf.py`.         |
| CH-APIDOC-06              | API pages with `mat:autosidecar` for Markdown and reST sidecar docs.                                                                                                                                                             | As pinned; the pages are `apidoc`'s.                                                                                                                        |

No scenario has the project root below the Sphinx source directory with sidecar docs in it, so none runs the exclusion (module-map notes, flag F10); none has `.md` configured without MyST, a project on another drive, a sidecar doc that cannot be read or is not UTF-8, `:no-title:`, a sidecar doc on two pages, or a fragment link to a heading slug. Unit tests cover them: the exclusion on a small project built in a temporary folder, with the list compared between two runs; the error and the drive warning with a made-up config; and `render` on a test document for each row of the title table, for each warning, and for the notes it makes.
