# 11: PR 33: The checks: files that were not checked, and folders in no list

**What to build:** The API check never passes for a file it could not check, and its JSON report uses the names of the object types. `scmd unlisted-folders` names the folders with MATLAB code that are in no list, as lines to paste into `conf.py`, and a CI job can fail on them.

Blocked by: 01 (PR 23): the gauntlet's expected exit status changes; 07 (PR 29): the two lists, and `node_modules` in the default of the exclude patterns, which the command would name otherwise.

In the stack it follows PR 32, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-33-checks`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E36, E56 (K4), E57 (K7), E75.

**Modules and their specs:** a new command module with its spec, which the PR names and places; [`cli`](../../../sphinxcontrib/matlab/cli.md), [`walk`](../../../sphinxcontrib/matlab/walk.md), [`config`](../../../sphinxcontrib/matlab/config.md), [`command`](../../../sphinxcontrib/matlab/command.md) (reading `conf.py` as a command does), [`api_check.rules`](../../../sphinxcontrib/matlab/api_check/rules.md), [`api_check.builder`](../../../sphinxcontrib/matlab/api_check/builder.md).

**Files that are not parsed (K4).** A file counted as "not parsed", such as a damaged `.mlapp`, fails the check with exit status 1, as an unreadable one does. `matlab_api_check_ignore_patterns` is asked before the "unreadable" and "not parsed" tests (`rules.before_parse` asks it after the first today), so it is the way out for both. An unreadable folder fails the check as it does today.

**`object_type` (K7).** In `api-check.json` the key `kind` of a finding becomes `object_type`, with the name of the object type: `attribute` for a property (was `property`), `staticmethod` for a static method (was `method`), the others as before. In `summary.checked` the key `property` becomes `attribute`, and `method` goes on counting static methods with the others. The text report still says "properties". The keys freeze at 1.0.0.

**`scmd unlisted-folders`** takes the docs folder and no other option. It lists the folders below the project root that hold MATLAB code and are in neither `matlab_src_search_path` nor `matlab_src_off_path_folders`, as entries to paste. What the exclude patterns match is not listed, nor the `+`, `@` and `private/` folders that a listed folder brings. It exits with 0 when there is none, 1 when it lists some and 2 for an error. It needs no MATLAB, and no build runs it. It is how the off-path folders are found (87 for bidspm, 141 for fieldtrip), and the docs propose it as the CI check for a stale list.

**Characterization snapshots that change:** the `api-check.json` of CH-APICHECK-01, 03 and 04; CH-APICHECK-06, with the project `apicheck-unparsed`. A new scenario for `scmd unlisted-folders`.

**Decisions it rests on:** [ticket 09](../../1.0-open-issues/issues/09-choices-frozen-at-1.0.md) (K4, K7), [the search path](../../1.0-open-issues/search-path.md), section 5, [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md) (R3).

**Acceptance criteria:**

- [ ] A damaged `.mlapp` makes the check end with exit status 1, and the report names it. With an ignore pattern for it, and for an unreadable file, the check passes.
- [ ] No `kind` is left in `api-check.json`. `docs/user-guide/api-check.rst` lists the values of `object_type`.
- [ ] `scmd unlisted-folders docs` prints lines that, pasted into one of the two lists, make the next run print nothing and exit with 0. A `conf.py` that cannot be read or has a config error exits with 2.
- [ ] The command works on a project whose `conf.py` has `matlab_src_search_path = []`, so that it can help to write the first list.
- [ ] `scmd --help` and the errors for an unknown command name it. A docs page describes it, with a CI example, and the page on the export links to it.
- [ ] The new module has a spec, rewritten for readers and measured with [doc-rewrite-eval](../../../.agents/skills/doc-rewrite-eval/SKILL.md). `docs/developer-guide/architecture.md`, its diagram and the import contracts of `pyproject.toml` have the module; "The commands import no page code" covers it.
- [ ] The gauntlet's `expected_rc` expects exit status 1 also for a file that is not parsed.

For every PR of the stack:

- [ ] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [ ] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten; only the new module's spec is. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [ ] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [ ] A difference from MATLAB that this PR adds is on the page "Where matlabdomain differs from MATLAB", with its reason.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-28: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/427.
- 2026-12-27: branch `1.0-pr-33-checks`, from PR 31 (#423), which is in its agent review. PRs 30 (#421) and 32 (#425) are merged, and their tickets are set to `done`. PR 31 had no finding yet, so the lessons added to `lessons.md` are those of the review of PR 30.
- 2026-12-27: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/427, from `1.0-pr-33-checks` into `1.0-pr-31-api-pages`.
- 2026-12-27, built. What came out differently than the ticket says, or what it left open, for the maintainer to check:
  - **The ignore patterns come first of all reasons but "not selected"**, so also before the hidden test: an ignored `Contents.m` counts as ignored now, no longer as hidden. The ticket asks only for "before the unreadable and not parsed tests"; any order that does that and keeps "unreadable" before "hidden" moves this case.
  - **"The report names it"** is read as `api-check.txt`: one line for each file or folder that fails the check without a finding, `<path>: error: <reference>: is not parsed, so it is not checked [not_parsed]`. `api-check.json` counts them under `not_checked` and names none; no key is added to what freezes.
  - **The lines of `scmd unlisted-folders`** have the form of the MATLAB export, `    "/tools/",`, so the two can be mixed and the reader of a long list in `search-path.rst` takes both.
  - **Left out of its lines:** a folder that `config.folder_list` refuses (`resources`, a name with a backslash), and, from R2026a, a folder below a class folder, whose files MATLAB cannot call; pasting it would only give `mat.not_callable`. The review of the diff found the second.
  - **The gauntlet's baseline is not replaced:** the run used `test_slow/repos` as a link, which changes the bytes of regularizeNd. Against the baseline every project differs only in the key `attribute`, with the same counts.
- 2026-12-28, decided by the maintainer on the questions of round 1 of the agent review:
  - **A folder that cannot be read** fails `scmd unlisted-folders`: exit 1, with a line on stderr that names the folder and says to make it readable or exclude it. Nothing had decided the exit 0; it came from the rule of `command` that a warning never changes an exit code. The command now fails by its own line, and the warning stays a warning.
  - **A folder of sidecar docs only** is printed when `matlab_src_sidecar_suffixes` has their suffix, since listing it brings them into the build.
  - **A folder name with a `"`** stays as it is: the lines are right in `conf.py`, and the recipe of "A long list" keeps the backslash for such a name, which Windows refuses and the MATLAB export cannot print either.
  - **CHF-72 is a fix: match MATLAB.** R2026b Update 4 and R2025b Update 5 both run `ns.x10` and `K2` from `/tools/@Shape/helpers/+ns/` and `.../helpers/@K2/` with `helpers` on the path; `h.m` directly in `helpers` runs in R2025b and not in R2026b. It is not built in this PR.
