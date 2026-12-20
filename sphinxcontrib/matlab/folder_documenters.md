# `folder_documenters`

## Purpose

`mat:autofolder` and `mat:autonamespace`. Each describes a **folder object** or a **namespace object** and, with `:members:`, lists the files of one folder, or of all folders of a **namespace**, and renders each with the documenter of its object class. It hides which files of a folder a listing shows and in what order. It knows no documenter: `directives` is given them, so a file type's documenter is used here without a change to this module.

## Layer and imports

Layer 13.

- Imports: `documenters` and the modules it imports (`embedded`, `domain`, `help_text`, `objects`, `index`, `resolution`, `reporting`, `model`, `naming`); also `sphinx.ext.autodoc`, `sphinx`, `docutils` and the standard library.
- Called by: `extension.setup_with` (`directives`, once, with the documenters of every page part), Sphinx (the `run()` of the two directives).
- Calls at run time what it does not import: the documenters it was given, through `documenters.run_inside`; the file types' `parse`, through `objects`; the callbacks of `autodoc-skip-member`.
- It does not import `sidecars`, so a listing shows no sidecar doc.

## Public interface

```python
LISTING_OPTIONS: Mapping[str, Callable[[Any], Any]]


class FolderDocumenter(MatDocumenter):
    option_spec = LISTING_OPTIONS

    def __init__(
        self,
        directive: DocumenterBridge,
        reference: PathReference,
        documenters: Mapping[type[Object], type[MatDocumenter]],
        *,
        place: tuple[str | None, int | None],
    ) -> None: ...


class NamespaceDocumenter(FolderDocumenter): ...


def directives(
    documenters: Iterable[type[MatDocumenter]],
) -> tuple[type[SphinxDirective], type[SphinxDirective]]: ...
```

- `LISTING_OPTIONS`: `documenters.MEMBER_OPTIONS`, and `synopsis` and `platform` (a text each) and `deprecated` (no value), which `mat:folder` and `mat:namespace` have.
- `FolderDocumenter`: describes the folder with the reference it is given and lists its files. It has no object class, no `Subject` and no `Auto`, and is in no `Pages`. `documenters` maps an object class to its documenter.
- `NamespaceDocumenter`: the same for a namespace; its reference is the `NamespaceRecord.reference`.
- `directives`: the two directive classes, `AutoFolder` and `AutoNamespace`, which `setup_with` registers as `mat:autofolder` and `mat:autonamespace`. Each call makes two new classes that hold the documenters by object class; nothing is kept in the module. Both take one argument and content, and their option spec is `DummyOptionSpec`, as `documenters.AutoDirective`'s. A documenter without an object class is left out; `documenters.auto_directives` refuses it.

### What a directive does

`run()` of both, in order:

1. `documenters.split_argument`, then `documenters.directive_options` with the listing's documenter; without options the directive adds nothing. So a written `inherited-members` warns here once, also for the classes in the listing.
2. Calls `records.note_lookup(env.docname)` and reads the argument, as below. Without an object the directive adds nothing.
3. Arguments or a text after `->` in the argument give a `mat.directive` warning; the directive goes on without them.
4. Makes the documenter, calls `generate` with its content, and returns `documenters.parse_result`. The origin is the object's reference with the folder's path; for a namespace, the path of its first folder.

**The argument of `mat:autofolder`** is read as `mat:folder` reads its own, with `domain.folder_argument`: `.` or `./` is the **project root**; otherwise `resolution.resolve` on `index.names(file_types)` with no current folder, accepting `model.FOLDER`, which finds a path reference with or without its last `/`, and the MATLAB name of a namespace with one folder. Several folders give `mat.ambiguous` with `resolution.advice`, and a text that is no folder (`a//b`, a quoted reference that does not close or has text after it, the path of a file) `domain`'s `mat.directive`, each as `mat:folder` gives it. A folder the project does not have gives `mat.not_found` with the words of `documenters` (`documenters.not_found`). On `big-update` the argument was looked up from the current folder; one reading for `mat:folder` and `mat:autofolder` is simpler.

**The argument of `mat:autonamespace`** is the MATLAB name of a namespace: a key of `index.namespaces`. Another text gives `mat.not_found` with the words of `mat:namespace`.

### What a documenter writes

`generate` writes, each line with the source and line of the auto directive:

1. An empty line, then `.. mat:folder:: <path reference>`, or `.. mat:namespace:: <MATLAB name>`.
2. `:no-index:` when `no-index` or `noindex` is set; `:synopsis:` and `:platform:` with their texts; `:deprecated:`. Then an empty line.
3. The content of the auto directive, not indented: a folder's description has no content, and the text follows it.
4. With `members`, the listing: each member by `documenters.run_inside`, at the same indent, after the description and not inside it.

The description itself is `domain`'s: what it shows (`folder <path reference>`, `namespace <MATLAB name>`), its anchor and index entry, and that it sets the **current folder** or the current namespace for the text after it. For a **class folder** `mat:folder` warns and describes nothing; then nothing is listed either. The help of a folder's `help_file` (`Contents.m`) is not shown. A listing has no summary table.

### The listing

**The files.** For a folder, `index.files_in(folder)`: every project file directly in it. For a namespace, the same for each of `NamespaceRecord.folders`, and with them the class file of every class folder directly in one of those folders (`FolderRecord.class_file`), so a class folder counts as its class. Subfolders are never listed: not `private/`, not a class folder in a folder listing, not an inner namespace, which is a namespace of its own. A **private folder** is listed when the directive names it.

**Noting.** With `members`, every one of these files is noted with `records.note_rendered(page, reference, stamp)`, the ones left out included, because whether a file is listed can change with its content. A file that is read is noted by `documenters.load`, with its warnings.

**The candidates** are the files that have a classification and whose object class has a documenter in `documenters`. A file without a classification is never listed (`filetype`); an auto directive that names it documents it without content. On `big-update` a listing showed a file that could not be read as a placeholder. `setup_with` refuses an object type whose object class no documenter renders, so in a build every classified file has a documenter; with a shorter list such a file is left out, and still noted.

- With `members` alone: the candidates whose record is `listed`. A file type decides that; `Contents.m` is not.
- With names: every candidate one of whose `Subject.names` is written, `listed` or not. A name is a file's name, or a file's name without its extension, which matches the files of every file type with that name in the folder; here and nowhere else a name without an extension finds a file. Only files directly in the folder are named: a path below it is no name. On `big-update` such a path was one.
- Several files of one name without extension are all candidates and all listed (FT1-R10, ready); `big-update` listed the first.

Each candidate is read with `documenters.load` and is a `Subject` with its record's reference and its parsed object. With names, only the files a name matches are read.

**Selection and order.** `documenters.select_members` with these candidates. A file counts as documented when its help text is not blank, so a file without help needs `undoc-members`. The access options do nothing to a file. `autodoc-skip-member` gets `folder` or `namespace`, the file's name without its extension, its parsed object, the decision and the listing's options. The group for `groupwise` is the `member_order` of the file's documenter. `bysource` is the order of the references' texts. Each name of `Selected.missing` gives the `mat.not_found` warning below.

**In several folders.** In a namespace listing, when selected files of two or more folders have one name without extension, one `mat.ambiguous` warning names them; each is still listed.

**Rendering.** Each selected file is written with `run_inside` and `documenters[type(object)]`, through that documenter's `auto_for` of the file's object type, so a script is written as `mat:script`. Handed on are `members` as `ALL` and every option of `documenters.MEMBER_OPTIONS` that is set in the listing. So a class in a listing shows its members, and `undoc-members`, `exclude-members`, `member-order`, the access options, `inherited-members`, `show-inheritance` and `no-index` reach the class as they are written at the listing. An option that only one documenter has (a file type's own) is not handed on; that documenter reads it from `autodoc_default_options`.

**Sidecar docs.** A listing shows none and notes none; `mat:autosidecar` renders one where a person writes it. `sidecars.render` gives nodes, and a documenter writes lines, so a documenter that wants the sidecar doc beside its file writes a `mat:autosidecar` line into its result.

## Invariants

- A listing shows only files directly in its folder, or in the folders of its namespace and their class folders' class files. No listing lists a folder, so no listing goes deeper than its own files and their members.
- With `members`, every project file directly in the listed folders is noted as rendered, whether it is shown or not.
- A file is rendered by the documenter of its object class and by nothing else; this module names no object type but `model.FOLDER` and `model.NAMESPACE`, no file type and no extension.
- A name without an extension matches by the file's name alone, never by a list of extensions.
- The options a file's documenter gets are its own defaults and what the listing hands on by name.
- The documenters are held by the classes `directives` returns. The module has no state and reads no registry.
- Every warning is at the auto directive, made with `domain.warning_at` and given to Sphinx by `reporting`.

## Errors and warnings

| When                                                                                       | Subtype         | Text                                                                                                                                                   |
| ------------------------------------------------------------------------------------------ | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| the argument of `mat:autofolder` is no folder                                              | `mat.not_found` | `documenters`' two texts: `don't know which object to document for <repr of the argument> ...`                                                         |
| it names several folders                                                                   | `mat.ambiguous` | `resolution.advice`                                                                                                                                    |
| it is no folder: `a//b`, a quoted reference that does not close, the path of a file        | `mat.directive` | `domain`'s, as for `mat:folder`: `<repr of the argument> is no folder of the project and cannot be the path of one; ...`                               |
| it names a class folder                                                                    | `mat.directive` | `domain`'s, from the `mat:folder` line: `<reference> is a class folder; document its class instead`                                                    |
| the argument of `mat:autonamespace` is no namespace                                        | `mat.not_found` | `'<name>' is not a namespace of the project; write the MATLAB name of a namespace (a.b for +a/+b/)`                                                    |
| arguments or a text after `->` are given                                                   | `mat.directive` | `signature arguments or return annotation given for autofolder <path reference>`; `... for autonamespace <MATLAB name>`                                |
| a name in `:members:` is no file of the folder (E2E-F3, ready)                             | `mat.not_found` | `missing attribute mentioned in :members:: folder <path reference>, attribute <name>`                                                                  |
| the same for a namespace                                                                   | `mat.not_found` | `missing attribute mentioned in :members:: namespace <MATLAB name>, attribute <name>`                                                                  |
| files of several folders of a namespace have one name                                      | `mat.ambiguous` | `'<MATLAB name of the namespace>.<name>' matches several objects: <references, joined by ", ">; each is documented; link to one by its path reference` |
| `:inherited-members:` is written while the setting is off; an option is unknown or refused | `mat.directive` | `documenters`'                                                                                                                                         |

The folder's warning for `:members:` said `in :members: or __all__: folder tools` on `big-update`, with the folder's name on disk. It names the path reference now, `tools/`: the name on disk of the project root is a name the project does not have.

`directives` raises `ValueError` for two documenters of one object class: `<A> and <B> both render <Class>.`

## Scenarios

| ID                                | What it shows of this module                                                                                                                                                                             | Status                                                                                                                                                               |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-NSPACE-01                      | A namespace of one folder with `:members:` and `:undoc-members:`: functions, a class, the class of a class folder and a script; `private/`, `+io/` and `Contents.m` left out; a class shows its members. | Open (CHF-38): pinned behaviour: code-point order, so `Box` and `Poly` stand before `area`; recommendation: sort without regard to case, with case as the tie-break. |
| CH-NSPACE-02                      | A namespace of two folders: the files of both, and `shared.m` of both with `mat.ambiguous`.                                                                                                              | As pinned.                                                                                                                                                           |
| CH-NSPACE-03                      | A folder listing leaves out `private/`, `sub/`, `@ToolCls/` and `+tns/`; `tools/private/` is listed when it is named.                                                                                    | As pinned.                                                                                                                                                           |
| CH-NSPACE-04                      | `mat:autofolder` of a class folder; arguments given to both directives.                                                                                                                                  | As pinned here. CHF-36 and CHF-18 (ready) change `mat:folder`, in `domain` and `page_records`.                                                                       |
| CH-NSPACE-05                      | Names in `:members:` that are no files of the folder: `nosuch`, a file in `sub/`, a file in `private/`.                                                                                                  | Changes with E2E-F3 (ready): the folder's text has no `__all__` and names the path reference.                                                                        |
| CH-NSPACE-06                      | `Contents.m` is not shown as the help of its folder or namespace.                                                                                                                                        | As pinned here. CHF-37 (ready) changes the index entry, in `domain`.                                                                                                 |
| CH-NSPACE-07                      | Nested namespaces: no listing goes into a subfolder; only a namespace listing shows the classes of class folders.                                                                                        | As pinned.                                                                                                                                                           |
| CH-FTYPE-02                       | Apps in a listing, with and without help, beside a function.                                                                                                                                             | As pinned.                                                                                                                                                           |
| CH-FTYPE-03                       | `thing.m` and `thing.mlapp` in one folder.                                                                                                                                                               | Changes with FT1-R10 (ready): the listing shows both.                                                                                                                |
| CH-CLASS-08                       | `:inherited-members:` written at `mat:autofolder` while the setting is off: one warning for the directive.                                                                                               | As pinned.                                                                                                                                                           |
| CH-CLASS-10                       | `autodoc-skip-member` for the files of a listing.                                                                                                                                                        | As pinned.                                                                                                                                                           |
| CH-NAMES-11                       | `Contents.m`, `pathdef.m`, `slblocks.m`, `matlabrc.m` and `sl_customization.m` are not `listed`.                                                                                                         | As pinned.                                                                                                                                                           |
| CH-CLASSIFY-01 to 06, CH-FAULT-01 | Each file of a listing is written by the documenter of its own object type.                                                                                                                              | As pinned here; the classification changes with CHF-23 and CHF-25, in the file type.                                                                                 |
| CH-FAULT-06, CH-FAULT-09          | A folder that cannot be read is described and lists nothing; a file the walk left out is in no listing.                                                                                                  | As pinned.                                                                                                                                                           |
| CH-CONFIG-08, CH-CONFIG-09        | `mat:autofolder` without a project root; files the patterns leave out are in no listing.                                                                                                                 | Changes with CHF-04 (ready): the text says the root is not set.                                                                                                      |
| CH-SIDECAR-01                     | A listing shows no sidecar doc.                                                                                                                                                                          | As pinned.                                                                                                                                                           |
| CH-INCR-01 to 03                  | A page with a listing is read again when a file of the folder changes, is added or is removed.                                                                                                           | As pinned.                                                                                                                                                           |

No scenario has two files of one name and two file types in a namespace listing, a name with an extension in `:members:`, `:member-order:` in a listing, or a file type's documenter in one. Unit tests cover them with the made-up file type of the test suite, whose page part arrives with this module, and `directives` with a list that lacks a documenter.
