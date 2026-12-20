# `sidecars`

## Purpose

`mat:autosidecar` renders a **sidecar doc**, a reST or Markdown file that sits beside the code, into the page that names it. The module reads and decodes the file, has `embedded` parse it, gives it a title and a section, and records it in the page records, so that `:mat:sidecar:` links to it, the page is read again when the file changes, and the **API check** knows where it is rendered and which of its targets are missing. It also keeps sidecar docs out of Sphinx's own documents. It hides how a Markdown file is parsed with MyST into the middle of a page, and that MyST is needed only for a project that has Markdown sidecar docs.

## Layer and imports

Layer 11.

- Imports: `embedded`, `domain`, `page_records`, `config`, `walk`, `reporting`, `filetype`, `file_text`, `model`, `naming`; also docutils, and `myst_parser` on first use.
- Of Sphinx it uses `SphinxDirective`, `ConfigError` through `config.bad_value`, and `clean_astext` (`sphinx.util.nodes`). Of MyST it uses `myst_parser.mdit_to_docutils.sphinx_.SphinxRenderer`, `myst_parser.parsers.mdit.create_md_parser`, `myst_parser.warnings_.create_warning` and `env.myst_config`, imported when the first Markdown sidecar doc is rendered and never when the module is imported.
- It makes a `page_records.Described` and a `page_records.MissingTarget` and reads `model.SIDECAR.name`.
- Called by: `extension.setup_with`, which adds `AutoSidecar` as `mat:autosidecar`, connects `exclusion(file_types)` to `config-inited` after `config`'s callback and connects `merge_slugs` to `doctree-read`; Sphinx (the directive and the two callbacks). No documenter calls `render`: a documenter's result is lines, so one that wants the sidecar doc beside its file writes a `mat:autosidecar` line (`documenters`), and a folder listing shows no sidecar doc (CH-SIDECAR-01).
- Calls at run time what it does not import: the `ProjectIndex` and the `PageRecords`, through `domain.of(env)`; `env.note_reread`; MyST, as above.

## Public interface

### The directive

```python
class AutoSidecar(SphinxDirective):
    required_arguments = 1
    final_argument_whitespace = True
    option_spec = {"no-title": directives.flag}

    def run(self) -> list[Node]: ...
```

`.. mat:autosidecar:: <path reference>` renders one sidecar doc where it stands. It has no content.

- The argument is the **path reference** of the sidecar doc from the **project root** (`util/notes.rst`, `+demo/guide.md`). It may hold spaces. It is stripped; a **quoted reference** is read with `naming.read_quoted` and keeps the white space between its quotes, and one that does not read, or has text after its closing quote, finds nothing. Then it is put in Unicode NFC, and nothing else is done to it: it is not looked up by the lookup order, not relative to the **current folder**, and a file name alone finds nothing.
- It names the sidecar doc of `ProjectIndex.sidecars` whose reference has exactly this text. The text is compared with the references' texts and is not parsed, because no file type has a sidecar doc's suffix.
- `run` calls `records.note_lookup(page)` first, found or not (CHF-34, ready): the page asked the index, so it is read again when a sidecar doc is added or removed. On `big-update` the directive noted a dependency on the path it did not find, which missed a sidecar doc that stopped being one.
- Found: the result of `render(self.state, self.lineno, reference, no_title=...)`.
- Not found: one `mat.sidecar` warning at the directive, and no nodes.
- `:no-title:` leaves the sidecar doc's own heading out, for a page that writes its own heading above the directive.

### Rendering

```python
def render(
    state: RSTState, lineno: int, reference: PathReference, *, no_title: bool = False
) -> list[Node] | None: ...
```

The sidecar doc `reference` as nodes for the page being read, with everything noted that the page records need. `None` when the index has no sidecar doc with this reference; nothing is noted then and nothing is warned, and the caller says what it wants to say. The directive is its one caller in 1.0; it is a function of its own so that a page module above this layer can render a sidecar doc as nodes.

`render` does this, in order:

1. **Notes the file.** `records.note_rendered(page, reference, index.stamp(reference))`. The page is then read again when the stamp of the sidecar doc changes.
2. **Reads it.** The bytes of `SidecarRecord.path`. When that raises `OSError`: one `mat.parse_error` at the file, `env.note_reread()` so the page is read again in the next build, and the result is an empty list. Nothing is described.
3. **Decodes it** with `file_text.decode(data, "utf-8")`. A sidecar doc is UTF-8, as a page of Sphinx is; `matlab_src_encoding` is for code. A byte-order mark is removed. Bytes that cannot be decoded are replaced, with one `mat.encoding` warning at the first such line.
4. **Parses it** with `embedded.parse_into(state, embedded.lines_from(lines, origin), origin, parse=...)`, where `origin` is `embedded.Origin(path)`. A file whose name ends in `.rst` is parsed as reST, without `parse`. One that ends in `.md` gets the Markdown `parse` of the next part. So relative paths resolve from the sidecar doc's folder and a warning names the sidecar doc and its line, which are `embedded`'s rules.
5. **Notes the missing targets.** For each `embedded.Missing` of `Parsed.missing`: `records.note_missing(page, MissingTarget(reference, missing.what == embedded.IMAGE, missing.target, missing.path, missing.line))`. The API check's rule `sidecar-links` reads them from the page records, so a later build that does not read the page, and a `-j` build, report the same findings. On `big-update` they were kept per page in a part of the domain's data of their own.
6. **Gives it a title and a section,** by the table below.
7. **Describes it.** `records.note_described(Described(reference, None, model.SIDECAR.name, page, anchor, path, line, title=title))`. `path` and `line` are the file and line that `state`'s state machine gives for `lineno`, as `SphinxDirective.get_source_info` does: the place of the directive that asked. The **chosen description** of a sidecar doc is the first one on the first page, which is `page_records`' rule.

The title and the section:

| The nodes               | `no_title` | Title                                                  | What is returned                                                                                                   | Anchor                                  |
| ----------------------- | ---------- | ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ | --------------------------------------- |
| a section is among them | false      | the text of the first section's title (`clean_astext`) | the nodes as parsed                                                                                                | the first id of that section            |
| a section is among them | true       | the same                                               | the nodes, with the first section replaced by what it holds without its title                                      | empty                                   |
| no section              | false      | the file's name (`plain.rst`)                          | one new section that has the file's name as its title and the nodes as its content, with one `mat.sidecar` warning | the id of the new section (`plain-rst`) |
| no section              | true       | the file's name                                        | the nodes as parsed                                                                                                | empty                                   |

"Among them" means directly in the result, not inside another node. The new section is noted in the document as an implicit target, as a section of the page is, and the table of contents shows it. An empty anchor makes a link go to the top of the page.

**Heading levels.** The top heading of a sidecar doc becomes a section directly below the section the directive stands in, and its lower headings follow below that, in reST and in Markdown alike. A sidecar doc with two top headings gives two sections side by side; the first is the title.

A second rendering of one sidecar doc on one page renders it again; `note_described` then returns `False` and links go to the first. `render` does not use `domain.written_at`: a description that is written in a sidecar doc is recorded at its own line there.

When `embedded.Parsed.refused` is true, the sidecar doc is already being rendered (it renders itself): `render` returns `None` for the inner call, describes nothing and gives no warning of its own; `embedded` has given the refusal.

### Markdown

The `parse` that `render` passes for a `.md` file renders the lines with MyST's Sphinx renderer and the project's MyST settings (`env.myst_config`), below the element it is given. The renderer is a subclass of `SphinxRenderer`, made when a Markdown sidecar doc is rendered, that differs from MyST's in these points only:

- The sections of the file go below the element, not below the document's top.
- A warning of MyST names the sidecar doc and the line in it.
- A warning in an `{eval-rst}` block, in a file such a block includes, and in a file included with MyST's `{include}` names its own file and its own line (LOC-2 and LOC-3, ready). On `big-update` each was reported at a later line of the sidecar doc. For the `{eval-rst}` block the renderer takes the reporter's line lookup away while the block is parsed, so docutils binds the block's own; myst-parser 5.2 does that itself, the releases before do not. With a myst-parser before 5.2 the line in a file included with `{include}` is one too high, which is MyST's fault (MyST #1165).
- A link MyST does not know (`[text](other.md)`, `[](../scale.m)`) is given to `embedded.link_node(env, target, path, line)`. A node from there is used, with the link's own text when it has one. With `None`, MyST handles the link as it does on a page, and warns `myst.xref_missing` for a target that does not exist.
- The word count MyST keeps for a page is not stored for the sidecar doc.
- The heading slugs of the file are not stored as the page's. They are kept on the page's document for `merge_slugs`.

MyST roles and directives work as on a Markdown page (`` {mat:func}`demo.run` ``, `{eval-rst}`). The host page may be reST or Markdown.

### Keeping sidecar docs out of Sphinx's documents

```python
def exclusion(file_types: FileTypes) -> Callable[[Sphinx, Config], None]: ...
```

The `config-inited` callback, with the file types of this `setup()` call. It runs after `config`'s callback, so the values it reads are checked. It does nothing when `matlab_src_sidecar_suffixes` is empty. Otherwise, in order:

1. With `".md"` among the suffixes and `myst_parser` not among `app.extensions`: the error below, through `config.bad_value(config.table(file_types), "matlab_src_sidecar_suffixes", message, {config.Run.PAGES})`.
2. With the project root on another drive than the Sphinx source folder: one `mat.sidecar` warning, and nothing more.
3. It walks the project: `walk.walk(config.project_settings(config, app.srcdir, file_types), file_types)`. The walk's warnings are dropped; the index stage reports them.
4. To `config.exclude_patterns` it adds, after the patterns that are there, one pattern for each sidecar doc of the walk and one for each folder with `WalkedFolder.sphinx_project`, when the path is below the Sphinx source folder (`walk.is_within`). That is every one of them when the project root is below the Sphinx source folder, and none otherwise.

A pattern is the path from the Sphinx source folder with `/`, with `*`, `?` and `[` written as `[*]`, `[?]` and `[][]`, so it matches that path. The last form matches `[` or `]`; it is the one that Sphinx's pattern syntax turns into a valid expression. The sidecar docs come first, then the folders, each in walk order, which is the same for the same files. Sphinx compares the stored config with the new one before `builder-inited`; so the patterns are added here and nowhere later, and an unchanged project gives an unchanged list.

A folder of another Sphinx project is excluded whole, because its `.rst` files are that project's pages and no sidecar docs (walk rule 5), and Sphinx would read them as pages of this project.

### What the role gets

```python
def merge_slugs(app: Sphinx, doctree: nodes.document) -> None: ...
```

The `doctree-read` callback. It puts the heading slugs of the Markdown sidecar docs that the page rendered into `env.metadata[page]["myst_slugs"]`, where the page does not have the slug itself. `:mat:sidecar:` with a fragment (`[x](guide.md#usage)`) reads them there. It must run after the page is parsed: MyST replaces that value when it finishes a Markdown page, which is after the directive ran. On `big-update` the domain's `process_doc` did this; `domain.md` no longer has it there.

`domain` resolves `:mat:sidecar:` and needs three things of this module, and nothing else:

- the description: reference, page, anchor and `title`, which a role without text shows;
- the slugs, above;
- that a sidecar doc is described only where it is rendered, so a role to one that no page renders is not found (`ref.sidecar` under `-n`).

## Invariants

- Importing the module does not import `myst_parser`. A project whose sidecar docs are all `.rst` builds without MyST installed.
- A sidecar doc is rendered only if it is in the index: the directive reads no file that the walk did not take.
- Every rendering notes the sidecar doc as rendered with the stamp of the index, and notes each `Missing` of that rendering. A page that is not read again keeps both.
- `mat:autosidecar` notes a lookup for every argument, found or not.
- The title of a described sidecar doc is never empty, and its anchor is an id on its page or empty.
- A build with the same files adds the same patterns in the same order. A pattern holds no wildcard, so it matches its own path, and beside it only a path with `]` where this one has `[`.
- The exclusion reports no warning of the walk and writes no file. The module writes no file at all.
- A rendering changes `env.metadata` of the page in one key, `myst_slugs`, and only through `merge_slugs`.
- The module names no file type. The two suffixes it tells apart, `.rst` and `.md`, are `walk.SIDECAR_SUFFIXES`.
- Nothing is kept in a module-level variable: the renderer class is made inside the function that renders Markdown, and `exclusion` holds its file types in the callback it returns.
- No function recurses. A sidecar doc that names another comes back through docutils, and `embedded` ends nesting.

## Errors and warnings

| Condition                                                                             | Type          | Message                                                                                                                      |
| ------------------------------------------------------------------------------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `matlab_src_sidecar_suffixes` has `".md"` and `myst_parser` is not a loaded extension | `ConfigError` | `matlab_src_sidecar_suffixes has '.md': add 'myst_parser' to extensions (pip install sphinxcontrib-matlabdomain[markdown]).` |

An `OSError` while a sidecar doc is read is a warning, below. An exception of MyST passes through `embedded.parse_into`.

Every warning is made with `domain.warning_at` and given to `reporting.warn` where it happens.

| Condition                                                                                                  | Subtype           | Message                                                                                                                                                                   | Location                               |
| ---------------------------------------------------------------------------------------------------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| the argument of `mat:autosidecar` is no sidecar doc of the index                                           | `mat.sidecar`     | `<argument> is not a sidecar doc (see matlab_src_sidecar_suffixes).`                                                                                                      | the directive                          |
| the same, when the argument's text starts with the text of a folder of the index that has `sphinx_project` | `mat.sidecar`     | `<argument> is not a sidecar doc: <folder> has a conf.py, so its files are the pages of another Sphinx project.`                                                          | the directive                          |
| a rendered sidecar doc has no heading, without `:no-title:`                                                | `mat.sidecar`     | `<reference> has no heading; its file name is its title.`                                                                                                                 | `<path>:1`                             |
| the sidecar doc cannot be read                                                                             | `mat.parse_error` | `<reference> cannot be read (<the system's message>).`                                                                                                                    | `<path>:1`                             |
| bytes of it are not valid in its encoding                                                                  | `mat.encoding`    | `<reference> is not valid <encoding>; the invalid bytes are replaced.`                                                                                                    | `<path>:<line of the first such byte>` |
| the project root is on another drive than the Sphinx source folder, at `config-inited`                     | `mat.sidecar`     | `matlab_src_code_project_root <root> is on another drive than the Sphinx source folder: relative paths in sidecar docs (images, downloads, includes) cannot be resolved.` | none                                   |

- `<folder>` is the longest such folder's reference. The second row is new (CHF-33, ready): on `big-update` the first text was given, which names the wrong setting. The issue gives no text; this one is proposed.
- `<encoding>` is `Decoded.encoding`, which is `UTF-8` unless the file has another byte-order mark.
- `<root>` is printed with `/` on every system.
- The warning for a file that cannot be read had no location on `big-update` (CHF-22, ready).
- Warnings of docutils, Sphinx and MyST about the content are theirs, at the file and line `embedded` and the renderer give them.

## Scenarios

| Scenario                  | What it shows of this module                                                                                                                                                                                                     | Status                                                                                                                                                               |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-SIDECAR-01             | An `.rst` sidecar doc rendered below the page's section; its title is the text of `:mat:sidecar:`; `mat:autofolder` lists nothing of it; it has no inventory item.                                                               | As pinned here. Changes with CHF-17 (ready) in the role's text, which is `domain`'s.                                                                                 |
| CH-SIDECAR-02             | A Markdown sidecar doc: MyST roles, an `{eval-rst}` block, `{mat:sidecar}` to itself, a warning at the sidecar doc's line.                                                                                                       | As pinned.                                                                                                                                                           |
| CH-SIDECAR-03             | An `.rst` sidecar doc with an include.                                                                                                                                                                                           | Changes with LOC-1 (ready): each warning is at its own file and line, which is `embedded`'s.                                                                         |
| CH-SIDECAR-04             | A Markdown sidecar doc whose `{eval-rst}` block includes a file.                                                                                                                                                                 | Changes with LOC-2 (ready): the warning in the included file is at `inc.rst:3`, and the one after the include at its own line.                                       |
| CH-SIDECAR-05             | A Markdown sidecar doc with MyST's `{include}`.                                                                                                                                                                                  | Changes with LOC-3 (ready): the warning in `part.md` names `part.md` and its line 3. Before myst-parser 5.2 the line is 4 (MyST #1165), and the scenario is skipped. |
| CH-SIDECAR-06             | No heading: the file name is the title and the section id is `plain-rst`. A missing file, a code file and a MATLAB name as arguments. No suffix configured: every `mat:autosidecar` warns, and the files are Sphinx's documents. | As pinned.                                                                                                                                                           |
| CH-SIDECAR-07             | Images, a download and links in an `.rst` and an `.md` sidecar doc; `myst.xref_missing` for a Markdown link without a target.                                                                                                    | As pinned, with the links that `embedded.link_node` makes in both formats. The silent missing reST link stays (CHF-35, wontfix).                                     |
| CH-SIDECAR-08             | The missing targets of a sidecar doc reach the API check.                                                                                                                                                                        | Changes with E2E-F5 (ready): each `MissingTarget` has the path and line of the file it is written in. This scenario passes with the API check's PR.                  |
| CH-REFS-01, CH-ANCHORS-01 | A sidecar doc is described with its title and the id of its section.                                                                                                                                                             | As pinned here.                                                                                                                                                      |
| CH-INCR-01                | A sidecar page is not read again when a code file it names changes.                                                                                                                                                              | As pinned.                                                                                                                                                           |
| CH-INCR-02, CH-INCR-03    | A `.m` file is added; one is removed and one moved.                                                                                                                                                                              | Changes with CHF-34 (ready): the page with `mat:autosidecar` is read again, because the directive notes a lookup.                                                    |
| CH-INCR-05                | A `conf.py` appears beside a rendered sidecar doc.                                                                                                                                                                               | Changes with E2E-F6 (ready): the page is read again and the build equals a clean one. Changes with CHF-33 (ready): the warning names the `conf.py`.                  |
| CH-APIDOC-06              | API pages with `mat:autosidecar` for Markdown and reST sidecar docs.                                                                                                                                                             | As pinned; the pages are `apidoc`'s.                                                                                                                                 |

No scenario has the project root below the Sphinx source folder with sidecar docs in it, so none runs the exclusion (module-map notes, flag F10); none has `.md` configured without MyST, a project on another drive, a sidecar doc that cannot be read or is not UTF-8, `:no-title:`, a sidecar doc on two pages, or a fragment link to a heading slug. Unit tests cover them: the exclusion on a small project built in a temporary folder, with the list compared between two runs; the error and the drive warning with a made-up config; and `render` on a test document for each row of the title table, for each warning, and for the notes it makes.
