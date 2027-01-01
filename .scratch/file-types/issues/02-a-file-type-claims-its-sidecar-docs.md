# 02: A file type claims its sidecar docs

Status: needs-triage

## What

A file type can claim the sidecar docs that belong to its files, as the Simulink file type claims `plant.md` beside `plant.slx` (a **Simulink sidecar doc**). The index knows which file a claimed sidecar doc belongs to; apidoc places it only through that file's entry and lists it nowhere by itself, and the file's page shows it. Today apidoc lists every sidecar doc on a namespace or folder page, so such a doc would be rendered twice (the `mat.duplicate` of [sidecars 02](../../sidecars/issues/02-which-page-a-link-goes-to.md)).

apidoc keeps placing every kind of file a build supports: `.m`, `.mlapp`, and the sidecar docs of `matlab_src_sidecar_suffixes`.

On the branch `simulink` this was a reach into the walk, the index and `check_config` (reach F of [map ticket 01](../../1.0-after-39/issues/01-what-the-simulink-branch-did.md)).

## Source

Split from [the Simulink ticket](../../simulink/issues/01-simulink-file-type.md) by the maintainer in [map ticket 07](../../1.0-after-39/issues/07-simulink-in-1-0-0.md) on 2026-12-31. After 1.0.0.
