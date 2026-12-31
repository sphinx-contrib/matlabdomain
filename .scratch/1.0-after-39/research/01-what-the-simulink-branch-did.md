# Research 01: what the `simulink` branch did, and what the file-type contract lacks

Ticket: [01](../issues/01-what-the-simulink-branch-did.md). Facts only; no design and no recommendation.

## Summary

- The branch `simulink` (`b81df510`) read `.slx` and `.mdl` files of every release since R2006a in Python, without MATLAB. Only the optional Help-button tools were MATLAB functions.
- A page showed a model, library, subsystem file or library block: description, mask, Help, metadata, mask parameters, a port table, an optional list of references, and the text of a "documentation file" (`plant.md` beside `plant.slx`). It added 4 auto directives, 4 description directives, 4 roles, 3 options, 3 `matlab_simulink_*` settings, the warning `mat.simulink`, Simulink sections in `scmd apidoc` and a Help-link step in `scmd quickstart`. The API check counted Simulink files as `simulink_files`, not checked.
- Commit `977eb45a` on `big-update` (child of `b81df510`) removed Simulink. Outside `mat_simulink/` it changed 16 Python modules (1,584 lines removed, about 136 functions and classes touched) and 6 templates. I could not reproduce the measure of 2026-11-24 (14 files, about 100 functions and classes, 336 lines).
- The reaches were for: the registry, naming, references into blocks, lookup, objects, the index (documentation files), config, documenters, the domain and its directives, the inventory and stable addresses, Sphinx callbacks, `scmd apidoc`, `scmd quickstart` and the API check. In the other direction, `.mlapp` read its zip and XML through the Simulink package.
- Today's contract (`1.0-rc`, `cbe6a7cf`) carries most of these needs. A file type has its own `classify`, `name` and object classes, a member separator `/`, settings, and a page part (`Pages`) with documenters, its own description directive and callbacks.
- Not carried, or carried in another form: a block name with a line break, or a `(`, in a reference or a directive argument; a setting that only HTML builds use, or that a change does not rebuild; code directives that skip a model of the same name (today precedence chooses, and object types do not); a documentation file split by block; reading a `.slx` with optional parts, or an OPC-text `.mdl`, through `container`; and the quickstart steps. File-types 01 is still open: `classify_file` accepts an object type without an object class.

## Sources and method

- The branch: `git show simulink:<path>`, at `b81df510`.
- The removal: `git show 977eb45a` (on `big-update`, parent `b81df510`). Its message lists what went. I used its diff to find every reach into the core, and its old line numbers, which are the branch's.
- Today: the worktree's `HEAD` (`c523c9c0`). Its `sphinxcontrib/`, `docs/` and `tests/` are the same as `1.0-rc` (`cbe6a7cf`), so citations say `1.0-rc:`.
- Earlier notes: `.scratch/big-update-try-2/module-map-notes.md`, "Simulink against the contract" (lines 79-106) and flag F3 (lines 297-307). Where today's code says otherwise, part 3 says so.
- The count of functions and classes is a script that maps the lines `977eb45a` removed to the innermost `def` or `class` around them (Python's `ast`). It counts some lines that were not Simulink's, such as comments about `.mlapp`.

## Part 1: for users

### What a page showed

The user guide on the branch is `simulink:docs/user-guide/simulink.rst`.

- **What is documented** (lines 12-22): models (`mat:autosimulink_model`), libraries (`mat:autosimulink_library`), subsystem files, the targets of Subsystem Reference blocks (`mat:autosimulink_subsystem_reference`), and library blocks (`mat:autosimulink_library_block`). A library block is a masked block at the top of a library, or below subsystems without a mask. A linked block and a sublibrary block were links, not objects. Blocks inside models and subsystem files were not documented: the file was the object.
- **The page** (lines 24-30; `simulink:docs/reference/directives.rst:299-314`), in order:
  - the description saved in the file or block, else the mask description;
  - the text of the file's documentation file;
  - the mask type, the mask description, and the mask Help. Help was a link when it was a URL, a `web(...)` call, or a call of the linker for another object. It was left out when it repeated the description;
  - the metadata that `matlab_simulink_metadata` names;
  - the mask parameters, like a function's inputs. Hidden ones appeared only with `:hidden-mask-parameters:`;
  - a table of the ports: inputs, outputs and physical connections by number, then the enable, trigger and action ports. Columns that only inherit were left out.
- **The signature** named the kind: _Simulink model_ `probeModel`, _Simulink library block_ `probeLib/Gain`. It had no arguments, because block names may hold parentheses (`simulink:docs/reference/directives.rst:303,310-312`).
- **References** (`:references:`): a list of the model references, subsystem references and library links of a model or subsystem file, each a link. A target outside the project, such as `simulink/Sources/Sine Wave`, stayed text without a warning (`simulink:docs/reference/directives.rst:332-339`).
- **A library with `:members:`** documented its blocks in the library's order, then the list _Links to other blocks_ (`simulink:docs/reference/directives.rst:350-369`).
- **A documentation file**: `plant.md` or `plant.rst` beside `plant.slx` (`simulink:docs/user-guide/simulink.rst:104-139`). The auto directive put its text after the description. Its first heading was dropped; deeper headings became rubrics. A library's file had one section per block, headed by the block path; the text before the first such section was the library's. It was not a sidecar doc and had no page of its own.
- **Example on the docs site**: `simulink:docs/src/simulink/shapeBlocks.slx` with `shapeBlocks.rst`, and `shapeAreas.slx` (`simulink:docs/user-guide/simulink.rst:141-163`).

### Names and references

- A Simulink file was named the way Simulink runs it (`simulink:docs/user-guide/simulink.rst:32-38`). A file in a `+` folder, directly in `private/`, or directly in an `@` folder had no MATLAB name, got `mat.not_callable`, and was documented by its path reference. The rule was probed in MATLAB R2024a to R2026b (`simulink:docs/user-guide/simulink.rst:42-66`; `simulink:sphinxcontrib/mat_naming.py:553-612`).
- A block followed its file after `/`: `lib.slx/Group/Gain`, or by MATLAB name `lib/Group/Gain`. A `/` in a block name was doubled (`lib.slx/A//B`). A line break in a block name was written as a space in a role's target, an auto directive's argument, `:members:` and `:exclude-members:`, and in `objects.inv` (`simulink:docs/user-guide/simulink.rst:68-75`).
- `plant.slx` and `plant.m` shared a MATLAB name, "like two `plant.m` in different folders" (`simulink:docs/user-guide/simulink.rst:77-79`). Code directives never took a Simulink file (`simulink:sphinxcontrib/mat_types.py:404-413`).
- "See also" entries and `matlab_auto_link` linked the names of models, libraries and subsystem files (`simulink:docs/user-guide/simulink.rst:101-102`; `simulink:docs/reference/configuration.rst:188-194`).

### Directives, roles, options

- Auto directives: `mat:autosimulink_model`, `mat:autosimulink_library`, `mat:autosimulink_subsystem_reference`, `mat:autosimulink_library_block` (`simulink:docs/reference/directives.rst:316-400`).
- Description directives: `mat:simulink_model`, `mat:simulink_library`, `mat:simulink_subsystem_reference`, `mat:simulink_library_block`, with the info fields `:maskparam name:` and `:maskparamtype name:`. A `:reference:` with a newline was written as a JSON string (`simulink:docs/reference/directives.rst:627-673`).
- Roles of the same four names (`simulink:docs/reference/directives.rst:733-749`).
- Options: `:metadata:`, `:hidden-mask-parameters:` and `:references:`. `autodoc_default_options` could set the last two; `:no-hidden-mask-parameters:` and `:no-references:` turned them off. Libraries also took `:members:`, `:undoc-members:` and `:exclude-members:` (`simulink:docs/reference/directives.rst:320-376`).

### Settings

All three are in `simulink:docs/reference/configuration.rst`.

- `matlab_simulink_metadata` (lines 253-263): default `["release", "model_version"]`. The names were `release`, `model_version`, `creator`, `created`, `last_modified_by`, `modified`. An unknown name stopped the build with a `ConfigError`; an unknown name in `:metadata:` was a `mat.simulink` warning.
- `matlab_simulink_doc_suffixes` (lines 265-285): default `[".md", ".rst"]`; the first suffix wins. `.md` needed `myst_parser`, else a `ConfigError`. `[]` turned the files off.
- `matlab_simulink_autobuild_server` (lines 304-322): the address of a sphinx-autobuild server. Only HTML builds used it (lines 14-17). The make files' `livehtml` target set it with `-D`.

### Warnings

- New subtype `mat.simulink` (`simulink:docs/reference/warnings.rst:102-110`): an unknown name in `:metadata:`; a documentation file that is not used; a heading in a library's file that names no masked block; masked blocks without a section.
- `mat.parse_error` for a `.slx` or `.mdl` file that is not a readable Simulink file, such as a Git LFS pointer or a file that is too large (`simulink:docs/reference/warnings.rst:27-34`).
- `mat.not_callable` for a Simulink file directly in `private/` or an `@` folder, or in a `+` folder (`simulink:docs/reference/warnings.rst:52-57`).
- `mat.folder_name` for a folder named like `.slx` or `.mdl` (`simulink:docs/reference/warnings.rst:35-39`).
- `mat.not_found` for a name in `:members:` that is no documented block (`simulink:docs/user-guide/simulink.rst:74-75`).
- One `info` line, not a warning, when the linker's settings file differs from the build (`simulink:docs/user-guide/simulink.rst:184-196`).

### `scmd` behaviour

- **`scmd apidoc`** (`simulink:docs/user-guide/apidoc.rst:110-112,146-148,158-163`): the sections Simulink Models, Simulink Libraries, Simulink Subsystem References and Simulink Library Blocks. apidoc read each library for its masked blocks (the only files it read) and gave each block an entry titled `library/Group/Block`. A library it could not read got `mat.apidoc` and no block entries. It also read `matlab_simulink_doc_suffixes` (`simulink:docs/reference/cli.rst:168-173`).
- **`scmd quickstart`** (`simulink:docs/reference/cli.rst:113-119`; `simulink:docs/user-guide/setting-up.rst:85-99,241-267`). In a project with Simulink files it:
  - wrote `+sphinxcontrib/+matlabdomain/simulinkDocumentationLinker.m` (on each run) and `simulinkDocumentationLinker.json` (once) into the project root;
  - asked for `html_baseurl`, the published site;
  - excluded `+sphinxcontrib/` in `conf.py`;
  - wrote `matlab_simulink_doc_suffixes = [".rst"]` when Markdown was off;
  - added `LIVEPORT` and `-D matlab_simulink_autobuild_server=...` to the `livehtml` targets of the make files (`simulink:sphinxcontrib/matlab_quickstart/templates/Makefile.jinja:19,36`);
  - counted models, libraries and subsystem files in its report (`simulink:sphinxcontrib/matlab_quickstart/_report.py:23-33`).
- **HTML builds** wrote `mat/simulinkDocumentationLinker.json` in the output folder at `build-finished`, so the Help links knew whether the last build was local or a server (`simulink:sphinxcontrib/mat_simulink/_linker.py:73-131`).

### The API check

Simulink files were counted as not checked, under `simulink_files`, because "no rule checks them yet" (`simulink:docs/reference/api-check-report.rst:58-59`; `simulink:docs/user-guide/api-check.rst:75-76`; `simulink:sphinxcontrib/mat_api_check.py:397,582-584`). The `Selected:` line counted them as indexed files (`simulink:docs/reference/api-check-report.rst:32-35`).

### Did it need MATLAB?

No, not to read a model or build a page. "The extension reads Simulink models, libraries and subsystem files (`.slx` and `.mdl`) without MATLAB, from every release since R2006a" (`simulink:docs/user-guide/simulink.rst:4-7`; `simulink:sphinxcontrib/mat_simulink/__init__.py:1-2`). The reader handled four layouts: classic `.mdl` (R2006a-R2021a), OPC-text `.mdl` (R2021b on), `.slx` with an XML diagram (R2012a-R2026a), and `.slx` with a JSON diagram (R2026b) (`simulink:docs/developer-guide/simulink-file-formats.rst:14-49`). It was pure Python: `zipfile`, `xml.etree`, `base64` (`simulink:sphinxcontrib/mat_simulink/_parts.py:7-13`; `_nodes.py:11-16`).

MATLAB was needed only for:

- the Help button: `simulinkDocumentationLinker.m` runs in MATLAB when a user clicks Help, and `setSimulinkHelp.m` writes the Help fields (`simulink:docs/user-guide/simulink.rst:165-212`);
- the probes that set the naming rule, run by hand (`simulink:test_slow/simulink/naming_probe.m`, `simulink_namespace_probe.m`, `simulink_namespace_call_probe.m`).

## Part 2: in the core

### Size

`977eb45a` removed Simulink. Its message says: "Besides its own package, their code sat in 14 core modules". The diff changed these Python modules outside `mat_simulink/`:

| Module (branch)                | Lines removed | Functions and classes touched |
| ------------------------------ | ------------: | ----------------------------: |
| `mat_documenters.py`           |           440 |                            30 |
| `mat_types.py`                 |           301 |                            33 |
| `mat_sidecars.py`              |           264 |                            15 |
| `matlab.py`                    |           169 |                            17 |
| `mat_naming.py`                |           104 |                             7 |
| `mat_handlers.py`              |            73 |                             9 |
| `matlab_apidoc/_generate.py`   |            61 |                             5 |
| `mat_config.py`                |            47 |                             4 |
| `matlab_quickstart/_cli.py`    |            38 |                             5 |
| `matlab_quickstart/_write.py`  |            36 |                             1 |
| `mat_directives.py`            |            13 |                             1 |
| `matlab_quickstart/_detect.py` |            12 |                             2 |
| `mat_urls.py`                  |             8 |                             3 |
| `matlab_apidoc/_names.py`      |             8 |                             1 |
| `mat_api_check.py`             |             5 |                             2 |
| `matlab_quickstart/_report.py` |             5 |                             1 |
| **16 modules**                 |     **1,584** |                      **~136** |

It also changed three apidoc templates and three quickstart templates. 14 of the 16 modules name Simulink in their text; `mat_directives.py` and `matlab_apidoc/_names.py` do not, but they changed. I could not reproduce "about 100 functions and classes, 336 lines" of 2026-11-24. That measure may have counted only the Simulink lines inside shared functions, without the classes and functions that were Simulink's alone. Its method is not recorded.

### Old modules and today's

The branch has the older `big-update` layout. This is my mapping by what each module does; it is not a recorded mapping.

| Branch                                         | Today (`1.0-rc`)                                                                      |
| ---------------------------------------------- | ------------------------------------------------------------------------------------- |
| `mat_handlers` (the registry)                  | `filetype` (the contract), `file_type_list` (the list), `filetypes/` (the file types) |
| `mat_naming`                                   | `naming`                                                                              |
| `mat_types` (index, lookup, objects, settings) | `walk`, `index`, `objects`, `resolution`, `model`, `config`                           |
| `mat_documenters`, `mat_directives`            | `documenters`, `class_documenters`, `folder_documenters`                              |
| `matlab.py` (domain and `setup()`)             | `domain`, `extension`, `external`                                                     |
| `mat_sidecars`                                 | `sidecars`, `embedded`                                                                |
| `mat_config`                                   | `config`                                                                              |
| `mat_urls`                                     | `html_output`, `output_names`, `owned_files`                                          |
| `mat_api_check`                                | `api_check/rules`, `api_check/builder`                                                |
| `matlab_apidoc/`                               | `apidoc/command`, `apidoc/pages`                                                      |
| `matlab_quickstart/`                           | `quickstart/`                                                                         |
| `mat_simulink/_parts`, `_nodes` (zip, XML)     | `container` (made from them in `977eb45a`)                                            |

### The reaches, by purpose

**A. The registry.** `mat_handlers.py` held `SimulinkHandler`, `SlxHandler` and `MdlHandler`, and registered them (`simulink:sphinxcontrib/mat_handlers.py:156-201,244-245`). The base `Handler` gained two attributes for Simulink: `blocks` (references go on into blocks) and `naming` (`"code"` or `"model"`) (lines 61-62). It also gained `block_extensions()` (lines 224-227) and `SIMULINK_DIRECTIVES` (lines 48-52). The handler's `read` gave `parse_error` for a file that is no Simulink file. Today: `filetype`, `file_type_list`.

**B. Naming.** `form_model_name`, `model_not_callable_reason` and `_model_folder_problem` held Simulink's naming rule (`simulink:sphinxcontrib/mat_naming.py:553-612`). `mat_types.name_sources` chose between them and the `.m` rule by `handler.naming` (`simulink:sphinxcontrib/mat_types.py:1469-1530`). `matlab_quickstart/_detect.py` chose the same way to count files (`simulink:sphinxcontrib/matlab_quickstart/_detect.py:469-471`). Today: `naming`, `index`, `quickstart/detect`.

**C. References into blocks.** `parse_reference` took a `block_extensions` argument and split `a/lib.slx/G/B` into the file and one member, the block path. `is_block_container` told such files apart (`simulink:sphinxcontrib/mat_naming.py:183-232`). `has_line_break` and `collapse_space` handled line breaks in block names (lines 160-170). `matlab_apidoc/_names.py` used `parse_reference` to name the page of a block (`simulink:sphinxcontrib/matlab_apidoc/_names.py:7-9,29,72-75`). Today: `naming`, `apidoc/pages`.

**D. Lookup.** In `simulink:sphinxcontrib/mat_types.py`:

- `_named` found a block by its library's MATLAB name (lines 366-380);
- `is_code_object` and `simulink_accepts` made code directives skip Simulink files, and Simulink directives take only their own class (lines 404-424);
- `_match` honoured these filters (lines 426-450);
- `same_block` compared block paths with white space collapsed (lines 452-457);
- `display_name` joined the file's name and the block path (lines 563-575).

`matlab.py` passed `is_code_object` to `_source_reference` (`simulink:sphinxcontrib/matlab.py:479`). The domain kept `_spaced`, `_documented` and `_by_display` changes for block names with line breaks (lines 1107, 1405-1425). Today: `resolution`, `domain`.

**E. Objects.** `MatSimulinkFile`, `MatModel`, `MatSubsystemFile`, `MatLibrary`, `MatBlock`, `SIMULINK_TYPES` and `SIMULINK_CLASSES` lived in `mat_types.py` (`simulink:sphinxcontrib/mat_types.py:2484-2609`). So did `MatObject.parse_simulink` (lines 1859-1869) and the placeholder of an unreadable file (lines 1558-1561). `MatLibrary.getter` gave a block by its path (lines 2544-2560). Today: `model`, `objects`.

**F. The index and documentation files.** In `simulink:sphinxcontrib/mat_types.py`:

- `IndexSettings.simulink_doc_suffixes` (lines 941, 958-960);
- `SourceIndex.simulink_docs` (lines 977-991);
- the walk took documentation-file candidates and the stems of Simulink files (lines 1028-1032, 1059, 1189);
- `_Indexer.add_documentation_files` (lines 1269-1295);
- the dependency key of names and lookups (line 1342);
- `analyze` filled the domain data, and raised a `ConfigError` for `.md` without `myst_parser` (lines 1363, 1380-1387).

In `simulink:sphinxcontrib/mat_sidecars.py`:

- `check_config` excluded the documentation files from Sphinx's documents (lines 75-125), with `_simulink_docs_below`, which walked the Sphinx source folder (lines 128-155);
- a parser of the documentation files, about 200 lines: `_doc_paths`, `_parsed`, `documented_blocks`, `simulink_documentation`, `_parse_simulink_doc`, `warn_simulink_docs`, `_split`, `_flat`, `_rubric` (lines 626-825).

`MatlabDocumenter` counted a block with a section as documented (`simulink:sphinxcontrib/mat_documenters.py:852`). Today: `walk`, `index`, `sidecars`, `page_records`.

**G. Config.** `matlab_simulink_autobuild_server`, `matlab_simulink_metadata` and `matlab_simulink_doc_suffixes` were rows of the core table, with checks `_autobuild_server` and `_simulink_metadata` (`simulink:sphinxcontrib/mat_config.py:114-137,221-230`). They had three different run sets: HTML only with no rebuild; pages with `env`; and sources with `env`. An `Ignored` error class was added for a bad value that a run can leave out, then left unused (lines 68-72; removal message). `mat_types.simulink_doc_suffix_list` normalized the suffixes (`simulink:sphinxcontrib/mat_types.py:839-852`). Today: `config`.

**H. Documenters.** In `simulink:sphinxcontrib/mat_documenters.py`:

- `MatSimulinkDocumenter`, `MatSimulinkLibraryDocumenter`, `MatSimulinkSubsystemDocumenter` and `MatSimulinkBlockDocumenter`, with the metadata labels, port kinds, mask, Help, port and reference renderers (lines 1944-2357, about 410 lines);
- `_FILE_ROLES` listed the Simulink roles for auto-linking (lines 166-172);
- the base documenter's `accepts` was `is_code_object` (line 316);
- `MatlabDocumenter` named a block member `ref/block` (line 941).

In `mat_directives.py`, `DEFAULT_OPTIONS` let `autodoc_default_options` set `hidden-mask-parameters` and `references`, with `:no-<option>:` (`simulink:sphinxcontrib/mat_directives.py:24,80-89`). Today: `documenters`.

**I. The domain and its directives.** In `simulink:sphinxcontrib/matlab.py`:

- `MatSimulinkObject`, the description directive: its label in the signature, the mask parameter field, a JSON `:reference:`, the placeholder for the documentation file, and the index text (lines 570-642);
- `SIMULINK_LABELS` (lines 645-650);
- the object types, directives and roles of the domain (lines 1011, 1028, 1044);
- domain data `simulink_doc_warnings` and `simulink_docs`, and `data_version` 35 (lines 1064, 1082, 1098, 1306, 1349);
- registration of the four documenters and their auto directives in `setup()` (lines 1875-1879).

Today: `domain`, `extension`.

**J. The inventory and stable addresses.** `MATLABDomain.inventory_name` wrote a block name with a line break with spaces, or left it out (`simulink:sphinxcontrib/matlab.py:1667-1690`). `mat_urls` used it (`simulink:sphinxcontrib/mat_urls.py:593`). `mat_urls._names` gave no name address to a name with `/`, so a block got none (lines 161, 169). Today: `domain`, `html_output`.

**K. Sphinx callbacks.**

- `missing-reference`: `_outside_simulink_file` kept a Simulink role to a target outside the project quiet (`simulink:sphinxcontrib/matlab.py:84-110`).
- `env-updated`: `mat_sidecars.warn_simulink_docs` (line 1803).
- `build-finished`: `simulink_linker.write_settings` (line 1814). That module imported `mat_urls.enabled`, `mat_urls._write`, `mat_urls.ROOT` and `mat_types.project_root` (`simulink:sphinxcontrib/mat_simulink/_linker.py:35,42,77-90`).

Today: `extension`, `external`, `html_output`.

**L. `scmd apidoc`.** The Simulink sections and their order (`simulink:sphinxcontrib/matlab_apidoc/_generate.py:80-94`). `_entries` read each library with `mat_simulink.read_diagram` to list its masked blocks, and warned when it could not (lines 219-255, 343, 506). It added the template variable `argument`, so a block name with a newline could go on to the next line (lines 208, 247). `_untangle_titles` gave no warning for blocks (line 465). Today: `apidoc/pages`, `apidoc/command`.

**M. `scmd quickstart`.**

- `_cli.py` asked for `html_baseurl`, wrote the linker, and passed `simulink` and `linker_exclude` to the templates (`simulink:sphinxcontrib/matlab_quickstart/_cli.py:45,171-177,372-377,518-528,546-583`).
- `_write.py` held `linker_files` and the constants of the linker; it imported `MATLAB_TOOLS` from `mat_simulink` (`simulink:sphinxcontrib/matlab_quickstart/_write.py:23,191-220`).
- `_detect.py` held `has_simulink` (lines 27, 454-456).
- `_report.py` held the nouns (lines 23-33).
- The templates: `conf.py.jinja:67-69,88-90,148`, `Makefile.jinja:19,36`, `make.bat.jinja:38-39`.

Today: `quickstart/`.

**N. The API check.** It imported `mat_simulink.KINDS` and counted those files as `simulink_files` (`simulink:sphinxcontrib/mat_api_check.py:21,397,582-584`). Today: `api_check/rules`.

**O. The other direction: `.mlapp` used the Simulink package.** `MatObject.parse_mlappfile` read its zip with `mat_simulink._parts.read_members` and its XML with `mat_simulink._nodes.parse_xml` (`simulink:sphinxcontrib/mat_types.py:57-58,1819-1843`). `977eb45a` moved these into a new `mat_container.py`, which is today's `container`.

## Part 3: against today

Today's contract has two parts (`1.0-rc:docs/developer-guide/architecture.md:132-159`):

- the project part, a `FileType` (`1.0-rc:sphinxcontrib/matlab/filetype.py:214`; spec `filetype.md`), listed in `file_type_list.file_types()` (`1.0-rc:sphinxcontrib/matlab/file_type_list.py:13-25`);
- the page part, a `Pages` value of documenters and callbacks (`1.0-rc:sphinxcontrib/matlab/documenters.py:148-160`), listed in `extension.pages()` (`1.0-rc:sphinxcontrib/matlab/extension.py:41-49`). A page module goes in `filetype_pages/<file type>.py`, layer 12. No page module ships yet, and the layer is still optional in the import contract (`1.0-rc:docs/developer-guide/architecture.md:294`).

Adding a file type is "its own modules and one line in `file_type_list.file_types()`", plus a page module and one line in `extension.pages()` when its objects need pages of their own (`architecture.md:159`). The test suite has a made-up file type built this way: two extensions, member separator `/`, a setting, its own object classes with members, and a page part with its own description directive and a callback (`1.0-rc:tests/toy_file_type.py:1-70`; `1.0-rc:tests/toy_pages.py:1-101`).

"Carried" below means the contract has a place for the need, by its spec and code. It does not mean anyone has built Simulink on it.

| Need (part 2)                                                                          | Carried today?              | Where, or what is missing                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| -------------------------------------------------------------------------------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. `.slx` and `.mdl` as one file type                                                  | Yes                         | `FileType.extensions` is a tuple (`filetype.md:50`).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| A. model, library, subsystem file; "not a Simulink file" with one warning              | Yes                         | `classify` returns the object type, or `Classified(None, warnings=...)` for a file that is not of its type (`filetype.md:55,131`). `.mlapp` does this (`1.0-rc:sphinxcontrib/matlab/filetypes/mlapp.py:76-109`).                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| B. Simulink's naming rule and `mat.not_callable`                                       | Yes                         | `name` is the file type's own and gets the folder's `Placement` and the MATLAB version (`filetype.md:56,147-150`). `.mlapp` has a rule of its own (`filetypes/mlapp.py:111-155`). One difference: today a file that is not callable is left out of folder listings, API pages and the API check (`filetype.md:148`). On the branch, apidoc listed such a file under its path (`simulink:docs/user-guide/apidoc.rst:164-165`), and quickstart counted namespaced models as documented (`simulink:sphinxcontrib/matlab_quickstart/_detect.py:469-471`).                                                                                                               |
| C. blocks as members after `/`                                                         | Yes                         | `member_separator`; after a separator that starts with `/`, a key is any member key, `/` inside included (`1.0-rc:sphinxcontrib/matlab/naming.py:424-428,473-484`). MATLAB name `lib/Group/Gain`: `naming.member_name` (`naming.py:1112-1129`). The toy file type has the key `Group/Gain` (`tests/toy_file_type.py:9-12`).                                                                                                                                                                                                                                                                                                                                         |
| C. a block name with a line break                                                      | No                          | A member key must be one line (`naming.py:170-192`), and `model.Object` refuses another (`1.0-rc:sphinxcontrib/matlab/model.py:227-231`). The branch kept the line break in the reference, wrote it as a space in roles and `objects.inv`, and as JSON in `:reference:`. Today has no form for it.                                                                                                                                                                                                                                                                                                                                                                  |
| C. a block name with leading or trailing white space, or ending in `/`                 | No                          | Same rule: no white space at either end, no `/` at the end (`naming.py:173-174`). The branch doubled a `/` inside a name (`simulink:docs/user-guide/simulink.rst:70`); a key `A//B` passes `is_member_key`, but the core gives `//` no meaning.                                                                                                                                                                                                                                                                                                                                                                                                                     |
| C, H. a block name with `(` in an auto directive's argument                            | No                          | The core splits an argument after the shortest path that is followed by `(`, or by white space and `(` or `->` (`naming.py:487-524`; `documenters.py:506-523`). Run on `1.0-rc` with the syntax `(".slx", "/")`, `split_path("/lib.slx/Gain (dB)")` gives `("/lib.slx/Gain", " (dB)")`, and `parse_reference` of a key with a line break gives `None`. The branch took the whole argument as the name (`simulink:sphinxcontrib/mat_documenters.py:2030-2040`). The split is a core rule, not the file type's.                                                                                                                                                       |
| D. code directives skip a model of the same name                                       | No, as it was               | Today "the object types do not choose between objects": the steps find one object, and `accepts` only makes it `Found` or `NotFound.other` (`1.0-rc:sphinxcontrib/matlab/resolution.md:322-324`). In one folder the higher `precedence` wins (`resolution.md:281`); CH-FTYPE-03 pins this for `thing.m` beside `thing.mlapp` (`resolution.md:439`). The module-map notes say `Context.accepts` carries it (`module-map-notes.md:91`). The spec of `resolution` says otherwise. The branch had no precedence between `.slx` and `.m`.                                                                                                                                |
| D. lookup by the library's name, `lib/Group/Gain`                                      | Yes                         | A name is split at each separator, longest start first (`resolution.md:283`).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| E. object classes of its own, with diagram data                                        | Yes                         | A file type's object class derives from `model.Object` as a frozen dataclass with defaults (`model.py:175-215`). Members are one level deep (`model.py:236-241`); that fits library blocks.                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| E. an object type without an object class                                              | Open (file-types 01)        | `ObjectType.object_class` may be `None` (`model.py:412-414`). `classify_file` does not refuse it (`1.0-rc:sphinxcontrib/matlab/filetype.py:666-692`), and `ObjectType.empty()` raises later (`model.py:451-466`). `setup_with` checks only types that have a class (`extension.py:138-146`). File-types 01 asks to refuse it where a file type is registered or a file classified, and to say in the contract that every object type needs an object class. It says Simulink's file type is the first to meet this. The ticket is `needs-triage`; the map of 2026-12-30 makes it a question of the Simulink grilling (`.scratch/1.0-after-39/map.md:16`).           |
| F. a documentation file beside each file                                               | Partly                      | Today the file would be a sidecar doc: it needs `matlab_src_sidecar_suffixes`, and gets a page of its own with `mat:autosidecar`. A documenter shows it by writing a `mat:autosidecar` line (`1.0-rc:sphinxcontrib/matlab/documenters.md:218`; `sidecars.md:16`). Nothing splits one file into per-block sections, or warns about headings that name no block. The module-map notes record "the setting `matlab_simulink_doc_suffixes` goes" (`module-map-notes.md:306`). That changes the branch's behaviour: no page of its own, and per-block sections. Warnings once per file: `page_records.note_rendered` takes any project file (`page_records.py:268-283`). |
| G. settings                                                                            | Partly                      | `FileType.settings` adds rows to the config table (`filetype.md:54,81-87`). Every such row is `env` and used by the source runs: pages, apidoc and unlisted folders (`1.0-rc:sphinxcontrib/matlab/config.py:784-803`). The branch's `matlab_simulink_autobuild_server` was HTML only and rebuilt nothing (`simulink:sphinxcontrib/mat_config.py:221`). A setting has no run set and no rebuild of its own. `Pages` has no settings, so a page-part setting such as `matlab_simulink_metadata` has to be declared by the project part.                                                                                                                               |
| H. documenters with their own options                                                  | Yes                         | `MatDocumenter.option_spec`. `read_options` takes `autodoc_default_options` and `:no-<option>:` for any option of the spec (`documenters.py:428-470`).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| H. auto-link and "See also" of models                                                  | Yes                         | The documenter looks names up with `accepts` set to the object types of all file types (`1.0-rc:sphinxcontrib/matlab/help_text.md:55`).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| I. its own description directive (label, mask-parameter field, index text)             | Yes                         | `MatDocumenter.described_by`, registered per object type (`documenters.py:590`; `extension.py:184-190`); the toy has one (`tests/toy_pages.py:26-43`). `ObjectType` gives the label, role, prefix and index text (`model.py:401-449`).                                                                                                                                                                                                                                                                                                                                                                                                                              |
| I. domain data for documentation-file warnings                                         | Changed                     | No per-file-type domain data. Per-page warnings go through `page_records` (row F).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| J. inventory entry and name address of a block                                         | Yes, for one-line names     | The anchor and output names escape every character (`naming.py:1151-1170`; `output_names` "the name escaped as one segment"). Names with line breaks: see C.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| K. callbacks: `missing-reference` quiet rule, `build-finished` file                    | Yes, with limits            | `Pages.callbacks` are connected with event and priority (`extension.py:223-225`). A page module may import the core up to layer 11 only (`architecture.md:136`). The branch's linker used `mat_urls.enabled`; today that logic is in `html_output`, layer 13, which a page module cannot import. `output_names.STABLE_FOLDER` (layer 2) and `owned_files` are within reach. `html_output` removes only files with its marker below `mat/`, and keeps other files there (`html_output.md:187,197`).                                                                                                                                                                  |
| L. apidoc sections                                                                     | Yes                         | `ObjectType.section` and the order of the object types (`1.0-rc:sphinxcontrib/matlab/apidoc/pages.py:261-266,344-356`). A type with `has_members` gets `:members:` and `:undoc-members:` (`apidoc/pages.py:226-233`). The branch's one entry per library block, read from the library, has no place; the module-map notes record that apidoc writes a library with `:members:` and does not parse (`module-map-notes.md:307`).                                                                                                                                                                                                                                      |
| M. quickstart: linker files, `html_baseurl` question, make-file lines, `conf.py` lines | No                          | `quickstart` takes `FileTypes` for its search and report, but has no slot for a file type's own steps or answers (`quickstart/command.py:389-866`). The module-map notes list this as one of two things with no place (`module-map-notes.md:303`).                                                                                                                                                                                                                                                                                                                                                                                                                  |
| M. quickstart report nouns                                                             | Yes                         | `ObjectType.noun` and `plural` (`1.0-rc:sphinxcontrib/matlab/quickstart/report.py:51,365`).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| N. API check counts them as not checked                                                | Yes, under other keys       | An object class without rules is counted as not checked under its object type's name (`1.0-rc:sphinxcontrib/matlab/api_check/rules.py:662-664,1209-1222`). The branch had one key, `simulink_files`; today there would be one per object type. Rules of their own would be a change to `api_check.rules` (`module-map-notes.md:304`).                                                                                                                                                                                                                                                                                                                               |
| O. a guarded zip and XML reader                                                        | Partly                      | `container.read_parts` reads named parts, and each must be there (`1.0-rc:sphinxcontrib/matlab/container.py:71-110`). `xml_texts` reads tags only (`container.py:154`). It cannot list parts, read an optional part such as `simulink/bddefaults.xml`, or read the OPC-text form of `.mdl`. A project part may bring its own reader: it imports only layers 1 to 4 and "its own parser library" (`architecture.md:134`).                                                                                                                                                                                                                                            |
| The Help-button MATLAB files shipped in the package                                    | Not covered by the contract | On the branch they lay in `mat_simulink/matlab/` and quickstart copied them (`simulink:sphinxcontrib/matlab_quickstart/_write.py:199-220`). The contract has no notion of files a file type ships for the user's project.                                                                                                                                                                                                                                                                                                                                                                                                                                           |

### Other facts for the grilling

- The glossary already names Simulink in **File type** and **Page part**: "as a Simulink model does" (`1.0-rc:GLOSSARY.md`). **Path reference** still says a member follows after "the file type's member separator (`.` for `.m`)", so it allows `/`.
- The core's `.m` rule lists `slblocks.m` and `sl_customization.m` among the files MATLAB and Simulink read by name; that rule is unchanged (`simulink:sphinxcontrib/mat_classify.py:43-54`; today in `filetypes/m/file_type.py:130-145`).
- `977eb45a` kept, "as part of the registry", the rule that a file its handler reads as `unknown` gets one warning at the index stage and is not parsed again. It added a test-only handler for it. Today's `Classified(None, warnings=...)` is that rule.

## What I could not establish

- How the measure of 2026-11-24 (14 files, about 100 functions and classes, 336 lines) was taken. The removal commit gives 16 modules, 1,584 lines and about 136 functions and classes.
- What "the feedback" of 2026-11-24 said about the Simulink design (memory note; not in the repository).
- Whether MATLAB runs `foo.slx` or `foo.m` first when both are in one folder. The branch made the name ambiguous; today it would need a `precedence` value. No probe on the branch answers it.
- Whether a block name with `(` reached a directive argument in a real project. The branch's tests and corpora were not run here.
