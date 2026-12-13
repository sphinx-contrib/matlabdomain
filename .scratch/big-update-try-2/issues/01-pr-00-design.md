# 01: PR 0: The design, for review before any code

**What to build:** The maintainers can review the whole design of 1.0 without reading code: the vocabulary, the decisions and their reasons, the module map with its diagram, one spec for each planned module, the import contract and the tickets. Nothing a user sees changes; 0.x still imports and its tests still pass.

Blocked by: None (can start immediately).

Status: ready-for-agent

**Acceptance criteria:**

- [ ] The agent-skills setup, `GLOSSARY.md` and the ADRs 0001 to 0004 are in the PR.
- [ ] The module map is the architecture page of the developer docs, a Markdown page with the diagram in a fenced `mermaid` block that GitHub renders. The draft in `.scratch/big-update-try-2/` is removed or points to the page, and the folder's `README.md` links the page.
- [ ] The forty module specs are beside their planned modules. 0.x still imports: the folder that holds them has no `__init__.py`.
- [ ] The import contract of the map's section 5 is in the PR as text, ready for `pyproject.toml`; import-linter itself starts with PR 1.
- [ ] The architecture test runs its checks 1 to 3: the diagram's rows equal the contract's layers, the row arrows link each row to the next, and the dashed arrows go down.
- [ ] The Markdown formatter deferred by #377 formats the specs, the glossary, the ADRs and the tickets in pre-commit.
- [ ] This spec and the tickets are in `.scratch/big-update-try-2/`: 01 to 22, one for each PR of the series, and the two docs tickets 23 and 24 that follow it.
- [ ] The upstream branch `1.0-rc` is cut from `master` just before this PR, and the PR targets it.
- [ ] 0.x's tests pass unchanged.

**Notes:**

- Package lines: 0.
- The specs stay out of the wheel from PR 1 on (decision 14). A wheel built from this PR alone would hold them; this PR is not released.
- Open for the maintainer before PR 1: the status of issues 23, 28 and 31, whose specs follow what MATLAB R2026b does; and the points the specs changed against the signed-off map, listed in the map's last section. [open-points.md](../open-points.md) has the whole list: what he accepted for now, what is open and what was not verified.
