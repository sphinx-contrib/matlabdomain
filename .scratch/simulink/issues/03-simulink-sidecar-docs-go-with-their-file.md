# 03: Simulink sidecar docs go with their file

Status: needs-triage

## What

A **Simulink sidecar doc** (`plant.md` beside `plant.slx`) belongs to its Simulink file. The index knows which file it belongs to; apidoc places it only through that file's entry and lists it nowhere by itself, and the file's page shows it. Today apidoc lists every sidecar doc on a namespace or folder page, so such a doc would be rendered twice (the `mat.duplicate` of [sidecars 02](../../sidecars/issues/02-which-page-a-link-goes-to.md)).

Only Simulink needs this. `.m` and `.mlapp` files do not claim sidecar docs: `f.md` beside `f.m` stays an ordinary sidecar doc, placed by apidoc as today. apidoc keeps placing every kind of file a build supports: `.m`, `.mlapp`, and the sidecar docs of `matlab_src_sidecar_suffixes`.

Since a file type edits no core module, the core still needs a place in the file-type contract where the Simulink file type says which sidecar docs are its own. How narrow that place can be is open. On the branch `simulink` this was a reach into the walk, the index and `check_config` (reach F of [map ticket 01](../../1.0-after-39/issues/01-what-the-simulink-branch-did.md)).

## Source

Split from [the Simulink ticket](01-simulink-file-type.md) by the maintainer in [map ticket 07](../../1.0-after-39/issues/07-simulink-in-1-0-0.md) on 2026-12-31, and narrowed by him the same day: "Only Simulink needs this. Not every file type needs this." After 1.0.0.
