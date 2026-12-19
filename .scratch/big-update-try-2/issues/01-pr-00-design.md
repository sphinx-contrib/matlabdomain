# 01: PR 0: The design, for review before any code

**What to build:** The maintainers can review the whole design of 1.0 without reading code: the vocabulary, the decisions and their reasons, the module map with its diagram, one spec for each planned module, the import contract and the tickets. Nothing a user sees changes; 0.x still imports and its tests still pass.

Blocked by: None (can start immediately).

Status: done

**Acceptance criteria:**

- [x] The agent-skills setup, `GLOSSARY.md` and the ADRs 0001 to 0004 are in the PR.
- [x] The module map is the architecture page of the developer docs, a Markdown page with the diagram in a fenced `mermaid` block that GitHub renders. The draft in `.scratch/big-update-try-2/` is removed or points to the page, and the folder's `README.md` links the page.
- [x] The forty module specs are beside their planned modules. 0.x still imports: the folder that holds them has no `__init__.py`.
- [x] The import contract is in the PR as text, ready for `pyproject.toml`; import-linter itself starts with PR 1.
- [x] The architecture test runs its checks 1 to 3: the diagram's rows equal the contract's layers, the row arrows link each row to the next, and the dashed arrows go down.
- [x] The Markdown formatter deferred by #377 formats the specs, the glossary, the ADRs and the tickets in pre-commit.
- [x] This spec and the tickets are in `.scratch/big-update-try-2/`: 01 to 22, one for each PR of the series, and the two docs tickets 23 and 24 that follow it.
- [x] The upstream branch `1.0-rc` is cut from `master` just before this PR, and the PR targets it.
- [x] 0.x's tests pass unchanged.

**Notes:**

- Package lines: 0.
- The specs stay out of the wheel from PR 1 on (decision 14). A wheel built from this PR alone would hold them; this PR is not released.
- Open for the maintainer before PR 1: the status of issues 23, 28 and 31, whose specs follow what MATLAB R2026b does; and the points the specs changed against the signed-off map, listed in the [module-map notes](../module-map-notes.md). [open-points.md](../open-points.md) has the whole list: what he accepted for now, what is open and what was not verified.

## Comments

- 2026-12-13: work is on the branch `big-update-try-2`. Done there: the module map moved to `docs/developer-guide/architecture.md`; the import contract is `[tool.importlinter]` in `pyproject.toml`, and the page no longer holds a copy, since every PR changes it; `tests/test_architecture.py` runs checks 1 to 3; prettier formats the Markdown files in pre-commit, with code blocks left as written and `characterization.md` excluded as a copy of a generated index.
- 2026-12-13: `1.0-rc` cut from `master` at a68b990 on sphinx-contrib. PR: https://github.com/sphinx-contrib/matlabdomain/pull/380, from `big-update-try-2` into `1.0-rc`. The PR workflow `pr-master.yml` now also runs for PRs into `1.0-rc`, so its checks run on every PR of the series.
- 2026-12-19: merged into `1.0-rc` as bcf88d6: https://github.com/sphinx-contrib/matlabdomain/pull/380. The agent review's nine findings were fixed and closed by the reviewer on Windows over ten rounds; the PR's comments hold the record. What PR 1 must take from them is under `## Comments` in ticket 02.
