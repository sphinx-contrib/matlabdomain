# 03: PR 25: Reading a file: its encoding and its classification

**What to build:** matlabdomain reads each `.m` file as MATLAB does. A UTF-8 file is never shown as mojibake, whatever encoding is set for the others. A script whose local functions come first is documented as a script, a help-only file beside a P-file as a function, and `startup.m` is an ordinary function in a namespace and no function in a plain folder.

Blocked by: 02 (PR 24): the run in MATLAB on Windows, which says what the default encoding is there.

In the stack it follows PR 24, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-25-reading-a-file`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E51 (B2), E27 (P2).

**Modules and their specs:** [`file_text`](../../../sphinxcontrib/matlab/file_text.md), [`config`](../../../sphinxcontrib/matlab/config.md), [`filetype`](../../../sphinxcontrib/matlab/filetype.md), [`filetypes.m.file_type`](../../../sphinxcontrib/matlab/filetypes/m/file_type.md), [`filetypes.m.parser`](../../../sphinxcontrib/matlab/filetypes/m/parser.md), [`index`](../../../sphinxcontrib/matlab/index.md), [`resolution`](../../../sphinxcontrib/matlab/resolution.md). Text only: [`sidecars`](../../../sphinxcontrib/matlab/sidecars.md), [`apidoc.command`](../../../sphinxcontrib/matlab/apidoc/command.md).

**The encoding (E51):**

- `matlab_src_fallback_encoding` replaces `matlab_src_encoding`. A byte-order mark decides first; a file that is valid UTF-8 is read as UTF-8; any other file is read in the fallback encoding. With `None`, the default, that is what MATLAB uses on the build machine: ISO-8859-1 on Linux (run in R2024a to R2026b), and on Windows what the run of PR 24 shows.
- `matlab_src_encoding` was in 0.x from 0.10.0. It is a removed name whose error says to use `matlab_src_fallback_encoding`.
- The two `mat.encoding` texts must stay true: "decoded as ... like MATLAB" holds only with `None`. The row in `docs/reference/warnings.rst` names the new setting.

**The classification (E27):** from the first line of code, and for a file that starts with `function` or `classdef` also from what the whole text parses as:

| The file                                                                         | Classification                                                                              |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| the first line of code starts with `function`                                    | function                                                                                    |
| it starts with `classdef`                                                        | class                                                                                       |
| any other first line of code                                                     | script                                                                                      |
| local functions first, then code at the top level after them                     | script, as MATLAB runs it (run in R2024a to R2026b)                                         |
| a help-only file with a MEX file or a P-file (`.p`) of the same name beside it   | function: that file's documentation                                                         |
| a help-only file without either                                                  | script                                                                                      |
| an empty file                                                                    | script, with `mat.empty_code_file`                                                          |
| the first line of code says one object type and the whole text parses as another | none: one `mat.invalid_matlab`; an auto directive documents it as an object without content |
| a syntax error elsewhere                                                         | the type of the first line, documented as far as it could be read                           |

- A file that fits both the row on local functions and the row on another type is a script. Its help text is the comment block at its top; without one it has none.
- The index asks the parser only for a file that starts with `function` or `classdef`, and skips one whose type the parse cannot change, such as a function file with no line of code after an `end`. A sketch of the skip took 1.1 s for matpower, 0.5 s for Psychtoolbox-3 and 2.0 s for fieldtrip; parsing every such file of matpower took 16.5 s. The classification is kept between builds. `index.md` and `file_type.md` say today that the index never parses.
- A `.p` file alone is not documented. Beside a `.m` file with code, the `.m` file is documented as usual.

**Files MATLAB reads by name**, compared with their case:

- `startup.m`, `finish.m`, `pathdef.m`, `matlabrc.m`, `slblocks.m`, `sl_customization.m` and `rtwmakecfg.m` in a plain folder only; `Contents.m` in a plain folder and in a namespace folder.
- There they are in the index and found by path reference only, never by MATLAB name. apidoc does not list them, nor does a folder listing unless the page names them by their file name (`:members: Contents.m`; today `Contents` does it), and they are never warned about.
- Anywhere else they are ordinary files: `+pkg/startup.m` is the function `pkg.startup`, `@C/finish.m` and `@C/Contents.m` are methods, `contents.m` and `Startup.m` are ordinary files. Today the code compares without case, in every place, and does not know `startup` and `finish`.

**Characterization snapshots that change:** CH-CONFIG-11 (the setting), CH-CLASSIFY-04 (`function = 1;` gets no classification). Likely: CH-CLASSIFY-05 and 06, CH-FAULT-01 and 04 (`mat.encoding`), CH-NAMES-11, CH-NSPACE-06 and CH-APICHECK-03 (`Contents.m` and the other names).

**Decisions it rests on:** [the lookup rules](../../1.0-open-issues/lookup-rules.md), sections 3 and 4; [ticket 04](../../1.0-open-issues/issues/04-rows-a-and-b.md) (B2); [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md) (R4).

**Acceptance criteria:**

- [ ] With `matlab_src_fallback_encoding = "latin-1"`, a UTF-8 file and a Latin-1 file of one project are both shown right.
- [ ] `matlab_src_encoding` in `conf.py` stops the build with an error that names `matlab_src_fallback_encoding`. No text in the README, the docs, the specs or the skill `setting-up-a-project` advises the old name.
- [ ] The default on Windows is what the recorded run of PR 24 shows, and a test of the Windows job names that run.
- [ ] Each row of the table above has a test. The rows on local functions and help-only files name their recorded run. No run of an empty file is recorded yet; this PR records one.
- [ ] A script whose local functions come first has the comment block at its top as help text, or none, never that of a local function.
- [ ] The files read by name behave as above in each place: a plain folder, a namespace, a class folder, another letter case.
- [ ] The time that the index takes on the largest projects of the gauntlet is in the PR, before and after, and a build that changes no file classifies nothing again.
- [ ] `docs/user-guide/auto-directives.rst` and `docs/reference/warnings.rst` say what is a script, a function and an object without content.
- [ ] CHF-06 (`wontfix` until now) is `done`: its mojibake is gone.
- [ ] `matlab-checks-3.md` moves to `tests/matlab_runs/`. The runs that only a review holds are taken out of it and recorded there too: from `lookup-rules-review.md`, E1 and E2, help-only files beside a P-file and a MEX file, and `startup`, `finish` and `Contents` by place and letter case; from `lookup-rules-review-4.md`, the help of a script whose local functions come first.
- [ ] No spec this PR touches calls a decided question "Open": in `filetypes/m/parser.md` CHF-10, in `filetypes/m/file_type.md` CHF-10 and CHF-11, in `index.md` CHF-11 and CHF-19, in `resolution.md` CHF-19.

For every PR of the stack:

- [ ] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [ ] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [ ] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-23, from PR 24: "ISO-8859-1 on Linux", in the facts above, `file_text.py` and the docs, is only part of what MATLAB does. MATLAB guesses the encoding of a file that is not valid UTF-8 from its bytes, and `0xE9`, the only one tried here, is `é` in windows-1252 and in ISO-8859-1. With the locale `en_US.UTF-8`, a file with `0x93` and `0x94` is read as windows-1252 (`“”`), and one that also has `0xE9` as ISO-8859-1 (U+0093, U+0094). With the locale `C` such bytes are U+FFFD in some files. So there is no single codec that reads as MATLAB does: [the record](../../../tests/matlab_runs/linux-R2026b.md), section 1, the same in R2026b and R2024b. What `None` means on Linux needs a decision, and so does the text "like MATLAB".
- 2026-12-23, from PR 24: on a Windows system whose ANSI code page is 1252, the run cannot tell "the ANSI code page" from "always windows-1252". The record says which code page it was made with.
- 2026-12-23: branch `1.0-pr-25-reading-a-file`, from PR 24. Only planning files are changed; the package is not. The ticket cannot be built as written: the run in MATLAB on Windows that it is blocked by is not recorded, and what `None` means on Linux is not decided.
- 2026-12-23, a further run on Linux (R2026b Update 4 and R2024b Update 10, the same in both, locale `en_US.UTF-8`): nine function files, each with one sentence saved as windows-1252, in its help and in a text of its code. MATLAB read all nine as ISO-8859-1, so curly quotes and dashes became control characters (U+0080 to U+009F). The sentences: German, French and Spanish with accents and curly quotes or dashes; English with `ï` and `’`; English with `“ ” –` and no accented letter; signs (`°`, `±`, `µ`) with a dash; `ß` with `…`; German without any curly sign. The windows-1252 results of PR 24's record are all from lines of a few bytes. So the letters from 0xC0 up do not decide it, as that record may suggest, and ISO-8859-1 is what these sentences get. The rule MATLAB guesses by is not known.
- 2026-12-24: the run in MATLAB on Windows is recorded: [windows-R2026b.md](../../../tests/matlab_runs/windows-R2026b.md), R2026b Update 4, section 1. MATLAB read each file there that is not valid UTF-8 and has no byte-order mark in the ANSI code page of the system, 1252, also those that mix a curly quote or a euro sign with a letter from 0xC0 up, which it read as ISO-8859-1 on Linux. That is what the default does on Windows today (`mbcs` in `file_text.py`). The run cannot tell the ANSI code page from a fixed windows-1252. This PR is no longer blocked by PR 24, which is merged. What `None` means on Linux is still the maintainer's to decide.
- 2026-12-24, decided by the maintainer: on Linux `None` means ISO-8859-1, always; on Windows it means the system's ANSI code page, as before. The texts say "ISO-8859-1, which MATLAB mostly uses" in place of "like MATLAB". The very short files that MATLAB on Linux reads as windows-1252 are a deviation, listed in the ticket of PR 26, which brings the page of deviations. The docs of the setting and of `mat.encoding` name the fix for curly quotes or dashes that are missing, `matlab_src_fallback_encoding = "windows-1252"`, and say that such a file can look right in a build on Windows and not on Linux.
- 2026-12-24: the runs of an empty file, of local functions that come first, of help-only files beside a P-file or a MEX file and of the files read by name are recorded in [matlab-checks-17.md](../../../tests/matlab_runs/matlab-checks-17.md), R2026b Update 4 and R2024b Update 10, the same in both.
- 2026-12-24, how two rows of the table were read. "Parses as another": a file has no classification when it starts with `function` or `classdef` and declares neither, such as `function = 1;`. A `classdef` without its `end`, or with a broken header, does declare a class; it stays one, with the syntax-error warning, as the last row says. "Never warned about": a file read by name gives no `mat.encoding` either.
- 2026-12-24, decided by the maintainer: a file that starts with `function` and has code outside its functions stays a function when one of them has the name of the file, with one `mat.invalid_matlab` that names the cause. MATLAB does not run such a file (`LocalFunctionNameSameAsFileName`, section 7 of [matlab-checks-17.md](../../../tests/matlab_runs/matlab-checks-17.md)), so the reason of the row on local functions, "as MATLAB runs it", does not hold for it.
- 2026-12-24: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/413.
