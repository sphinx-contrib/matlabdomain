# 02: The Help button of a model opens its page

**What to build:** clicking Help on a masked block or model in Simulink opens its page on the docs site, local or published, as the branch `simulink` did with `simulinkDocumentationLinker.m` and `setSimulinkHelp.m`.

Status: needs-triage

After [ticket 01](01-simulink-file-type.md). Taken out of the file type in [map ticket 07](../../1.0-after-39/issues/07-simulink-in-1-0-0.md) on 2026-12-31 (Q5): it needs what the file-type contract lacks.

## What it needed on the branch

- MATLAB files shipped in the package and copied into the project by `scmd quickstart`: the contract has no notion of files a file type ships.
- A quickstart question for `html_baseurl`, lines in `conf.py` and in the make files' `livehtml` targets: the quickstart has no slot for a file type's own steps.
- `matlab_simulink_autobuild_server`, a setting for HTML builds only that rebuilds nothing: a file type's setting has no run set of its own.
- A file written at `build-finished` below `mat/`, using logic that is now in `html_output` (layer 13), out of a page module's reach.

Facts: [map ticket 01](../../1.0-after-39/issues/01-what-the-simulink-branch-did.md), rows K and M.
