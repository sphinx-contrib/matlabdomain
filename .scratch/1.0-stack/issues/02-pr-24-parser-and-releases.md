# 02: PR 24: The parser and the MATLAB releases

**What to build:** The docs of a project for R2026b are right without a setting: R2026b is a supported release and the default, and a later release is refused with a clear error. A class with a dotted abstract method signature reads without a warning, a member with `Access = {}` is private as in MATLAB, and the known issues name the one parser defect that is left. The maintainer gets a script to run in MATLAB on Windows, whose output two later PRs need.

Blocked by: 01 (PR 23): its baseline is from before the parser changes.

In the stack it follows PR 23, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-24-parser-and-releases`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E10 (A6, CHF-70), E11 (J10), E12 (P4), E13 (P4), E54 (J9).

**Modules and their specs:** [`naming`](../../../sphinxcontrib/matlab/naming.md), [`config`](../../../sphinxcontrib/matlab/config.md), [`model`](../../../sphinxcontrib/matlab/model.md), [`walk`](../../../sphinxcontrib/matlab/walk.md), [`quickstart.detect`](../../../sphinxcontrib/matlab/quickstart/detect.md), [`quickstart.command`](../../../sphinxcontrib/matlab/quickstart/command.md). The parser's module does not change; its pin does.

**Facts:**

- **tree-sitter-matlab 1.3.5** (2026-12-17) reads `r = pkg.Conv(o)` in `methods (Abstract)`. The pin 1.3.4 is in `pyproject.toml`, `uv.lock`, the pyright hook of `.pre-commit-config.yaml` and `docs/CHANGES.rst`. Two more results change, both accepted: `blockCommentIncomplete.m` warns "has a syntax error at line 3", as MATLAB gives `MATLAB:m_unterminated_block_comment`; and the broken line `A double @@ = 1` loses its type `double`.
- CHF-70 is done with it: the rows `BROKEN` and `BROKEN_OBJECTS` of `tests/test_m_parser.py`, the entry `known-issue-chf-70`, and the `Status:` of the issue. `tests/test_documentation.py` compares entries and issues, so they change in one commit.
- **The tab.** tree-sitter-matlab 1.3.4 and 1.3.5 read a tab after a command's name (`edit<tab>f.m`) as a syntax error, so a valid file gets `mat.invalid_matlab`. MATLAB runs it. A space in place of the tab avoids it. There is no workaround in the package.
- **Supported releases** are R2024a to R2026b. `naming.DEFAULT_VERSION` is R2026a today, and `MatlabVersion.parse` refuses only a release before R2024a. The assessment of R2026b is done: `namelengthmax` is 2048, apps are named as class files are, the path order decides between a class folder and a file, and `help` makes syntax lines from `arguments` blocks. The tool models none of these as new in R2026b.
- `quickstart.detect` takes the release that a project names most often. It has a rule for one older than the oldest supported release, and needs the mirror of it: a later one gives the newest supported release, with a note that names it. Its spec promises a version that `MatlabVersion.parse` accepts.
- **`Access = {}`** makes a member private in MATLAB (run in R2024b and R2026b). `model.access` gives the level `list` without classes. An `Access` value that MATLAB refuses goes on counting as public.
- **`mat.invalid_matlab`** is documented with one cause, NUL bytes. It has more: a syntax error, a class named unlike its file, a first line of code that disagrees with the whole text, and what else the code gives it for.

**Characterization snapshots that change:** CH-CLASSIFY-01 (the unclosed block comment). The 26 snapshot files that name R2026a, mostly in "not callable in MATLAB R2026a": CH-ANCHORS-08, CH-APICHECK-02 and 03, CH-APIDOC-01 and 02, CH-CLASS-06, CH-CONFIG-06, CH-FAULT-01 and 08, CH-NAMES-04, 06, 08 and 10, CH-QSTART-04 and 06, CH-REFS-07. A scenario that sets R2026a on purpose (CH-NAMES-10) keeps it.

**Decisions it rests on:** [ticket 04](../../1.0-open-issues/issues/04-rows-a-and-b.md) (A6, P4), [ticket 08](../../1.0-open-issues/issues/08-rows-h-i-and-j.md) (J9, J10), [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md) (R6, R7, R14), [ticket 12](../../1.0-open-issues/issues/12-draw-the-stack.md) (the run on Windows), [ADR 0006](../../../.agents/adr/0006-follow-matlab.md), "Which MATLAB", [tree-sitter-matlab 02](../../tree-sitter-matlab/issues/02-tab-after-a-command-name.md).

**Acceptance criteria:**

- [ ] tree-sitter-matlab is pinned to 1.3.5 in every place that names the pin. The dotted abstract signature gives no warning and its method is documented. CHF-70 is `done`, and its entry is gone.
- [ ] `docs/reference/known-issues.rst` has the entry `known-issue-tree-sitter-matlab-02`: what the user sees, and to write a space. The issue has `Known issue: yes` in the same commit.
- [ ] For the maintainer: the report upstream, drafted in the issue, is posted by the maintainer or with their word, and the entry links it.
- [ ] `matlab_version` defaults to R2026b and takes R2024a to R2026b. `R2027a` is refused as a release before R2024a is, with a text that names the newest supported release.
- [ ] A project whose files name a later release gets R2026b from `scmd quickstart`, and the report says why.
- [ ] A property or method with `Access = {}` has the access level `private`, so it is shown and left out as other private members are. The row `empty-cell` of `tests/test_model.py` says so.
- [ ] `docs/reference/warnings.rst` lists every cause of `mat.invalid_matlab`, checked against the places in the code that give it.
- [ ] `tests/matlab_runs/` exists (E14: the recorded runs outlast `.scratch/`; each PR moves the ones it rests on), with a short README: what a recorded run holds (the example, the release, what MATLAB printed) and how to run a script again. This PR moves there from `1.0-open-issues/sources/` the runs it rests on: `matlab-checks-4.md`, `matlab-checks-8.md`, and `matlab-checks-10.md` with `release_claims.m`.
- [ ] It also brings there a MATLAB script for Windows that writes its own record: which encoding MATLAB reads a file in that is not UTF-8, the order of the folders that `genpath` gives, and what letter case does (a folder of the path and a file name, each written in another case).
- [ ] For the maintainer: the script is run in MATLAB on Windows, and its output is committed to `tests/matlab_runs/` before PR 25 starts. PR 25 needs the encoding, PR 29 the other two. macOS is stated as not run.
- [ ] No spec this PR touches calls a decided question "Open": in `model.md` the notes on CHF-10 and CHF-38, in `naming.md` those on CHF-11 and CHF-19. The issues CHF-11 and CHF-38 are `wontfix`, as decided (triage A2 and A4).

For every PR of the stack:

- [ ] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [ ] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [ ] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-23: work is on the branch `1.0-pr-24-parser-and-releases`, from `1.0-pr-23-ground-work` ([#411](https://github.com/sphinx-contrib/matlabdomain/pull/411)). PR 23 had no finding of the agent review when this one started; its contract pass was still running.
- 2026-12-23: "its method is documented" is read as: the class is read without an error, and its other methods are documented. `pkg.Conv` itself is a declaration and no member, as CHF-70 and decision 25 have it.
- 2026-12-23: `GetAccess = {}` and `ListenAccess = {}` are private too, run in R2024b and R2026b (`tests/matlab_runs/matlab-checks-8.md`, section 1).
- 2026-12-23: the script for Windows is `tests/matlab_runs/windows_checks.m`. Its run on Linux, `linux-R2026b.md`, shows that MATLAB guesses the encoding of a file that is not UTF-8 from its bytes, so "ISO-8859-1 on Linux" is not the whole rule. Nothing changes for it here; [ticket 03](03-pr-25-reading-a-file.md) has the note.
- 2026-12-23: the specs edited here are edited in place, as the stack's spec says, so no spec is rewritten or measured.
- 2026-12-23: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/412, from `1.0-pr-24-parser-and-releases` into `1.0-pr-23-ground-work`.
- 2026-12-23: the gauntlet at `a35bbdb4`: 0 problems, and all 15 projects are identical to the baseline.
- 2026-12-24: the gauntlet at `bf04c371` on Windows: 0 problems, all 15
  projects pass, and every `-j` build is identical to its serial build. The
  first Windows baseline is `test_slow/gauntlet/summaries/windows.json`. Its
  HTML counts and bytes differ from the Linux baseline, as expected for
  platform-specific output paths and file-system behavior; Windows also uses
  its ANSI code page for files that are not valid UTF-8.
- 2026-12-24: the Windows gauntlet at `2329869e`: 0 problems and all 15
  projects pass. Fourteen projects are identical to the first Windows baseline.
  Fieldtrip has 19 more `property-description` findings, in
  `ft_plot_mesh_interactive.m`, and 584 fewer HTML bytes in both `conf` and
  `all`, from removing help that is not for those properties. The Windows
  baseline now holds this result.
- 2026-12-24: the R2026b Update 4 run on Windows is
  `tests/matlab_runs/windows-R2026b.md`. Invalid UTF-8 is decoded by the
  Windows ANSI code page (1252 on this system); `genpath` returns folders in
  `dir()`/character-code order, not case-folded order; the file system folds
  path and file case, but MATLAB requires the declaration's case in code. For
  two files whose names differ only by case, exact case selects one in either
  path order, while an all-caps third spelling fails and `which -all` follows
  path order.
- 2026-12-23: a fresh agent reviewed the diff. Fixed: the script for Windows had no file that mixes the bytes on which the guess turns, did not record the locale, and could let a short user folder through; the conclusion on the encoding was too simple; the flag `read-only` did not read an empty access list as private.
- 2026-12-23: the parser's module does change, for the agent review: tree-sitter-matlab reads a `%{` after code as the start of a block comment, and 1.3.5 also reports it as not closed. MATLAB reads a comment to the end of the line (`tests/matlab_runs/matlab-checks-11.md`), so the parser keeps such a `%{` from the grammar.
- 2026-12-24: a member with anything before it on its line has no help text, as in MATLAB (`tests/matlab_runs/matlab-checks-15.md`). The gauntlet on Linux: 0 problems, and 14 of 15 projects are identical to the baseline. In fieldtrip, 19 properties of `ft_plot_mesh_interactive.m` lose the comment above their line (`tri; pos; time;`), which `help` in R2026b and R2024b gives to the first property alone. The Windows run shows the same difference, and the Windows baseline now holds it.
- 2026-12-24: the text of a comment goes on to the LF, as in MATLAB (`tests/matlab_runs/matlab-checks-16.md`), so a form feed or a vertical tab no longer splits a block or cuts a comment short. The gauntlet on Linux: 0 problems, and all 15 projects are identical to the run before this change.
- 2026-12-24: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/412.
