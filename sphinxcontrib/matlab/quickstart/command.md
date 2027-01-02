# `quickstart.command`

## Purpose

`scmd quickstart` sets up Sphinx documentation for a MATLAB **project** that has none, and `quickstart.command` is that command. It asks one question per choice, with what `quickstart.detect` found as the default; then it writes the docs folder with a `.gitignore` and a `.gitattributes` of its own, and the first **API pages**, adds the docs dependencies, and prints a report.

It promises that:

- a run that stops with a usage error or a bad answer (exit code 2) has written nothing;
- a dry run writes nothing but an answers file that the user asks for;
- without `--force`, no file of the docs folder that exists is written over;
- a saved answers file, read back with `--quiet` and the same `-o`, gives the same run again.

The module owns the command line, the questions, the answers file, the order of a run, what a run prints and its exit code. The one file it reads itself is the answers file, and the one it writes itself is the saved answers file: the facts are `quickstart.detect`'s, the report text is `quickstart.report`'s, and every other file and every program is `quickstart.write`'s or `apidoc.command.generate`'s. It hides when the command stops before it writes and what a dry run leaves out.

## Layer and imports

Layer 16, in the package `quickstart`, above its three other modules (the contract "quickstart: the command over its parts").

- Imports: `quickstart.detect`, `quickstart.report`, `quickstart.write`, `apidoc.command`, `apidoc.pages`, `api_check.rules`, `command`, `config`, `index`, `naming` (the type `PathReference`), `walk`, `filetype`, `reporting`, `package_version`; also the standard library (`argparse`, `os`, `time`, `tomllib`, `json`).
- It imports no page code (the contract "The commands import no page code") and not `subprocess`.
- What it takes: `apidoc.command.generate` and `Result`; `apidoc.pages.ApidocOptions`, `build_pages` and `GROUPS`; `command.fail`, `counted`, `count_warnings`, `add_version_flag` and the exit codes; `index.build`; `walk.ProjectSettings`, `walk`, `normalize_pattern`, `split_patterns`, `PatternError` and `DEFAULT_EXCLUDE`; `reporting.warn_all`; from `config`, `table(file_types)` for the defaults of `matlab_apidoc_page_size` and `matlab_external_names`; from `filetype`, the type `FileTypes` and `FileTypeError`; `package_version.version`.
- From `api_check.rules` it takes `RULES`, the rule names in report order, for the `conf.py` it writes; each is set to `"warning"`.
- Called by: `cli`.
- Calls at run time: nothing that is passed in. It hands the file types to `walk.walk`, `index.build`, `config.table`, `generate` and `report.lines`, and calls no file type.

## Public interface

```python
def main(
    argv: Sequence[str], file_types: FileTypes, prog: str = "scmd quickstart"
) -> int: ...
```

`cli` calls it: it runs `scmd quickstart` with the arguments `argv` and the file types of the run, and returns the exit code. `prog` is the name in usage and error lines; `cli` builds it. For `-h`, `-V` and a usage error, argparse raises `SystemExit`, as in every command.

| Exit code               | When                                                                                                                  |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `command.EXIT_OK`       | the run completed, with or without warnings, also a dry run                                                           |
| `command.EXIT_PROBLEMS` | `uv add` failed; a file could not be written; the run was interrupted                                                 |
| `command.EXIT_USAGE`    | a bad command line; a stop of steps 1 to 4, of a `FileTypeError`, of a bad answer, or of step 7. Nothing was written. |

A run has this order; [A run](#a-run) gives each step. It reads the answers file and checks the docs folder and git (steps 1 to 4), finds the facts and asks most questions (5 and 6), makes the settings of the project (7), then builds the index once, asks the last two questions and writes (8), and prints the report (9).

```text
scmd quickstart [-h] [-V] [-o DOCS] [-q] [-n] [-a FILE] [-f] [ROOT]
```

| Argument                       | Meaning                                                                                                                    |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------- |
| `ROOT`                         | the **project root**; default: the working folder                                                                          |
| `-o DOCS`, `--output-dir DOCS` | the docs folder: the Sphinx source directory to write, inside `ROOT`; relative to the working folder; default: `ROOT/docs` |
| `-q`, `--quiet`                | ask nothing: the answers file, then the defaults; nothing is read from stdin                                               |
| `-n`, `--dry-run`              | write nothing; print what would be written and the report                                                                  |
| `-a FILE`, `--answers FILE`    | the answers of a TOML file; ask only for the others                                                                        |
| `-f`, `--force`                | when `DOCS/conf.py` exists, write the command's own files again                                                            |
| `-V`, `--version`              | from `command.add_version_flag`                                                                                            |

No abbreviation of an option is taken. A path given as an option is relative to the working folder; a path typed at a prompt is relative to `ROOT`.

### The answers

Twelve answers, in this order. Each comes from the answers file when it has the key, else from its question, else (with `--quiet`) from its default.

| Key                        | Question                                                                         | Default                                                                   | Value                                                    |
| -------------------------- | -------------------------------------------------------------------------------- | ------------------------------------------------------------------------- | -------------------------------------------------------- |
| `project`                  | `Project name`                                                                   | the name of the `ROOT` folder ¹                                           | a text that is not blank                                 |
| `author`                   | `Author names`                                                                   | `GitState.author`, else `The <project> authors`                           | a text that is not blank                                 |
| `matlab_version`           | `MATLAB release the code targets`                                                | `Facts.version`                                                           | what `detect.matlab_version` accepts                     |
| `group`                    | `API pages per namespace or per folder`                                          | `namespace`                                                               | one of `apidoc.pages.GROUPS`                             |
| `theme`                    | `HTML theme`                                                                     | `detect.suggested_theme`: `furo`, or `shibuya` for more than 50 API pages | a text that is not blank                                 |
| `exclude`                  | `Folders and files not to document (patterns relative to ROOT, comma-separated)` | none                                                                      | a list of patterns that `walk.normalize_pattern` accepts |
| `markdown`                 | `Markdown pages with MyST`                                                       | `Facts.myst`                                                              | true or false                                            |
| `sidecars`                 | `Markdown notes next to the code as API pages (<n> found)`                       | true when `<n>` is not 0                                                  | true or false                                            |
| `make`                     | `Make files through uv or plain`                                                 | `uv` in a uv project, else `plain`                                        | `uv` or `plain`                                          |
| `guide`                    | `A build guide for contributors (BUILDING_DOCS.md)`                              | true                                                                      | true or false                                            |
| `api_pages`                | `API pages committed, or generated before each build`                            | `commit`                                                                  | `commit` or `generate`                                   |
| `napoleon_custom_sections` | `Use these napoleon_custom_sections`                                             | `Headings.sections`                                                       | a list of headings and `[heading, style]` pairs          |

¹ `project` when `ROOT` is the root of a drive or of the file system, which has no name. A character of the name that UTF-8 cannot write is taken as `?`, here and in every answer.

- A question is printed as `> <question> [<default>]: `, and the reply is read from stdin. An empty reply is the default. A reply that the check refuses, or that is no valid text, prints `* <message>` and the question again.
- A true or false default is shown as `Y/n` or `y/N`, and the reply is `y`, `yes`, `n` or `no` in any letter case. A list is shown joined with `, `, or as `none`, and typed with commas; `walk.split_patterns` reads the reply, so a pattern for a name with a comma has a `?` in its place.
- `sidecars` is asked only when `markdown` is true. `<n>` is the number of Markdown files next to the code: the sidecar docs of one `walk.walk`, with the suffix `.md`, the exclude patterns of the run and the docs folder as its `source_folder`, whose folder holds a project file. When `markdown` is false, `sidecars` is false.
- `theme` is asked after the index is built, because its default is `detect.suggested_theme(<pages>)`, where `<pages>` is the number of **API pages** that step 8.7 will write: those of `apidoc.pages.build_pages` with the index and the options of that step. The quickstart never sets `matlab_apidoc_separate`, so these are the pages by namespace or by folder. An answer from the answers file is taken as it is, whatever the size of the project.
- `napoleon_custom_sections` is asked after the index is built, and only when `Headings.sections` is not empty; else it is the empty list. The lines of `report.section_lines` come before the question, the default is shown as `Y/n`, and `n` gives the empty list.

**The answers file** is TOML with any of the twelve keys, in UTF-8 with or without a byte-order mark. A value is checked as a reply is. Two more keys are optional and are never asked: `search_path` and `off_path_folders`, the lists of `matlab_src_search_path` and `matlab_src_off_path_folders`. They are checked as `config` checks the settings, against the disk too. `search_path` takes the place of the detected one. A folder of `off_path_folders` is taken out of a detected search path. `exclude` is a list of texts, and a pair of `napoleon_custom_sections` is a list of two texts.

**Saving.** After the summary, unless `--quiet`: `> Save the answers to a file [y/N]: `, with yes as the default in a dry run. After a yes: `> File [<default>]: `, where the default is `FILE` of `--answers`, else `ROOT/scmd-quickstart.toml`. When that file exists and holds something else than what would be written, CRLF counted as LF and a byte-order mark as nothing, or is there and cannot be read, the command asks `> <file> exists; write it over? [y/N]: `, also for the file of `--answers`; no saves nothing. A folder is not asked about: `cannot write <file>: it is a folder.` ends the run with `EXIT_PROBLEMS`, as a file that cannot be written does. The file gets a comment line, `# Answers of scmd quickstart: --answers FILE reads them back.`, and the twelve keys in order, then the two lists if the answers file had them, as UTF-8 with LF; a list that is not empty has one item per line. Then `Saved the answers: --answers <path> reads them back.` is printed. The end of input at any of these prompts prints an empty line and saves nothing; the exit code stays 0.

### A run

Nothing is written before step 8. In step 8 the dependencies come first, so a failed `uv add` writes no docs file and no API page.

1. `ROOT` is made absolute and must be a folder.
2. The answers file, when one is given, is read and checked.
3. The docs folder must be below `ROOT` and not `ROOT` itself. It is in use when it exists, has no `conf.py`, and is a file or a folder with anything in it. Then the command prints `<docs> is in use: it has files but no conf.py.` and asks `> Sphinx source directory, relative to ROOT: ` until the reply is not empty, and checks that folder the same way; with `--quiet` it stops. A docs folder with a `conf.py` stops the run unless `--force` is given.
4. `write.git_state(ROOT)`.
5. `detect.facts(ROOT)`. When `GitState.submodules` of step 4 is not `None`, it takes the place of `Facts.submodules`: git reads `.gitmodules` as `conf.py` reads it at each build, where `quickstart.detect` reads it without git. In a uv project (below), a file of `write.OUTSIDE_FILES`, that is `pyproject.toml`, in `GitState.dirty` stops the run; a dry run prints `Would stop: <the error's text>` and goes on. Elsewhere `uv add` never runs, so nothing stops: a project that is no uv project, or a `pyproject.toml` that git does not track yet, as before the first commit. The root's `.gitignore` and `.gitattributes` do not stop it: the run does not touch them.
6. The questions up to `api_pages`, but for `theme`.
7. The settings of the project: `walk.ProjectSettings` with the root `ROOT`; the search path, from the answers file, else from `detect.search_path`; the off-path folders of the answers file; the exclude patterns `walk.DEFAULT_EXCLUDE`, then `Facts.submodules`, then the `exclude` answer, each through `walk.normalize_pattern`; the sidecar suffix `.md` when `sidecars` is true; the docs folder as its `source_folder`; the `matlab_version` answer; no encoding and no value of a file type, so those are the defaults.
8. Inside `command.count_warnings()`, with nothing suppressed:
   1. `index.build(settings, file_types)`, once. `index.warnings()` goes to `reporting.warn_all` with the default prefix.
   2. `apidoc.pages.build_pages` for the number of API pages, and the `theme` question; `detect.survey`, `detect.napoleon_headings` and the last question.
   3. `write.render` of a `write.Context` made from the answers, the facts and the defaults. `copyright` is the year and the author. `install` is `write.pip_lines` for the guide; an editable install, one from a `file:` address or one that is not `write.printable` is written there as `<distribution>>=<version>`, with `package_version.version()` without a local part (`+g<sha>`), so the guide names no folder of this machine and no address that a shell may change, and pip takes no older release, which cannot build the pages written here.
   4. The docs dependencies (below).
   5. `write.write_files(docs, files, dry_run=...)`.
   6. The lines for git, in the docs folder, which exists by then: `/_build/` in `<docs>/.gitignore`, also `/API/` when `api_pages` is `generate`, and `write.GITATTRIBUTES_LINE` (`/make.bat text eol=crlf`) in `<docs>/.gitattributes`. A line that starts with `/` matches beside its `.gitignore` or `.gitattributes` alone, so `/make.bat` names no other file of the project, so the lines cover the docs folder and nothing else, whatever the folder is called. Only the lines of `write.missing_lines` are taken, so a second run, or `--force` over the user's own lines, adds nothing twice. They are added with `write.append_lines`, also outside a git work tree, being files of the docs folder; a dry run only prints them. When `api_pages` is not `generate`, `write.remove_lines` takes `/API/` out of `<docs>/.gitignore` first, so that git sees the committed pages: an earlier run with `generate` wrote it, and `--force` would leave it. A dry run only says so, when the file holds the line.
   7. `apidoc.command.generate(index, file_types, ApidocOptions(group=<group>, page_size=<its default>), docs / write.API_DIR, force=<--force>, dry_run=<--dry-run>)`, with the options of step 8.2. The other options are the defaults of the config table, which is what the new `conf.py` says, so the pages are those `scmd apidoc` writes from it.
9. The report: `report.lines`. Then the summary line, and the question about saving.

**The docs dependencies.** `write.requirements(theme, markdown, Facts.install)` gives them, and `write.uv_commands` the commands.

| Case                                                     | What happens                                                                                                                     |
| -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| a uv project, in a git work tree, `uv` found, no dry run | each command is printed as `Running <command>` and run with `write.run_uv`; a status other than 0 ends the run                   |
| a uv project, in a dry run                               | `Would run:` and the commands; nothing is run                                                                                    |
| a uv project outside a git work tree                     | `Not in a git repository; run:` and the commands                                                                                 |
| a uv project whose `pyproject.toml` git does not track   | `git does not track <file>, so git restore could not undo uv add; run:` and the commands, `<file>` as in `GitState.untracked`    |
| a uv project, `uv` not found                             | `uv was not found; run:` and the commands                                                                                        |
| a uv project, the `uv` found first is a batch file       | `uv is a batch file here, not the program uv.exe that make.bat needs; install uv with its installer, then run:` and the commands |
| no uv project, `make` is `uv`                            | `Install the docs dependencies:`, then `uv init --bare` when there is no `pyproject.toml`, then the commands                     |
| no uv project, `make` is `plain`                         | `Install the docs dependencies:` and `write.install_lines`                                                                       |

A uv project here has `Facts.uv` and `Facts.pyproject`: `ROOT/pyproject.toml` is there. With `uv.lock` alone, `uv add` would look for a `pyproject.toml` above `ROOT` and edit that one, so the project counts as no uv project.

A command is printed as `write.shell` gives it, and every line below a header is indented by two spaces. When `write.printable(Facts.install)` is false, the command that installs the package from its folder or address is not printed, in any case of the table: its place has one line, ``Not printed: the command that installs matlabdomain from <from>, since a shell may change its $, %, `, " or !. Install it from there yourself.``. `<from>` is the folder of an editable install, in `/`, and else the requirement after its `@ `. In the first case of the table that command, the second of `write.uv_commands`, still runs, without a shell, and its line is `Running the command that installs matlabdomain from <from>`. It is a line of the output, not a warning: there is no `conf.py` yet to suppress one, and the exit code does not change. `uv add` runs only in a git work tree, on a `pyproject.toml` that git tracks, because step 5 has then shown that `ROOT/pyproject.toml` has no uncommitted change, so `git restore` undoes exactly what `uv add` changes there. `uv` is `write.uv_path()`, the one found first on `PATH`. A `.bat` or `.cmd` there (`write.batch_file`) is not run: Windows starts it through `cmd.exe`, which reads the `>` of `sphinx>=8.0` as a redirection, so `uv add` would get `sphinx`, and its output would go to a file of the working folder. The quickstart and the `make.bat` it writes take `uv` to be a program, `uv.exe` on Windows, as uv's installers put it on `PATH`, and handle a batch-file `uv` no further: the header says so, and the printed commands are for that program.

### What a run prints

On stdout, in this order, between the questions. `<docs>` is the docs folder relative to `ROOT`. Every path is printed with `/` on every system. A character that the encoding of stdout cannot hold is printed as an escape, such as `\u8cc7`.

| Line                                                                            | When                                                                                         |
| ------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| the lines of the docs dependencies                                              | step 8.4                                                                                     |
| `Creating file <docs>/<name>.`                                                  | each of `Written.created`, then                                                              |
| `Updating file <docs>/<name>.`                                                  | each of `Written.updated`                                                                    |
| `Would create file`, `Would update file`                                        | the same two in a dry run                                                                    |
| `Adding to <docs>/<file>: <line>`                                               | each line added to `<docs>/.gitignore` and `<docs>/.gitattributes`, after the files          |
| `Would add to <docs>/<file>: <line>`                                            | the same in a dry run                                                                        |
| `Removing from <docs>/.gitignore: /API/ (the API pages are committed)`          | before those, when the line goes; `Would remove from` in a dry run                           |
| `Removing file <docs>/API/<name>.`                                              | each of `Result.removed`, before the next line; `Would remove file` in a dry run             |
| `Writing <n> API page(s) in <docs>/API.`                                        | `<n>` pages of `Result.created` and `Result.updated`, when not 0; `Would write` in a dry run |
| the report                                                                      | always                                                                                       |
| `<mode><files> in <docs>, <pages>; <indexed> indexed, <warnings>, <seconds> s.` | last, once                                                                                   |

- `<mode>` is `Dry run: ` in a dry run, else empty.
- `<files>`, `<pages>`, `<indexed>` and `<warnings>` are `command.counted` of the files created and updated (`file`), of `Result.pages` (`API page`), of the files of the index (`file`) and of `WarningCount.count` (`warning`). A file that cannot be read is indexed.
- `<seconds>` is the time since the command line was read, with two decimals.

On stderr: the warnings, as `command.count_warnings` prints them, and an error line.

The exit codes are in the table of [Public interface](#public-interface).

## Invariants

**What a run writes and runs**

- A run writes only where it is pointed: below the docs folder, its `.gitignore` and `.gitattributes` among them; `ROOT/pyproject.toml`, through `uv add`; and the answers file the user names, written over only after a yes when it holds something else. It never touches `uv.lock`, the root's `.gitignore` and `.gitattributes`, the project's MATLAB code or its CI files, and never commits. So in a git work tree `git status` shows the docs folder, `pyproject.toml` after `uv add`, and the answers file.
- With `--dry-run` none of these is written or changed but the answers file, after the user's yes, and no program runs but the five `git` commands of `write.git_state`, which change nothing. The printed numbers are those of the run without it.
- A run that ends with `EXIT_USAGE` has written nothing and run no `uv`.
- Without `--force`, no file of the docs folder that exists is written over: the folder is new or empty. With `--force`, only the files of `write.DOCS_FILES` and the API pages are written, and the lines of step 8.6 that are missing are added to the docs folder's `.gitignore` and `.gitattributes`, also to ones the project wrote, and `/API/` is taken out of that `.gitignore` when the API pages are committed; any other file of the docs folder stays. The API pages are `generate`'s with `force`, so a page without the marker line is written over too, or renamed where only the case differs. A marked page that is no page any more is removed, with or without `--force`.
- User data is private: nothing that is detected or answered is sent anywhere. The package opens no connection; `uv add` is the only step that may, and it runs only in a uv project, in a git work tree, without `--dry-run`.

**What a run reads and asks**

- The index is built once per run, and `generate` gets that index. `walk.walk` runs at most once besides.
- With `--quiet`, nothing is read from stdin and nothing is asked.
- An answer is checked by the same rule whether it comes from the file or from a reply. A saved answers file, read back with `--quiet` and the same `-o`, gives the same run: the docs folder is no answer.

**What a run gives**

- After a run, `scmd apidoc DOCS --check` exits with 0.
- A warning never changes the exit code.
- `main` ends in no uncaught exception for a file of the project, a program that is missing or fails, or a file that cannot be written.
- Nothing printed holds a colour code or a backslash as a path separator; usage and help texts are argparse's, and tests that compare them set `NO_COLOR`.

**What the module holds**

- The module names no object type and no extension of a file type. `.md` is the Markdown suffix of `walk.SIDECAR_SUFFIXES`.
- A run loads no page code. The module keeps no state, and nothing here is recursive.

## Errors and warnings

Each error is one `<prog>: error: <message>` line on stderr, through `command.fail`.

| Condition                                               | Message                                                                                                                                                                        | Exit code |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------- |
| `ROOT` is no folder                                     | `ROOT '<ROOT>' is not a folder.`                                                                                                                                               | 2         |
| a folder above the docs folder, below `ROOT`, is a file | `-o <absolute docs folder>: <that file> is a file.`                                                                                                                            | 2         |
| the name of the docs folder is not valid UTF-8          | `-o <absolute docs folder>: the name of the folder is not valid UTF-8.`                                                                                                        | 2         |
| the docs folder cannot be listed                        | `cannot read <absolute docs folder> (<the system's message>).`                                                                                                                 | 2         |
| the answers file cannot be read                         | `--answers <FILE>: <the system's message>.`                                                                                                                                    | 2         |
| the answers file is a folder                            | `--answers <FILE>: it is a folder.`                                                                                                                                            | 2         |
| it is no TOML, not UTF-8, or nested too deep            | `--answers <FILE>: <Python's message>.`                                                                                                                                        | 2         |
| it has other keys                                       | `--answers <FILE>: unknown keys <keys>; the keys are <the twelve keys and the two lists>.`                                                                                     | 2         |
| a value of it is refused                                | `--answers <FILE>: <message of the check>`                                                                                                                                     | 2         |
| the file says `sidecars = true` and `markdown` is false | `sidecars = true needs markdown = true.`                                                                                                                                       | 2         |
| the docs folder is not below `ROOT`                     | `-o <absolute docs folder>: the Sphinx source directory must be inside ROOT.`                                                                                                  | 2         |
| the docs folder is in use, with `--quiet`               | `<docs> is in use: it has files but no conf.py. Choose another folder with -o.`                                                                                                | 2         |
| `<docs>/conf.py` exists, without `--force`              | `<docs>/conf.py exists, so nothing is written (--force rewrites the files scmd quickstart writes).`                                                                            | 2         |
| uncommitted changes                                     | `<files> has uncommitted changes: commit or stash them first, so that git status shows exactly the edits of scmd quickstart.`, with `have` for several files, joined with `, ` | 2         |
| a `path` of `.gitmodules` is no pattern                 | `.gitmodules: <message of walk.PatternError>`                                                                                                                                  | 2         |
| `config.table` raises `FileTypeError`                   | its text                                                                                                                                                                       | 2         |
| `uv add` exits with another status than 0               | `<command> failed:`, a line break and the program's output                                                                                                                     | 1         |
| a file cannot be written (`OSError`)                    | `cannot write <path> (<the system's message>).`                                                                                                                                | 1         |
| Ctrl+C, or the end of input at a question               | no error line: an empty line and `[Interrupted.]` on stdout                                                                                                                    | 1         |

The messages of the checks, printed after `--answers <FILE>: ` or after `* ` at a prompt:

| Answer                                         | Message                                                                                                                                                                                                                      |
| ---------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `markdown`, `sidecars`, `guide`                | `<key> must be true or false, not <repr>.`; at a prompt `Answer y or n.`                                                                                                                                                     |
| `group`, `make`, `api_pages`                   | `<key> must be '<a>' or '<b>', not <repr>.`                                                                                                                                                                                  |
| `project`, `author`, `theme`, `matlab_version` | `<key> must be a text, not <repr>.`                                                                                                                                                                                          |
| `matlab_version`                               | `matlab_version ` and `naming`'s message: `must look like 'R2026a' or 'R2025b'; got <repr>.`, `<version> is older than the oldest supported release R2024a.`, `<version> is newer than the newest supported release R2026b.` |
| `exclude`                                      | `exclude must be a list of glob patterns.`; `exclude: ` and the message of `walk.PatternError`                                                                                                                               |
| `search_path`, `off_path_folders`              | the messages of `config.folder_list` and `config.check_folders`, with the key in the place of the setting's name                                                                                                             |
| `napoleon_custom_sections`                     | `<key> must be a list, not <repr>.`; `<key> must be a list of headings and [heading, style] pairs, not <repr>.`                                                                                                              |

A stop before anything is written gives 2, and work that failed gives 1; an interrupted run gives 1, also before anything is written. After a failed `uv add` or a failed write, what was written before stays.

The module words no warning. It passes on, in this order: the warnings of the index stage (prefix `[sphinxcontrib-matlabdomain]`, each with its location) and those `generate` gives (prefix `[scmd apidoc]`). There is no `conf.py` yet, so nothing is suppressed, and the only `mat.config` warning is that of a folder of the answers file that does not exist.

## Scenarios

| Scenario     | What it shows of this module                                                                                                                                                                                                                                            | Status                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-QSTART-01 | `-q -a FILE` outside a git work tree: the `pip install` line, six `Creating file` lines, the two `Adding to` lines of the docs folder's git files, `Writing 3 API pages in docs/API.`, the report, the summary, exit code 0; eleven new files, all below `docs`.        | Changes: the `conf.py` and `make.bat` that are written (`write.md`), the step of the report about the strict build (`report.md`), and the `pip install` line of `BUILDING_DOCS.md`, which names the running version as the lowest (step 8.3). The exit code and the list of files are as pinned. Changes (PR 34): the lines for git go into `docs/.gitignore` and `docs/.gitattributes`, written after the files and also outside a git work tree, and the report gives the Windows commands (`report.md`). |
| CH-QSTART-02 | `-n`: the same with `Would` lines and `Dry run: `, and no file.                                                                                                                                                                                                         | Changes: the step of the report about the strict build (`report.md`). Changes (PR 34): `Would add to docs/.gitignore: /_build/` and `Would add to docs/.gitattributes: /make.bat text eol=crlf`, after the files, and the Windows commands of the report.                                                                                                                                                                                                                                                   |
| CH-QSTART-03 | A docs folder in use with `-q`: one error line, exit code 2. A `conf.py` without `-f`: one error line, exit code 2, nothing changed. With `-f`: `Updating file docs/index.rst.`, no line about API pages, `1 file in docs, 3 API pages`, and the user's own file stays. | Changes: the step of the report about the strict build (`report.md`). Changes (PR 34): no line for git, since the first run wrote them into the docs folder, and the Windows commands of the report.                                                                                                                                                                                                                                                                                                        |
| CH-QSTART-04 | Warnings on stderr, counted in the summary, exit code 0.                                                                                                                                                                                                                | Changes with CHF-45 (ready): the file that is no zip container gives one `mat.parse_error` of the index stage, with its location (CHF-22), before the two `[scmd apidoc]` warnings; the summary says `3 warnings`. The report changes as `report.md` says. `thing` stays in both the report and the warning (FT1-R8). Changes (PR 34): the git lines as in CH-QSTART-02, and the report's names (`report.md`).                                                                                              |
| CH-QSTART-05 | The folder that a run wrote builds with `-n` and no warning.                                                                                                                                                                                                            | As pinned.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| CH-QSTART-06 | Two files without read permission.                                                                                                                                                                                                                                      | Changes with CHF-45 and CHF-46 (ready): each gives the index stage's `mat.parse_error` (`... cannot be read (Permission denied); it is left out of folder listings and API pages.`), with its location, in place of one `[scmd apidoc]` warning for the `.m` file alone; the warning for `helper` follows; the summary says `3 warnings`. Changes (PR 34): as CH-QSTART-04.                                                                                                                                 |

No scenario covers a question and its replies, a saved answers file, a bad answers file, the docs folder asked for again, `-o`, uncommitted changes, a uv project, a failing `uv add`, the lines for git in a git work tree, a batch-file `uv`, an interrupt, the end of input at the save question, or a project with more than `detect.LARGE_PROJECT_PAGES` API pages. Unit tests cover them with replies queued for `input`, a temporary git repository and a made-up `uv`; one test runs `scmd apidoc --check` on the folder a run wrote.
