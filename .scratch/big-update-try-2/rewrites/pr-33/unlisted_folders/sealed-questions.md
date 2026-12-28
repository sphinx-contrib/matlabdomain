# Reader questions for sphinxcontrib/matlab/unlisted_folders.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests, import contracts and specs in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. How do the command module and `walk.unlisted_folders` split the work: what does the walk compute, and what does the command add?

Key points:

- (a) `walk.unlisted_folders` runs the same walk as a build (`_Walk`), but with the selection `_Everywhere`, which brings every folder, so the walk sees every file of a file type below the root that the exclude patterns do not leave out; it reads only the extensions of the file types
- (b) it takes the bringing folder (`naming.bringing_folder`) of each file found, removes the folders of the two lists, and returns an `Unlisted`: the folders sorted by their names from the root, and the walk's warnings; for a root that is `None` or no folder it returns an empty `Unlisted`
- (c) the command module reads and checks `conf.py` and makes the settings (through `command` and `config`), drops the folders that no list can hold (`_accepted`, through `config.folder_list`), turns the rest into lines, prints the warnings and chooses the exit code; the walk prints nothing

Source: sphinxcontrib/matlab/walk.py, `unlisted_folders`, `Unlisted`, `_Everywhere`; sphinxcontrib/matlab/unlisted_folders.py, `main`, `_settings`, `_accepted`; tests/test_walk.py, `test_unlisted_folders_warn_as_the_walk_does`.

## Q2. I typed `/Tools/` into `matlab_src_search_path` by hand, but the folder on disk is `/tools/`. What does a run do, and how is that different from listing a folder that does not exist at all?

Key points:

- (a) a folder in another letter case than on disk is a config error, raised by `config.project_settings` (its check of the lists against the disk): `matlab_src_search_path: /Tools/ is /tools/ on disk; write it in the same letter case.`
- (b) so the run stops before the walk: one line `<prog>: error: <message>` on stderr, no line on stdout, exit code 2
- (c) a listed folder that does not exist in any letter case is only a `mat.config` warning from the walk (`... the folder /gone/ does not exist; it brings no files.`); the run goes on, prints the unlisted folders, and its exit code is 0 or 1 as usual

Source: sphinxcontrib/matlab/config.py, `project_settings`, `check_folders`, `_check_on_disk`; tests/test_config.py, the letter-case rows near line 1227; sphinxcontrib/matlab/unlisted_folders.py, `main`; tests/test_unlisted_folders.py, `test_the_warnings_of_the_walk_and_the_config_are_printed`; .scratch/1.0-open-issues/search-path.md, section 1, rules 7 and 8.

## Q3. Where does the module sit in the layers, and which import contract limits what it may import?

Key points:

- (a) layer 15, the tools, with `api_check`, `apidoc` and `skills`: above `command` (layer 14) and below `quickstart` (16), and `cli` above them calls it
- (b) it is a source module of the import-linter contract "The commands import no page code", which forbids it to import the page code: `extension`, `domain`, `embedded`, `documenters`, `sidecars`, the class and folder documenters, `external`, `html_output` and `api_check.builder`

Source: pyproject.toml, `[tool.importlinter]`, the layers contract and the contract "The commands import no page code"; docs/developer-guide/architecture.md, the table of layers and its diagram.
