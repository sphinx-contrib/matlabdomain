# Evaluation report: README.rst for 1.0.0 (label: readme)

Page: `README.rst` in the worktree `1.0-pr-22-polish-for-1.0.0`. Snapshots: `pages/old/README.rst`, `pages/new/README.rst` in this folder.
Reader: a MATLAB developer who finds the project on GitHub or PyPI, may have used 0.x.
Models: sealed-question writer opus, readers haiku (3 per page per question set), lost-facts audit opus, grader sonnet. Seed of both blind gradings: 2026-12-21.

## Verdict: better

Mean grade on the open questions went from 2.00 to 5.67 of 6. The gap, 3.67, is far over a tenth of the maximum (0.6). All 6 open questions changed for the better, by the grade and by the key-point share: every new reader scored above every old reader on each.

The sealed questions barely moved: 0.17 to 0.50 of 3. The gap, 0.33, is just over a tenth of the maximum (0.3), but it comes from one question (Q1, 0.5 to 1.5), no sealed question changed by the `--compare` rule, and both pages score near zero. So the open questions improved and the sealed ones did not in any real sense: **the page was fitted to its questions**. What the sealed questions ask (below) is detail that a readme links out to: `matlab_auto_link` for "See also" links, `matlab_src_sidecar_suffixes` and `mat:autosidecar`, and the Zenodo DOI and entry of `CITATION.bib`. Neither page answers them; the new page answers them less wrongly (no contradiction left).

## Grades

| | old | new |
| --- | --- | --- |
| Open, mean of 6 | 2.00 (sets 2.0, 2.0, 2.0) | 5.67 (sets 5.5, 6.0, 5.5) |
| Open, per question (max 3) | 1.5, 0.0, 0.0, 1.5, 1.5, 1.5 | 3.0, 2.0, 3.0, 3.0, 3.0, 3.0 |
| Sealed, mean of 3 | 0.17 (sets 0.5, 0.0, 0.0) | 0.50 (sets 0.5, 0.5, 0.5) |
| Sealed, per question (max 3) | 0.5, 0.0, 0.0 | 1.5, 0.0, 0.0 |

## Key-point share

| | old | new |
| --- | --- | --- |
| Open, page | 29%, 3 contradicted | 96%, 0 contradicted |
| Open, per question | 33, 0, 0, 33, 56, 50 | 100, 78, 100, 100, 100, 100 |
| Sealed, page | 4%, 2 contradicted | 11%, 0 contradicted |
| Sealed, per question | 11, 0, 0 | 33, 0, 0 |

Changed, old to new (`score.py --compare`): open, by grade and by key points, Q1 to Q6 all better. Sealed: none.

## Contradicted key points

None on the new page. On the old page:

- Open Q2 (b), Python 3.11+ and Sphinx 8.0+, by 3 of 3 readers: "The package is tested with Python 3.10 or later and Sphinx 7.2.0 or later."
- Sealed Q1 (b), `matlab_auto_link`, by 2 of 3 readers: the old page lists the setting as 0.x and its note says 0.x settings "do not work here", so readers said "See also" links do not work in 1.0.

## Regressions

None by grade or key-point share. The one open key point the new page does not always carry: Q2 (a), the second command name `sphinxcontrib-matlabdomain`, missed by 2 of 3 new readers ("The install also gives the scmd command"). The name is on the page, in a parenthetical clause. Not misleading, left as is.

## Length and words read (side information)

| | old | new |
| --- | --- | --- |
| Words (`words_read.py` counter) | 1422 | 1110 |
| Words (`wc -w`) | 1458 | 1136 |
| Mean words read, open | 450 (1 `not_on_page`, 0 `quote_not_found`) | 399 (0, 0) |
| Mean words read, sealed | 700 (0, 0) | 455 (0, 0) |

The page is over the outline's word guide (600 to 900 by `wc -w`): the audit fixes added conditions (napoleon must be listed, where skills go for each agent, the quickstart build step, `primary_domain`, the blank line before a field list). Every section earns its place; left over.

## Lost-facts audit (opus)

109 items of the old page: 36 kept, 35 moved (to the 1.0 docs pages and CHANGES.rst, which the page links to), 30 deleted on purpose (0.x settings, directives, module index, outdated demo; each with its source), 8 lost.

Restored on the page:

- "modelled after the Python autodoc" and "usage is the same as for documenting Python code": now "as Sphinx's autodoc does for Python".
- `primary_domain = "mat"` and "do not set the primary domain" when documenting Python too: one bullet in "conf.py by hand".
- "a blank comment line before the parameter descriptions": now stated beside the example, as reST.

Left lost on purpose: "`matlab_class_signature` added in 0.20.0" (0.x history, kept in the 0.x readme on PyPI); "a comment after a property is its help" (a help-text detail; the docs say where help is found; not readme material); "Python and MATLAB documented together since 0.10.0" (covered by the `primary_domain` bullet).

Contradictions fixed:

- "A wrong `matlab_*` name or value stops the build": now "a wrong `matlab_*` name, or a wrong value of a setting the build uses".
- The build command right after `scmd quickstart` (`sphinx-build -M html docs docs/_build`) skipped installing the docs dependencies (the theme): now "install the docs dependencies as the report says, and build in the docs folder with `make html`".

Imprecisions fixed: `sphinx.ext.napoleon` must be added to `extensions`; Markdown sidecar docs need `myst_parser` in `extensions`; stable addresses only in an HTML build and sidecar rendering only when turned on ("can also"); quickstart adds dependencies and git lines or prints them; a relative `matlab_src_code_project_root` is relative to the Sphinx source folder; `scmd apidoc` needs both settings; `scmd skills install` goes to `.github/skills` by default, with `-d .claude/skills` or `.agents/skills` for Claude and Codex.

Not fixed, outside this document: `docs/CHANGES.rst` heads the section "1.0.0 (Unreleased)"; `docs/user-guide/building.rst` has the same over-broad "A wrong matlab_* name or value stops the build" wording; the `tests.yml` badge shows only the monthly and manual runs (runs called from "PR master" count to that workflow). Read the Docs `latest` and the `blob/master/CITATION.bib` link show 1.0 content only once 1.0 is on master.

The audit changed the page before any reader saw the new version, so no answers were voided: all new-page readers read the final page.

## Departures from the outline

- `primary_domain` was dropped in the outline and is back, as an optional bullet (audit: lost fact still true; quickstart writes it).
- No other departure. The outline had no stop, by the brief.

## Checks

- `uv run pytest -q -p no:randomly tests/test_documentation.py tests/test_wheel.py tests/test_build_commands.py --no-cov`: 28 passed.
- `uvx pre-commit run --files README.rst`: all hooks passed (doc8, codespell, rst hooks).
- `uv run sphinx-build -W --keep-going -n -b html docs <working folder>/html -d <working folder>/doctrees -q`: exit 0, no warnings.
- `uvx --from readme-renderer python -m readme_renderer README.rst -o readme.html`: renders, no system messages; headings and 32 links checked in the HTML. Not looked at on GitHub itself.
- No `big-update`, `1.0-rc`, PR or decision number, CHF-/E2E- ID or `.scratch` link on the page.
- Inbound links: no file links into README.rst sections; `pyproject.toml` (`readme`), `MANIFEST.in` and the tests name the file only.

## Not done

- The rendered page was not viewed on GitHub; only the PyPI renderer output was checked.
- Possible unmeasured addition, for the user to decide: one line each on `matlab_auto_link` ("See also" links), sidecar docs turned on with `matlab_src_sidecar_suffixes`, and the Zenodo DOI. The sealed questions are used up, so such an edit would not be measured.

## Files

- Page: `/home/jason/Desktop/sphinx_workspace/matlabdomain/.claude/worktrees/1.0-pr-22-polish-for-1.0.0/README.rst`
- Working folder: `/tmp/claude-1000/s/390888882913/scratchpad/rewrite/readme/` (outline.md, pages/, answers/, grader/, grader-sealed/, sealed/, score-open.txt, score-sealed.txt, readme.html)
