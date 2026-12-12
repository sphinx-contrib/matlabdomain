# `matlab_src_dir` is removed, not redefined

1.0 locates MATLAB code differently: a project root relative to the Sphinx source directory, with include and exclude patterns, and objects identified by path reference instead of dotted names. That is a new interface, so it gets new names (`matlab_src_code_project_root`, `matlab_src_include_patterns`, `matlab_src_exclude_patterns`), and setting `matlab_src_dir` raises a `ConfigError` that names them. Keeping the old name with a new meaning would change existing builds without telling anyone; a removed name makes the break as visible to users as it is in the code.

## Considered Options

- **Keep `matlab_src_dir` and add include and exclude patterns** (suggested in review of #373). Rejected: the same name with different behaviour is a silent break.
- **Keep `matlab_src_dir` as a deprecated alias.** Rejected: 1.0 keeps no legacy aliases, and an alias would carry the 0.x meaning into code that no longer has it.
