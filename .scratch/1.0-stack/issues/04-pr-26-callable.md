# 04: PR 26: Callable: what MATLAB can call, and the page of deviations

**What to build:** A file that MATLAB cannot call gets one warning that says why, and is treated the same everywhere: a page can document it by its path, and nothing else lists or checks it. The docs have a page "Where matlabdomain differs from MATLAB", with a reason for each difference.

Blocked by: 02 (PR 24): R2026b in the texts of `mat.not_callable`, and its deviation; 03 (PR 25): the keyword rule needs the classification.

In the stack it follows PR 25, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-26-callable`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E24 (P2), E25 (ticket 17), E26 (ticket 20), E70 (P6).

**Modules and their specs:** [`naming`](../../../sphinxcontrib/matlab/naming.md), [`filetype`](../../../sphinxcontrib/matlab/filetype.md), [`filetypes.m.file_type`](../../../sphinxcontrib/matlab/filetypes/m/file_type.md), [`filetypes.mlapp`](../../../sphinxcontrib/matlab/filetypes/mlapp.md), [`folder_documenters`](../../../sphinxcontrib/matlab/folder_documenters.md), [`apidoc.pages`](../../../sphinxcontrib/matlab/apidoc/pages.md), [`api_check.builder`](../../../sphinxcontrib/matlab/api_check/builder.md) (likely), [`quickstart.report`](../../../sphinxcontrib/matlab/quickstart/report.md).

**The rules.** A file's name, its place and its classification decide, never whether its code is valid. Each file type answers through the file-type contract; an app follows the rules of a class file in every case.

1. The stem matches `^[A-Za-z][A-Za-z0-9_]{0,N-1}$`, where `N` is 63 before R2025a and 2048 from R2025a. The names of `+` and `@` folders follow the same rule, and a file below a folder that breaks it is not callable.
2. A stem that is a keyword is callable as a script or a function directly in a namespace folder (`+a/for.m` is `a.for`), and as a script, a function or a method file directly in a class folder (`@C/end.m`, `@C/for.m`). Every other file with a keyword name is not callable: at the top level, in a private folder, and every class. Whether the code declares the keyword plays no part. (Changed on 2026-12-24, see the comments.)
3. A keyword as the first namespace of a run (`+for/g.m`) makes every file below it not callable. Later in the run it is a normal namespace (`+a/+for/g.m` is `a.for.g`). A class folder `@for/` is not callable.
4. The placement rules stay: a `+` or `@` folder inside a class folder, a class in a plain subfolder of a class folder, a class in `@C` whose name is not `C`, and from R2026a a function or script in a plain subfolder of a class folder.
5. A function or script in a `private/` folder has its stem as its name for the code of the parent folder. A class or an app in a private folder is not callable, with a reason of its own: MATLAB allows no class in a private folder.
6. A function or script in a private folder below a plain subfolder of a class folder (`@C/sub/private/y.m`) has its name before R2026a, and none from R2026a, as the files of the subfolder itself. Today it has none at any version: `naming._private_name` loses its check for a plain folder below a class folder.

7. A file of a `+`, `@` or private folder in a private folder (`private/@Y/Y.m`, `private/+q/f.m`, `private/private/z.m`) is not callable, with a reason of its own. An ordinary folder in between starts afresh. (Added on 2026-12-24, see the comments.)

**What a not-callable file gets:**

- One `mat.not_callable` in every Sphinx build, with the reason, below `private/` too. A function or script that the code of the folder above can call gets none for being private. (Changed on 2026-12-24, see the comments.)
- It stays in the index and is documented by its path reference, with an auto directive or by hand. It shadows no other file.
- apidoc writes no entry or page for it, with `matlab_apidoc_private` either. A folder listing leaves it out unless the page names it. The API check does not check it. The quickstart report counts it on one line, "Not callable (N)".
- `matlab_src_exclude_patterns` silences it. No setting keeps the file and hides its warning.

**The page of deviations (E70)** starts here, with every deviation that is true by now:

- a keyword-named script, or a function named `end`, at the top level is not callable, though `feval('while')` runs it; in a `+` or `@` folder `+pkg/if.m` that declares `if` is `pkg.if`, though MATLAB cannot parse it;
- a script directly in a class folder has the name `C.x`; MATLAB lists it among the methods and refuses to run it;
- an `@` folder without a `classdef` (an old-style class) is no class: its files are documented as functions with dotted names;
- a script whose local functions come first, without a comment block at its top, has no help text; `help` shows that of its first local function, a bug of MATLAB;
- a converter method whose name holds a dot (`pkg.Conv`) is no member of its class;
- `help` in R2026b prints syntax lines from `arguments` blocks; a page does not;
- `what` lists files whose names are not callable; the tool warns about them and leaves them out of apidoc;
- a page whose current folder is a folder finds the files of its `private/` folder by MATLAB name; MATLAB's command line does not;
- a help-only `.m` beside a `.p` file is documented as a function, also when the P-code is a class or a script;
- a file MATLAB reads by name is found by path reference only; MATLAB also runs it by its name (`startup`);
- a method in a method file has the MATLAB name `C.run`; MATLAB calls it `run`, dispatched on its first argument;
- a method in a P-file or MEX file of a class folder, with no `.m` file, is not listed among the class's members;
- a class or an app directly in a `private/` folder shadows nothing; MATLAB stops at it with an error;
- an app whose class has another name than its file gets no warning, since an app's code is not read; MATLAB refuses to run it;
- from R2026a a function or script in a subfolder of a class folder is not callable, wherever the subfolder is; MATLAB still runs some, such as `@C/+q/x/f.m`;
- a file that is not valid UTF-8 is read as ISO-8859-1 on Linux and macOS, always. MATLAB on Linux guesses from the bytes, and reads some very short files as windows-1252: a file with `0x93` and `0x94` alone shows curly quotes there, and control characters on a page (`tests/matlab_runs/linux-R2026b.md`, section 1). The rule it guesses by is not known, and it reads whole sentences as ISO-8859-1. What to do: save the file as UTF-8, or set `matlab_src_fallback_encoding = "windows-1252"`. From PR 25;
- a function or class below a line that starts with `...` has its help text; `help` finds none in such a file (`tests/matlab_runs/matlab-checks-17.md`, section 7). From PR 25;
- a file MATLAB reads by name gives no warning, not even for its encoding or invalid code. From PR 25;
- **no search path:** a name that several files share gets a chooser page or `mat.ambiguous`. This entry goes with PR 29.

**Characterization snapshots that change:** CH-APIDOC-01 and 02 (the files leave the pages), CH-NAMES-08, CH-FAULT-01. Likely: CH-NAMES-06, CH-APICHECK-02 and 03. The others with a `mat.not_callable` are read too: CH-ANCHORS-08, CH-CLASS-06, CH-FAULT-08, CH-NAMES-04 and 10, CH-REFS-07.

**Decisions it rests on:** [the lookup rules](../../1.0-open-issues/lookup-rules.md), sections 5 and 12; [ticket 14](../../1.0-open-issues/issues/14-naming-rules-of-mlapp.md), [ticket 17](../../1.0-open-issues/issues/17-classes-matlab-refuses.md), [ticket 20](../../1.0-open-issues/issues/20-private-folder-below-a-class-subfolder.md); [ADR 0006](../../../.agents/adr/0006-follow-matlab.md).

**Acceptance criteria:**

- [x] `matlab_name` and `not_callable_reason` take the classification, not only whether the file is a class, and each rule above has rows in `tests/test_naming.py`, `tests/test_m_file_type.py` and `tests/test_mlapp_file_type.py`.
- [x] In `tests/test_naming.py`, `@C/sub/private/y.m` has the name `y` before R2026a, and the rows `6-below-sub` and `6-below-sub-run` are gone. In `naming.md` the last sentence of the private folder's row in "Names" and the third case of reason 6 are gone.
- [x] A class and an app in `private/` get one `mat.not_callable` that says MATLAB allows no class there.
- [x] A not-callable file is in no page of `scmd apidoc`, in no folder listing that does not name it, and in no report of the API check, but for what counts it. A page can document it by its path.
- [x] The core names no file type: the reasons come through the file-type contract.
- [x] `docs/reference/warnings.rst` describes `mat.not_callable` with its reasons.
- [x] The page "Where matlabdomain differs from MATLAB" is in the user docs, with the deviations above, each with its reason, and one entry says where the lookup is not MATLAB's yet.
- [x] These move to `tests/matlab_runs/`: `matlab-checks.md`, `matlab-checks-2.md`, `matlab-checks-9.md` with `mlapp_naming_rules.m`, and `matlab-checks-11.md` with `priv_below_sub.m` and `class_sub_edges.m`. From `lookup-rules-review.md`, E1, the runs of `@C/end.m`, `@C/for.m` and of who sees a private file are recorded there too.
- [x] No spec this PR touches calls a decided question "Open": in `folder_documenters.md` CHF-38. In `apidoc/pages.md` the notes on CHF-66 say that nested toctrees are decided; PR 31 builds them.

For every PR of the stack:

- [x] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [x] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [x] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-24: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/414.
- 2026-12-23: branch `1.0-pr-26-callable`, from PR 25. Only planning files are changed; the package is not. The ticket cannot be built as written: it is blocked by ticket 03 (PR 25), which is not built and waits for the maintainer. Rule 2 asks whether a file is a script or a function, and today a script whose local functions come first is classified as a function, so `+a/for.m` of that kind would be called not callable, though MATLAB calls it `a.for`. The page of deviations also describes what PR 25 brings: help-only files beside a P-file, the help of a script whose local functions come first, and `startup`, found by path reference only.
- 2026-12-24: built. The rules hold as written; [matlab-checks-19.md](../../../tests/matlab_runs/matlab-checks-19.md) records the runs of rules 2 and 5 in R2024b and R2026b, among them those of E1.
- 2026-12-24: `matlab-checks-11.md` of the open issues moved as [matlab-checks-18.md](../../../tests/matlab_runs/matlab-checks-18.md), since PR 24 had taken 11 in `tests/matlab_runs/`. The links to it follow.
- 2026-12-24, how three points of "What a not-callable file gets" were read. A method file that is not callable (`@C/for.m`, `@C/bad-name.m`) is no member of its class either, or the class's page would list it. The API check counts such a file under `hidden`, which the docs explain as "those no folder listing shows", so its report has no new key. The quickstart's line counts every file that is not callable, also a private one that gives no warning, but not the files MATLAB reads by name.
- 2026-12-24: the end of the warning is new, "it is left out of folder listings and API pages, and a page can document it by its path reference". The old end, "it is documented by its path reference", would now be wrong for a project whose pages come from `scmd apidoc`.
- 2026-12-24, for the maintainer: the variable `callable` of the template `object.rst.jinja` and of a listed file is now always true. It stays, because removing a name that a project's own template may read is not this ticket's to decide.
- 2026-12-24: CH-APIDOC-05 changed too, which the ticket does not name: with `matlab_apidoc_page_size = 4` its Global page has 11 items, no longer 15, so three pages in place of four. In CH-FAULT-08 the page now names its two files, since the one it is about is not callable.
- 2026-12-24, after the fresh review. A class that is not callable because of a folder above it (`+for/@Box/Box.m`) keeps its method files on the page that documents it: only a method file whose own name is wrong is no member. Below a private folder a wrong own name is the reason given, whatever the folders above. Files that are not callable no longer count in the `mat.ambiguous` of a namespace listing.
- 2026-12-24, open, for the maintainer: a class folder or a namespace folder in a private folder. `private/@Y/Y.m` has the name `Y` and `private/+q/f.m` the name `q.f`, as before this PR; MATLAB finds neither, not even from a private function ([matlab-checks-19.md](../../../tests/matlab_runs/matlab-checks-19.md), section 3). The rules above name no such folder and say that the placement rules stay, so nothing was changed; the page of deviations has an entry. Recommended: both are not callable, with the reason that MATLAB finds no `+` or `@` folder in a private folder.
- 2026-12-24: the page of deviations has five entries more than the list above, each true today: "See also" needs the exact name (goes with PR 29), the help of a folder (`Contents.m`), a function named like its class folder in a namespace, a class or namespace folder in a private folder, a comment beside a form feed.
- 2026-12-24, decided by the maintainer ([comment on #414](https://github.com/sphinx-contrib/matlabdomain/pull/414#issuecomment-8046436133)), after finding 1 of the agent review: a script, a function and a method file with a keyword name are callable directly in a namespace folder or a class folder, and a class with a keyword name never is. `end` is no special case. Rule 2 above says so now. MATLAB runs such a function when its declaration parses ([matlab-checks-19.md](../../../tests/matlab_runs/matlab-checks-19.md), section 2b). A file that starts with `function` and declares nothing has no classification, so with a keyword name it stays not callable.
- 2026-12-24, decided in the same comment: the files of a class folder or a namespace folder in a private folder are not callable. This settles the open point above, and is rule 7 now. Section 3b of the same record is new: a folder inside such a folder is not found either, while an ordinary folder starts afresh. The reason comes before a wrong name of the file's own, since another name would not make it callable.
- 2026-12-24: the page of deviations lost its entry on those folders and got one on a script in a class folder: MATLAB lists it among the methods and refuses to run it (section 2b).
- 2026-12-24, after a fresh review of the two rules: a function that declares a keyword without an output or with several (`function if`, `function [a, b] = if(x)`) loses its help text, since tree-sitter reads the keyword as the start of a statement. So a listing leaves it out without `:undoc-members:`. The parser is not changed here; the page of deviations says it. A function or script below a private folder in another place than a `+` or `@` folder there (`private/x/+for/f.m`) stays without a warning, as before.
- 2026-12-24: the Windows gauntlet at `4fb804fb`: 0 problems and all 15
  projects pass. Four projects differ from the PR 24 Windows baseline, with the
  PR 25 and PR 26 changes already seen on Linux: fieldtrip, mtex,
  Psychtoolbox-3 and vhlab-toolbox-matlab. The Windows baseline now holds the
  PR 26 result.
- 2026-12-24, decided by the maintainer: the variable `callable` of the template `object.rst.jinja` and of a listed file is removed. Every listed file is callable, so it was always true, and after 1.0.0 no template variable can go.
- 2026-12-24, noted at the maintainer's request: a script directly in a class folder keeps its name `C.x`, though MATLAB runs none ([matlab-checks-19.md](../../../tests/matlab_runs/matlab-checks-19.md), section 2b). The 15 projects of the gauntlet have 12 such files. Nine of them hold comments alone: seven `Contents.m`, and `@chebfun/eigs.m` and `@chebfun/expm.m`, each the help of a method. Were such scripts not callable, that help would be on no API page.
- 2026-12-24, decided by the maintainer: every file that is not callable gets the warning, below a private folder too. Before, `+for/private/y.m`, `private/x/+for/f.m` and, from R2026a, `@C/sub/private/z.m` had none. Q40 says that a private file is never warned about for being private, and that stays; this ticket had shortened it to "never". So the `.m` file type has no exception left. `private/private/z.m` and `private/+q/private/f.m` get the warning too, with a reason that names the folder in place of "MATLAB cannot form a name for it"; section 3b of [matlab-checks-19.md](../../../tests/matlab_runs/matlab-checks-19.md) has two more runs for it, and section 3c runs the private folders of a namespace folder, of a class folder and of a plain folder. It also shows that `feval` reaches a file of `+for/`, and through it one of `+for/private/`: code cannot write such a name, so the rule stays, and the docs say it. With the exception gone, a wrong folder is the reason before a wrong name of the file's own below a private folder too, as everywhere else: `+for/private/a-b.m` names `for`.
- 2026-12-24, decided by the maintainer: the page of deviations gets one more entry that the list above does not have, "An ordinary folder below a private folder is private too". The code does not change. The ticket of [PR 29](07-pr-29-search-path.md) has the rule for such a folder on the search path.
- 2026-12-24: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/414.
