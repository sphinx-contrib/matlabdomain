# 01: `scmd apidoc` and `scmd unlisted-folders` take the Sphinx source folder and the configuration folder apart

Status: needs-triage

**What to build:** both commands take the two folders that `sphinx-build` takes, under the words of `GLOSSARY.md`: the **Sphinx source folder**, where the relative paths of `matlab_src_code_project_root` and `matlab_apidoc_output_dir` start, and the **configuration folder**, where `conf.py` is. Today each command takes one folder and uses it as both, so with a configuration folder apart from the Sphinx source folder the command and the build start those paths at different folders.

## Where they part

- **`sphinx-build -c`:** a second build of the same pages with other settings, such as `sphinx-build -c ci/strict docs out`. `scmd apidoc -c ci/strict` starts the project root and the output folder at `ci/strict`, the build at `docs`. This is the case the commands get wrong today.
- **sphinx-multiproject:** one `conf.py` in `docs` and a Sphinx source folder `docs/<project>` for each project. The docs (`projects-and-versions.rst`) avoid the problem with a `conf.py` in each project folder, which `scmd apidoc --conf-dir docs/<project>` reads.
- **sphinx-multiversion:** it passes `-c` for each version. The commands do not run per version: the API pages are written in the checkout and committed.

## Today

- `scmd apidoc -c/--conf-dir FOLDER`, default the working folder; its help says "the folder of conf.py, the Sphinx source folder" (`apidoc/command.py`, `_parser` and `main`, which calls the folder `source`).
- `scmd unlisted-folders DOCS`, a positional folder used as both (`unlisted_folders.py`, `main`).

## Proposed

Words of the glossary in the interface, and the order of `sphinx-build`:

```console
scmd apidoc [SPHINX_SOURCE_FOLDER] [-c CONFIGURATION_FOLDER]
scmd unlisted-folders [SPHINX_SOURCE_FOLDER] [-c CONFIGURATION_FOLDER]
```

- `SPHINX_SOURCE_FOLDER` defaults to the working folder; `-c/--configuration-folder` defaults to the Sphinx source folder. No "source dir" or "conf dir" in an option, a metavar or a help line: `GLOSSARY.md` avoids "source directory, source dir" and "configuration directory, config folder", and "source" alone also means MATLAB code here.
- `-c` stays the short form, as in `sphinx-build`.
- A command line of today, `scmd apidoc -c docs` run above `docs`, would read `conf.py` from `docs` and start the paths at the working folder: a silent change. Refuse `-c` without a Sphinx source folder named, with an error that shows the new form.
- The help, `docs/user-guide/apidoc.rst`, `unlisted-folders.rst`, `projects-and-versions.rst` and every other example of `--conf-dir` change with it; a test row runs each command with the two folders apart and checks that the pages and the build agree.

## Open

- [ ] When: before 1.0.0 (the interface freezes there; breaking it now costs only the examples in the docs) or after, with the docs saying meanwhile that the two folders must be the same.
- [ ] The names: `SPHINX_SOURCE_FOLDER` and `--configuration-folder`, or shorter ones that the glossary also allows.

## Comments

- 2026-12-30: from the maintainer's review of PR 39 (#440), decision B. The maintainer: "source-dir" is overloaded; the option names follow the glossary.
