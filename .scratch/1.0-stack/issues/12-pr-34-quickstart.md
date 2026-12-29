# 12: PR 34: The quickstart on Windows, in git and with shared names

**What to build:** `scmd quickstart` prints commands that work in PowerShell and in `cmd.exe`, asks before it writes over a saved answers file, touches no git file outside the docs folder, and its report names the MATLAB names whose file depends on the order of the search path.

Blocked by: 07 (PR 29): it writes the search path, and the lookup says which file is chosen; 08 (PR 30) and 11 (PR 33): with them the last rules are in specs, which the ADR's sentence waits for.

In the stack it follows PR 33, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-34-quickstart`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** the rest of E38, E73 and E74 (PR 29 has the first part), E60 (F1), E61 (F2), E62 (F4), E63 (F6), E64 (F8), E65 (K3).

**Modules and their specs:** [`quickstart.command`](../../../sphinxcontrib/matlab/quickstart/command.md), [`quickstart.detect`](../../../sphinxcontrib/matlab/quickstart/detect.md), [`quickstart.report`](../../../sphinxcontrib/matlab/quickstart/report.md), [`quickstart.write`](../../../sphinxcontrib/matlab/quickstart/write.md) and the templates.

**What changes:**

- **The report's names (E38).** In place of the line "Duplicate MATLAB names", the report lists the names whose chosen file depends on the order of the search path: the name, the chosen file and the shadowed ones. A name whose files lie in one folder does not depend on it.
- **Windows commands (F1).** The report and `BUILDING_DOCS.md` print bare `make` and `set SPHINXOPTS=...` for Windows. PowerShell does not run a file of the current folder by its bare name. They say: `.\make.bat` in place of `make`, which works in `cmd.exe` as well; `set SPHINXOPTS=-n` for `cmd.exe` and `$env:SPHINXOPTS = "-n"` for PowerShell; then `clean` and `html` as two commands, since `make.bat` runs only its first target. The words are those of commit `80f77254` on the branch `1.0-pr-22-polish-for-1.0.0`, which changed `docs/user-guide/quickstart.rst`; `1.0-rc` does not have it, so that page changes here too.
- **New API pages.** `BUILDING_DOCS.md` says that an edit inside an existing file needs no new API pages. An edit that changes the object type of a file, or whether it is callable, does (R14).
- **Saving the answers (F2).** When the file exists and holds something else than what would be written, the command asks `<file> exists; write it over? [y/N]`, also for the file given with `--answers`. "No" saves nothing.
- **`_toml` (F4)** calls itself, and ADR 0002 says that code does not recurse. The values are one level deep, so it is written without the call. The spec stays.
- **A batch-file `uv` (F6).** When the `uv` found first on `PATH` is a `.bat` or `.cmd`, the quickstart does not run it and prints the commands, as when `uv` is not found: `cmd.exe` would read `>=` and `<` in an argument. That it does was read from the code and not run.
- **The `Makefile` (F8).** A test runs the rendered `Makefile` with GNU Make, without uv; the test of today puts a recorder in place of uv. It is skipped where `make` is missing. GNU Make on Windows is left out: Windows has `make.bat`, with a test of its own.
- **The git lines (K3).** Today `*.bat text eol=crlf` goes into the root `.gitattributes`, and a committed `build.bat` of the project shows as modified. The quickstart writes `<docs>/.gitignore` (`/_build/`, and `/API/` when the API pages are generated before each build) and `<docs>/.gitattributes` (`make.bat text eol=crlf`), and does not touch the root's two files. Outside the docs folder it then writes only `pyproject.toml`, through `uv add`, and the answers file when the user saves it.
- **The skill (E73).** The skill `setting-up-a-project` says all of this: the report's names, the Windows commands, the git lines in the docs folder, which files must have no uncommitted change.
- **ADR 0006 (E74)** loses the sentence that names `lookup-rules.md` and `search-path.md` of `.scratch/1.0-open-issues/`: the rules are in the specs now.

**Characterization snapshots that change:** CH-QSTART-01, 02, 03, 04 and 06: each prints the Windows commands and the git lines. CH-QSTART-04 and 06 have the line of duplicate names. The rendered files in `tests/quickstart_write/uv/` change too.

**Decisions it rests on:** [ticket 07](../../1.0-open-issues/issues/07-rows-f-and-g.md) (F1, F2, F4, F6, F8), [ticket 09](../../1.0-open-issues/issues/09-choices-frozen-at-1.0.md) (K3), [the search path](../../1.0-open-issues/search-path.md), sections 5 and 7, [ticket 11](../../1.0-open-issues/issues/11-adr-follow-matlab.md), "For the stack", [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md) (R10, R14).

**Acceptance criteria:**

- [ ] The Windows job runs the printed commands, the ones for `cmd.exe` in `cmd.exe` and the ones for PowerShell in PowerShell.
- [ ] A test of the Windows job shows what `cmd.exe` does to `sphinx>=8.0` as an argument of a batch file, and another that a `uv.cmd` first on `PATH` is not run and the commands are printed.
- [ ] After `scmd quickstart` in a git repository with a committed `build.bat` with CRLF line ends, `git status` shows only the docs folder, and `pyproject.toml` in a uv project. `_build/` and, when generated, `API/` are ignored.
- [ ] A project whose root `.gitignore` and `.gitattributes` have uncommitted changes is not stopped for them.
- [ ] A dry run followed by "yes" to saving never writes over a file with other content without the new question.
- [ ] The report's names agree with the lookup: for each, changing the order in `conf.py` changes the file that the name finds.
- [ ] `git grep -n "1.0-open-issues"` finds nothing in `.agents/`, the package, the tests and the docs. For each section of the two files, the PR names the spec that holds it.
- [ ] `docs/user-guide/quickstart.rst` says what is written where, and what is asked.

For every PR of the stack:

- [ ] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [ ] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [ ] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [ ] A difference from MATLAB that this PR adds is on the page "Where matlabdomain differs from MATLAB", with its reason.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-29: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/428.
- 2026-12-28: branch `1.0-pr-34-quickstart`, from PR 33 (#427), which waits for its agent review. No PR merged since PR 33 started, so no ticket changes its status. PRs 31 and 33 had no thread, so `lessons.md` gets only a note.
- E74 was done in PR 29 (commit `68c0b0a1`): ADR 0006 names no file of `.scratch/1.0-open-issues/`, and `git grep -n "1.0-open-issues"` finds nothing in `.agents/`, the package, the tests and the docs.
- 2026-12-28: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/428, from `1.0-pr-34-quickstart` into `1.0-pr-33-checks`.
- 2026-12-28, built. What came out differently than the ticket says, or what it left open, for the maintainer to check:
  - **The git files of the docs folder are written outside a git work tree too.** The ticket says where the lines go, not whether they are only printed outside a work tree, as the root's lines were. Being files of the docs folder, the run writes them always (a dry run prints them), so `BUILDING_DOCS.md` can list them in its layout. They are added after the files of the docs folder, which must exist first, so the printed order changes.
  - **`SPHINXOPTS` is cleared after each Windows build.** The words of `80f77254` set it and leave it; in one shell, `-n -W` of the strict build then made the next printed step, `.\make.bat matlab-api-check`, fail on the warnings of the audit (seen with `make` on Linux). The report, `BUILDING_DOCS.md`, the guide and the skill add `set SPHINXOPTS=` or `Remove-Item Env:SPHINXOPTS`.
  - **The `cmd.exe` lines of the two builds run `.\make.bat` with `call`** (since `504ccbe9`, after the agent review). A batch file goes on after another batch file only with `call`, and `call` also works typed at the prompt. The test runs those lines as printed, in a batch file; it adds `call` only to the `On Windows:` lines of one target, which PowerShell shares. The PowerShell commands run as printed, in Windows PowerShell and in `pwsh`.
  - **The report's names are those of listed files, in their own letter case.** A name counts when its listed files lie in two or more folders of the search path, as `NameTable.place` places them. A file that cannot be read, which is not listed, and a name in another letter case, which help text matches, are not in the list, though the lookup can find them; `detect.md` says so. Each listed name does change its file with the order.
  - **The question before writing over the answers file** takes CRLF as LF and a byte-order mark as nothing, so a committed file in a Windows checkout, or one that Windows PowerShell 5.1 wrote, with the same answers is not asked about. The mark was the maintainer's answer to the question of round 1 (contract pass).
  - **Changed after the review, at the maintainer's word:** after `-f` from `api_pages = "generate"` to `"commit"`, the run takes `/API/` out of `<docs>/.gitignore`, which kept it before (lines were only added). See the comment of 2026-12-29 below.
  - **The quickstart gauntlet** gives 6 problems on this system, all in the projects above 1,000 files, whose suggested theme `shibuya` is no dependency of the dev environment; with `uv run --with shibuya` those six pass. The quickstart writes `shibuya` into the dependencies it prints, so a user who installs them is not affected.
- 2026-12-28, after rounds 1 and 2 of the agent review. What came out differently than the ticket says:
  - **The line of `<docs>/.gitattributes` is `/make.bat text eol=crlf`, with a `/`** (`62b1276d`). Without it the line covers every `make.bat` below the docs folder; with it, only the docs folder's own.
  - **The `uv add` line printed for a batch-file `uv` is for `cmd.exe`** (`94a5b814`). Its header says to type it there: PowerShell drops the quotes of `"sphinx>=8.0"` when it starts a batch file. No PowerShell form is printed, since no test here could run one.
- 2026-12-29, after the agent review closed, three changes the maintainer asked for, from its list "Not from this PR":
  - **`pyproject.toml` stops the run only in a uv project, and only when git tracks it** (`57e19a78`). Elsewhere `uv add` never runs. One that git does not track yet, as before the first commit, gets the `uv add` commands printed, since `git restore` could not undo them. `GitState` has `untracked` for it.
  - **`--answers <folder>`** ends with `--answers <folder>: it is a folder.` (`f21ff579`).
  - **`BUILDING_DOCS.md`, with committed API pages,** says to run `make apidoc` after a new folder or another order of `matlab_src_search_path` (`be0ad96b`).
  - **`/API/` goes with committed pages** (`b9a5edf8`): after `-f` from `generate` to `commit`, the run takes `/API/` out of `<docs>/.gitignore` and says `Removing from <docs>/.gitignore: /API/ (the API pages are committed)`; `write.remove_lines` does it.
  - **`make.bat` runs `pushd "%~dp0"`, in quotes**, so that it works in a folder whose name has an `&`, as a OneDrive folder named after an organization may. Sphinx's own `make.bat` has the line without quotes. The Windows test of `make.bat` runs it from another folder, also in a folder named `OneDrive - A & B & C`.
