# `matlab_src_dir` is removed, not redefined

> Changed in part by [ADR 0006](0006-follow-matlab.md): a path reference starts with `/`, the lookup order below is replaced, and `matlab_src_search_path` with `matlab_src_off_path_folders` replaces `matlab_src_include_patterns`. The removal of `matlab_src_dir` stands.

In 0.x, `matlab_src_dir` is the folder the MATLAB code is in, and every object is named with dots from that folder, plain folders included. 1.0 replaces that naming. An object's identity is its path reference from the project root (`target/+package/ClassBar.m`), and readers see its MATLAB name (`package.ClassBar`). A name written on a page is resolved in a fixed order: as a path reference, then relative to the current folder (its private folder included), then as a MATLAB name that exactly one documented object outside private folders has, and last as a folder path. The settings that locate the code changed with it: `matlab_src_code_project_root` is relative to the Sphinx source directory, and `matlab_src_include_patterns` and `matlab_src_exclude_patterns` select the files. That is a new interface, so it has new names, and setting `matlab_src_dir` raises a `ConfigError` that names them. Keeping the old name with a new meaning would change existing builds without telling anyone; a removed name makes the break as visible to users as it is in the code.

## Considered Options

- **Keep `matlab_src_dir` and add include and exclude patterns** (suggested in review of #373). Rejected: the same name with different behaviour is a silent break.
- **Keep `matlab_src_dir` as a deprecated alias.** Rejected: 1.0 keeps no legacy aliases, and an alias would carry the 0.x meaning into code that no longer has it.
