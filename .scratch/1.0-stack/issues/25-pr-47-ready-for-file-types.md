# 25: PR 47: ready for file types after 1.0.0

**What to build:** 1.0.0 gets ready for file types that come after it (Simulink's `.slx` and `.mdl`, `.mlx`, `.ssc`, Stateflow's `.sfx`), so that each one can land in a 1.x release. By [ADR 0010](../../../.agents/adr/0010-new-file-types-are-opt-in.md), a new file type lands behind an **opt-in setting**, so it changes nothing until a project turns it on. Four things would still change for a 1.0.0 project whatever it turns on, so they are done now:

- folders named like a file MATLAB runs;
- the keys of the API-check JSON;
- what the docs promise about a 1.x release;
- the deviations page.

This PR also records MATLAB's precedence order for every file it runs by name, and puts the possible file types on the roadmap for contributors, with what is known of each. Grilled in [map ticket 17](../../1.0-after-39/issues/17-core-features-for-file-types-after-1-0.md) on 2027-01-01.

Blocked by: nothing. It comes after [the code below a class folder's subfolder](19-pr-41-code-below-a-class-subfolder.md), which also changes `walk.md`, and after [the ground work of the docs](23-pr-45-docs-ground-work.md), whose style its page text takes.

In the stack it follows PR 46, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-47-ready-for-file-types`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Modules and their specs:** [`walk`](../../../sphinxcontrib/matlab/walk.md), [`filetype`](../../../sphinxcontrib/matlab/filetype.md), [`api_check.rules`](../../../sphinxcontrib/matlab/api_check/rules.md).

## What changes

- **A recorded run**, `tests/matlab_runs/runnable_extensions.m` and `matlab-checks-30.md`, with its row in the README's table. It covers which extensions MATLAB runs by name, and their order in one folder. Run it in R2026b and in the oldest supported release, R2024a. The map ticket's run in R2026b Update 4 found this order, highest first:

  MEX > `.slxp` > `.slx` > `.mdl` > `.sfx` > `.mlapp` > `.mlx` > `.p` > `.m` > `.sscp` > `.ssc`

  Every one of them but `.sscp` and `.ssc` wins over `.m`. Nineteen other extensions are not found by name: `.fig .mat .mltbx .mlappinstall .mlpkginstall .mlproj .sldd .slreqx .mldatx .prj .class .jar .mn .mu .mlp .sltx .slmx .mdlp .ssp`. The run says its limit. Stateflow was not installed, and protecting a model needs Simulink Coder and MATLAB Coder, so `.sfx` and `.slxp` were empty files. The run shows how a name finds them, not what a real chart or protected model does.

- **Folder names.** The walk refuses a folder named like every file MATLAB runs by name, with `mat.folder_name` as it refuses `x.m/` today (`walk.md`, rule 3). Those files are `.slx`, `.slxp`, `.mdl`, `.sfx`, `.mlx`, `.ssc`, `.sscp`, `.p` and the eight MEX extensions (`.mexw64`, `.mexa64`, `.mexmaci64`, `.mexmaca64`, `.mexw32`, `.mexglx`, `.mexmaci`, `.mexmac`). They come from a constant of the walk's own, apart from the file types' extensions and `SIDECAR_SUFFIXES`, so a file type added later leaves the rule as it is. `walk.md` cites run 30. The message names the extension, as it does for `.m`. Add a row or a case to the folder-name test in `tests/test_walk.py`; write no new test. The maintainer, 2027-01-01: "I don't want users to ever name folders like files."
- **`filetype.md`, at `precedence`:** give the whole order and cite run 30, so whoever adds a file type places it from that record. `precedence` stays an `int` (0 for `.m`, 1 for `.mlapp`). It is internal, so a 1.x release can respace it when a file type needs room between them.
- **`api_check/rules.md`:** the existing keys and values of the JSON report freeze at 1.0.0, and a 1.x release may add keys. A new object type adds one to `summary.not_checked`. Today's text says both that a file type adds a key and that the keys freeze; after this PR it says only the first. The API-check page says that a program reading the report must ignore keys it does not know.
- **`docs/user-guide/stable-addresses.rst`:** a section, "What a 1.x release may change", written for the returning user:
  - A 1.x release may add settings, directives, roles, options, warning subtypes and keys of the API-check JSON.
  - A change that alters what a project sees, such as a new file type, comes behind a new `matlab_` setting that is off by default. Only a major release turns it on by default.
  - `-W` builds, `scmd apidoc --check` and `scmd unlisted-folders` may fail after any upgrade, because a fix can add a warning. They may also fail after a project turns on a new file type. Run them again.
  - Stable addresses and anchors do not change.
- **`docs/user-guide/differences-from-matlab.rst`:**
  - "A file that is not documented can be the one MATLAB runs" names `.sfx`, `.slxp`, `.ssc` and `.sscp` beside `.p`, `.mlx`, MEX and Simulink. It also says that `.ssc` and `.sscp` lose to a `.m` file in one folder, and win from an earlier folder.
  - A new entry: a `.m` file in MATLAB's plain-text live code form (one with a `%[appendix]` line) is documented as a `.m` file, and its help text is shown as written, with its `[text] ` and `# ` marks.
- **`docs/developer-guide/roadmap.rst`:** the new file types are possible contributions, beside Simulink, in the style the [docs ticket](30-pr-52-docs-for-four-readers.md) gives the roadmap: "what could be, if you contribute". There are no GitHub issues for them, and this PR files none. Each entry says what is known, so that a contributor in a few years starts from it, and links ADR 0010 and run 30:
  - **Opt-in file types.** A new file type lands behind an opt-in setting (ADR 0010). The first one decides the setting's shape: one list of file types, or one setting each. It also decides how a major release turns it on, and whether `precedence` is respaced.
  - **Live scripts and functions (`.mlx`).** A zip. The code is in `matlab/document.xml`, the outputs are in `matlab/output.xml`, and the help is in `documentation/doc.xml`, which the Live Editor writes for a live function only. A live script or class shows just "is a live function/script". It is a function, script or class, named by the `.m` rules. A help-only `.m` beside it is ignored. It wins over `.p` and `.m`, and loses to `.mlapp`.
  - **Simscape files (`.ssc`, `.sscp`).** A component, domain or Simscape function, callable by name. `+` and private folders work as for `.m`, but in a class folder such a file is neither a method nor callable. The help text is the comment block after the first line, and its first line is the title that names the library block. They need object types of their own, with members (nodes, parameters, variables, inputs, outputs), and a naming rule of their own: without one, `@ZqK/zqkm.ssc` would be named `ZqK.zqkm`, which MATLAB does not do. `.sscp` wins over `.ssc`, and both lose to `.m`. `ssc_build` makes `<namespace>_lib.slx`.
  - **Plain-text live code.** A `.m` file with a `%[appendix]` line. Its text is MathWorks's Markdown-like markup (`# ` title, `## ` headings, backticks, `**bold**`), which reST reads differently. Reading it means turning it into reST or reading it with MyST, and the whole format is not known yet. It changes pages a project already has, so it needs an opt-in setting too.
  - **Stateflow charts (`.sfx`).** A standalone chart is run by name, between `.mdl` and `.mlapp`. Nothing else has been checked: what a chart holds, whether it has help text, what its objects are, and how it relates to Simulink.
  - **Simulink (`.slx`, `.mdl`)** stays, and says that a protected model (`.slxp`) is run by name and wins over `.slx`.
  - The sentence "Three items stand out" changes to fit.
- **`docs/CHANGES.rst`:** a folder named like a file MATLAB runs by name is now refused.

## Acceptance criteria

- [ ] Run 30 is recorded in R2026b and R2024a, with its limit for `.sfx` and `.slxp`, and listed in `tests/matlab_runs/README.md`.
- [ ] `x.slx/`, `x.sfx/`, `x.ssc/` and `x.mexa64/` each give `mat.folder_name` and are left out. `x.fig/` is walked. The list of reserved extensions is a constant of the walk that cites run 30.
- [ ] `filetype.md` gives the order of run 30 at `precedence`.
- [ ] `rules.md` and the API-check page say that keys may be added and existing keys and values do not change.
- [ ] The section "What a 1.x release may change" is on `stable-addresses.rst`. The two deviations entries and the five roadmap entries are written.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The gauntlet is run, since this changes the lookup (a folder named like a file MATLAB runs is left out), and each difference from the baseline is explained in the PR.
