# Recorded MATLAB runs

What MATLAB does is settled by running it on a small example, never from memory ([ADR 0006](../../.agents/adr/0006-follow-matlab.md)). This folder holds those runs. A test or a spec that rests on one names its file and section.

A recorded run holds:

- **the example:** the files, or the script that writes them;
- **the release:** each MATLAB release it was run in, with its update, and the system;
- **what MATLAB printed,** trimmed, with paths relative to the example;
- what follows from it.

| Run                                        | What it shows                                                                                                                                                                  | Script                                                                       |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| [matlab-checks.md](matlab-checks.md)       | badly named files, a subfolder of a class folder, the order of members, a property and a method of one name, "See also"                                                        | none: the files are described                                                |
| [matlab-checks-2.md](matlab-checks-2.md)   | "See also" with file names, a namespace against a class, the order of a namespace's members, keyword names in a namespace, long names                                          | none: the files are described                                                |
| [matlab-checks-3.md](matlab-checks-3.md)   | badly named folders and files, keywords as names, members that no `.m` file declares, a script whose local functions come first                                                | none: the files are described                                                |
| [matlab-checks-4.md](matlab-checks-4.md)   | which comment block is the help, names outside ASCII, the signature `help` shows, the default encoding, an unclosed `%{`                                                       | none: the files are described                                                |
| [matlab-checks-5.md](matlab-checks-5.md)   | which superclass a class inherits, from which folder                                                                                                                           | none: the files are described                                                |
| [matlab-checks-6.md](matlab-checks-6.md)   | a namespace, class or private folder as the current folder, a chosen file that is no class or lacks the member, "See also" in another letter case, what shadows nothing        | none: the files are described                                                |
| [matlab-checks-8.md](matlab-checks-8.md)   | what each `Access` value means, a tab after a command's name                                                                                                                   | none: the files are described                                                |
| [matlab-checks-9.md](matlab-checks-9.md)   | how an app is named, beside a class file with the same code; a class in a private folder                                                                                       | [mlapp_naming_rules.m](mlapp_naming_rules.m)                                 |
| [matlab-checks-10.md](matlab-checks-10.md) | what depends on the release: R2024a, R2024b, R2025b, R2026a and R2026b side by side                                                                                            | [release_claims.m](release_claims.m)                                         |
| [matlab-checks-11.md](matlab-checks-11.md) | a `%{` after code, at the end of its line                                                                                                                                      | [inline_block_comment.m](inline_block_comment.m)                             |
| [matlab-checks-12.md](matlab-checks-12.md) | which white space may stand beside `%{` and `%}`, and which characters end a line                                                                                              | [block_comment_blanks.m](block_comment_blanks.m)                             |
| [matlab-checks-13.md](matlab-checks-13.md) | where a form feed and a vertical tab end a line, and how the lines are numbered                                                                                                | [form_feed_line_ends.m](form_feed_line_ends.m)                               |
| [matlab-checks-14.md](matlab-checks-14.md) | whose help a comment after a form feed or a vertical tab is                                                                                                                    | [form_feed_help.m](form_feed_help.m)                                         |
| [matlab-checks-15.md](matlab-checks-15.md) | whose help a comment is when members, comments or the keyword share a line                                                                                                     | [form_feed_members.m](form_feed_members.m)                                   |
| [matlab-checks-16.md](matlab-checks-16.md) | how far the text of a comment goes when a line holds several comments or code                                                                                                  | [form_feed_runs.m](form_feed_runs.m)                                         |
| [matlab-checks-17.md](matlab-checks-17.md) | what an empty file, a help-only file and a file with local functions first are, and the files MATLAB reads by name                                                             | [file_kinds.m](file_kinds.m)                                                 |
| [matlab-checks-18.md](matlab-checks-18.md) | private folders below a subfolder of a class folder, and which subfolders R2026a closes                                                                                        | [priv_below_sub.m](priv_below_sub.m), [class_sub_edges.m](class_sub_edges.m) |
| [matlab-checks-19.md](matlab-checks-19.md) | files named like a keyword, who sees a private file, a class without `classdef`, how a method is called                                                                        | [callable_names.m](callable_names.m)                                         |
| [matlab-checks-20.md](matlab-checks-20.md) | a class and a namespace of one name: what each call reaches, from where, and which one wins                                                                                    | [class_namespace_twins.m](class_namespace_twins.m)                           |
| [matlab-checks-21.md](matlab-checks-21.md) | the export of the search path that the documentation gives, on a project with links                                                                                            | [search_path_export.m](search_path_export.m)                                 |
| [matlab-checks-22.md](matlab-checks-22.md) | the order of the current folder and the path, a namespace over two folders, what `addpath` takes, the folders of a project and of `genpath`, files of other kinds              | [search_path.m](search_path.m)                                               |
| [matlab-checks-23.md](matlab-checks-23.md) | a tab after a command's name, `x(end')`, code after the `end` of a function, a Ctrl-Z, and `% %}` in a block comment                                                           | [once_misread_code.m](once_misread_code.m)                                   |
| [matlab-checks-24.md](matlab-checks-24.md) | a property and a method file of one name, also inherited and beside a namespace; the function line `help` shows                                                                | [property_and_method.m](property_and_method.m)                               |
| [matlab-checks-25.md](matlab-checks-25.md) | which two members of one name a class can have, what an enumeration member is, and the superclasses of a class                                                                 | [same_name_members.m](same_name_members.m)                                   |
| [matlab-checks-26.md](matlab-checks-26.md) | which class an inherited member comes from when several superclasses declare it, and the outputs of a function line and of a call                                              | [overridden_members.m](overridden_members.m)                                 |
| [matlab-checks-27.md](matlab-checks-27.md) | a sealed method of one superclass, `delete` in two, what `help`, `methods` and "See also" give for an inherited member, and the package compared with MATLAB on random classes | [sealed_members.m](sealed_members.m)                                         |
| [matlab-checks-28.md](matlab-checks-28.md) | which namespaces and plain folders a "See also" line links, on and off the search path                                                                                         | [see_also_namespaces.m](see_also_namespaces.m)                               |
| [matlab-checks-29.md](matlab-checks-29.md) | the Editor's default line width for code and for comments, and where it is counted from                                                                                        | none: the run reads settings                                                 |
| [matlab-checks-30.md](matlab-checks-30.md) | the code of a namespace folder and a class folder below a subfolder of a class folder, at five releases                                                                        | [class_sub_code.m](class_sub_code.m)                                         |
| [linux-R2026b.md](linux-R2026b.md)         | the encoding of a file that is not UTF-8, the order of `genpath`, and letter case, on Linux, to compare with a run on Windows                                                  | [windows_checks.m](windows_checks.m)                                         |
| [windows-R2026b.md](windows-R2026b.md)     | the encoding of a file that is not UTF-8, the order of `genpath`, and letter case, on Windows                                                                                  | [windows_checks.m](windows_checks.m)                                         |

The Linux record was made with the locale `en_US.UTF-8`; the encoding depends
on it. The Windows record used R2026b Update 4 and ANSI code page 1252, so it
cannot tell that code page from a fixed windows-1252. macOS: nothing here was
run on it.

## Run a script again

From this folder, with a new folder or a new file as the argument, where a script takes one:

```bash
matlab -batch "release_claims('<a new folder>')"
matlab -batch "file_kinds('<a new folder>')"
matlab -batch "callable_names('<a new folder>')"
matlab -batch "class_namespace_twins('<a new folder>')"
matlab -batch "search_path_export('<a new folder>')"
matlab -batch "search_path('<a new folder>')"
matlab -batch once_misread_code
matlab -batch "property_and_method('<a new folder>')"
matlab -batch "sealed_members('<a new folder>')"
matlab -batch "priv_below_sub('<a new folder>'); class_sub_edges('<another new folder>')"
matlab -batch "class_sub_code('<a new folder>')"
matlab -batch "mlapp_naming_rules('<an app>.mlapp', '<a new folder>', '<out>.md')"
matlab -batch "windows_checks('windows-R2026b.md')"
```

The first eleven print; compare them with the sections of `matlab-checks-10.md`, `matlab-checks-17.md`, `matlab-checks-19.md`, `matlab-checks-20.md`, `matlab-checks-21.md`, `matlab-checks-22.md`, `matlab-checks-23.md`, `matlab-checks-24.md`, `matlab-checks-27.md`, `matlab-checks-18.md` and `matlab-checks-30.md`. `mlapp_naming_rules` writes a table to compare with section 4 of `matlab-checks-9.md`. `windows_checks` writes its own record, on any system. What differs in a new release is what that release changed.

A record that replaces an older one is a new file or a new section with its date. Leave out user names and home folders.
