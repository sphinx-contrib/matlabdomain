# 10: Rows L, M and N: docs pages, release, GitHub issues

Type: grilling
Status: resolved

## Question

Decide the rows of sections L, M and N: the docs pages that did not come over (roadmap, blog, how to release), the release steps (the approval for `master`, PyPI, Read the Docs, closing the issues 1.0 fixes), the unanswered review on #380, and the GitHub issues.

## Sources

- [triage L](../triage.md#l-docs-pages)
- [triage M](../triage.md#m-release-and-people)
- [triage N](../triage.md#n-open-github-issues)
- [the GitHub issues audit](../sources/github-issues-audit.md)

## Answer

Grilled on 2026-12-23. All rows of sections L, M and N of [the triage](../triage.md) have their decisions, and three rows are new: M7, N8 and N9. GitHub, PyPI and Read the Docs were checked the same day. L1 and L2 differ from the triage's recommendation.

| Row        | Decision                                                                                                                                                                                                                                                                |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| L1         | **before**: decisions for large projects affect the design of 1.0. With A5 in [ticket 18](18-large-projects.md), before the stack is drawn.                                                                                                                             |
| L2         | **before**: [ticket 24](../../big-update-try-2/issues/24-docs-publishing-a-site.md) as it stands. Its unverified points are checked first.                                                                                                                              |
| L3         | **before**, as below.                                                                                                                                                                                                                                                   |
| L4         | **drop**: the ADRs record what is needed, and the specs and the tickets in the git history the rest. Decided "after" here, and dropped by the maintainer later on 2026-12-23.                                                                                           |
| L5         | **before**: a section "Making a release" in `DEVELOPMENT.rst`, from the release steps in the closed issue #353: the bypass on the tag ruleset, the release candidate, and who owns what.                                                                                |
| M1, M2     | **release**.                                                                                                                                                                                                                                                            |
| M3         | **before**: `matlab-help-spec.rst`, `matlab-help-plan.rst`, `matlab-markup-spec.rst` and `matlab-markup-plan.rst` of `big-update` (`docs/developer-guide/`) are copied to `.scratch/matlab-help/` and `.scratch/matlab-markup/`. **release**: the branches are deleted. |
| M4         | **done**, but for the bypass that each tag needs (**release**).                                                                                                                                                                                                         |
| M5, M6     | **done**.                                                                                                                                                                                                                                                               |
| M7         | **before**: `push-master.yml` makes a GitHub pre-release for a tag such as `1.0.0rc1`. **release**: `1.0.0rc1` goes out first.                                                                                                                                          |
| N1, N6     | **release**.                                                                                                                                                                                                                                                            |
| N2         | **drop**: #373 is closed.                                                                                                                                                                                                                                               |
| N3         | **before**: `node_modules` is in the default of `matlab_src_exclude_patterns`, at any depth. The search path keeps it out of the docs, but React Native packages hold Objective-C `.m` files, which the command that lists folders in no list would name.               |
| N4, N5, N7 | **drop**: they stay on GitHub. #37, #132 and #260 join the milestone "Parked, Wishlist".                                                                                                                                                                                |
| N8, N9     | **release**.                                                                                                                                                                                                                                                            |

**The release rows** are one checklist for the maintainer, outside this folder because PR 22 removes it: [the release steps](../../release-1.0.0/issues/01-release-steps.md).

**The roadmap page (L3)** goes in the developer guide and is short:

- It points to the milestone "Parked, Wishlist" and says that the milestone is right where the two differ.
- It highlights Simulink. Its issue is #409, made on 2026-12-23 in the same milestone.
- It highlights MATLAB markup as the format of help text (#140), and says that someone else will likely need to build it.
- It has the tool that writes the comments of `arguments` blocks into the help text: #265, already in the milestone. It is an `scmd` command, not a builder as the old page says: [arguments-blocks 01](../../arguments-blocks/issues/01-document-arguments-blocks.md).
- The old page's "file-type registry" is gone from the design and from the text.

**For [ticket 12](12-draw-the-stack.md).** L3, L5, M3, M7 and N3 are small and depend on nothing, but N3 touches the default that the search path's PR also touches. L2 is a docs page. L1 waits for ticket 18.
