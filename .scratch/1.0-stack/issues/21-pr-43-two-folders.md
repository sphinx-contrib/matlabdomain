# 21: PR 43: `scmd apidoc` and `scmd unlisted-folders` take the Sphinx source directory and the configuration directory apart

**What to build:** both commands take the two folders that `sphinx-build` takes, in `sphinx-build`'s form: the **Sphinx source directory**, where the relative paths of `matlab_src_code_project_root` and `matlab_apidoc_output_dir` start, as a required positional argument, and the **configuration directory**, where `conf.py` is, with `--conf-dir`. Today each command takes one folder and uses it as both, so with a configuration directory apart from the Sphinx source directory the command and the build start those paths at different folders. With it, the words of the two folders change everywhere to the ones `GLOSSARY.md` now defines.

Blocked by: [the loose ends of `scmd apidoc`](20-pr-42-apidoc-loose-ends.md), which changes the same files (`apidoc/command.py`, `docs/user-guide/apidoc.rst`).

In the stack it follows PR 42, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: done

**Branch:** `1.0-pr-43-two-folders`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

Decided by the maintainer on 2026-12-31, in [the grilling of the map ticket 04](../../1.0-after-39/issues/04-two-folders-before-or-after.md); every decision below is the maintainer's. It lands before 1.0.0: the interface freezes there, `scmd` has never been released, and after 1.0.0 the change would break the `Makefile` and `make.bat` of every project that `scmd quickstart` set up.

## Where the two folders part

- **`sphinx-build --conf-dir`:** a second build of the same pages with other settings, such as `sphinx-build --conf-dir ci/strict docs out`. Today `scmd apidoc --conf-dir ci/strict` starts the project root and the output folder at `ci/strict`, the build at `docs`. This is the case the commands get wrong.
- **sphinx-multiproject:** one `conf.py` in `docs` and a Sphinx source directory `docs/<project>` for each project. The docs (`projects-and-versions.rst`) avoid the problem with a `conf.py` in each project folder.
- **sphinx-multiversion:** it passes `-c` for each version. The commands do not run per version: the API pages are written in the checkout and committed.

## Today

- `scmd apidoc -c/--conf-dir FOLDER`, default the working folder; its help says "the folder of conf.py, the Sphinx source folder" (`apidoc/command.py`, `_parser` and `main`, which calls the folder `source`).
- `scmd unlisted-folders DOCS`, a required positional folder used as both (`unlisted_folders.py`, `_parser` and `main`).

## The interface

```console
scmd apidoc SPHINX_SOURCE_DIRECTORY [--conf-dir CONFIGURATION_DIRECTORY] ...
scmd unlisted-folders SPHINX_SOURCE_DIRECTORY [--conf-dir CONFIGURATION_DIRECTORY]
```

- `SPHINX_SOURCE_DIRECTORY` is required in both commands, as `SOURCE_DIR` is in `sphinx-build`: no default to the working folder. Run inside `docs`, the line is `scmd apidoc .`.
- `-c/--conf-dir`: Sphinx's name for the option, kept by the naming rule of `GLOSSARY.md` (a Sphinx thing has Sphinx's word). Its default is the Sphinx source directory.
- Help lines: "the Sphinx source directory, where the pages are" and "the configuration directory, where conf.py is (default: SPHINX_SOURCE_DIRECTORY)". The metavars and help lines use the glossary words, not `sphinx-build`'s `SOURCE_DIR` and `PATH`.
- No guard of its own. A command line of today, `scmd apidoc --conf-dir docs` run above `docs`, gets argparse's usage error, "the following arguments are required: SPHINX_SOURCE_DIRECTORY", with exit code 2, as `sphinx-build --conf-dir docs` does. So a line written for the old meaning fails, and never writes pages from another folder.

## What changes with it

- **The files `scmd quickstart` writes:** `Makefile.jinja` and `make.bat.jinja` call `scmd apidoc "$(SOURCEDIR)"` (with `--check`, `--quiet` as today), the pre-build of `livehtml` becomes `scmd apidoc . --quiet`, and the comment in `conf.py.jinja` shows the new line. Their snapshots (`CH-QSTART-01`), `tests/quickstart_write/` and `quickstart/write.md` follow.
- **The words of the two folders:** "Sphinx source folder" becomes **Sphinx source directory**, and "configuration folder" **configuration directory**, wherever they are left: about 20 lines in the docs pages (`building.rst`, `configuration.rst`, `sidecars.rst`, `apidoc.rst`, `unlisted-folders.rst`, `quickstart.rst`, `warnings.rst`, `projects-and-versions.rst`, `sphinx-primer.rst`, `architecture.md`, `CHANGES.rst`), and about 70 in the modules, their specs, the tests and the skill `setting-up-a-project`. Error and warning texts that say it change with their snapshots. The two glossaries and their `:term:` links already changed in the planning PR.
- **Long forms:** every command line that this PR touches, in the docs, the quickstart files, the skill, the help and the error texts, writes the long form of each option (`--conf-dir`, not `-c`). The rule is in `AGENTS.md`.
- **The examples:** the help, `docs/user-guide/apidoc.rst`, `unlisted-folders.rst`, `projects-and-versions.rst`, and every other example of `--conf-dir` or of the old positional.
- **The gauntlet:** `test_slow/gauntlet/gauntlet.py` calls `apidoc -c docs`, which ends with a usage error once the positional is required. It calls `apidoc docs` instead.
- **The ticket of sphinx-autobuild** ([ticket 24](24-pr-46-sphinx-autobuild-docs.md), PR 46): its pages show the pre-build line of `livehtml`, which this PR changes. Whichever lands second takes the other's line.

**Modules and their specs:** [`apidoc.command`](../../../sphinxcontrib/matlab/apidoc/command.md), [`unlisted_folders`](../../../sphinxcontrib/matlab/unlisted_folders.md), [`command`](../../../sphinxcontrib/matlab/command.md) (the shared reading of `conf.py`), [`quickstart.write`](../../../sphinxcontrib/matlab/quickstart/write.md) and its templates, [`quickstart.command`](../../../sphinxcontrib/matlab/quickstart/command.md); the other modules only for the word.

## Acceptance criteria

- [ ] Both commands take `SPHINX_SOURCE_DIRECTORY`, required, and `-c/--conf-dir CONFIGURATION_DIRECTORY`, with the help lines above; without the positional each ends with argparse's usage error and exit code 2.
- [ ] A test row runs each command with the configuration directory apart from the Sphinx source directory, and checks that the paths start where the build starts them: the pages land in `matlab_apidoc_output_dir` from the Sphinx source directory, and a build with the same two folders reads them.
- [ ] The files `scmd quickstart` writes call `scmd apidoc` with the Sphinx source directory, and a project they set up builds and checks its API pages with `make apidoc`, `make apidoc-check` and `make livehtml` (and `make.bat`) as before.
- [ ] No text of the package, its docs, its specs, its tests or its skills says "Sphinx source folder" or "configuration folder", except in `.scratch` records and in the release notes of a version already out.
- [ ] Every command line this PR touches writes the long form of each option.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The gauntlet is run with its new call of `scmd apidoc`, and its API pages and API check match the baseline.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-30: from the maintainer's review of PR 39 (#440), decision B. The maintainer: "source-dir" is overloaded; the option names follow the glossary.
- 2026-12-31: moved from `.scratch/scmd-two-folders/issues/01-sphinx-source-folder-and-configuration-folder.md` into the stack, after the grilling of map ticket 04. The open points (when, and the names) are decided above. On the way the glossary changed: a Sphinx thing has Sphinx's word, so the two folders are the **Sphinx source directory** and the **configuration directory**, and the option keeps Sphinx's name `--conf-dir`.
- 2027-01-01: branch `1.0-pr-43-two-folders`, from PR 42 (#446), whose second round is under review. PRs 40 (#444) and 41 (#445) merged, so tickets 18 and 19 are done. The lessons of the reviews of PR 41 and PR 42 are added to `lessons.md`.
- 2027-01-01: draft PR [#447](https://github.com/sphinx-contrib/matlabdomain/pull/447). `matlab_apidoc_templatedir` starts at the Sphinx source directory, as the other `matlab_*` paths, which the ticket did not say; the PR asks the maintainer. New beside the ticket: the error `the Sphinx source directory '<x>' is not a folder.`, as `sphinx-build` stops without its source directory. The `-d` of the `livehtml` line became `--doctree-dir`, since the PR touches that line.
- 2027-01-02: done. PR 43 merged as [#447](https://github.com/sphinx-contrib/matlabdomain/pull/447).
