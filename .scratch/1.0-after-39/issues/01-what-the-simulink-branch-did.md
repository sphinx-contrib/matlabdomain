# 01: What the `simulink` branch did, and what the file-type contract lacks

Type: research
Status: claimed

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

What did Simulink support do on the branch `simulink` (at `b81df51`), and what would it need from `1.0-rc` to come back as a file type that changes no core module? Facts only, no design:

1. **For users:** what a page showed of a model, a library and a subsystem file (`.slx`, `.mdl`); the directives, roles, settings, warnings and `scmd` behaviour it added; what the API check counted; whether it needed MATLAB.
2. **In the core:** where its code reached into core modules (about 100 functions and classes of 14 files, measured on 2026-11-24), grouped by what each reach was for.
3. **Against `1.0-rc`:** for each of those needs, whether the file-type contract of `1.0-rc` (`filetype`, the registry, `filetypes/m` and `filetypes/mlapp` as the examples) carries it, and if not, what is missing. Include what [file-types 01](../../file-types/issues/01-refuse-an-object-type-without-an-object-class.md) says.

## Sources

- The memory of 2026-11-24 and 2026-12-12: the maintainer cut Simulink because it was interleaved through the core, and said the contract "shall be ready" for it, `.slx` and `.mdl` both.
- [The Simulink ticket](../../1.0-stack/issues/xx-simulink.md), GitHub #409.
