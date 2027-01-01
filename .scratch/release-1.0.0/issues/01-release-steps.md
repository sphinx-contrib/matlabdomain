# 01: The steps of the release of 1.0.0

Status: ready-for-human

For the maintainer, on GitHub, PyPI, Read the Docs and Zenodo. Nothing here changes the package. Decided on 2026-12-23 in ticket 10 of `1.0-open-issues` (triage rows M1 to M7, N1, N4 to N9). Changed on 2027-01-01 by [map ticket 11](../../1.0-after-39/issues/11-pr-22-and-the-release-steps.md): #357 as it is now, #360 read by the docs PR, #265 fixed by 1.0, a line for each old PR.

## Before the PR to `master`

After PR 22 has merged into `1.0-rc`, so that both look at what is released:

- [ ] #357: the four public projects (bids-matlab, spm_2_bids, bidspm, regularizeNd) are migrated again, each from its 0.x `main`, not from its old `matlabdomain-1.0` branch: `migrating-from-0x`, then `writing-help-text` on the result. bids-matlab is done again though its skill PR tried it, since the docs and the polish came after. regularizeNd starts from its own repository, not the gauntlet's copy. Each result is pushed to a branch of its project, named in a comment on #357. A problem that breaks a migration blocks the PR to `master`; any other becomes a ticket for after 1.0.0 in its topic folder. The November trials were on `big-update` at `0270cc88`, before the search path became required.
- [ ] `Tests` is run by hand on `1.0-rc` and is green on Linux, Windows and macOS.
- [ ] #375, #367 and #265 are in the milestone 1.0.0. #409 (Simulink) stays in "Parked, Wishlist", as it says.
- [ ] #37, #132 and #260 are in the milestone "Parked, Wishlist".

## The PR from `1.0-rc` to `master`

- [ ] Its body has a line `Closes #N` for each of the 31 issues 1.0 fixes: 44, 53, 54, 73, 147, 149, 180, 184, 222, 243, 246, 247, 264, 265, 269, 271, 272, 273, 274, 275, 276, 280, 281, 282, 299, 335, 336, 337, 338, 339 and 367. Also for #349, #375 and #360 (the docs PR reads the docs for #360, but a PR into `1.0-rc` closes no issue).
- [ ] Remi and Anton are asked for a release approval, not a review line by line, with the 20-minute path. The ruleset `master` wants the approval of a code owner who did not push last, and has no bypass.
- [ ] After two weeks without an answer: add a bypass for yourself, say so on the PR, merge, and remove the bypass.

## The release

- [ ] `Push master` is green on the merge commit, and `Tests`, run by hand on it.
- [ ] PyPI: the old trusted publisher `python-package.yml` (environment "Any") is removed, before the first tag. The one for `push-master.yml` stays.
- [ ] Before the tag `1.0.0`: the date in `CHANGES.rst`, and the year and the DOI in `CITATION.bib`.
- [ ] For each tag, first `1.0.0rc1` and then `1.0.0`: add the bypass to the ruleset `release-tags`, push the tag, remove the bypass, approve the `pypi` deployment. This run is the first use of trusted publishing.
- [ ] `1.0.0rc1` installs from PyPI in an empty environment, and GitHub shows it as a pre-release, before `1.0.0` is tagged.
- [ ] Read the Docs: `stable` is 1.0.0.
- [ ] Zenodo: the release has its record. Zenodo was transferred to the maintainer. The webhook on GitHub dates from 2023-03-17 and GitHub shows it as unused, so check in Zenodo's GitHub settings that the repository is switched on, and after `1.0.0rc1` that the release arrived.

## After the release

- [ ] A comment on the issues whose fix is not quite what was asked for: #149 (`scmd apidoc`; the folder directives do not recurse), #222 (the comment above an abstract method is its help, not the one below), #271 (a setting of its own, `matlab_src_exclude_patterns`), #338 (the new tree-sitter pins; tree-sitter has no wheel for the free-threaded 3.14, so that builds from source).
- [ ] A comment on #140 on what 1.0 does; it stays open. #265 is closed by the merge; its closing note says what `scmd argument-sections` does (what each `arguments` block declares is written into the help text, so the page and MATLAB's `help` show it; the page shows the help text, not the block), and answers @elskewe's offer to help. #279 is closed with a pointer to #265.
- [ ] The six old PRs into `master` are closed with thanks, each with its line:
  - #248: the `:members:` crash on a conversion method with a dotted name (`casadi.DM`) is gone in 1.0's documenter. Closed as not planned.
  - #298: both crashes, no query match and an argument such as `~`, are gone on 1.0's parser. Closed as not planned.
  - #346: 1.0 implements `:inherited-members:` and closes #180; the note links its docs page and corrects the older design its comments describe. Closed as completed.
  - #347: a validator with a namespace (`{x.y.z}`) parses in 1.0 (#335). Closed as not planned.
  - #340: 1.0's tests build every test doc strictly, and the test roots it changed are gone. Closed as not planned.
  - #211: autosummary written for 0.x, which fails on Sphinx 8.2; points to #37. Closed as not planned.
- [ ] #349, #265 and discussion #376 say how to install 1.0.0, in place of the branch `big-update` and the temporary docs site. That site then points to Read the Docs or is taken down, and the link in #358 is fixed.
- [ ] The links to `big-update` in #363, #365, #368, #371, #372 and #374 become permanent links to a commit, or links to the new roadmap page.
- [ ] The ruleset `1.0-rc` is removed, since it blocks the deletion of the branch. Then the branches of the series, `1.0-rc`, `big-update` and `big-update-characterize` are deleted. `simulink` stays.
- [ ] The five `review:` labels are deleted.
