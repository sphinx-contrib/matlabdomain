# Reader questions for sphinxcontrib/matlab/skills/command.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from the code, tests, pyproject.toml, the ticket and the decisions in the worktree, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What is `scmd skills` for, and which skills ship with the PR that brings it?

Key points:

- (a) it lists the agent skills that ship with sphinxcontrib-matlabdomain and copies them into a project, where an agent tool reads them from its own folder: GitHub Copilot from `.github/skills` (the default), Claude from `.claude/skills`, Codex from `.agents/skills`
- (b) PR 20 ships one skill, `setting-up-a-project` (its `SKILL.md` and `scripts/group_warnings.py`), which tells an agent how to set up the docs of a MATLAB project that has none, with `scmd quickstart`; `migrating-from-0x` comes with PR 21, and the skills scenarios pass only then
- (c) skills are not core: by the decisions, quickstart and skills may slip past 1.0.0 without blocking it

Source: sphinxcontrib/matlab/skills/command.py, `_parsers` (description, epilog, `--dest` help), `_DEFAULT_DEST`; sphinxcontrib/matlab/skills/setting-up-a-project/SKILL.md (front matter); tests/test_cli.py, `test_skills_runs_without_the_file_types`; .scratch/big-update-try-2/issues/21-pr-20-skills-command.md ("What to build", Notes); .scratch/big-update-try-2/decisions.md, decision 7.

## Q2. What does `skills.command` take from the shared `command` module, and where does it sit in the import contract?

Key points:

- (a) it imports only `EXIT_OK`, `EXIT_PROBLEMS`, `EXIT_USAGE`, `add_version_flag` and `fail` from `sphinxcontrib.matlab.command` (0, 1, 2); `add_version_flag` gives `-V`/`--version`, which prints `scmd skills <version>` and exits 0
- (b) `fail(prog, message, code)` prints `<prog>: error: <message>` on stderr and returns the code (default `EXIT_USAGE`), never exiting; `_install` calls it with `<prog> install` for a `DIR` that is no folder (code 2), for each existing `DIR/NAME` (its return ignored; the closing `Nothing copied; --force replaces them.` is printed directly, then 1 is returned), and for a failed copy (code 1)
- (c) in the import-linter layers, `skills` shares a layer with `api_check` and `apidoc` (independent of each other), below `quickstart` and `cli | extension` and above `command`

Source: sphinxcontrib/matlab/skills/command.py, imports and `_install`; sphinxcontrib/matlab/command.py, `EXIT_*`, `fail`, `add_version_flag`; pyproject.toml, `[tool.importlinter]` layers contract; tests/test_skills.py, `test_the_version_line`.

## Q3. I add a new script `scripts/check_links.py` to `setting-up-a-project` and name it in its `SKILL.md`. What do I have to do so it ships, passes the tests and keeps the coverage gate?

Key points:

- (a) nothing in the module or in `pyproject.toml`: the package-data glob `"sphinxcontrib.matlab.skills" = ["*/**/*"]` puts every file of a skill folder in the wheel whose name and folders do not start with `.` (with `include-package-data = false`), and `tests/test_wheel.py` checks that skill files, nested folders included, are in the wheel
- (b) the script is measured for coverage as a file of its folder (`source` includes `sphinxcontrib/matlab/skills`), and the combined report fails under 100% line and branch coverage, so it needs tests; those load it from its file with `runpy.run_path`, as an agent runs it, never by import
- (c) it must not import the package (`test_no_script_imports_the_package`), `SKILL.md` must name it by the path `setting-up-a-project/scripts/check_links.py` (`test_a_skill_names_only_scripts_of_its_own_folder`), and a script of the same name in another skill must be the same bytes (`test_scripts_of_one_name_are_the_same_file_in_every_skill`)

Source: pyproject.toml, `[tool.setuptools]`, `[tool.setuptools.package-data]`, `[tool.coverage.run]` and the comment above `[tool.coverage.report]`; .github/workflows/tests.yml (`coverage report --fail-under=100`); tests/test_wheel.py; tests/test_skills.py, module docstring, `group_warnings` helper, `test_no_script_imports_the_package`, `test_a_skill_names_only_scripts_of_its_own_folder`, `test_scripts_of_one_name_are_the_same_file_in_every_skill`.
