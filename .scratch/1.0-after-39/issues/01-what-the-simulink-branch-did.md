# 01: What the `simulink` branch did, and what the file-type contract lacks

Type: research
Status: resolved

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What did Simulink support do on the branch `simulink` (at `b81df51`), and what would it need from `1.0-rc` to come back as a file type that changes no core module? Facts only, no design:

1. **For users:** what a page showed of a model, a library and a subsystem file (`.slx`, `.mdl`); the directives, roles, settings, warnings and `scmd` behaviour it added; what the API check counted; whether it needed MATLAB.
2. **In the core:** where its code reached into core modules (about 100 functions and classes of 14 files, measured on 2026-11-24), grouped by what each reach was for.
3. **Against `1.0-rc`:** for each of those needs, whether the file-type contract of `1.0-rc` (`filetype`, the registry, `filetypes/m` and `filetypes/mlapp` as the examples) carries it, and if not, what is missing. Include what [file-types 01](../../file-types/issues/01-refuse-an-object-type-without-an-object-class.md) says.

## Sources

- The memory of 2026-11-24 and 2026-12-12: the maintainer cut Simulink because it was interleaved through the core, and said the contract "shall be ready" for it, `.slx` and `.mdl` both.
- [The Simulink ticket](../../simulink/issues/01-simulink-file-type.md), GitHub #409.

## Answer

Resolved 2026-12-30 by a research subagent. The findings are on the branch `research/what-the-simulink-branch-did` (`73f41015`, never merged), in `.scratch/1.0-after-39/research/01-what-the-simulink-branch-did.md`, with the reaches into the core grouped A to O and each old module mapped to today's. Facts only.

- **Reading:** the branch read `.slx` and `.mdl` of every release since R2006a in Python, without MATLAB. MATLAB was needed only for the optional Help-button functions and for naming probes run by hand.
- **Pages:** description, mask (type, description, Help), metadata, mask parameters, a port table, an optional list of references, and the text of a documentation file beside the model (`plant.md` beside `plant.slx`); a library's documentation file was split by block heading.
- **What it added:** 4 auto directives, 4 description directives, 4 roles, 3 options, 3 `matlab_simulink_*` settings, the warning `mat.simulink`, sections in `scmd apidoc`, Help-link steps in `scmd quickstart`; the API check counted Simulink files as not checked.
- **The reaches:** the commit that removed it on `big-update` (`977eb45a`) changed 16 Python modules outside its folder, about 136 functions and classes, 1,584 lines removed. One reach went the other way: `.mlapp` read its zip through the Simulink package.
- **Today's contract carries:** extensions, classification, the naming rule, blocks as members, object classes and documenters of its own, options, the description directive, callbacks, apidoc sections, quickstart nouns, API-check counting.
- **It does not carry, or only in part:** a block name with a line break (a member is one line) or with `(` in a directive's argument (`naming.split_path` cuts there, checked on `1.0-rc`); a setting for HTML builds only, or one that rebuilds nothing; a model skipped by code directives of the same name (precedence decides today, which contradicts the module-map notes); one documentation file split by block; `container` listing parts, reading optional ones or OPC-text `.mdl`; a place in the quickstart for a file type's steps and the MATLAB files it copies; a page module that needs `html_output`'s stable-URL check.
- **file-types 01:** still open; `classify_file` accepts an object type with no object class.
- **Not established:** how the measure of 2026-11-24 was taken; what the feedback on the design said; whether MATLAB runs `foo.slx` or `foo.m` first in one folder (a MATLAB run for the grilling); whether a block name with `(` occurs in real projects.
