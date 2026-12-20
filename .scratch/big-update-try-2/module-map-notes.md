# The module map: planning notes

The [architecture page](../../docs/developer-guide/architecture.md) describes the design of 1.0. This file keeps what the design session produced besides it: the line counts, the checks of the contract against Simulink and against a skeleton, the package layouts weighed, the PR sequence, the decisions taken at sign-off, the flags, the prototype and how `big-update`'s tangles go. It is working material for the 1.0 series, moved here from the architecture page. Where the page departs from a decision, the flags below say so and why.

## Line counts

Line counts are `big-update`'s lines for the matching code: about 13,900 package lines there, about 13,450 here, both without the skill scripts. The new code will be longer than that (flag F9).

| Layer | Modules                                                 | Lines |
| ----- | ------------------------------------------------------- | ----- |
| 1     | `naming`, `package_version`                             | 615   |
| 2     | `output_names`, `owned_files`, `file_text`, `container` | 515   |
| 3     | `model`                                                 | 300   |
| 4     | `filetype`                                              | 180   |
| 5     | `filetypes`, `resolution`, `reporting`, `walk`          | 2,220 |
| 6     | `index`, `file_type_list`                               | 435   |
| 7     | `objects`                                               | 300   |
| 8     | `page_records`, `help_text`, `config`                   | 1,160 |
| 9     | `domain`                                                | 850   |
| 10    | `embedded`                                              | 200   |
| 11    | `documenters`, `sidecars`                               | 1,030 |
| 12    | `class_documenters`                                     | 800   |
| 13    | `folder_documenters`, `external`, `html_output`         | 1,210 |
| 14    | `command`                                               | 130   |
| 15    | `api_check`, `apidoc`, `skills`                         | 1,760 |
| 16    | `quickstart`                                            | 1,550 |
| 17    | `cli`, `extension`                                      | 190   |

Each module, as the module map gave it:

| Module                          | Lines                                      |
| ------------------------------- | ------------------------------------------ |
| `naming`                        | 600                                        |
| `package_version`               | 15                                         |
| `output_names`                  | 160                                        |
| `owned_files`                   | 150                                        |
| `file_text`                     | 110                                        |
| `container`                     | 95                                         |
| `model`                         | 300                                        |
| `filetype`                      | 180                                        |
| `filetypes`                     | 1,370                                      |
| `filetypes.m.parser`            | 850                                        |
| `filetypes.m.file_type`         | 420                                        |
| `filetypes.mlapp`               | 100                                        |
| `resolution`                    | 300                                        |
| `reporting`                     | 70                                         |
| `walk`                          | 480                                        |
| `index`                         | 420                                        |
| `file_type_list`                | 15                                         |
| `objects`                       | 300                                        |
| `page_records`                  | 380                                        |
| `help_text`                     | 450                                        |
| `config`                        | 330                                        |
| `domain`                        | 850                                        |
| `embedded`                      | 200                                        |
| `documenters`                   | 550                                        |
| `sidecars`                      | 480                                        |
| `class_documenters`             | 800                                        |
| `folder_documenters`            | 250                                        |
| `external`                      | 230                                        |
| `html_output`                   | 730                                        |
| `command`                       | 130                                        |
| `api_check`                     | 830                                        |
| `api_check.rules`               | 380                                        |
| `api_check.builder`             | 450                                        |
| `apidoc`                        | 770                                        |
| `apidoc.pages`                  | 420                                        |
| `apidoc.command`                | 350, and the templates                     |
| `skills`                        | 160, and the skill folders as package data |
| `quickstart`                    | 1,550                                      |
| `quickstart.detect`             | 480                                        |
| `quickstart.report`             | 230                                        |
| `quickstart.write`              | 240                                        |
| `quickstart.command`            | 600                                        |
| `cli`                           | 40                                         |
| `extension`                     | 150                                        |
| the package root, `__init__.py` | 15                                         |

## Simulink against the contract

Simulink is not in 1.0 (decision 7). The contract must be ready for it: `.slx` and `.mdl`, added without a change to a core module. I checked the contract against the `simulink` branch (`b81df51`), where Simulink changed 16 modules outside its own package. Each thing it needed there has a place here.

| What Simulink needed                                                                    | Where it goes                                                                                                                                                               |
| --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `.slx` and `.mdl`, whose layout is told from the content                                | one file type with `extensions = (".slx", ".mdl")` and its own readers                                                                                                      |
| a model, a library, a subsystem file; a block of a library                              | four object types, and object classes of its own                                                                                                                            |
| a file that is no Simulink file (a Git LFS pointer)                                     | `Classified` without an object type, with one warning                                                                                                                       |
| its own naming rule; `mat.not_callable` directly in `private/`                          | `name`, with `Placement` and the warnings of `FileName`                                                                                                                     |
| library blocks as objects: `lib.slx/Group/Gain`, and by name `lib/Group/Gain`           | members; `member_separator = "/"`; the block path is the member key                                                                                                         |
| block names with dots, spaces and line breaks                                           | a key is one line; `output_names` and `anchor` take a parsed reference and escape every character                                                                           |
| `mat:autofunction:: same` finds `same.m` beside `same.slx`                              | `Context.accepts`                                                                                                                                                           |
| documenters with their own options, and a directive class of its own                    | its page part; the option half of `run()` handles any option                                                                                                                |
| a folder listing that shows models                                                      | `folder_documenters` takes the documenters from `setup()`                                                                                                                   |
| three `matlab_simulink_*` values                                                        | `settings`                                                                                                                                                                  |
| a file written at `build-finished`; a `missing-reference` rule for `simulink/...` names | `Pages.callbacks`                                                                                                                                                           |
| a documentation file beside the model                                                   | a sidecar doc with the file's stem. The walk, the index, the exclusion and incremental builds handle sidecar docs already; its documenter renders it with `sidecars.render` |
| that file's warnings once per file, also with `-j`                                      | `page_records.note_rendered` takes any project file                                                                                                                         |
| the API check counts Simulink files as not checked                                      | an object class without rules is counted so                                                                                                                                 |
| sections of API pages, nouns of the quickstart report                                   | `ObjectType`                                                                                                                                                                |
| a guarded zip reader                                                                    | `container`, or a reader of its own                                                                                                                                         |

**What adding Simulink costs.** Its project part (a package in `filetypes/`) and one line in `file_type_list.file_types()`. Its page module (`filetype_pages/simulink.py`, in layer 12) and one line in `extension.pages()`. The name `filetype_pages` in the layers contract. No other module changes. On the skeleton of "The import-linter contract" below this was two new packages, the two lists and `pyproject.toml`, with every contract kept.

**What the contract does not carry** is in flag F3: what the quickstart wrote for Simulink, and API-check rules for an object class of its own.

**The proof.** The test suite holds a made-up file type that is unlike `.m`: two extensions, an object class of its own with members, the separator `/`, a setting, and a page part with a documenter, a directive of its own and a `build-finished` callback. It lives in `tests/` and is built through `setup_with()` and `scmd`, from outside the package. Its project part arrives with the foundation PR and its page part with `folder_documenters` (PR 9). So "ready for Simulink" is a test that runs.

## The diagram: how it renders and is checked

**How it renders.** This page is Markdown with the diagram in a fenced `mermaid` block. GitHub renders that as it is, so a reviewer sees the diagram without building anything. From the foundation PR on, the docs build renders the same block with `sphinxcontrib-mermaid` and `myst-parser` (`myst_fence_as_directive = ["mermaid"]`); `big-update`'s docs group already has both. A reST page with `.. mermaid::`, as on `big-update`, was the other choice: GitHub shows that as source text.

On failure it prints the rows the contract implies, ready to paste. A generated diagram would need a step that people forget, and could not carry the dashed arrows and the callers. Checks 1 to 3 need two text files and no code, so they work in PR 0. Check 4 starts for a module in the PR that brings it.

## The import-linter contract

The contract is `[tool.importlinter]` in `pyproject.toml`. It is not copied here, because each PR of the series changes it ("How it starts" below). It starts from the two contracts of `b8bf8fb`: the layers contract and "only `mat_tree_sitter_parser` imports tree-sitter". What changes:

- The root is `sphinxcontrib.matlab`, not `sphinxcontrib`, so only this package is analysed. This needs the one-package layout ("Package layout: the options weighed").
- The layers contract uses `containers` and `exhaustive`: a module that is in no layer fails the check.
- It has no `ignored_imports`. `b8bf8fb` needed them for upward imports that exist on `big-update`.
- Seven more contracts state rules of the [architecture page](../../docs/developer-guide/architecture.md), and four state the order inside the packages.

**Checked.** I ran this with import-linter 2.17 on a skeleton of the package in which each module holds only the imports its spec lists.

- All 12 contracts are kept.
- Thirteen planted violations were each reported by a contract meant for them: an upward import inside a function; one under `TYPE_CHECKING`; `index` importing the `.m` file type; `extension` importing a file type; `.mlapp` importing the `.m` parser; `model` importing tree-sitter; `walk` importing Sphinx; `naming` importing the package root; `apidoc.command` importing the domain; `cli` importing `extension`; `documenters` importing `sidecars`; `quickstart.detect` importing `subprocess`; a module that is in no layer.
- Adding Simulink to the skeleton as the architecture page's "File types" says keeps every contract. Two contracts arrive with it: "only the extension names a file type's pages", and the order inside its package.
- The table of "PR sequence", and the commits of the foundation PR, bring no module before a module it imports.

**How it starts.** import-linter cannot run in PR 0: until the foundation PR, `sphinxcontrib.matlab` is a module, and a root must be a package. PR 0 puts the contract in `pyproject.toml` for review, and the diagram test reads its layers from there. The foundation PR turns the check on in pre-commit and CI, with every layer that does not exist yet in parentheses (import-linter's optional layers; run on a tree with only the first module: kept). Each PR removes the parentheses of its modules. A contract other than the layers contract cannot name a module that does not exist, so each arrives with the first module it names, and the lists of the "project model" and "commands" contracts grow with their modules. Until then it waits below. A contract whose `ignored_imports` alone names a missing module runs from the foundation PR on without that line, which comes with the module. The ticket of each PR says which lines change.

**What waits.** What the contract in `pyproject.toml` gains as the modules arrive, as of foundation commit 10. A PR moves its lines into `pyproject.toml` and removes them here; the subsection goes when nothing waits.

- The "project model" contract's `source_modules` gains each of its modules with that module: `apidoc.pages`, `api_check.rules`, `quickstart.detect`, `quickstart.report`.
- With `command` (PR 13), the commands contract, whose two lists grow with their modules.
- With `apidoc.command` (PR 14), `api_check.builder` (PR 16) and `quickstart.command` (PR 19), the order inside each package.
- With `quickstart.write` (PR 18), the `subprocess` contract gains `ignored_imports`.

```toml
# subprocess contract, PR 18
ignored_imports = ["sphinxcontrib.matlab.quickstart.write -> subprocess"]

# PR 13, each list with its modules
[[tool.importlinter.contracts]]
forbidden_modules = [
    "sphinxcontrib.matlab.extension",
    "sphinxcontrib.matlab.domain",
    "sphinxcontrib.matlab.embedded",
    "sphinxcontrib.matlab.documenters",
    "sphinxcontrib.matlab.sidecars",
    "sphinxcontrib.matlab.class_documenters",
    "sphinxcontrib.matlab.folder_documenters",
    "sphinxcontrib.matlab.external",
    "sphinxcontrib.matlab.html_output",
    "sphinxcontrib.matlab.api_check.builder"
]
name = "The commands import no page code"
source_modules = [
    "sphinxcontrib.matlab.cli",
    "sphinxcontrib.matlab.command",
    "sphinxcontrib.matlab.apidoc",
    "sphinxcontrib.matlab.quickstart",
    "sphinxcontrib.matlab.skills"
]
type = "forbidden"

# PR 16
[[tool.importlinter.contracts]]
containers = ["sphinxcontrib.matlab.api_check"]
exhaustive = true
layers = ["builder", "rules"]
name = "api_check: the builder over the rules"
type = "layers"

# PR 14
[[tool.importlinter.contracts]]
containers = ["sphinxcontrib.matlab.apidoc"]
exhaustive = true
layers = ["command", "pages"]
name = "apidoc: the command over the page model"
type = "layers"

# PR 19
[[tool.importlinter.contracts]]
containers = ["sphinxcontrib.matlab.quickstart"]
exhaustive = true
layers = ["command", "write | report", "detect"]
name = "quickstart: the command over its parts"
type = "layers"
```

`tests/test_import_directions.py` and the `archi` tox environment of `big-update` are not carried over; this contract and the diagram test replace them.

## Package layout: the options weighed

**Option A (decided): one package `sphinxcontrib/matlab/`.**

```text
sphinxcontrib/matlab/
    __init__.py            __version__, setup() that calls extension.setup
    naming.py  naming.md   one spec beside each module
    ...
    filetypes/m/file_type.py  filetypes/m/parser.py  filetypes/mlapp.py
    file_type_list.py
    api_check/rules.py  api_check/builder.py
    apidoc/pages.py  apidoc/command.py  apidoc/templates/
    quickstart/detect.py  report.py  write.py  command.py  templates/
    skills/command.py  skills/<skill folders>
    extension.py  cli.py
```

- For: one name in the `sphinxcontrib` namespace that other distributions share. import-linter analyses only this package and can use `containers` with `exhaustive`. Module names need no `mat_` prefix. It is what LAY1 asked for.
- Against: `sphinxcontrib.matlab` becomes a package, so `setup()` is reached through three lines in `__init__.py`, and importing any module runs `__init__.py` (a version lookup, nothing else). Every 0.x import path changes (`sphinxcontrib.mat_types` and the others go). 0.x's `matlab.py` cannot stay beside the package.

**Option B: top-level `mat_*` modules in `sphinxcontrib/`, as on `big-update`.**

- For: `sphinxcontrib/matlab.py` stays a plain module that holds `setup()`. The contract of `b8bf8fb` carries over almost as it is.
- Against: about 35 names in the shared namespace. import-linter refuses a single module as a root ("root_packages should only contain packages"), so the root must be `sphinxcontrib`, which analyses every installed `sphinxcontrib.*` distribution, and `exhaustive` would have to list their modules too. A module that is in no layer is then not caught.

**Option C: `sphinxcontrib/matlab.py` with only `setup()`, and the code in a package `sphinxcontrib/matlabdomain/`.**

- For: `setup()` is in a real module at the top, and the code is one package.
- Against: two names for one thing. import-linter either takes the namespace root, as in B, or leaves `matlab.py` outside the contract. `scmd` lives under the other name.

A is decided. Its cost is the three-line `setup()` in `__init__.py`. B and C lose the `exhaustive` check or analyse other people's packages.

**The specs and the wheel.** In PR 0 the specs sit in `sphinxcontrib/matlab/` beside the 0.x `matlab.py`. A folder without `__init__.py` does not shadow the module, so 0.x still imports. The specs must stay out of the wheel (decision 14), and the skill folders hold `.md` files that must stay in. As `pyproject.toml` is now, a wheel built after PR 0 would hold the specs. I recommend leaving PR 0 as design only and doing both things in the foundation PR: the exclusion, which covers only the `.md` files directly beside modules, and a test of the built wheel that checks the specs are out and the skill files are in. Nothing is released from `1.0-rc` before 1.0, so the time in between harms no one (flag F14).

## PR sequence

The foundation is one PR (decisions 4 and 8). After it, about 400 package lines each. The target is soft; no PR cuts a module. Tests and docs do not count. `extension`, `cli` and `file_type_list` grow by a few lines of wiring in later PRs; those lines count in the PR that adds them. A scenario "passes" against its snapshot from `big-update-characterize`, amended by the ready issues named in its row of `characterization.md`.

| PR                      | Modules                                                                                                                                                                          | Lines | Scenarios it makes pass                                                                                                                                   |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0                       | Design only: the agent-skills setup, the glossary, the ADRs, the architecture page, the module specs, the import contract, the diagram test, the tickets, the Markdown formatter | 0     | none                                                                                                                                                      |
| **Foundation**          |                                                                                                                                                                                  |       |                                                                                                                                                           |
| 1                       | The foundation: ten commits, listed below                                                                                                                                        | 4,660 | CH-CONFIG-01..06                                                                                                                                          |
| **Core and file types** |                                                                                                                                                                                  |       |                                                                                                                                                           |
| 2                       | `objects`                                                                                                                                                                        | 300   | none                                                                                                                                                      |
| 3                       | `page_records`                                                                                                                                                                   | 380   | none                                                                                                                                                      |
| 4                       | `domain`                                                                                                                                                                         | 850   | none                                                                                                                                                      |
| 5                       | `help_text`, `embedded`                                                                                                                                                          | 650   | none                                                                                                                                                      |
| 6                       | `documenters`                                                                                                                                                                    | 550   | CH-HELP-01, 02, 03, 06, 08, 09; CH-FTYPE-07                                                                                                               |
| 7                       | `html_output`                                                                                                                                                                    | 730   | CH-NAMES-10; CH-REFS-03; CH-ANCHORS-04, 05, 06; CH-FAULT-03, 04                                                                                           |
| 8                       | `class_documenters`                                                                                                                                                              | 800   | CH-HELP-04, 05, 07, 11; CH-NAMES-02, 03; CH-ANCHORS-08; CH-REFS-10                                                                                        |
| 9                       | `folder_documenters`                                                                                                                                                             | 250   | CH-CLASS-01..11; CH-CLASSIFY-01..06; CH-NSPACE-01..08; CH-NAMES-01, 04, 05, 06, 07, 09, 11, 12; CH-CONFIG-07, 08, 09, 11; CH-FAULT-02, 05..09; CH-REFS-04 |
| 10                      | `sidecars`                                                                                                                                                                       | 480   | CH-SIDECAR-01..07; CH-REFS-01, 02, 05; CH-ANCHORS-01, 02, 03, 07; CH-INCR-01..06                                                                          |
| 11                      | `filetypes.mlapp`                                                                                                                                                                | 100   | CH-FTYPE-01..06; CH-NAMES-08; CH-FAULT-01; CH-REFS-09                                                                                                     |
| 12                      | `external`                                                                                                                                                                       | 230   | CH-REFS-06, 07, 08                                                                                                                                        |
| **Tools**               |                                                                                                                                                                                  |       |                                                                                                                                                           |
| 13                      | `command`, `apidoc.pages`                                                                                                                                                        | 550   | none                                                                                                                                                      |
| 14                      | `apidoc.command`, `cli`                                                                                                                                                          | 390   | CH-APIDOC-01..10                                                                                                                                          |
| 15                      | `api_check.rules`                                                                                                                                                                | 380   | none                                                                                                                                                      |
| 16                      | `api_check.builder`                                                                                                                                                              | 450   | CH-APICHECK-01..06; CH-HELP-10; CH-SIDECAR-08; CH-INCR-07; CH-CONFIG-10                                                                                   |
| 17                      | `quickstart.detect`                                                                                                                                                              | 480   | none                                                                                                                                                      |
| 18                      | `quickstart.report`, `quickstart.write`                                                                                                                                          | 470   | none                                                                                                                                                      |
| 19                      | `quickstart.command`                                                                                                                                                             | 600   | CH-QSTART-01..06                                                                                                                                          |
| 20                      | `skills.command`, the skill `setting-up-a-project`                                                                                                                               | 220   | none                                                                                                                                                      |
| 21                      | the skill `migrating-from-0x`                                                                                                                                                    | 577   | CH-SKILLS-01..06                                                                                                                                          |
| 22                      | polish for 1.0.0, no module (ticket 25)                                                                                                                                          | 0     | none                                                                                                                                                      |

All 136 scenarios are in the table once. The foundation is 4,660 lines, the core and the `.mlapp` file type 5,320, and the tools 4,117, of which 637 are the skill scripts. That is 21 code PRs; PR 22 adds no code.

The commits of the foundation PR. Each is whole modules with their specs and unit tests, in the order a reviewer reads them.

| Commit | Modules                                                                                                      | Lines |
| ------ | ------------------------------------------------------------------------------------------------------------ | ----- |
| 1      | The tooling; removes the 0.x modules and their tests; the package root with `__version__`, `package_version` | 30    |
| 2      | `naming`                                                                                                     | 600   |
| 3      | `output_names`, `owned_files`, `file_text`, `container`                                                      | 515   |
| 4      | `model`, `filetype`                                                                                          | 480   |
| 5      | `filetypes.m.parser`                                                                                         | 850   |
| 6      | `filetypes.m.file_type`                                                                                      | 420   |
| 7      | `walk`                                                                                                       | 480   |
| 8      | `resolution`                                                                                                 | 300   |
| 9      | `index`                                                                                                      | 420   |
| 10     | `reporting`, `config`, `file_type_list`, `extension` (a first `setup()`)                                     | 565   |

Notes on the order.

- **The foundation PR is read commit by commit.** Commit 1 is the tooling alone: Python 3.11 and Sphinx 8.0 as the floor, Ruff's numpy convention, pyright in standard mode, import-linter in pre-commit and CI, the 100% gate, the wheel test, and the shared test setup (`NO_COLOR` for tests that compare `sphinx-build` or `scmd` output; `tempfile.tempdir` set to the test's own folder; `.gitignore`'s `build/` anchored as `/build/`, because it hides fixture folders). The 0.x modules go in this commit, and every TEMPORARY ignore of #377 goes with them. It also replaces the 0.x docs with the 1.0 docs skeleton, which builds the architecture page. Its diff is thousands of removed lines, so `naming`, the first new code a reviewer reads, is a commit of its own. The root's `setup()` arrives with `extension` in commit 10.
- **Commit 3 is layer 2:** four small modules without a connection between them, each with its spec.
- **Commit 5** pins tree-sitter and tree-sitter-matlab exactly.
- **Commit 10** brings the characterization harness with its first scenarios. The config table gets the rows of the core here; the rows of `apidoc` and of the API check arrive with PR 13 and PR 15.
- **`documenters` (6) comes before `html_output` (7),** so the first page scenario passes as early as the layers allow. Its seven scenarios snapshot a page and its warnings. A scenario that snapshots `objects.inv` waits for PR 7, because `html_output` writes the stable addresses into the inventory.
- **PR 9 makes 44 scenarios pass with 250 lines** because most fixtures document a folder with `mat:autofolder`. It also measures the cost of flag F12.
- **`sidecars` (10) comes right after,** so the incremental and `-j` scenarios (CH-INCR) pass one PR after the pages do. Their fixture has a sidecar page. By then 92 scenarios pass.
- **The tools come last, API check before quickstart and skills,** so they can slip past 1.0.0 (decision 7). If the API check slips, CH-CONFIG-10 goes with it.
- Sphinx's own crash log is outside the rule that a build writes only to its output and doctree folders; CH-REFS-10 keeps it.

**Reviews.** Decision 5 stands as it is: while a PR is under review, its successor is open as a draft stacked on it, and no more than that one. So the next PR has used an interface before the review of that interface ends. A later PR may change a merged module and its spec; its ticket says so.

## Decided at sign-off

The maintainer's answers to the questions of the first two drafts.

1. **Layout:** option A, one `sphinxcontrib/matlab/` package ("Package layout: the options weighed"). Decision 15 now says so.
2. **Foundation:** one PR, as decisions 4 and 8 say (F1).
3. **The list of file types** is in `file_type_list`, a module of its own (F2).
4. **Reviews:** decision 5 stands. One draft is open ahead of the PR under review, and no more.
5. **Open issues:** their triage waits. No open issue has to be decided before the specs (F7).
6. **A file type may have two parts** (F3). ADR 0003 and decision 13 now say so.
7. **A prototype was built before the specs** (F8). Its seven checks pass on Sphinx 9.2 and 8.0. It changed no layer, import or contract.
8. **The cost of not keeping parsed objects is measured in PR 9** (F12).
9. **Sphinx's class-based `Documenter`:** decision 26 stands. The rework comes when Sphinx changes it, not before, and nothing is posted on Sphinx's tracking issue.
10. **The MATLAB code parser stays in the `.m` file type** (2026-12-13). Live scripts and the code of an app may need it some day; the design is adjusted then. MATLAB Function blocks of Simulink are never read for help text.
11. **The pages `scmd apidoc` writes get nested toctrees** (2026-12-13, CHF-66). The pattern is settled before PR 13.
12. **The quickstart suggests a theme by the project's size** (2026-12-13): `furo`, and `shibuya` above 1,000 files (`quickstart.detect`).
13. **Two docs tickets follow the series** (2026-12-13): a page for large projects (23) and one on publishing a site (24).

## Changed by the specs

The module map as signed off gave each module an "Imports" line and an "Interface" line. That outline is at `git show 4570a31:docs/developer-guide/architecture.md`, section 2; the specs replace it, and the specs call it "the signed-off outline". What the module specs decided differently from it, or added to it, is below. Each is stated in the spec named.

1. **Roles are not lookups** (`page_records`). A page that only has roles is written again, not read again, when what it links to changes (CH-INCR-02, CH-INCR-03). Roles call `note_link`; `note_lookup` is for what asks the project index.
2. **Parse-stage warnings and `mat.duplicate` are reported in every build** (`page_records`, `domain`), each once, also for a page that was not read again. So `domain` has no `env-before-read-docs` callback.
3. **A path written without its extension is not found** (`resolution`; CH-NAMES-07, CH-FTYPE-03). Only the names of a `:members:` option of a folder listing match without it (`folder_documenters`).
4. **One strict lookup** (`resolution`). `resolve` returns only what the caller accepts and puts the any-type result in `NotFound.other`: a role links it (CHF-12), an auto directive warns (FT1-R8).
5. **`ObjectType` has four more fields** (`model`): `parentheses`, `has_members`, `member`, `prefix`. `model.access(member)` is the one rule for who may use a member.
6. **The guard returns `Failed`** (`filetype`), and its message ends by stage: `it is left out of folder listings and API pages.` after `classify` or `name`, `it is documented without content.` after `parse`. `scmd apidoc` reports the index stage's warnings as they are.
7. **A file is always documented as its classification** (`filetypes.m.file_type`). `function = 1;` is a function without content, with `mat.invalid_matlab`, not a script.
8. **Help text positions follow MATLAB R2026b** where an issue asked (`filetypes.m.parser`): a block between two members belongs to the member below (CHF-28); a script that starts with `%{ ... %}` gets `{` (CHF-23); a script's help has no code before it (CHF-67); a comment on the line of a member over several lines is no help (CHF-68); a method file takes the block before `function` (CHF-31, as pinned).
9. **Control characters are removed in `help_text`**, for every file type (CHF-26).
10. **A documenter declares its auto directives** (`documenters`): `autos: tuple[Auto, ...]`, each with the object types it accepts and the one it writes. `AutoDirective` and `auto_directives(...)` take the place of one directive class per object type. An inner documenter gets the options the outer one hands on.
11. **A listing shows no sidecar doc** (`folder_documenters`; CH-SIDECAR-01), and a documenter that wants one writes a `mat:autosidecar` line.
12. **Warnings carry a prefix and a location that `reporting` words**: the absolute path with `/`, then `:<line>`, and `:1` for a whole file. A `mat.*` warning in help text has that form too.
13. **`walk` holds `ProjectSettings`, the pattern rules and the sidecar suffixes**; `config` makes the settings from a checked config.
14. **`config`**: `register(add, table)`, `runs_of(builder)`, `bad_value(...)`; the two check functions return `mat.config` warnings as data.
15. **`command`**: `fail(prog, message, code)`, `count_warnings(suppress)`, `counted(number, noun)`; it does not import `reporting`.
16. **Imports changed**: `sidecars` adds `page_records` and `model`; `domain` adds `walk`, for the type of the project settings; `api_check.builder` adds `walk` and drops `sidecars` and `embedded`; `external` and the three documenter modules drop `config`, whose values they read from Sphinx's config; `apidoc.command` drops `output_names` and `naming`; `cli` takes `filetype` for `package_version`. No layer changed.
17. **Sphinx calls not in the table before**: `warn-missing-reference` and `process_doc` (`domain`), `doctree-read` (`sidecars`).

## Flags

**F1. The foundation PR is large.** It is one PR of about 4,700 package lines with seventeen specs, and more once docstrings and types are in (F9). Its ten commits are whole modules in layer order, each with its spec and unit tests, so it can be read commit by commit. Nothing in it can be seen end to end before commit 10, where `setup()` arrives.

**F2. The file types are listed in a module of their own, not in `setup()`.** Decided; ADR 0003 and decision 13 now say so. `scmd` needs the list too. My first draft put it in `extension`, which made `scmd apidoc` load the domain, the documenters and the HTML output. Now `file_type_list` holds it, and `extension` and `cli` both call it. `setup()` still passes the list in; the one line for a new file type is in `file_type_list`. With the contract "the commands import no page code", E2E-F10 is gone from what is imported and from what runs.

**F3. A file type has two parts.** Decided. ADR 0003 spoke of one object and one line. On the `simulink` branch, Simulink needed four things that a reader of files cannot give: objects inside a file, a documentation file beside each file, Sphinx parts that are not documenters (a directive class, two callbacks, config values), and lookups that depend on the directive. The file-type contract has a place for each, in a project part and a page part.

- ADR 0003 now reads: "Adding a file type is its own modules and one line in the list of file types; a file type whose objects need pages of their own adds one line in the list of page parts. No other module changes."
- `setup_with()` refuses a file type whose object class has no documenter, so the two parts cannot be half there.
- `function`, `class` and `script` are core object types that `.m` uses; they are not `.m`'s own. Members, folders and namespaces need them without naming `.m`.
- Nothing below is decided for Simulink; these are notes for when it returns. Two things Simulink had on the branch have no place in the contract. Both are in tools.
  - **The quickstart.** There it wrote Simulink's MATLAB function and its settings into the project, asked for the site's address, and added lines to `conf.py` and the make files. When Simulink returns, either the quickstart gets a slot for a file type's own steps, or those steps move to the docs.
  - **API-check rules for an object class of its own.** The branch had none. Here such objects are counted as not checked. Rules for them would be a change to `api_check.rules`.
- Two things change for Simulink against the branch, so that it fits.
  - Its documentation file is a sidecar doc with the file's stem. The setting `matlab_simulink_doc_suffixes` goes; it was the only thing that reached the walk.
  - A library is one object with its blocks as members. apidoc writes it with `:members:`, as it writes a class, and does not parse.

**F4. Four places where "every call goes down" and "no recursion" hold by rule, not by the linter.**

- A part that `setup()` passed in is called through its contract. The linter sees that the caller imports the contract and not the part. That the part lies lower is checked by the layers contract; that only contract methods are called is a rule for the reviewer.
- Sphinx's `Documenter` is a template class: its `generate()` calls methods our classes override. I count that as Sphinx calling in. Between our own modules there is no such template: shared code is a function the higher module calls, and each documenter module defines the directives of its own documenters.
- A folder documenter runs class documenters, which run member documenters. That re-enters Sphinx's `generate()` on another object, at most three deep. It is how class-based autodoc works (decision 26).
- Help text and sidecar docs are reST, so docutils parses them inside the page being parsed, and a directive in them runs our code again. `embedded` refuses a file that is already being rendered, so this is bounded.

**F5. One config table in the core also lists the tools' names.** Decision 22 makes an unknown `matlab_*` name an error everywhere, so every run must know every name. The table holds, for a tool's value, only what can be checked from the value alone. A check that needs the tool's vocabulary (the API check's rule names) stays in the tool. `setup()` connects it, so a build still reports it. `scmd apidoc` does not import the API check, so it no longer reports a wrong rule name; no scenario pins that. A file type's values come with the file type, so `scmd` knows them too.

**F6. The glossary changed with this map.** As you asked, I added what the map needs.

- New: **object type**. The glossary said to avoid "file kind" and `big-update` called it `Kind`.
- **File type:** known by its extensions, and Simulink is `.slx` and `.mdl`.
- **Classification:** the object type a file's file type gives it; a file that cannot be read, or is not what its extension says, has none.
- **Member:** an object inside the object a file defines, not only of a class.
- Not changed yet: "Members follow after `.`" under **Path reference**. It is true for `.m`; Simulink's blocks would follow after `/`.

**F7. Eight open issues touch specs, and none has to be triaged first.** CHF-10, 11, 19, 38 and 66 are `needs-triage`; CHF-23, 28 and 31 are `needs-info`. (On 2026-12-13, after the design, the maintainer made 23 and 28 `ready-for-agent` and 31 `wontfix`.) None moves a module or an edge. Each spec states the behaviour the suite pins and the issue's recommendation, and marks the issue open. Two of them reach the foundation PR, so its specs keep the later choice inside a module:

- **CHF-19** (a method and a file with one path reference, `Odd.m.m`). `parse_reference` stays a rule about the text alone. The index knows the files, so a collision is detected there, whatever is decided about it.
- **CHF-11** (an `@` folder without a classdef). The index keeps a record for every class folder, with or without a classdef. If such a folder becomes a class later, that is a change in the `.m` file type, `index` and `objects`, not in the contract.
- CHF-66 (nested toctrees in `scmd apidoc`) came after the sign-off. Its direction is decided, its pattern is settled before PR 13, and it stays inside `apidoc.pages` and the templates of `apidoc.command`.
- The other five stay inside one module: CHF-23, 28 and 31 (where help text is taken from) in `filetypes.m.parser`; CHF-10 (outputs in signatures) and CHF-38 (member order) in `documenters`.

**F8. The first page scenario passes at PR 6.** The package folder replaces `matlab.py` in the foundation PR, so 0.x stops there. Hand-written directives come with PR 4 and auto directives with PR 6. So the foundation PR and PRs 2 to 5 are reviewed before a page has gone through their interfaces; whole modules in layer order allow nothing earlier. Until PR 6 the 100% gate rests on unit tests, though decision 17 puts end-to-end coverage first, and PR 0 holds every spec before any of the code has run. Two things limit the cost: the draft of the next PR has used an interface before its review ends (decision 5), and a later PR may change a merged module and its spec. A third is done: a throwaway prototype, run before the specs.

**The prototype.** About 1,250 lines of Python on the local branch `prototype/big-update-try-2` (commit `fb46e2a`; never merged, not pushed), in `.scratch/big-update-try-2/prototype/`. `run.py` there runs all of it. A small package with this map's module names, and a made-up file type in two parts kept outside it, build a project of nine pages: clean, again without a change, after an edit, after a file is added, and with `-j 2`. It ran on Sphinx 9.2.0 (Python 3.15) and Sphinx 8.0.2 (Python 3.12) with the same result.

| What this map states                                                                  | Result                                                                                                                                                             |
| ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Parts passed in by `setup()` work under Sphinx, without module-level state            | Yes. Seven builds, each a new process on the stored environment, two of them with `-j 2`.                                                                          |
| The stored index is reused                                                            | Yes. A build without a change classifies no file; after an edit, one. The names are computed in every build. The stored data loads without the file type's module. |
| A parse warning is reported once, also with `-j 2`; a classify warning in every build | Yes. The warnings and the page text of a `-j 2` build equal those of a serial build.                                                                               |
| A folder listing uses the documenters it was handed, a file type's included           | Yes.                                                                                                                                                               |
| The sidecar exclusion belongs at `config-inited`                                      | Yes. A build without a change reads no page. Moved to `builder-inited`, it reads all nine.                                                                         |
| The project part runs without Sphinx                                                  | Yes. Neither Sphinx nor docutils is imported.                                                                                                                      |
| `setup_with()` refuses a file type without its page part                              | Yes.                                                                                                                                                               |

It changed no layer, import or contract. It found six things this map did not say; each is now written where it belongs: the location of a warning (`reporting`), the note of a lookup (`page_records`), how an error looks on Sphinx 9.2 (`config` and `extension`), the options of a documenter and a documenter inside another (`documenters`), where the pages read in a build are noted (step 4 of "What a build does" on the architecture page), and numbers for F12.

It did not cover: the rendering of a sidecar doc, `mat.duplicate`, the lookup order, the HTML output, a change of `DATA_VERSION` or of the read settings, a file that cannot be read, Windows.

**F9. Line counts are low, and seven modules are over the target.** The counts are `big-update`'s. There, 243 of 691 functions have no docstring and 85 of 1,157 parameters have a type; decision 16 asks for numpy docstrings and pyright in standard mode, and the map puts named dataclasses where tuples and dicts were. Expect a quarter to a third more lines, and so more PRs over 400 than the table shows. The modules that are over the target on their own stay whole: `filetypes.m.parser` (850), `domain` (850), `class_documenters` (800), `html_output` (730), `naming` (600), `quickstart.command` (600), `documenters` (550).

**F10. Which PR a scenario lands in is read from its fixture and its snapshots,** not from a run. Each ticket confirms its list by running. Some snapshots change with a ready issue: CHF-03 turns the `-D` case of CH-CONFIG-01 into an error, and FT1-R9 turns the crash of CH-REFS-10 into a warning. The suite does not pin everything this map states: no scenario gives a `mat.*` warning in a second build, and CH-INCR never runs the sidecar exclusion, because its docs and code folders are siblings. On `big-update` unit tests pin both; the tickets of the PRs that hold the behaviour bring those tests over.

**F11. The diagram is rendered and checked.** With mermaid 11.17.2 in a headless Chromium it parses and draws 35 nodes, 17 layer boxes in the order 17 to 1, and 22 arrows, and every label can be read. The first render drew four layers (15, 8, 2 and 1) as columns; `direction TB` in every box makes each layer a row. GitHub uses a newer mermaid, whose default layout ignores `direction TB` and drew layers 15, 8, 2 and 1 as columns again; mermaid 12.4.1 does the same. So the first line of the diagram sets the `dagre` layout, which both 11.17.2 and 12.4.1 draw as rows. The settings are an `%%{init}%%` line, not a `---` block, because MyST reads a `---` block as the options of the directive and the docs build fails. It is not yet rendered through `sphinxcontrib-mermaid`; the docs build of the foundation PR does that.

**F12. Parsed objects are not kept between builds.** `big-update` kept them in the domain data and collected them from `-j` workers. Here a page that is read again parses its files again, and each worker parses what it needs. The prototype shows the cost: after an edit to one of four files, the folder page was read again and all four were parsed; a clean `-j 2` build parsed three of the four twice, once in each worker. PR 9, the first PR with folder pages, measures it: the build after an edit to one file of a slow fixture, against `big-update`. If the difference matters, keeping parsed objects is a change in `objects` and `domain` only.

- For: nothing a file type defines is pickled. The stored data is made of core dataclasses and names only, so it loads whatever the list of file types is, and `merge_domaindata` carries page records only.
- Against: a folder page that is read again parses every file it lists.
- No scenario pins the cache. Decision 27 names "the cached objects"; with this, `DATA_VERSION` covers the index and the page records.
- **Measured in PR 9 (#391)**, against `big-update`, with one `mat:autofolder` page with `:members:` and `:undoc-members:` per folder (Python 3.13, Sphinx 9.2.0, medians of three): matpower (990 files, 17 pages) builds clean in 24.3 s against 23.2 s, after an edit to one file in 4.24 s against 1.68 s, and with `-j 2` in 23.1 s against 21.7 s; fieldtrip (3,023 files, 27 pages) in 8.95 s against 7.14 s, 4.60 s against 1.71 s, and 7.52 s against 5.71 s. One page is read again after the edit on both. What the re-parse costs is the edit build minus a build with no change: 0.78 s against 0.66 s on matpower, and 1.23 s against 0.62 s on fieldtrip, where the page lists 1,032 files (about 0.6 ms a file). With one page per folder no two `-j` workers parse one file. The rest of the gap, about 2.3 s in every build with no change, is `owned_files.remove_owned`, which `html_output` calls twice; it is no cost of F12. **Kept as it is:** the re-parse costs at most about 0.6 s after an edit; `remove_owned` is the larger cost and a matter of its own.

**F13. The duplicate skill script stays a copy.** The open item says only "duplicate `group_warnings.py`". A skill folder is copied as it is and must work alone, so the two skills each keep the file, and a test keeps the two identical, as on `big-update`.

**F14. The wheel exclusion is in the foundation PR, not PR 0.** See "Package layout: the options weighed".

## Appendix: how the known tangles go

| Item          | On `big-update`                                                                           | Here                                                                                                                                                    |
| ------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| IMP1          | Upward imports hidden inside functions and under `TYPE_CHECKING`; a cycle of five modules | The layers contract counts them. `config` imports no tool; shared names and markers are in layers 1 and 2; the domain is below everything that renders. |
| FT1-R1        | Whether `.mlapp` exists depends on what was imported first                                | The list is an argument. A test passes its own.                                                                                                         |
| FT1-R2        | The registry keeps the function it got at import, so a test's patch is never reached      | No registry. A test passes a `FileType` of its own.                                                                                                     |
| FT1-R3        | A file type in one registry and not the other stops the build                             | `setup_with()` refuses a file type without a documenter for its object class; every call to a file type is guarded.                                     |
| FT1-R4        | Tests spell out the file types and object types                                           | Tests take them from the `FileTypes` they pass.                                                                                                         |
| FT1-R5        | Registration checks only the extension                                                    | `setup_with()` refuses clashes of extensions, object types, roles, directives and settings.                                                             |
| FT1-R6        | Role names and plurals typed in outside `Kind`                                            | Every word is a field of `ObjectType`; documenters, API pages and reports read it.                                                                      |
| FT1-R7        | An object class must have members the docs do not name                                    | Every parsed object derives from `model.Object`, and its fields are all the core reads. They are in the spec.                                           |
| FT1-R8        | A new file type gets `.m` naming; a directive takes any file                              | `FileType.name` names the file. A directive checks the classification.                                                                                  |
| FT1-R9        | `mat:autoclass` of a function crashes                                                     | A documenter accepts only its object class; another class is a warning.                                                                                 |
| FT1-R10       | `thing.m` hides `thing.mlapp` in a folder listing                                         | Files and members are keyed by path reference.                                                                                                          |
| FT1-R11       | Auto-link knows only the roles `class` and `func`                                         | The role comes from the `ObjectType`.                                                                                                                   |
| G4-u          | The lookup order written three times, with different results                              | One `resolution`; naming rules only in `naming`.                                                                                                        |
| E2E-F10       | `scmd apidoc` imports the API check through `mat_config`                                  | `config` imports no tool, `cli` does not import `extension`, and a contract keeps page code out of the commands.                                        |
| CT1           | String-keyed dicts and tuples at module boundaries                                        | Named dataclasses, defined in the lowest module that needs them.                                                                                        |
| Private names | `_x` names imported across modules                                                        | What another module uses is public and has a spec section. No name starting with `_` is imported.                                                       |
