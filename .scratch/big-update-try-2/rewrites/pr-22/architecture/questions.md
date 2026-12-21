# Reader questions for docs/developer-guide/architecture.md

Reader: a maintainer who knows Sphinx and Python well but has never seen this package, and needs to find where a change goes, what may import what, and how to add a file type.
Key points come from `pyproject.toml` (`[tool.importlinter]`), `tests/test_architecture.py`, `tests/toy_file_type.py`, the module specs beside the code (`sphinxcontrib/matlab/*.md`), ADRs 0002 and 0003 in `.agents/adr/`, and `GLOSSARY.md`, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What happens in a build, stage by stage, and which module does each stage?

Key points:

- (a) Sphinx calls the package root's `setup(app)`, which calls `extension.setup`; that passes the shipped file types and page parts to `extension.setup_with`, which registers the config table, the domain `mat`, every directive and the builder and connects every callback, all at setup, and nothing is registered later.
- (b) The index stage: at `builder-inited`, `domain.index_stage` calls `index.build`, which walks the project and gives every file its classification and MATLAB name through the file type's `classify` and `name`, without parsing any file; the result is a `ProjectIndex`.
- (c) The parse stage: `objects.ObjectStore` asks a file's file type to parse it (`parse`) on the first request and keeps the result for the rest of the build, so each file is parsed at most once.
- (d) An auto directive (`documenters`) finds the object through `domain.of(env)`, writes the reST a person would write, and parses it once into the page; at `env-get-outdated` `domain.outdated` names the pages to read again, and at `env-updated` `domain.updated` reports the duplicate and parse warnings.

Source: (a) `sphinxcontrib/matlab/extension.md`, Purpose and "What `setup_with` does, in order"; (b) `sphinxcontrib/matlab/domain.md`, "The callbacks", and `sphinxcontrib/matlab/index.md`, Purpose; (c) `sphinxcontrib/matlab/objects.md`, Purpose; (d) `sphinxcontrib/matlab/documenters.md`, Public interface, and `domain.md`, "The callbacks".

## Q2. What may a module import, what counts as an import, and what may call what?

Key points:

- (a) The modules sit in 17 layers, listed top first in the import-linter layers contract and numbered from the bottom (`extension` and `cli` are layer 17); modules that share a layer are listed on one line, separated by `|`, and a module imports only from layers below its own.
- (b) Every import counts: imports inside functions and under `if TYPE_CHECKING:` too; a type that a lower module needs moves down to a layer both sides can import, rather than being imported upward.
- (c) Run-time calls go down as well: Sphinx enters only through the top layer, where `setup()` connects the callbacks, and every call goes down a layer; a file type sits below the code that calls it and never calls back; nothing is recursive.

Source: (a) `pyproject.toml`, `[tool.importlinter]`, contract "Layers: a module imports only from the layers below it", `tests/test_architecture.py`, `contract_layers` and `layer` (counted from the bottom), and `sphinxcontrib/matlab/extension.md`, "Layer and imports" (Layer 17); (b) and (c) `.agents/adr/0002-acyclic-layered-modules.md`; (c) also `sphinxcontrib/matlab/filetype.md`, "Layer and imports".

## Q3. How does a file type plug in, and what has to change to add one?

Key points:

- (a) Its project part subclasses `filetype.FileType`: it declares `extensions`, `object_types`, `member_separator` and `settings`, implements `classify`, `name` and `parse`, imports no Sphinx (so the `scmd` tools can use it) and keeps no state between calls.
- (b) The core never names a file type: it gets the build's file types as one `FileTypes` value from `setup()` and calls them only through the guard functions `filetype.classify_file`, `name_file` and `parse_file`.
- (c) Adding one is its own modules under `filetypes/` plus one entry in `file_type_list.file_types()`; no core module changes. The directives and roles `mat:<name>`, `:mat:<role>:` and `mat:auto<name>` are derived from its object types.
- (d) Only when its object class is one no documenter renders does it also need a page part (`documenters.Pages`) in `filetype_pages/<file type>.py` and one line in `extension.pages()`; the first such page module also turns on `filetype_pages` in `pyproject.toml` (its layer loses its parentheses and it joins the "commands import no page code" contract).

Source: (a) `sphinxcontrib/matlab/filetype.md`, "What a file type declares", `.agents/adr/0003-m-is-one-file-type-among-many.md` (the project part imports no Sphinx, so that `scmd` can use it), and the contract "The project model does not import Sphinx or docutils" in `pyproject.toml`; (b) `filetype.md`, Purpose, and `.agents/adr/0003-m-is-one-file-type-among-many.md`; (c) `sphinxcontrib/matlab/file_type_list.md`, Public interface, and `sphinxcontrib/matlab/extension.md`, "The checks of the parts"; (d) `sphinxcontrib/matlab/file_type_list.md`, Purpose (the page module `filetype_pages/<file type>.py`), `extension.md`, Public interface (the line in `pages`), and `tests/test_architecture.py`, `turned_on` (the change to `pyproject.toml`).

## Q4. What is kept from one build to the next, and what is made again in every build?

Key points:

- (a) Only `env.domaindata["mat"]` is kept, pickled with Sphinx's environment: the `ProjectIndex` and the `PageRecords`, and nothing else; an object type is stored by its name, never as an `ObjectType`, and no parsed object, node or callable is stored.
- (b) The parsed objects (`ObjectStore`), the `Changes` of the index stage and the name table live on the domain instance for one build in one process; they are never stored and never merged from `-j` workers.
- (c) A file keeps its classification from the last build without being read while its stamp (`mtime_ns`, size), its siblings and its file type's `ReadSettings` are unchanged and it was readable last time; names are computed again in every build.
- (d) `domain.DATA_VERSION` is the domain's `data_version`: it rises with every change to a stored class, Sphinx then discards the old environment and reads every page, and a test fails when the stored fields change and the number does not.

Source: (a), (b) and (d) `sphinxcontrib/matlab/domain.md`, "The domain class and what is stored" and Invariants; (a) also `sphinxcontrib/matlab/index.md`, Purpose; (b) also `sphinxcontrib/matlab/objects.md`, Purpose; (c) `index.md`, "What is kept".

## Q5. Which architecture rules does a machine check, and with what?

Key points:

- (a) import-linter checks the contracts in `pyproject.toml` (`[tool.importlinter]`), run as the `lint-imports` hook in pre-commit and in CI; the layers contract is exhaustive, so every module of the package must be placed in a layer.
- (b) Forbidden contracts keep tree-sitter to `filetypes.m.parser`, keep Sphinx and docutils out of the project-model modules (such as `filetype`, `index`, `walk`, `model`), keep page code out of the commands (`cli`, `command`, `apidoc`, `quickstart`), and stop any module importing the package root; an independence contract stops file types importing each other.
- (c) Only `file_type_list` may import a file type; a page module may import a file type too, and since import-linter cannot tell which, check 4 of `tests/test_architecture.py` holds it to its own.
- (d) `tests/test_architecture.py`: checks 1 to 3 compare the one mermaid diagram of the architecture page with the layers contract (its rows are the layers, row arrows go to the next row, dashed arrows go down, outside callers point only to `cli` or `extension`); check 4 compares each module's imports, from import-linter's graph, with the Imports line of the spec beside it.

Source: (a) `pyproject.toml`, `[tool.importlinter]`, and `.agents/adr/0002-acyclic-layered-modules.md`; (b) `pyproject.toml`, the forbidden and independence contracts; (c) `sphinxcontrib/matlab/file_type_list.md`, Invariants, and `pyproject.toml`, contract "Only the list of file types names a file type"; (d) `tests/test_architecture.py`, module docstring, `check_callers_and_dashed` and `check_spec_imports`.

## Q6. When a rule is broken, what fails, and where?

Key points:

- (a) A set of file types that cannot work together (two take one extension, a setting not starting with `matlab_`, two different object types of one name, a bad member separator) makes `FileTypes(...)` raise `FileTypeError` where the set is built, before `setup_with` gets it; `cli` prints it and exits with 2.
- (b) A half-added file type (an object type whose object class no documenter of the page parts renders) or a name that clashes with the domain's own directives or roles makes `setup_with` raise `sphinx.errors.ExtensionError`, with a message starting `sphinxcontrib.matlab: `, before anything is registered.
- (c) A file type that raises, or returns a wrong value, while the build runs does not stop the build: the guard returns `Failed` with one `mat.parse_error` warning; after the index stage the file is left out of folder listings and API pages, after the parse stage it is documented without content.
- (d) The guard's `mat.parse_error` text tells reading from parsing: an `OSError` gives `<reference> cannot be read (<strerror>); ...` and marks the file unreadable, so it is read again in the next build; any other exception gives `<reference> cannot be parsed (<ExceptionType>: <message>); ...`; a wrong value from the file type gives `cannot be parsed (<what was wrong>)`, naming the method and what it returned.

Source: (a) `sphinxcontrib/matlab/filetype.md`, "Errors and warnings"; (b) `sphinxcontrib/matlab/extension.md`, "The checks of the parts" and "Errors and warnings"; (c) `filetype.md`, "The guard"; (d) `filetype.md`, "The guard" (`Failed.unreadable`) and "Errors and warnings" (the guard's table and placeholders), and `sphinxcontrib/matlab/index.md`, "What is kept" (an unreadable record is classified again).
