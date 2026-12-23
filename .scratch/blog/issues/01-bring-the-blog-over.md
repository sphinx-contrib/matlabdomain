# 01: Bring the blog over

Status: needs-triage

## What

`big-update` has a blog in `docs/blog/` with two posts, which did not come over to 1.0. Bring it over:

- Check both posts against 1.0. "A file type is an add" (2026-11-26) describes the file-type registry, which the design of 1.0 does not have. "reST warning locations" (2026-11-18) has a demo to run again.
- Add to `docs/blog/README.md` that each post has a status line and a "revisit when" line, and add both lines to the first post.
- Decide which posts of the backfill list to write. The list is item BL1 of `open-items.md` in the maintainer's `matlabdomain-ai-files`: path references, index first and parse on demand, MATLAB's naming rules, staying on legacy autodoc, the tree-sitter pins, memory use of large files, the coverage gate, what the gauntlet found, the trust model, stable addresses, incremental builds equal clean builds, and why Simulink was cut.

The branch `big-update` is deleted when 1.0.0 is released. The files are in the git history at `096da9ba`; copy them before, or keep that commit reachable.

## Source

Decided "after" in the grilling of ticket 10 of `1.0-open-issues` on 2026-12-23 (triage row L4).
