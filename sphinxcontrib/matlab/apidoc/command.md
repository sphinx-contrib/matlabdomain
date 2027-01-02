# `apidoc.command`

## Purpose

`scmd apidoc` reads `conf.py`, builds the index of the **project**, and renders and writes the **API pages** that `apidoc.pages` describes. `cli` calls `main`, the command. `scmd quickstart` calls `generate`, the writing alone, to write its first API pages. The module owns the command line, the default templates, what a run prints and its exit code.

It promises six things a reviewer can check:

- Every setting comes from `conf.py`, and its relative paths start at the Sphinx source directory of the command line, as in a `sphinx-build` with the same two folders. No option sets a `matlab_*` value; the options only control one run.
- A run writes, renames and removes only below the output folder it is pointed at.
- A file is written over or renamed only when it carries the marker line, or with `--force`; a file is removed only when it carries the marker. A page whose text did not change is not written.
- A second run on an unchanged project changes nothing, and `--check` then exits with 0.
- `--dry-run` and `--check` write, rename, remove and make nothing, and the numbers they print are those of the run without them.
- A warning never changes the exit code. An error of `conf.py`, of a value or of a template is one line, `<prog>: error: <message>`, with exit code 2; a page that cannot be read, written, renamed or removed gives that line with exit code 1. A bad command line ends in argparse's usage and error text and its `SystemExit` with code 2.

It hides how a page's text is made from its template, and how the pages already in the output folder are kept, written over, renamed and removed.

## Layer and imports

Layer 15, in the package `apidoc`, above `apidoc.pages`. The five default templates lie beside it as package data, in `apidoc/templates/`.

- Imports: `apidoc.pages`, `command`, `config`, `index`, `walk`, `filetype`, `owned_files`, `reporting`, `model`; also `jinja2`, `sphinx.config` and `sphinx.errors` (for `Config` and `ConfigError`) and the standard library (`argparse`, `os`, `sys`, `time`, `unicodedata`, `dataclasses`, `pathlib`).
- It imports nothing of layers 9 to 13 and no other tool: no domain, no documenter, no API check. The layers contract and "The commands import no page code" check it.
- From `walk` it takes the type `ProjectSettings` and from `model` `ProjectWarning`. The names of the pages arrive in the pages, so it imports neither `output_names` nor `naming`.
- Called by: `cli` (`main`) and `quickstart.command` (`generate`, `Result`).
- Calls at run time: nothing that is passed in. It hands the file types to `command.read_conf`, `config` and `index.build`, and calls no file type.

## Public interface

`main` is the command: it parses the command line, reads `conf.py`, builds the index, calls `generate` and prints what happened. `generate` writes the pages of an index that is already built; it is the part that `scmd quickstart` calls.

### An example run

A project has three files without problems, `code/a.m`, `code/+pk/b.m` and `code/+pk/+in/c.m`, and a `docs/conf.py` that sets `matlab_src_code_project_root = "../code"` and `matlab_apidoc_output_dir = "api"`. It gets four pages: `global`, `index`, `pk` and `pk.in`. Run from the folder above `docs`, with `<abs>` for that folder's absolute path:

```text
$ scmd apidoc docs
Creating file <abs>/docs/api/global.rst.
Creating file <abs>/docs/api/index.rst.
Creating file <abs>/docs/api/pk.rst.
Creating file <abs>/docs/api/pk.in.rst.
4 pages: 4 created, 0 updated, 0 unchanged, 0 removed; 3 files indexed, 0 warnings, 0.03 s.
```

The exit code is 0. A second run says `4 pages: 0 created, 0 updated, 4 unchanged, 0 removed;` and changes no file, so no time stamp. `scmd apidoc docs --check` on a folder without the pages lists `Would create file` lines, starts its last line with `Check: `, writes nothing, prints `scmd apidoc: the pages in <abs>/docs/api are out of date.` on stderr and exits with 1; on current pages it exits with 0.

### The command line

```python
def main(
    argv: Sequence[str], file_types: FileTypes, prog: str = "scmd apidoc"
) -> int: ...
```

Runs `scmd apidoc` with the arguments `argv` and returns the exit code. `prog` is the name in usage and error lines; `cli` builds it. For `-h`, `-V` and a usage error, argparse raises `SystemExit`, as in every command.

```text
scmd apidoc [-h] [-V] [-c CONFIGURATION_DIRECTORY] [-f] [-n] [-k] [-q]
            SPHINX_SOURCE_DIRECTORY
```

| Argument or option                         | Meaning                                                                                    |
| ------------------------------------------ | ------------------------------------------------------------------------------------------ |
| `SPHINX_SOURCE_DIRECTORY`                  | the Sphinx source directory, where the pages are; required, with no default                |
| `-c`, `--conf-dir CONFIGURATION_DIRECTORY` | the configuration directory, where `conf.py` is; default: `SPHINX_SOURCE_DIRECTORY`        |
| `-f`, `--force`                            | also write over files that do not carry the marker                                         |
| `-n`, `--dry-run`                          | write, rename and remove nothing; list what would change                                   |
| `-k`, `--check`                            | a dry run that exits with 1 when a page would be created, written over, renamed or removed |
| `-q`, `--quiet`                            | print nothing on stdout; warnings and errors still go to stderr                            |
| `-V`, `--version`                          | from `command.add_version_flag`                                                            |

The two folders are `sphinx-build`'s, through `command.add_directory_arguments`. Without `SPHINX_SOURCE_DIRECTORY` the command ends with argparse's usage error, `the following arguments are required: SPHINX_SOURCE_DIRECTORY`, and exit code 2, as `sphinx-build` does without its `SOURCE_DIR`: a command line of the old form, `scmd apidoc --conf-dir docs`, writes no page. No abbreviation of an option is taken. No option sets a `matlab_*` value, so nothing wins over `conf.py`: the options only control one run. Every setting comes from `CONFIGURATION_DIRECTORY/conf.py`, and its relative paths start at `SPHINX_SOURCE_DIRECTORY`, as in a build:

| Setting                                                                                                                                                                                                                                                                              | What it sets                                                                           |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------- |
| `matlab_src_code_project_root` (required), `matlab_src_search_path` (required), `matlab_src_off_path_folders`, `matlab_src_search_path_changes`, `matlab_src_exclude_patterns`, `matlab_src_sidecar_suffixes`, `matlab_src_fallback_encoding`, `matlab_version`, the file types' own | the index, through `config.project_settings`                                           |
| `matlab_apidoc_output_dir` (required)                                                                                                                                                                                                                                                | the output folder, relative to `SPHINX_SOURCE_DIRECTORY`                               |
| `matlab_apidoc_group`, `matlab_apidoc_separate`, `matlab_apidoc_maxdepth`, `matlab_apidoc_tocfile`, `matlab_apidoc_page_size`, `matlab_apidoc_private`                                                                                                                               | the fields of `pages.ApidocOptions`                                                    |
| `matlab_apidoc_templatedir`                                                                                                                                                                                                                                                          | a folder of templates that replace the defaults, relative to `SPHINX_SOURCE_DIRECTORY` |
| `matlab_apidoc_remove_old`                                                                                                                                                                                                                                                           | whether marked pages that are no longer pages are removed                              |
| `suppress_warnings`                                                                                                                                                                                                                                                                  | the warnings that are not printed and not counted                                      |

A run has three stages. Steps 1 to 5 read and check, and an error there ends the run before anything is written. Step 6 builds the index and writes the pages. Step 7 reports. The steps, in this order:

1. `command.directories` gives the two folders; a `SPHINX_SOURCE_DIRECTORY` that is not a folder is a `ConfigError`. Then `command.read_conf(CONFIGURATION_DIRECTORY, file_types)`, inside `command.count_warnings()` with no `suppress`: `suppress_warnings` is not known before `conf.py` has run, so a warning that Sphinx logs while `conf.py` is read (`language = None`) is printed, counted in `early`, and cannot be hidden.
2. `config.check_start` and `config.check_builder`, each with the run `Run.APIDOC`. Their `mat.config` warnings are kept for step 6.
3. The project root is required. Then `config.project_settings(conf, folder, file_types)`, with `folder` the absolute `SPHINX_SOURCE_DIRECTORY`.
4. The output folder is required, and it is not a file. The template folder, when one is set, is a folder. Both paths are made absolute and normalized; links are not resolved.
5. A `ConfigError` of steps 1 to 4, or a `filetype.FileTypeError` from the config table, ends the run with `command.fail(prog, <its text>)`. Nothing else is printed and nothing is written.
6. Inside `command.count_warnings(conf.suppress_warnings)`, which counts in `counter`: the `mat.config` warnings go to `reporting.warn_all` with the prefix `[scmd apidoc]`; `index.build(settings, file_types)`; `index.warnings()` goes to `reporting.warn_all` with the default prefix; then `generate`.
7. What a run prints (below), and the exit code. `<warnings>` of the summary counts `early.count + counter.count`.

Two failures can still end the run after step 5, each through `command.fail`: a `jinja2.TemplateError` that `generate` lets pass, which also stands for any other exception that a template raises (exit code 2: `generate` renders every page before it writes one, so nothing is written), and an `OSError` that `generate` lets pass (exit code 1: the pages written before it stay). Their messages are in "Errors and warnings".

### Writing the pages

```python
@dataclass(frozen=True)
class Result:
    pages: tuple[str, ...]
    created: tuple[str, ...] = ()
    updated: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()
    kept: tuple[str, ...] = ()
    renamed: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()

    @property
    def changed(self) -> bool: ...


def generate(
    index: ProjectIndex,
    file_types: FileTypes,
    options: ApidocOptions,
    output_dir: Path,
    *,
    templatedir: Path | None = None,
    remove_old: bool = True,
    force: bool = False,
    dry_run: bool = False,
) -> Result: ...
```

`generate` writes the pages of `index` below `output_dir` and says what happened. It takes an index that is built, so a caller that needs the index for more builds it once. It prints nothing. It gives its warnings, those of the page model and its own, to `reporting` with the prefix `[scmd apidoc]`; the caller runs it inside `command.count_warnings`, and reports the warnings of the index itself.

- `pages`: the names of all pages, sorted. The other fields hold paths relative to `output_dir`, with `/`: files with `.rst`, and in `renamed` also folders.
- `created`, `updated`, `unchanged`, `kept`: each page's file is in exactly one of them.
- `renamed`: files and folders that existed in another letter case and got the case of a page's path.
- `removed`: marked files that are no page of this run.
- `changed`: something is in `created`, `updated`, `renamed` or `removed`. `kept` does not count.

The rules of writing: a file is written over or renamed only when it carries `API_PAGE_MARKER`, or with `force`. A file is removed only when it carries the marker, and `force` does not change that. A page whose text did not change is not written, so its time stamp stays. A file that holds the page's text with CRLF in place of LF (a checkout with `autocrlf`) counts as unchanged: it is not written and keeps its CRLF. A page whose file is a link, or has a link in a folder of its path below `output_dir`, is not written or renamed, with or without `force`: it gives a warning and is in `kept`. `output_dir` itself may be a link, as the user's choice.

The steps:

1. `pages.build_pages(index, file_types, options)`.
2. Every page is rendered, before anything is written. Whatever loading or running a template raises, not only a `jinja2.TemplateError` (`{{ 1 / 0 }}` raises `ZeroDivisionError`, a template file that is not UTF-8 raises `UnicodeDecodeError`), is raised as a `jinja2.TemplateError` whose message is `<exception name>: <its text>`.
3. A page's file is `output_dir/<name>.rst`. On Windows, a path longer than 259 characters gives a warning, and the page is still written. Then, for each page, `owned_files.is_link` is asked of each part of its file's path below `output_dir`, from the first folder to the file (a part that does not exist is no link, and ends the look); a page for which it is true gives a warning, is in `kept`, and is left out of steps 4 and 5.
4. One call `owned_files.rename_case(output_dir, <all page files but those of step 3 behind a link>, API_PAGE_MARKER, force=force, dry_run=dry_run)`. A path in its `kept` gives a warning and is in `kept`, not written. A path in its `failed` is raised as `OSError`.
5. Each other page, in the order of the names: `owned_files.write_if_changed(file, text, API_PAGE_MARKER, force=force, dry_run=dry_run)`. `CREATED`, `UPDATED` and `UNCHANGED` fill the fields of those names. `KEPT` gives a warning and is in `kept`.
6. With `remove_old`, when `output_dir` is a folder: one `os.walk` over it.
   - The walk is top down, with names sorted.
   - It does not enter a folder whose name starts with `.` or `_`, nor one for which `owned_files.is_link` is true, so a junction or a symbolic link in the output folder leads nothing outside it to be removed. `output_dir` itself may be a link, as the user's choice.
   - The files whose names end in `.rst` go to one call `owned_files.remove_owned(files, API_PAGE_MARKER, keep=<all page files>, root=output_dir, dry_run=dry_run)`. A dry run renames nothing, so it spells the removed paths below a folder of `CaseRenames.renamed` as that rename would, in the order a run would give them.

### Templates and text

A page's text is `owned_files.API_PAGE_MARKER.text`, an empty line, what the page's template renders with `Page.context`, without the line breaks at its start and end, and one line break. It is written as UTF-8 with LF. The marker is added outside the templates.

The templates are jinja2 templates. They are loaded from `templatedir` first and from the package's `apidoc/templates/` second, so a template that a project does not bring is the default. For example, with `matlab_apidoc_templatedir = "../templates"` in `docs/conf.py` (relative to `SPHINX_SOURCE_DIRECTORY`, here `docs`) and one file `templates/root.rst.jinja`, the root page comes from the project's template and the other pages from the defaults (CH-APIDOC-06 does so with three templates). Their names (`namespace.rst.jinja`, `folder.rst.jinja`, `object.rst.jinja`, `sidecar.rst.jinja`, `root.rst.jinja`) and their variables are fixed in `apidoc/pages.md`. Templates are the project's own files and are trusted. The environment has jinja2's defaults, but an undefined name is an error (`jinja2.StrictUndefined`), so a misspelled variable never writes a page with a part missing. It has these filters:

- `e`, `escape`: a backslash before every ASCII punctuation character but `.`, and before a `.` at the start of the text.
- `heading(level=1)`: the text, a line break, and an underline of `=`, `-` or `~` for the levels 1, 2 and 3. The underline is as wide as the text; a wide or full-width East Asian character counts as two.

Both give what Sphinx's `ReSTRenderer` gives. The module renders with jinja2 and does not import `ReSTRenderer`, and a test compares the two.

What the default templates write:

| Template              | Text                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `namespace.rst.jinja` | The title. On a namespace's own page, `.. mat:namespace:: <name>`; the global namespace has none. A local `contents` when the page has a section or a sidecar doc. Under `Namespaces`, a toctree of the child pages. On an overview page, under `Pages`, a toctree of the ranged pages. For each section a heading of level 2; then for each file a heading of level 3 with its `title` and its directive, `.. <directive>:: <ref>` with one line for each option. With `separate`, a toctree of the files' `docname` in place of the files. Last, under `sidecar_section`, `.. mat:autosidecar:: <ref>` for each sidecar doc. |
| `folder.rst.jinja`    | The title. On the folder's own page, `.. mat:autofolder:: <ref>` without `:members:`. The local `contents` as above. The README as `.. mat:autosidecar:: <readme>` with `:no-title:`. The child pages under `Folders`, the ranged pages and the sections as above. Last, under `sidecar_section`, a toctree of the sidecar docs' pages.                                                                                                                                                                                                                                                                                        |
| `object.rst.jinja`    | The `title` as heading, and the directive with its options.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `sidecar.rst.jinja`   | `.. mat:autosidecar:: <ref>`; the page's title is the sidecar doc's own first heading.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `root.rst.jinja`      | The title and, when there are pages, a toctree of the top pages; then, when a page describes a folder or a namespace, a line with a link to the MATLAB Folder Index, `` :ref:`MATLAB Folder Index <mat-folderindex>` ``.                                                                                                                                                                                                                                                                                                                                                                                                       |

Every toctree has `:maxdepth: <maxdepth>` and `:titlesonly:`, and every title goes through `e` and `heading`. Which page lists which is in `apidoc/pages.md`, "Which page lists which".

### What a run prints

On stdout, unless `--quiet`. `<output>` is the absolute output folder. Every path is printed with `/` on every system. A character that the encoding of stdout does not hold (a redirected stdout of Windows) is printed as a backslash escape, as on stderr.

| Line                                                                                                                            | When                                        |
| ------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| `Creating file <output>/<path>.`                                                                                                | each of `created`, then                     |
| `Updating file <output>/<path>.`                                                                                                | each of `updated`, then                     |
| `Renaming <output>/<path>.`                                                                                                     | each of `renamed`, by its new name, then    |
| `Removing file <output>/<path>.`                                                                                                | each of `removed`                           |
| `Would create file`, `Would update file`, `Would rename`, `Would remove file`                                                   | the same four with `--dry-run` or `--check` |
| `<mode><pages>: <c> created, <u> updated, <n> unchanged<kept><renamed>, <x> removed; <files> indexed, <warnings>, <seconds> s.` | last, once                                  |

- `<mode>` is `Check: ` with `--check`, else `Dry run: ` with `--dry-run`, else empty.
- `<pages>`, `<files>` and `<warnings>` are `command.counted(n, "page")` of `Result.pages`, `counted(n, "file")` of the records in `index.files`, and `counted(n, "warning")` of the warnings counted in steps 1 and 6. A file that cannot be read is indexed.
- `<kept>` is `, <k> kept (-f overwrites)` for the pages of `Result.kept` that have no marker line, then `, <l> kept (a link)` for those behind a link, which `-f` does not write; `<renamed>` is `, <r> renamed`; each is left out when its number is 0.
- `<seconds>` is the time of step 6, with two decimals.

On stderr: the warnings, as `command.count_warnings` prints them; an error line; and, with `--check` when `Result.changed`, `<prog>: the pages in <output> are out of date.`, also with `--quiet`.

| Exit code               | When                                                                                                         |
| ----------------------- | ------------------------------------------------------------------------------------------------------------ |
| `command.EXIT_OK`       | the run completed, with or without warnings; `--check` found nothing to change                               |
| `command.EXIT_PROBLEMS` | `--check` found a page to change; a page could not be written                                                |
| `command.EXIT_USAGE`    | a bad command line; an error of `conf.py` or of a value the command uses; a template that cannot be rendered |

### The plural helper

`counted(number, noun)` is `command.counted`: `1 page`, `0 pages`, `2 warnings`.

## Invariants

- A run writes, renames and removes only below the output folder, and follows no link below it out of it: a page whose file or folder of its path is a link is neither written nor renamed. It reads `conf.py`, the project, the templates and the output folder.
- With `--dry-run`, `--check` or `dry_run`, nothing is written, renamed, removed or made, and `Result` and the printed numbers are those of the run without it.
- A file that does not carry `API_PAGE_MARKER` is never removed, and is written over or renamed only with `--force`.
- Every page that is written starts with the marker line, is UTF-8 with LF and ends in one line break.
- A second run on an unchanged project writes no file, changes no time stamp, and has every page in `unchanged`, also when the files have CRLF line ends; `--check` then exits with 0.
- `created`, `updated`, `unchanged` and `kept` together hold each page once.
- One run makes one `rename_case` call and at most one `remove_owned` call, and renders every page before it writes the first.
- Folders whose names start with `.` or `_`, files without the marker and files with another suffix than `.rst` are never removed.
- A warning never changes the exit code. `suppress_warnings` hides the same warnings as in a build.
- `main` ends in no uncaught exception for `conf.py`, a `matlab_*` value, a template or a file that cannot be written.
- Every printed path has `/`, and is absolute but for the two folders of the command line in their errors, which are printed as given. Nothing printed holds a colour code; usage and help texts are argparse's, with the colour of Python 3.14 switched off.
- A run loads no page code: after `main`, no module of layers 9 to 13 is imported (E2E-F10). So a wrong rule name in `matlab_api_check_rules` is not reported here (module-map notes, flag F5).
- The module keeps no state, and nothing here is recursive: the output folder is walked with `os.walk`.

## Errors and warnings

Errors of this module. Each is one `<prog>: error: <message>` line on stderr, through `command.fail`. The first four are raised as `ConfigError`. Those of `command.directories`, `command.read_conf` and `config` have the same form and the code 2; their texts are in `command.md` and `config.md`.

| Condition                                                                                                                                                        | Message                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Exit code |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- |
| `matlab_src_code_project_root` is `None`                                                                                                                         | `matlab_src_code_project_root is required in <conf>/conf.py.`, with the configuration directory as given, with `/`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 2         |
| `matlab_apidoc_output_dir` is `None`                                                                                                                             | `matlab_apidoc_output_dir is required in <conf>/conf.py.`, with the configuration directory as given, with `/`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 2         |
| the output folder exists and is no folder                                                                                                                        | `matlab_apidoc_output_dir '<path>' is not a folder.`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 2         |
| the template folder is no folder                                                                                                                                 | `matlab_apidoc_templatedir '<path>' is not a folder.`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 2         |
| a template cannot be loaded, compiled or rendered (a `jinja2.TemplateError`, which `generate` lets pass; any other exception of the template is turned into one) | `matlab_apidoc_templatedir '<path>': <file>:<line>: <message>` when the failing template file is in the project's template folder; `the package's template <name>:<line>: <message>` when it is one of the five defaults; `<name>` is relative to `apidoc/templates/`. `<file>` is absolute, with `/`; `:<line>` is left out when no line is known (a file that is not UTF-8), and `<file>:<line>: ` altogether when the exception has no template frame. `<message>` is jinja2's, or `<exception name>: <its text>` for another exception. The file and line are those of the innermost template frame, so a template that is included or extended gives its own. Line breaks in the message become spaces, so the error stays one line. | 2         |
| a page cannot be read, written, renamed or removed (`OSError`, which `generate` lets pass)                                                                       | `cannot write <path> (<the system's message>).`; `<path>` is the file of the error: the page, also when the system's error names no file, as with a page that another program holds locked, since `owned_files` gives the error the page's path (CHF-77). Only an `OSError` that names no file, which no step of `generate` raises, gives the output folder                                                                                                                                                                                                                                                                                                                                                                               | 1         |

`<path>` is absolute, with `/`. Pages written before an `OSError` stay.

No scenario pins the last two rows. The codes follow `command.md`: 2 when nothing was written, 1 when the work failed, as CHF-47 (ready) settled for `scmd skills`.

Warnings of this module, given to `reporting.warn` with the prefix `[scmd apidoc]`. They have no path and no line, so no location; the message holds the absolute path, with `/`.

| Condition                                                                                                      | Subtype      | Message                                                                                                                       |
| -------------------------------------------------------------------------------------------------------------- | ------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| on Windows, a page's path is longer than 259 characters                                                        | `mat.apidoc` | `<path> has <n> characters; Windows allows 259 unless long paths are enabled.`                                                |
| a page's file is a link, or has a link in a folder of its path below the output folder (`owned_files.is_link`) | `mat.apidoc` | `<path> is a link, or is below one in the output folder; it is kept, since a run writes only below the output folder.`        |
| a page's file exists in another letter case and does not carry the marker (`CaseRenames.kept`)                 | `mat.apidoc` | `<path on disk> has no marker line and its name differs from <page's file name> only by case; it is kept (-f overwrites it).` |
| a page's file holds other text and does not carry the marker (`Outcome.KEPT`)                                  | `mat.apidoc` | `<path> has no marker line; it is kept (-f overwrites it).`                                                                   |

The warnings it passes on, in this order: `mat.config` (texts in `config.md`; prefix `[scmd apidoc]`); those of the index stage (prefix `[sphinxcontrib-matlabdomain]`, each with its location); the four `mat.apidoc` warnings of `apidoc.pages` (prefix `[scmd apidoc]`); then the four above, the first for all pages, then the link warnings (one for each page, in the order of the names), then the case warnings, then the marker warnings.

## Scenarios

| Scenario                   | What it shows of this module                                                                                                                                                                                                                                                                                    | Status                                                                                                                                                                                                                                                                                                                                                                                               |
| -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-APIDOC-01               | One `Creating file` line per page, in the order of the names; the summary line; the text of the namespace and root templates; exit code 0 with five warnings. A build of the pages gives no warning but those of the index stage.                                                                               | Changes with CHF-22 (ready): the four `mat.not_callable` warnings of the index stage start with their location, `<path>:1`, which `reporting` makes. The pages, stdout and the `mat.apidoc` warning are as pinned.                                                                                                                                                                                   |
| CH-APIDOC-02               | The text of the folder and object templates; pages in output folders that mirror the folder tree.                                                                                                                                                                                                               | Changes with CHF-22 (ready), as CH-APIDOC-01.                                                                                                                                                                                                                                                                                                                                                        |
| CH-APIDOC-03               | `-n` and `-k`: the `Would` lines, `Dry run: ` and `Check: `, nothing written; exit code 1 with the `out of date` line when a page would be created, written over or removed, 0 on current pages.                                                                                                                | As pinned.                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-APIDOC-04               | A second run: every page unchanged. The marked pages of a namespace that is gone are removed, or stay with `matlab_apidoc_remove_old = False`; a hand-written file stays. A page without its marker line is kept with a warning and `1 kept (-f overwrites)`, and written over with `-f`.                       | As pinned.                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-APIDOC-05               | The files of an overview page, its ranged pages and an escaped page name; `:maxdepth: 1` in the root page.                                                                                                                                                                                                      | As pinned.                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-APIDOC-06               | `matlab_apidoc_templatedir = "../templates"`, relative to `SPHINX_SOURCE_DIRECTORY`: the project's three templates are used, and the filters `e` and `heading` give Sphinx's text.                                                                                                                              | As pinned.                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-APIDOC-07               | A missing output folder setting is one error line and exit code 2, and nothing is written. The other errors reach the same line through `command.read_conf` and `config`. The bad value that only a build uses is one `mat.config` warning, printed with `[scmd apidoc]` and counted, and the run exits with 0. | As pinned.                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-APIDOC-08               | Two pages written and the warning of the page model printed and counted.                                                                                                                                                                                                                                        | As pinned for the command. The Sphinx build of the Global page changes with CHF-41 (ready): its sections `thing.m` and `thing.mlapp` have no `dupnames`, since the signatures of the domain no longer carry `names`.                                                                                                                                                                                 |
| CH-APIDOC-09               | A file that cannot be read: one warning, exit code 0, and `2 files indexed` counts it.                                                                                                                                                                                                                          | Changes: the one warning is the index stage's `mat.parse_error` (`<src>/locked.m:1: WARNING: [sphinxcontrib-matlabdomain] locked.m cannot be read (Permission denied); it is left out of folder listings and API pages. [mat.parse_error]`), as `apidoc/pages.md` says: the page model gives none for a file without a classification. `big-update` printed a `mat.apidoc` warning of its generator. |
| CH-APIDOC-10               | `NMPKG.rst` for the page `nmpkg`: `Renaming <output>/nmpkg.rst.`, `1 renamed`, the page unchanged. Without its marker line it is kept, with the warning that names both spellings.                                                                                                                              | As pinned.                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-QSTART-01, CH-QSTART-02 | `generate` called by `quickstart.command`: three pages in `docs/API`, and none with `dry_run`.                                                                                                                                                                                                                  | As pinned.                                                                                                                                                                                                                                                                                                                                                                                           |
| CH-QSTART-04, CH-QSTART-06 | The warnings `generate` gives carry `[scmd apidoc]` in `scmd quickstart` too.                                                                                                                                                                                                                                   | As pinned for this module. CHF-45 and CHF-46 (ready) change what `quickstart` reports.                                                                                                                                                                                                                                                                                                               |

No scenario covers `--quiet`, a missing project root, an output folder that is a file, a template folder that is none, a template that fails, a page that cannot be written or whose error names no file, a folder renamed by case, a long path on Windows, or `counted`. Unit tests cover them on temporary folders. The wheel test checks that the five templates are in the wheel and this spec is not. `tests/test_apidoc_command.py` covers the options, the errors, the rules of writing and removing, the templates and the filters (compared with Sphinx's `ReSTRenderer`), and `tests/test_upstream_issues.py` the regression of #149.
