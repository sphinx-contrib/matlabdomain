# 01: The steps of the release of 1.0.0

Status: ready-for-human

For the maintainer, on GitHub, PyPI, Read the Docs and Zenodo. Nothing here changes the package. Decided on 2026-12-23 in ticket 10 of `1.0-open-issues` (triage rows M1 to M7, N1, N4 to N9).

## Before the PR to `master`

After PR 22 has merged into `1.0-rc`, so that both look at what is released:

- [ ] #357: the public projects (bids-matlab, spm_2_bids, bidspm, regularizeNd) are migrated again with the skill. They were done on `big-update`, before the search path became required.
- [ ] #360: the docs are read end to end at least three times.
- [ ] `Tests` is run by hand on `1.0-rc` and is green on Linux, Windows and macOS.
- [ ] #375 is in the milestone 1.0.0.
- [ ] #37, #132 and #260 are in the milestone "Parked, Wishlist".

## The PR from `1.0-rc` to `master`

- [ ] Its body has a line `Closes #N` for each of the 30 issues 1.0 fixes: 44, 53, 54, 73, 147, 149, 180, 184, 222, 243, 246, 247, 264, 269, 271, 272, 273, 274, 275, 276, 280, 281, 282, 299, 335, 336, 337, 338, 339 and 367. Also for #349 and #375.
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
- [ ] A comment on #140 and #265 on what 1.0 does; both stay open. On #265, also: it is planned as an `scmd` command, not the builder named there on 2026-12-16, and @elskewe's offer to help is answered. #279 is closed with a pointer to #265.
- [ ] The old PRs are closed with thanks: #248, #298, #346 and #347 (1.0 handles what they fix), #340 (its test docs are gone), #211 (written for 0.x; point to #37).
- [ ] #349, #265 and discussion #376 say how to install 1.0.0, in place of the branch `big-update` and the temporary docs site. That site then points to Read the Docs or is taken down, and the link in #358 is fixed.
- [ ] The links to `big-update` in #363, #365, #368, #371, #372 and #374 become permanent links to a commit, or links to the new roadmap page.
- [ ] The ruleset `1.0-rc` is removed, since it blocks the deletion of the branch. Then the branches of the series, `1.0-rc`, `big-update` and `big-update-characterize` are deleted. `simulink` stays.
- [ ] The five `review:` labels are deleted.
