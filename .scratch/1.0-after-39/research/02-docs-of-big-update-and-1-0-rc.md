# Research 02: The docs of `big-update` and `1.0-rc`, page by page

Ticket: [02](../issues/02-docs-of-big-update-and-1-0-rc.md). Facts only; the maintainer judges in [ticket 08](../issues/08-docs-for-four-readers.md).

## Summary

- `1.0-rc` (this branch's `docs/`, from `c523c9c0`) has 27 pages; `big-update` (`sphinx-contrib/big-update`, `cddfbbb4`) has 35, without the blog. Both have five toctree captions; the last is "Changes" on `1.0-rc` and "Project", with the blog, on `big-update`.
- 22 pages of `big-update` have a page of the same kind on `1.0-rc`: four renamed, four merged into a `1.0-rc` page, one in part. The other 13 have none, or only a section there. Of `1.0-rc`'s pages, 19 have one on `big-update` and 8 do not.
- Only `big-update` has: a tutorial quickstart, a migration guide, a reference of the commands and of the directives, a user guide page on configuration, and three developer pages (contributing, testing, debugging) plus four spec and plan pages.
- Only `1.0-rc` has: the search path, `scmd unlisted-folders`, stable addresses, large projects, publishing, `scmd skills`, the differences from MATLAB, and the known issues.
- `big-update`'s docs render live examples from a sample project in `docs/src/`. `1.0-rc`'s `conf.py` sets no `matlab_*` value, so its examples are code blocks only.
- Front page: `big-update` has 84 lines of text before its first toctree (an example, the three tools, the requirements, where to start). `1.0-rc` has 18 (two sentences and a pre-release note).
- `README.rst`: `1.0-rc` has 352 lines. A pre-release note at the top links nine pages on GitHub; the rest describes 0.x. `big-update` has 82 lines, all for 1.0, and names file paths in `docs/` but no hosted site.
- A brand-new user on `1.0-rc` goes from the front page through Installation to the primer, which ends with `make html`. On `big-update`, the front page says to start with the primer, then also with Installation.
- The local branch `big-update` (`096da9ba`) is not `sphinx-contrib/big-update` (`cddfbbb4`). The two branches have split. In `docs/`, 15 files differ: the local one adds a blog post (three more blog files differ), describes a `mat_filetypes/` folder in `architecture.rst`, and differs in ten other files. `README.rst` is the same on both.

## Method and sources

- `1.0-rc`: the files of this branch (`research/docs-of-big-update-and-1-0-rc`, cut from `c523c9c0`), which has the docs of `1.0-rc` after PR 37 (#434).
- `big-update`: `git show sphinx-contrib/big-update:<path>` and `git ls-tree -r sphinx-contrib/big-update docs`, at `cddfbbb4`.
- Local `big-update` against the remote: `git diff --stat big-update sphinx-contrib/big-update -- docs README.rst` gives 15 files, +74 −247. The merge base is `4d6a9c0d`. The local branch has 12 commits that the remote lacks, and the remote has 18 that the local branch lacks.
- Lengths are `wc -l` of the source file. Titles and sections come from the reST underlines and Markdown `#` lines. "First screen" means the opening lines of the source, read, not a rendered page. Nothing was built.
- Left out: `docs/blog/` on `big-update` (`index.md`, `README.md`, one post `2026/11/18-rest-warning-locations.md` with a `demo/` folder of 5 files; the blog was dropped on purpose), the API pages, `docs/snippets/` (14 reST files that pages include) and `docs/src/` (the sample MATLAB project and its sidecar doc `+shapes/notes.rst`).
- Words: those of `GLOSSARY.md`. "Front page" means `docs/index.rst`. The glossary lists "landing page" under _Avoid_ for **Overview page**, so this file does not use that word.

## 1. Every page

Readers: **1** brand new; **2** new, but not brand new; **3** coming back (troubleshooting, expanding); **4** reading deeply. The reader column is my reading, not a fact of the page.

### `1.0-rc` (27 pages)

| Path (below `docs/`)                     | Title                                       | Lines | Reader (my reading) | Same kind on `big-update`                                                                                                                                    |
| ---------------------------------------- | ------------------------------------------- | ----- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `index.rst`                              | sphinxcontrib-matlabdomain                  | 71    | 1                   | `index.rst`                                                                                                                                                  |
| `getting-started/installation.rst`       | Installation                                | 71    | 2                   | `getting-started/installation.rst`                                                                                                                           |
| `getting-started/sphinx-primer.rst`      | Sphinx primer for MATLAB users              | 263   | 1                   | `getting-started/sphinx-primer.rst`                                                                                                                          |
| `user-guide/quickstart.rst`              | Setting up documentation: `scmd quickstart` | 258   | 2                   | `user-guide/setting-up.rst` (renamed)                                                                                                                        |
| `user-guide/building.rst`                | Loading the extension                       | 136   | 2                   | `user-guide/builds.rst`, in part; its `conf.py` part is in `user-guide/configuration.rst`                                                                    |
| `user-guide/search-path.rst`             | The search path                             | 142   | 2                   | none; `big-update` selects files with include and exclude patterns (`user-guide/configuration.rst`, "Selecting files")                                       |
| `user-guide/unlisted-folders.rst`        | Folders in no list: `scmd unlisted-folders` | 132   | 3                   | none                                                                                                                                                         |
| `user-guide/directives-and-roles.rst`    | Directives and roles                        | 710   | 3                   | `user-guide/referencing.rst`, merged with the hand-written part of `user-guide/documenting.rst` and the description directives of `reference/directives.rst` |
| `user-guide/auto-directives.rst`         | Auto directives                             | 522   | 2                   | `user-guide/documenting.rst` (renamed), merged with "Auto directives" of `reference/directives.rst`                                                          |
| `user-guide/help-text.rst`               | Help text                                   | 139   | 3                   | `user-guide/help-text.rst`                                                                                                                                   |
| `user-guide/sidecars.rst`                | Sidecar docs                                | 146   | 3                   | `user-guide/sidecars.rst`                                                                                                                                    |
| `user-guide/stable-addresses.rst`        | Stable addresses                            | 136   | 4                   | none as a page; a section of `user-guide/linking-projects.rst`                                                                                               |
| `user-guide/apidoc.rst`                  | Writing the API pages: `scmd apidoc`        | 384   | 3                   | `user-guide/apidoc.rst`, merged with `reference/templates.rst`                                                                                               |
| `user-guide/api-check.rst`               | Checking the help text: `matlab-api-check`  | 234   | 3                   | `user-guide/api-check.rst`, merged with `reference/api-check-report.rst`                                                                                     |
| `user-guide/large-projects.rst`          | Large projects                              | 390   | 3                   | none as a page; a section of `user-guide/builds.rst`                                                                                                         |
| `user-guide/projects-and-versions.rst`   | Several projects and versions               | 285   | 3                   | `user-guide/projects-and-versions.rst`                                                                                                                       |
| `user-guide/publishing.rst`              | Publishing the site                         | 146   | 3                   | none                                                                                                                                                         |
| `user-guide/skills.rst`                  | Agent skills: `scmd skills`                 | 108   | 2                   | none as a page; "`scmd skills`" in `reference/cli.rst` and the "AI agent skills" box of `index.rst`                                                          |
| `user-guide/differences-from-matlab.rst` | Where matlabdomain differs from MATLAB      | 273   | 4                   | none                                                                                                                                                         |
| `user-guide/faq.rst`                     | Frequently asked questions                  | 55    | 3                   | `user-guide/FAQ.rst` (renamed to lower case)                                                                                                                 |
| `reference/configuration.rst`            | Configuration values                        | 485   | 3                   | `reference/configuration.rst`                                                                                                                                |
| `reference/glossary.rst`                 | Glossary                                    | 196   | 1                   | `reference/glossary.rst`                                                                                                                                     |
| `reference/warnings.rst`                 | Warnings                                    | 262   | 3                   | `reference/warnings.rst` and `user-guide/warnings.rst` (merged)                                                                                              |
| `reference/known-issues.rst`             | Known issues                                | 80    | 3                   | none                                                                                                                                                         |
| `developer-guide/architecture.md`        | Architecture                                | 300   | 4                   | `developer-guide/architecture.rst` (reST became Markdown, rewritten)                                                                                         |
| `developer-guide/roadmap.rst`            | Roadmap                                     | 38    | 4                   | `developer-guide/roadmap.rst`                                                                                                                                |
| `CHANGES.rst`                            | Release notes                               | 1122  | 3                   | `CHANGES.rst`                                                                                                                                                |

Other files: `conf.py`, the make files, and five PNG images of 0.x renderings, three of which `CHANGES.rst` shows.

### `big-update` (35 pages, without the blog)

| Path (below `docs/`)                     | Title                                                  | Lines | Reader (my reading) | Same kind on `1.0-rc`                                                                                                                                      |
| ---------------------------------------- | ------------------------------------------------------ | ----- | ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `index.rst`                              | sphinxcontrib-matlabdomain                             | 133   | 1                   | `index.rst`                                                                                                                                                |
| `getting-started/installation.rst`       | Installation                                           | 83    | 2                   | `getting-started/installation.rst`                                                                                                                         |
| `getting-started/quickstart.rst`         | Quickstart                                             | 164   | 1                   | none; in part the primer's "Set up the docs" and "Build the site", and the `conf.py` of `user-guide/building.rst`                                          |
| `getting-started/sphinx-primer.rst`      | Sphinx primer for MATLAB users                         | 204   | 1                   | `getting-started/sphinx-primer.rst`                                                                                                                        |
| `user-guide/configuration.rst`           | Configuration                                          | 400   | 2                   | none as a page; in part `user-guide/building.rst`, `user-guide/search-path.rst` and `reference/configuration.rst`                                          |
| `user-guide/setting-up.rst`              | Setting up a project: `scmd quickstart`                | 256   | 2                   | `user-guide/quickstart.rst` (renamed)                                                                                                                      |
| `user-guide/documenting.rst`             | Documenting MATLAB code                                | 361   | 2                   | `user-guide/auto-directives.rst` (renamed); its hand-written part is in `user-guide/directives-and-roles.rst`                                              |
| `user-guide/referencing.rst`             | Names, references and links                            | 256   | 3                   | `user-guide/directives-and-roles.rst` (merged)                                                                                                             |
| `user-guide/linking-projects.rst`        | Linking between projects                               | 218   | 3                   | none as a page; "Links between projects" of `projects-and-versions.rst`, "Links into other projects" of `directives-and-roles.rst`, `stable-addresses.rst` |
| `user-guide/help-text.rst`               | Help text                                              | 210   | 3                   | `user-guide/help-text.rst`                                                                                                                                 |
| `user-guide/apidoc.rst`                  | Generating pages: `scmd apidoc`                        | 408   | 3                   | `user-guide/apidoc.rst`                                                                                                                                    |
| `user-guide/sidecars.rst`                | Sidecar docs                                           | 195   | 3                   | `user-guide/sidecars.rst`                                                                                                                                  |
| `user-guide/api-check.rst`               | Checking help text: `matlab-api-check`                 | 404   | 3                   | `user-guide/api-check.rst`                                                                                                                                 |
| `user-guide/warnings.rst`                | Warnings                                               | 206   | 3                   | `reference/warnings.rst` (merged)                                                                                                                          |
| `user-guide/builds.rst`                  | Builds and performance                                 | 165   | 3                   | `user-guide/building.rst`, in part; its "Large projects" is a page there, `user-guide/large-projects.rst`                                                  |
| `user-guide/projects-and-versions.rst`   | Several projects and versions                          | 284   | 3                   | `user-guide/projects-and-versions.rst`                                                                                                                     |
| `user-guide/migration.rst`               | Migrating from 0.22 and earlier                        | 277   | 3                   | none; `1.0-rc` has the note at the top of `README.rst` and the breaking changes in `CHANGES.rst`                                                           |
| `user-guide/FAQ.rst`                     | Frequently asked questions                             | 76    | 3                   | `user-guide/faq.rst` (renamed)                                                                                                                             |
| `reference/configuration.rst`            | Configuration values                                   | 488   | 3                   | `reference/configuration.rst`                                                                                                                              |
| `reference/glossary.rst`                 | Glossary                                               | 140   | 1                   | `reference/glossary.rst`                                                                                                                                   |
| `reference/directives.rst`               | Directives, roles and indices                          | 605   | 3                   | none as a page; the tables of `auto-directives.rst` and `directives-and-roles.rst`                                                                         |
| `reference/cli.rst`                      | Command-line tools                                     | 356   | 3                   | none as a page; "The options of the command" in `quickstart.rst`, `apidoc.rst` and `skills.rst`, "Reference" in `unlisted-folders.rst`                     |
| `reference/templates.rst`                | `scmd apidoc` templates                                | 163   | 4                   | "Templates" of `user-guide/apidoc.rst` (merged)                                                                                                            |
| `reference/api-check-report.rst`         | `matlab-api-check` reports                             | 104   | 4                   | "The reports" and "The exit status" of `user-guide/api-check.rst` (merged)                                                                                 |
| `reference/warnings.rst`                 | Warnings                                               | 102   | 3                   | `reference/warnings.rst`                                                                                                                                   |
| `developer-guide/contributing.rst`       | Contributing                                           | 315   | 4                   | none in `docs/`; `DEVELOPMENT.rst` at the repository root (221 lines)                                                                                      |
| `developer-guide/testing.rst`            | Testing                                                | 227   | 4                   | none in `docs/`; "Testing" of `DEVELOPMENT.rst`                                                                                                            |
| `developer-guide/architecture.rst`       | Architecture                                           | 236   | 4                   | `developer-guide/architecture.md`                                                                                                                          |
| `developer-guide/debugging.rst`          | Debugging and profiling                                | 46    | 4                   | none                                                                                                                                                       |
| `developer-guide/roadmap.rst`            | Roadmap                                                | 66    | 4                   | `developer-guide/roadmap.rst`                                                                                                                              |
| `developer-guide/matlab-markup-spec.rst` | Specification: MATLAB markup in help text (docstrings) | 542   | 4                   | none; `roadmap.rst` links issue #140                                                                                                                       |
| `developer-guide/matlab-markup-plan.rst` | Plan: MATLAB markup in help text                       | 256   | 4                   | none                                                                                                                                                       |
| `developer-guide/matlab-help-spec.rst`   | Specification: a Sphinx site in the MATLAB help system | 347   | 4                   | none                                                                                                                                                       |
| `developer-guide/matlab-help-plan.rst`   | Plan: a Sphinx site in the MATLAB help system          | 165   | 4                   | none                                                                                                                                                       |
| `CHANGES.rst`                            | Release notes                                          | 1101  | 3                   | `CHANGES.rst`                                                                                                                                              |

The four spec and plan pages are in a toctree of `roadmap.rst`, not of `index.rst`. Other files: `conf.py`, the make files, `_ext/glossary_tips` (`.py`, `.css`, `.js`, which preview a glossary term on hover), `snippets/` and `src/`.

## 2. Pairs: what one has that the other lacks

**`index.rst`.**

- `big-update`'s first line: "New to Sphinx? Start with the Sphinx primer and Glossary." Then come a description and an "AI agent skills" box, with an "important" box about learning Sphinx first (one to two hours). Then how objects are named, the three tools, a `conf.py` and a page that document one function, the requirements, and "Start with Installation". After the toctrees, "Indices and tables" (general index, folder index, search).
- `1.0-rc`: two sentences, then a note that 1.0 is being built, with what works so far and that the 0.x docs are in the `README.rst` of the 0.x releases on PyPI. Then the toctrees. No example, no requirements, no link in the text to a first page, no indices.

**`getting-started/installation.rst`.**

- `1.0-rc` opens with `uv add --group docs "sphinxcontrib-matlabdomain>=1.0"` and says why `>=1.0`. It says most projects install the extension to run `scmd quickstart`, as the primer shows. It pins `tree-sitter` 0.27.0 and `tree-sitter-matlab` 1.3.6. It names the tests run on each system, and lists `scmd unlisted-folders` and `scmd skills` among what gets installed. It points to `DEVELOPMENT.rst`.
- `big-update` opens with `uv add sphinxcontrib-matlabdomain`, without a group or version bound. It says examples use `uv run`. It pins 0.26.1 and 1.3.3, and has the `typing-extensions` line for Python 3.11, the tested versions as substitutions, and a paragraph on Python 3.15 needing a C compiler. It points to `contributing.rst`.

**`getting-started/sphinx-primer.rst`.**

- `1.0-rc` promises a first site in about fifteen minutes. It has sections of its own: "Go to the project folder", "Install uv" (uv brings its own Python), "Add the extension" (with `--name` for a folder name that is not a valid package name), "Set up the docs" (`uv run --group docs scmd quickstart`, then `uv lock` and `uv sync --group docs`), "Build the site" (`make html` or `.\make.bat html` in `docs`, how to open the page, what `[docutils]` and `[mat.…]` warnings mean, and a link to publishing). Its "Read a page source" names `matlab_src_search_path` and the `mat.duplicate` warning beside the API pages.
- `big-update` covers Git Bash: how to paste there and the `/c/` paths. It has one section, "Install and build": install Python and uv, `uv add sphinxcontrib-matlabdomain`, `uv run scmd quickstart`, then `uv run --group docs sphinx-build -M html docs docs/_build` from the project folder. It says to hover over a term link for a preview. It has no `uv sync` step and no explanation of warnings.

**`1.0-rc` `user-guide/quickstart.rst` and `big-update` `user-guide/setting-up.rst`** (both are about `scmd quickstart`).

- `1.0-rc` opens with the command and `-n`. It has "The search path", "Build and look at the result", "Without questions" (the answers file) and the options of the command.
- `big-update` opens with what the command writes and an agent-skill tip. It has "A first look" (the dry run), "The answers file", "What it detects", "Next steps". Its options are in `reference/cli.rst`.

**`1.0-rc` `user-guide/building.rst` and `big-update` `user-guide/builds.rst`.**

- `1.0-rc` ("Loading the extension") opens with a pre-release note and the `conf.py` lines, `matlab_src_search_path` among them. Its sections: "What a build does", "What is read again" (`-E`), "A wrong setting".
- `big-update` ("Builds and performance") has the index, parse and cache stages; incremental builds; builders that share a doctree folder; building some pages; parallel builds; large projects; "What a build trusts"; and "Working with other tools" (sphinx-autobuild, sphinx-multiversion). `1.0-rc` has none of the last four sections, though large projects is a page of its own there.

**`1.0-rc` `user-guide/directives-and-roles.rst` and `big-update` `user-guide/referencing.rst`.**

- `1.0-rc` (710 lines) opens with a pre-release note and the two ways to name an object (a path from `/`, `./` or `../`, or a MATLAB name). Its sections: writing a path, describing an object (fields), folders and namespaces (the folder index), linking (which file a name finds, the text of a role, a class and a namespace of one name, inherited members, a property and a method file of one name, a near miss), and links into other projects. It has 10 directive examples, as code blocks.
- `big-update` (256 lines) has "How MATLAB names files", path references, roles, how a target is found, files MATLAB cannot call, link anchors, linking from other projects, and "Coming from Python".

**`1.0-rc` `user-guide/auto-directives.rst` and `big-update` `user-guide/documenting.rst`.**

- `big-update` opens with a table of auto and description directives. It documents a sample project (`docs/src/+shapes`), and for each example shows the source of the directive and then the rendered result (12 directives or includes). It has a section on directives written by hand.
- `1.0-rc` opens with a pre-release note, a code block, and a table of each auto directive and what it documents. It has sections that `big-update` lacks: "Files MATLAB reads by name", "The signature", "Apps", "Other extensions". Its examples are code blocks only; nothing is rendered.

**`user-guide/help-text.rst`.**

- `big-update` has "Which comments are the help" (rules checked against R2026a), "What kind of file is it?", "Help text is reStructuredText", "Richer help" (napoleon, with a rendered example), paths and links.
- `1.0-rc` opens with a pre-release note and refers to `differences-from-matlab.rst` for which comment is the help. It has "How help text is read" (indentation, control characters, the summary line), "Links in help text" (`matlab_auto_link`), and "Paths and warnings". It has no napoleon section.

**`user-guide/sidecars.rst`.**

- Both turn it on, say which files are sidecar docs, render them, and cover paths and links.
- `big-update` also has "Sidecar docs with `scmd apidoc`", "Checking sidecar docs" and "Builds", and its opening names apidoc and the API check.

**`user-guide/apidoc.rst`.**

- `big-update` has "A worked example" (`examples/apidoc`, which the tests regenerate), "What the pages contain", "Output file names", "Run it before each build", "Customizing the output", and "Write your own" (a script on its Python interface). Its variables of the templates are in `reference/templates.rst`.
- `1.0-rc` opens with a run and its printed lines. It has the options, "How the pages are nested", "Which files it writes over", "What a run prints", and "Templates" with the variables.

**`user-guide/api-check.rst`.**

- `big-update` has "The rules", "Section headers" (the labels that start a section), "Configuration", and "In CI". The report formats are in `reference/api-check-report.rst`.
- `1.0-rc` opens with a command and its sample output. It has "How it runs", "What it checks" (rules are in `matlab_api_check_rules`), "The exit status", "The reports", and "Checking some files". It also checks that each sidecar doc is on a page.

**`user-guide/projects-and-versions.rst`.**

- The sections are the same. `1.0-rc` opens with a table of what was tried on 2026-12-29 (Python 3.13, Sphinx 8.2.3 and 9.2.0). It names sphinx-multiversion 0.2.4, sphinx-multiproject's issue 12 and sphinx-multiversion's issue 201, and `matlab_src_search_path`.
- `big-update` names sphinx-multiversion 0.2.5, `PYTHONSAFEPATH` and an `html_context` recipe.

**`1.0-rc` `user-guide/faq.rst` and `big-update` `user-guide/FAQ.rst`.**

- Both have the `docs/docs` question and the wrong-setting-looks-like-a-crash question.
- `1.0-rc` has a third: why a second build shows no warnings. Its `docs/docs` answer shows the error text and `make html` in `docs`.
- `big-update`'s crash answer shows a sample of the crash report, and its `docs/docs` example is the API check.

**`reference/configuration.rst`.**

- `1.0-rc` has 32 `confval` entries, in "The project", "The pages", "The HTML output", "The API pages", "The API check" and "Removed values". It has `matlab_src_search_path`, `matlab_src_search_path_changes`, `matlab_src_off_path_folders`, `matlab_src_fallback_encoding` and `matlab_warn_shadowed`.
- `big-update` has 33 entries, with "Reviewing settings" and "Sphinx and autodoc values". It has `matlab_src_include_patterns`, `matlab_link_shadowed_files_to_chooser_pages`, and the 0.x values as entries.

**`reference/glossary.rst`.**

- `1.0-rc` has 34 terms. It adds `API page`, `help text`, `MATLAB name`, `path reference`, `project root`, `search path`, `sidecar doc`, `Sphinx source folder` and `configuration folder`.
- `big-update` has 32. It has `source directory`, `configuration directory`, `master document`, the `RemovedInSphinx…Warning` entries and `Unicode NFC`, and says a hover preview shows each term. `GLOSSARY.md` lists "source directory" and "configuration directory" under _Avoid_.

**`1.0-rc` `reference/warnings.rst` and `big-update` `reference/warnings.rst` with `user-guide/warnings.rst`.**

- `1.0-rc` (262 lines) is one page: a table of 21 subtypes with when each comes, a sample warning, and "Files MATLAB cannot call".
- `big-update` splits it: the reference page has a table of 17 subtypes (raised for, emitted), and the user-guide page explains each one, how to turn them off, and when they appear.

**`developer-guide/architecture`.**

- `1.0-rc` (Markdown) has: what a build does (one file from the walk to its page, the steps, what is kept, where a warning goes), layers, what Sphinx calls, file types, a diagram, the import contract, and the package layout. It names the module specs and the ADRs.
- `big-update` has a table of modules, the two stages, state and Sphinx's lifecycle, names and references, the file-type registry, fault tolerance, and the shift from 0.x.

**`developer-guide/roadmap.rst`.**

- `1.0-rc` names three items with their issues (Simulink #409, MATLAB markup #140, the help text of `arguments` blocks) and says the GitHub milestone is the list of record.
- `big-update` has more file types (Simulink, Simscape, live scripts), `scmd apidoc`, help text, MATLAB releases, and the MATLAB documentation window, with a toctree of the four spec and plan pages.

**`CHANGES.rst`.**

- `big-update`'s 1.0.0 entry has "Highlights", "Requirements", "Breaking changes", "New features", "Fixes", "Project", and tells the reader to read the migration page first.
- `1.0-rc`'s 1.0.0 entry opens with what the series has built so far, then the breaking changes, new settings, the new builder, new commands, new pages of the docs, and fixes.

## 3. The two `README.rst` files

**`1.0-rc`** (352 lines):

- At the top, a table of two badges: GitHub Actions, and Read the Docs "latest", which links to `sphinxcontrib-matlabdomain.readthedocs.io/en/latest/`.
- A note: this is a pre-release of 1.0, and the rest of the file describes 0.x. It lists the renamed settings and directives. It links nine pages on GitHub (`blob/1.0-rc/docs/...`): building, directives and roles, auto directives, help text, sidecar docs, `scmd apidoc`, `scmd quickstart`, `scmd skills` and `CHANGES.rst`. It says the file is rewritten for 1.0.0. It does not link Installation, the primer or the glossary.
- The rest is 0.x: `pip install`, Python >= 3.10 and Sphinx >= 7.2.0, the 0.x settings (`matlab_src_dir`, `matlab_short_links`, and others), the 0.x directives (`module`, `automodule`), an example class, the module index, documenting Python and MATLAB together, an online demo marked "highly outdated", four users (Cantera, CoSMo MVPA, The Cobra Toolbox, RepLAB), and a Zenodo citation badge. "Recent Changes" links to `blob/master/CHANGES.rst`.

**`big-update`** (82 lines; the same on the local and the remote branch):

- What the extension is, and what it also ships: `scmd quickstart`, `scmd apidoc`, `matlab-api-check`, sidecar docs.
- A note that the branch is a rework to be released as 1.0.0, linking issue 349.
- "Install": `uv add sphinxcontrib-matlabdomain` or `pip install`, with the requirements.
- "Use": `scmd quickstart`, or by hand a `conf.py` (`matlab_src_code_project_root`, `matlab_apidoc_output_dir`) and a page with `mat:autoclass` and `mat:autofunction`, then `scmd apidoc -c docs` and the API check command.
- "Documentation": the docs are in `docs/`, with what the parts hold and the build command (`sphinx-build -M html docs docs/_build` after `uv sync --all-extras`). Then paths, not links: `docs/CHANGES.rst`, `docs/developer-guide/contributing.rst`, and `LICENSE`.
- No badges, no hosted site, no users, no citation.

## 4. Navigation

### The toctrees of `docs/index.rst`

All toctrees have `:maxdepth: 2`, except the last, which has `:maxdepth: 1`.

| Caption         | `1.0-rc`                                                                                                                                                                                                                                           | `big-update`                                                                                                                                                                |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Getting started | installation, sphinx-primer                                                                                                                                                                                                                        | installation, quickstart, sphinx-primer                                                                                                                                     |
| User guide      | quickstart, building, search-path, unlisted-folders, directives-and-roles, auto-directives, help-text, sidecars, stable-addresses, apidoc, api-check, large-projects, projects-and-versions, publishing, skills, differences-from-matlab, faq (17) | configuration, setting-up, documenting, referencing, linking-projects, help-text, apidoc, sidecars, api-check, warnings, builds, projects-and-versions, migration, FAQ (14) |
| Reference       | configuration, glossary, warnings, known-issues                                                                                                                                                                                                    | configuration, glossary, directives, cli, templates, api-check-report, warnings                                                                                             |
| Developer guide | architecture, roadmap                                                                                                                                                                                                                              | contributing, testing, architecture, debugging, roadmap (and, through roadmap, the four spec and plan pages)                                                                |
| Last caption    | "Changes": CHANGES                                                                                                                                                                                                                                 | "Project": CHANGES, blog/index                                                                                                                                              |

### A brand-new user, from the front page to a first build

**`1.0-rc`:**

1. Front page: two sentences, the pre-release note, then the toctrees. The text links to no first page. The first caption, "Getting started", lists Installation, then the primer.
2. Installation: `uv add --group docs "sphinxcontrib-matlabdomain>=1.0"`. The first paragraph says most projects install it to run `scmd quickstart`, "as the Sphinx primer shows", and links there.
3. Primer (about fifteen minutes, it says):
   1. Open a terminal (Windows Terminal with PowerShell or `cmd.exe`, macOS Terminal, or Linux).
   2. `cd` to the project folder.
   3. Install uv, open a new terminal, and run `uv --version`.
   4. `uv init --bare --vcs none`, if there is no `pyproject.toml`.
   5. `uv add --group docs "sphinxcontrib-matlabdomain>=1.0"`.
   6. With git: `git status --short`, `git add -- pyproject.toml uv.lock`, and `git commit`.
   7. `uv run --group docs scmd quickstart`, answering its questions.
   8. The report's first step (a `uv add` line, when quickstart did not add the dependencies), then `uv lock` and `uv sync --group docs`.
   9. `cd docs` and `make html` (`.\make.bat html` on Windows).
   10. Open `_build/html/index.html`.
4. The primer's last section, "Read a page source", links on to auto directives, directives and roles, and help text. The next page in the toctree is `user-guide/quickstart.rst`.

The primer is also reachable from the front page directly, as the second entry of "Getting started".

**`big-update`:**

1. Front page: the first line says "New to Sphinx? Start with the Sphinx primer and Glossary." Further down, the text links to Quickstart ("shows the result") and says "Start with Installation". "Getting started" lists Installation, Quickstart, then the primer.
2. Path a, new to Sphinx, through the primer:
   1. Open a terminal (also Git Bash).
   2. `cd` to the project folder.
   3. Install Python 3.11 or newer and uv, and run `uv --version`.
   4. `uv init --bare --vcs none`.
   5. `uv add sphinxcontrib-matlabdomain`.
   6. With git: `git status --short`, `git add -- pyproject.toml uv.lock`, and `git commit`.
   7. `uv run scmd quickstart`.
   8. `uv run --group docs sphinx-build -M html docs docs/_build`.
   9. Open `docs/_build/html/index.html`.
3. Path b, from "Start with Installation":
   1. Installation: `uv add sphinxcontrib-matlabdomain`; it links Quickstart.
   2. Quickstart: `uv run scmd quickstart`, then `cd docs` and `make html`, then open `docs/_build/html/index.html`.
   3. Or Quickstart's "By hand": lay out `src/times_two.m`, run `sphinx-quickstart docs`, edit `conf.py`, add `mat:autofunction`, and build with `uv run sphinx-build -M html docs docs/_build`. It shows the rendered function.
   4. "Next steps" links apidoc, documenting, referencing, api-check, and the agent skill.

## What could not be established

- How the pages look when rendered (the first screen in a browser, what furo shows in the sidebar). Nothing was built; the first screens above are from the sources.
- Whether `big-update`'s docs still build at `cddfbbb4`, and what the Read the Docs "latest" badge of `1.0-rc`'s README serves today.
- Whether each command of `big-update`'s pages works with the 1.0 of `1.0-rc`; this note compares text only.
