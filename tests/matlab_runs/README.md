# Recorded MATLAB runs

What MATLAB does is settled by running it on a small example, never from memory ([ADR 0006](../../.agents/adr/0006-follow-matlab.md)). This folder holds those runs. A test or a spec that rests on one names its file and section.

A recorded run holds:

- **the example:** the files, or the script that writes them;
- **the release:** each MATLAB release it was run in, with its update, and the system;
- **what MATLAB printed,** trimmed, with paths relative to the example;
- what follows from it.

| Run                                        | What it shows                                                                                                                   | Script                                           |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| [matlab-checks-3.md](matlab-checks-3.md)   | badly named folders and files, keywords as names, members that no `.m` file declares, a script whose local functions come first | none: the files are described                    |
| [matlab-checks-4.md](matlab-checks-4.md)   | which comment block is the help, names outside ASCII, the signature `help` shows, the default encoding, an unclosed `%{`        | none: the files are described                    |
| [matlab-checks-8.md](matlab-checks-8.md)   | what each `Access` value means, a tab after a command's name                                                                    | none: the files are described                    |
| [matlab-checks-10.md](matlab-checks-10.md) | what depends on the release: R2024a, R2024b, R2025b, R2026a and R2026b side by side                                             | [release_claims.m](release_claims.m)             |
| [matlab-checks-11.md](matlab-checks-11.md) | a `%{` after code, at the end of its line                                                                                       | [inline_block_comment.m](inline_block_comment.m) |
| [matlab-checks-12.md](matlab-checks-12.md) | which white space may stand beside `%{` and `%}`, and which characters end a line                                               | [block_comment_blanks.m](block_comment_blanks.m) |
| [matlab-checks-13.md](matlab-checks-13.md) | where a form feed and a vertical tab end a line, and how the lines are numbered                                                 | [form_feed_line_ends.m](form_feed_line_ends.m)   |
| [matlab-checks-14.md](matlab-checks-14.md) | whose help a comment after a form feed or a vertical tab is                                                                     | [form_feed_help.m](form_feed_help.m)             |
| [matlab-checks-15.md](matlab-checks-15.md) | whose help a comment is when members, comments or the keyword share a line                                                      | [form_feed_members.m](form_feed_members.m)       |
| [matlab-checks-16.md](matlab-checks-16.md) | how far the text of a comment goes when a line holds several comments or code                                                   | [form_feed_runs.m](form_feed_runs.m)             |
| [matlab-checks-17.md](matlab-checks-17.md) | what an empty file, a help-only file and a file with local functions first are, and the files MATLAB reads by name              | [file_kinds.m](file_kinds.m)                     |
| [linux-R2026b.md](linux-R2026b.md)         | the encoding of a file that is not UTF-8, the order of `genpath`, and letter case, on Linux, to compare with a run on Windows   | [windows_checks.m](windows_checks.m)             |
| [windows-R2026b.md](windows-R2026b.md)     | the encoding of a file that is not UTF-8, the order of `genpath`, and letter case, on Windows                                   | [windows_checks.m](windows_checks.m)             |

The Linux record was made with the locale `en_US.UTF-8`; the encoding depends
on it. The Windows record used R2026b Update 4 and ANSI code page 1252, so it
cannot tell that code page from a fixed windows-1252. macOS: nothing here was
run on it.

## Run a script again

From this folder, with a new folder or a new file as the argument:

```bash
matlab -batch "release_claims('<a new folder>')"
matlab -batch "file_kinds('<a new folder>')"
matlab -batch "windows_checks('windows-R2026b.md')"
```

The first two print; compare them with the sections of `matlab-checks-10.md` and `matlab-checks-17.md`. The third writes its own record, on any system. What differs in a new release is what that release changed.

A record that replaces an older one is a new file or a new section with its date. Leave out user names and home folders.
