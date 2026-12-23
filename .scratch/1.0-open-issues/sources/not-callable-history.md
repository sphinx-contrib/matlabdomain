# "Not callable": history on big-update, rules on HEAD, cost of dropping invalid names

Worktree: matlabdomain/.claude/worktrees/1.0-unaddressed-issues (HEAD 8c8b6bd). Branch `big-update` read with git.
Context: `.scratch/1.0-open-issues/triage.md:43` (P2, accepted in principle) is waiting on this history.

## 1. What "not callable" was meant for on big-update

Short answer: the evidence partly supports the maintainer. The first design was about placement
(`@C/sub/x.m`), and invalid file names were added to the list later the same day. Once added,
invalid names were kept, documented and tested throughout big-update. No step ever chose to index
them over dropping them, because indexing every file was already the default.

Timeline (plan commits are in `matlabdomain-ai-files`, code commits on `big-update`):

- **0.22.1** (`git show 0.22.1:sphinxcontrib/mat_types.py:619-640`): `MatModule.safe_getmembers`
  lists every `*.m`/`*.mlapp` with no identifier check. Invalid names were already being indexed
  before 1.0.
- **plan `fbf5583` (2026-10-25), first design of path references**: "Files MATLAB cannot call for
  `matlab_version` (e.g. `@C/sub/x.m` from R2026a) are documented by path with a warning." It lists
  as an open question "warning scope for other non-callable files". The only example is a
  placement quirk, which supports the maintainer.
- **code `1b3c276` (2026-10-23) / `960f8d2` (2026-10-25)**: `form_matlab_name` (a port of
  `formNames.m`) returns None for non-callable files. `960f8d2` only logs at verbose level
  ("is not callable … it has no MATLAB name") and still indexes the file, which keeps its old key.
  No file is dropped.
- **plan `0c9a23e` (2026-10-25 20:00, committed by the maintainer)**: the open question is
  resolved by listing every case: "`@C/sub/x.m` (from R2026a), keyword namespaces (`+for/`),
  invalid file names (`bad-name.m`), class files not matching their folder (`@Bad/Other.m`) and
  nested class folders (`@Outer/@Inner`)". This is the moment invalid names joined
  "documented by path". The question it answered was which files get the warning, not whether
  they are indexed (plan-history.md:173-178).
- **code `003f27d` (2026-10-25) "feat(naming)!: identify objects by path reference"**: "display =
  MATLAB name, or the path for non-callable files … warn once per non-callable file
  (mat.not_callable, suppressible)". Plan-history.md:1100-1103 records `bad-name.m` among the
  covered cases. Its motivating fixtures were `@NmBox/sub/nm_legacy.m` and `+for/nm_kw.m`
  (tests/roots/test_naming, from `960f8d2`). No `bad-name.m` fixture yet.
- **`9794c77` (2026-10-28, apidoc)**: adds `tests/roots/test_apidoc_basics/bad-name.m`
  ("Invalid file name: not callable."). From here, documenting an invalid name by path is tested
  end to end (apidoc lists it by path). **`c85ec73` (2026-10-31)** adds a second one for api-check.
- **Gauntlet triage G13 (plan-history.md:4255, Phase 8, 2026-10-30/31)**: "`mat.not_callable` 300
  (Psychtoolbox-3 `_gl*.m`) … Correct warnings; no change". These are invalid identifiers (names
  starting with `_`) in a real project, and they were accepted as documented by path. The same
  gauntlet's vhlab cases (`file/@dirstruct/notyetconverted/*.m`, plan-history.md:1568) are the
  placement kind.
- **`9e19322` (2026-11-04)**: `not_callable_reason` adds the reason to each warning, including
  "its name … is not a valid MATLAB identifier".
- **big-update docs** say it explicitly: `docs/user-guide/referencing.rst` ("Files MATLAB cannot
  call": "file names that are not valid MATLAB names (`bad-name.m`)"),
  `docs/user-guide/warnings.rst` ("an invalid name such as `my-file`"), and `docs/CHANGES.rst:87-90`
  ("keyword namespaces, invalid names, `@C/sub` files from R2026a").
- **PR #373 body**: says nothing about not-callable or invalid names. It mentions only "Objects get
  the names MATLAB uses … and every file also has a path reference".
- **`Odd.m.m`** was never a big-update fixture. It first appears in the characterization suite
  (`eeaa23c`, 2026-12-12, branch `big-update-characterize`) as a probe, and became
  CHF-19 (`.scratch/characterization/issues/19-...md`). The triage there already said:
  "`Odd.m.m` is not a name MATLAB can call."
- **The MATLAB reference disagrees with big-update.** `reference/formNames.m:166-182` drops every
  file without a name: "Documentation for the following files will not be generated … files that
  are not callable", with warning `formNames:UnableToFormName`. `formNamesTest.m:107-133` tests
  that drop (`warnsAndDropsFiles…`). The function checks `isvarname(stem)` (`formNames.m:203, 241`).
  So the ScrapeHelp origin dropped invalid names, and it also dropped placement quirks. Big-update
  reversed both into "document by path".

Verdict: the maintainer's account fits the first design (`fbf5583`) and the motivating fixtures.
Invalid names were folded in by the `0c9a23e` plan edit, in a planning session, apparently
without discussing it. After that they were deliberate in the sense of documented and tested,
including the Psychtoolbox triage. I found no record weighing "drop" against "document by path"
for invalid names.

## 2. How big-update classified `.m` files

- `big-update:sphinxcontrib/mat_classify.py:141-160` `classify()` is the port of
  `identifyMfile.m`. The type comes from the first line of code only: `function` gives function,
  `classdef` gives class, anything else gives script. A help-only file next to a MEX file is a
  function. `unknown` is returned for an extension other than `.m`/empty, or a file it can't read.
  The file name is never checked, except that `HIDDEN_FILES` (`Contents.m`, ...) are left out of
  listings.
- Naming was separate: `big-update:sphinxcontrib/mat_naming.py` `form_matlab_name` /
  `not_callable_reason` (lines 405-440) port `formNames.m`. Unlike `formNames.m`, a None result
  did not drop the file. `mat_types.py:1399-1436` warned `mat.not_callable` and kept it.
- So **classification did not exclude invalid names, and `Odd.m.m` was classified**. `splitext`
  gives `.m`, the first line gives a type, and the stem `Odd.m` fails naming. The
  characterization snapshot taken on big-update shows it indexed with one `mat.not_callable`
  (`tests/characterization/snapshots/CH-ANCHORS-08/warnings.txt:1`).
  `reference/identifyMfile.m:42-50` also classifies it, because `fileparts` gives ext `.m`.
  Only `formNames.m` dropped it.
- HEAD has the same split. `filetypes/m/file_type.py:186-229` `classify` looks at the text, plus
  `_READ_BY_NAME` for `listed`. `file_type.py:231-275` `name()` calls `naming.matlab_name` and
  `not_callable_reason`, and warns "is not callable in MATLAB {version} ({reason}); it is
  documented by its path reference" when the file is listed and not private.
  `filetypes/mlapp.py:132-149` does the same with `is_class=True`. `index.py:611-617` computes a
  reason for files that no file type named.
- big-update's version rules (`mat_naming.py:44-56`): floor R2024a, default R2026a, rule table
  `namelengthmax_2048: R2025a` and `class_subfolder_not_callable: R2026a`. HEAD keeps the same
  facts as `MatlabVersion` properties.

## 3. Every "not callable" rule on HEAD

Code: `sphinxcontrib/matlab/naming.py` (`_gives_names` 757, `matlab_name` 890,
`_class_folder_name` 931, `_private_name` 951, `not_callable_reason` 980, `_folder_reason` 1018).
Spec: `naming.md:347-364` (names) and `naming.md:424-447` (the 6 reason rules).

| # (naming.md:430-437)                                                                                      | Example                                                                                                                                 | Kind                                                                                                     | Depends on version?                                                                                                                          |
| ---------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| 5a stem has wrong characters                                                                               | `bad-name.m`, `1bad.m`, `Odd.m.m`, `café.m`, `_glFoo.m`, `My App.mlapp`                                                                 | **Invalid identifier**                                                                                   | no                                                                                                                                           |
| 5b stem longer than `name_length_max`                                                                      | 64-char `name_of_64….m`                                                                                                                 | **Invalid identifier** at that release                                                                   | yes: 63 before R2025a, 2048 from R2025a (`naming.py:77-79, 97`)                                                                              |
| 5c stem is a keyword, file not in a class folder                                                           | `end.m`, `for.m`                                                                                                                        | **Invalid identifier**: legal characters but reserved. `@C/end.m` is allowed (`naming.py:944`)           | no (keyword list fixed, `naming.py:832-839`)                                                                                                 |
| 2 a `+`/`@` folder name is not an identifier, or is a keyword as the first of its run or as a class folder | `+1bad/f.m`, `+for/f.m`, `@while/…`, 64-char `+ns…/` at R2024a                                                                          | **Placement**: the file name is valid, the folder isn't. Note `feval("for.scooby")` runs (naming.md:402) | the length case: yes (R2025a)                                                                                                                |
| 1 `+`/`@` folder inside a class folder                                                                     | `@C/+p/f.m`, `@Outer/@Inner/Inner.m`                                                                                                    | **Placement**                                                                                            | no                                                                                                                                           |
| 3a class in a plain subfolder of a class folder                                                            | `@C/sub/K.m` (classdef)                                                                                                                 | **Placement**                                                                                            | no (never callable)                                                                                                                          |
| 3b script/function in a plain subfolder of a class folder                                                  | `@C/sub/x.m`, `@First/dlls/mexfunction.m`                                                                                               | **Placement**                                                                                            | **yes**: callable before R2026a (only after `cd` into it, plan.md:453), not from R2026a (`naming.py:82-88, 98`, `class_subfolders_callable`) |
| 4 class in `@C` whose stem isn't `C`                                                                       | `@Bad/Other.m`                                                                                                                          | **Placement / mismatch** (valid name)                                                                    | no                                                                                                                                           |
| 6 anything else (private-folder files only, never warned)                                                  | `private/PrivCls.m` (a class), `private/private/z.m`, before R2026a `@C/sub/private/y.m` (`naming.md:441-447`, `_private_name` 951-968) | **Placement**                                                                                            | the last case only                                                                                                                           |

Also, with no warning: a file with an invalid stem below `private/` has no name and is still
documented by path silently (`file_type.py:263` skips the warning when `placement.private`;
`test_m_file_type.py:346-347`).

`matlab_version` (`config.py:197, 314-319, 440`; `naming.py:41-70, 90-93`; docs
`docs/reference/configuration.rst:84-92`):

- Accepts any string matching `R\d{4}[ab]` that is at least **R2024a**.
- There is **no upper bound**: `R2027a` or `R2099b` parse and use the newest rules.
- Default **R2026a**.
- Only two rules depend on the version: the R2025a name length and the R2026a class-subfolder
  rule. `naming.md:52-59` lists them.
- Triage P4 (triage.md:45) wants a fixed supported range. That is not implemented.

## 4. Cost of dropping invalid-identifier files (rules 5a/5b/5c), one warning each

Fixture files with an invalid stem: `test_apidoc_basics/bad-name.m`, `test_api_check/src/bad-name.m`,
`anchors-duplicate/src/Odd.m.m`, `names-release/name_of_64_….m` (R2024a only), and `café.m`
(written at runtime by fault-files). No fixture has a keyword stem.

Characterization scenarios that change (of 136 in `tests/characterization/README.md`). The
`mat.not_callable` line becomes the new warning in every warnings file; the rest of each
scenario's change is listed per row.

- **CH-NAMES-08** (README:14): bad-name.m drops from objects.inv and pages.
- **CH-ANCHORS-08** (README:36): the file `Odd.m.m` leaves. CHF-19's collision disappears, and the
  method keeps the anchor.
- **CH-FAULT-08** (README:79): `café.m` (not ASCII, so not an identifier) is no longer documented.
  The scenario's purpose (NFC/NFD twins, `mat.parse_error`, links in both forms) is lost. It needs
  a new fixture name such as `cafe`-style folder names or `café/` as a folder.
- **CH-APIDOC-01, -02, -05** (page-size, private): `.. mat:autofunction:: bad-name.m` entries and
  `api/bad-name.m.rst` (separate) are gone. Global page contents change, and ranged pages shift.
- **CH-APIDOC-03, -04, -10**: "27 files indexed" becomes 26 in stdout. Is a dropped file still
  counted as indexed? That needs deciding.
- **CH-APICHECK-02** (3 cases): bad-name.m's `[description]`/`[example]` findings disappear from
  api-check.txt.
- **CH-APICHECK-03** (5 cases): the warnings change, and "Selected: 4 of 19 files" counts may
  change.
- **CH-NAMES-10/R2024a only**, if the over-long stem counts as invalid: the 64-character function
  is dropped at R2024a but kept at R2026a. The namespace-folder case is rule 2 (placement) and
  stays.

Total: 11 scenarios (12 with CH-NAMES-10), about 34 snapshot files that name the file, plus the
"files indexed" stdout lines.

Unit tests that pin "invalid name, documented by path" (`grep bad-name|Odd.m.m|not_callable tests/*.py`):

- `test_index.py:87, 231-236, 462, 498, 584, 648` (Odd.m.m in the index and lookup)
- `test_apidoc_command.py:173-200`
- `test_apidoc_pages.py:175, 217, 329, 362-368`
- `test_domain.py:45, 437, 602`; the hand-written `mat:function:: bad-name.m` cases at 264/501
  can stay
- `test_extension.py:33, 80`
- `test_quickstart_detect.py:1153`
- `test_mlapp_file_type.py:244` (`My App.mlapp`)
- `test_m_file_type.py:343-347`, if the drop happens in the file type rather than in `index`

`test_naming.py` is unaffected, because the naming rules themselves don't change.

User-visible losses:

- **Folder listings**: `mat:autofolder :members:` and folder pages no longer list the file by path.
- **apidoc**: no Global/folder-page entry and no separate page. Real projects lose pages. The
  Psychtoolbox-3 gauntlet would lose about 294 `_gl*.m` entries (plan.md:1739).
- **api-check**: such files are no longer checked. Today they get findings
  (CH-APICHECK-02 api-check.txt:16-17).
- **Linking**: `:mat:func:`bad-name.m`` and the inventory entry `bad-name.m` stop resolving.
  Hand-written directives still work. Existing intersphinx links to such anchors break, which is
  acceptable before release.
- **Quickstart** report: "Not callable (N; documented by path)" (`quickstart/report.py:210-213`)
  must split into "not indexed" (invalid names) and "not callable" (placement).
- **Docs to rewrite**, because they use invalid names as the not-callable example:
  - `docs/reference/warnings.rst:14-17` (`1bad.m`)
  - `docs/user-guide/directives-and-roles.rst:113`
  - `docs/CHANGES.rst:98`
  - `docs/user-guide/auto-directives.rst:348`
  - `GLOSSARY.md:154` and the CHF-19 notes in `naming.md:390, 467`, `index.md:292`,
    `resolution.md:187-200`, `output_names.md:252-275`, `objects.md:233`, `domain.md:377`,
    `documenters.md:440`, `class_documenters.md:218`. The "two references share one text" caveat
    goes away.

Gains:

- CHF-19 (`Odd.m.m`) is solved at the source.
- `formNames.m` behavior is restored for names.
- The warning text no longer claims an invalid-name file "is documented by its path reference".
