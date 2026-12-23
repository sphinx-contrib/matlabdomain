# Checks of rows F and G: quickstart, apidoc, performance (ticket 07)

Run on 2026-12-23 for [ticket 07](../issues/07-rows-f-and-g.md), on Linux, with this branch at `f77a68a7`, Python 3.15.2 and Sphinx 9.2.0. The projects were copies in a scratch folder. Nothing was run on Windows.

## 1. Values of `matlab_apidoc_tocfile` (F3)

One file `f.m` with `matlab_apidoc_output_dir = 'API'`; `scmd apidoc` ended with exit code 0 for every value.

| Value                                                            | Root page written    | Result                                                                        |
| ---------------------------------------------------------------- | -------------------- | ----------------------------------------------------------------------------- |
| `.`, `..`                                                        | `..rst`, `...rst`    | the build warns `toctree contains reference to nonexisting document 'global'` |
| `index.rst`                                                      | `index.rst.rst`      | builds                                                                        |
| `a:b`, `aux`, `a.`, `a*b`                                        | the value and `.rst` | builds on Linux; Windows does not take `a:b` and `a*b`, and `aux` is a device |
| `übersicht`, `a b`, a leading space, `a%b`, `~7Ex`, a line break | the value and `.rst` | builds                                                                        |

## 2. The answers file after a dry run (F2)

`scmd-quickstart.toml` held `# my own notes`. `scmd quickstart -n .`, with an empty reply to every question, wrote the twelve answers over it without a question.

## 3. The generated `Makefile` (F8)

GNU Make 4.3, the `Makefile` without uv: `make html`, `make clean html SPHINXOPTS=-n`, `make apidoc-check` and `make matlab-api-check` end with exit code 0. `make livehtml` was not run.

## 4. A large project with shibuya (F5)

The `.m` files of fieldtrip (5,332), set up by `scmd quickstart -q`: shibuya 2026.7.12, 41 API pages. A full build with `-j 6` takes 9.8 s. Looked at: the API index, a namespace page and a page of the global namespace, in light, dark and at a width of 375 px. Nothing is broken, and nothing scrolls sideways at 375 px. The sidebar lists 38 pages named like "Global (401-500)", which say nothing of what is in them.

## 5. `remove_owned` in a build with no change (G1)

The site of check 4: 8,365 files below `mat/`. Three builds each, in turn, timed in one process; the walk of `mat/` is not counted.

|            | Whole build    | `remove_owned`, two calls |
| ---------- | -------------- | ------------------------- |
| as it is   | 3.42 to 3.47 s | 1.74 to 1.79 s            |
| the sketch | 1.84 to 1.87 s | 0.18 to 0.19 s            |

A profile puts almost all of the time in `_through_link`, called 33,462 times: for each file, as a candidate and as one to keep, it looks at every folder up to the root again.

The sketch only measures; it stops instead of removing a file. Within one call it:

- asks `_through_link` once for each folder, and looks at the file itself with one `os.lstat`;
- compares a file with `keep` before it reads it, so a file that stays is not read.
