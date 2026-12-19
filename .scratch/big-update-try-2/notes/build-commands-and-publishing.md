# Build commands, the doctree folder and publishing

An audit of 2026-12-13, by a subagent. Two questions: where does a build command put the doctree folder inside the HTML folder, and what is there about publishing a site. What follows from it for the design is in [open-points.md](../open-points.md).

## The practice

The doctree folder is never inside the folder that is published.

- `sphinx-build -M html <source> <build>` writes the HTML to `<build>/html` and the doctrees to `<build>/doctrees`.
- `sphinx-build -b html <source> <out>` puts the doctrees in `<out>/.doctrees`. A command with `-b` names a doctree folder with `-d`.
- `sphinx-autobuild <source> <build>/html -d <build>/doctrees`.

## Facts, with their source

- `-b`: the default doctree folder is `OUTPUT_DIR/.doctrees` (`sphinx/cmd/build.py`, `_parse_doctreedir`).
- `-M`: `<build>/doctrees` and `<build>/<builder>` (`sphinx/cmd/make_mode.py`). `-M` must be the first argument.
- sphinx-autobuild 2025.8.25 parses its arguments with Sphinx's parser, so it takes `-d`. It also takes `-M`, which its help and README do not name: a run of `sphinx-autobuild -M html src out` wrote `out/html` and `out/doctrees`. Without `-d` it wrote `out/.doctrees`.
- sphinx-autobuild 2025.8.25 does not loop on its own output: it ignores the output folder, the `-d` folder and the `-w` file. Its built-in ignores for `.venv` and `.git` are relative to the working folder, so the `--ignore` patterns of the quickstart's make files are needed.
- Read the Docs runs `python -m sphinx -T -b html -d _build/doctrees -D language=<lang> . $READTHEDOCS_OUTPUT/html` from the folder of `conf.py`. The doctrees are outside the published folder ([its Sphinx backend](https://raw.githubusercontent.com/readthedocs/readthedocs.org/main/readthedocs/doc_builder/backends/sphinx.py)).
- `actions/upload-pages-artifact` leaves out every entry that starts with a dot unless `include-hidden-files: true` ([its `action.yml`](https://raw.githubusercontent.com/actions/upload-pages-artifact/main/action.yml)). So it drops `.doctrees`.
- `ghp-import` copies the whole folder and filters nothing ([its source](https://raw.githubusercontent.com/c-w/ghp-import/master/ghp_import.py)). It publishes a `.doctrees` folder that is in the HTML folder.

## Where `big-update` does not follow the practice

These texts come over with the PR that brings their page or skill.

| Where                                                                                                             | Now                                                                                               | Should be                                                                                                                                                         |
| ----------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Skill `migrating-from-0x`, step 9                                                                                 | `sphinx-build -b html -n -w warnings.txt docs docs/_build/html`                                   | `sphinx-build -M html docs docs/_build -n -w warnings.txt`                                                                                                        |
| Skill `migrating-from-0x`, step 12                                                                                | `sphinx-autobuild docs docs/_build/html …`                                                        | add `-d docs/_build/doctrees`                                                                                                                                     |
| `docs/user-guide/linking-projects.rst`, "Publish from an empty output folder" and the forced rebuild further down | `sphinx-build -b html docs docs/_build/html`                                                      | `-M html docs docs/_build`. This is the command people publish from.                                                                                              |
| `docs/user-guide/builds.rst`                                                                                      | `sphinx-autobuild docs docs/_build/html --watch src …`                                            | add `-d docs/_build/doctrees`                                                                                                                                     |
| `docs/user-guide/projects-and-versions.rst`                                                                       | `-b html docs/alpha docs/_build/alpha/html`; for sphinx-multiversion only "leave `.doctrees` out" | `-M html docs/alpha docs/_build/alpha`                                                                                                                            |
| `docs/user-guide/api-check.rst` (four places), `README.rst`                                                       | `sphinx-build -b matlab-api-check docs docs/_build/api-check`                                     | `-M matlab-api-check docs docs/_build`, as `make matlab-api-check` does. Nothing is published from there, but the build does not share the HTML build's doctrees. |
| `docs/blog/README.md`                                                                                             | `-b html . _build/html`, `sphinx-autobuild . _build/html`                                         | `-M`, and `-d`                                                                                                                                                    |
| `docs/developer-guide/debugging.rst`, `.vscode/launch.json`                                                       | `-b html docs docs/_build/html`                                                                   | local only; low priority                                                                                                                                          |

Already right on `big-update`: the quickstart's `Makefile` and `make.bat` (every target through `-M`; `livehtml` with `"$(BUILDDIR)/html" -d "$(BUILDDIR)/doctrees"`), its `BUILDING_DOCS.md`, its `.gitignore` line `<docs>/_build/`, the skill `setting-up-a-project` (only `make`), `quickstart.rst`, `sphinx-primer.rst`, `apidoc.rst`, `contributing.rst`, the package's own `docs/Makefile`, tox and Read the Docs.

## Publishing: what exists

- `apidoc.rst` has a Read the Docs snippet with `build.jobs.pre_build: - scmd apidoc --conf-dir docs`.
- The skill `migrating-from-0x` names Read the Docs' `pre_build` and GitHub Actions in one line. The skill `setting-up-a-project` says "publishing from the default branch" and gives no command.
- `linking-projects.rst` mentions GitHub Pages and `404.html`.
- The package's own docs are on Read the Docs (`readthedocs.yml`: `method: uv`, `command: sync`, `groups: [docs]`, `fail_on_warning: true`).
- There is no page or section about publishing, nothing about `ghp-import`, `gh-pages` or `.nojekyll`, and `BUILDING_DOCS.md` has no section for it. `scmd quickstart` writes no CI file and no `.readthedocs.yaml`, by design (`quickstart/command.md`).

## Publishing: facts for a recommendation

- GitHub Pages from a branch: `make html`, then `ghp-import -n -p -f docs/_build/html`. `-n` adds `.nojekyll`, `-p` pushes, `-f` forces the push, `-b` names the branch (default `gh-pages`), `-o` makes one commit without history, `-c` writes a `CNAME` file ([README](https://raw.githubusercontent.com/c-w/ghp-import/master/README.md)).
- `.nojekyll` is needed because Jekyll leaves out what starts with `_`, `.` or `#` ([GitHub's page](https://docs.github.com/en/pages/setting-up-a-github-pages-site-with-jekyll/about-github-pages-and-jekyll)): Sphinx's `_static`, `_sources` and `_images` would be gone. `sphinx.ext.githubpages` also writes `.nojekyll` in every HTML build.
- A minimal `.readthedocs.yaml` for a project that installs its docs group with uv:

  ```yaml
  version: 2
  build:
    os: ubuntu-24.04
    tools:
      python: "3.13"
  sphinx:
    configuration: docs/conf.py
    fail_on_warning: true
  python:
    install:
      - method: uv
        command: sync
        groups: [docs]
  ```

  With generated API pages that are not committed, add `build.jobs.pre_build: [scmd apidoc --conf-dir docs --quiet]`.

- A MATLAB project needs no MATLAB for the build. Its submodules need no checkout: the `conf.py` the quickstart writes reads their paths from `.gitmodules`.

## Not verified

- Which version of sphinx-autobuild first took `-M`, and whether it is supported. Older versions' behaviour with doctrees in a watched folder.
- Whether GitHub Pages runs Jekyll for a site that a workflow deploys.
- Whether `scmd` is found in Read the Docs' `pre_build` with `method: uv`, and whether `uv sync` installs a MATLAB repository's own project there.
- How sphinx-multiversion handles `-d`.
