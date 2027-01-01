# The 1.0 series: start here

sphinxcontrib-matlabdomain 1.0 is being built as a series of small PRs into the upstream branch `1.0-rc`, which merges into `master` once at the end. PR 0 is the design, PR 1 the foundation, PRs 2 to 21 add the rest, core first, and PR 22 removes what does not last and prepares the release. Two docs pages are outside the series. The behaviour to reach is that of the branch `big-update` (PR #373), without Simulink. `big-update` is a reference for behaviour only: it is not ported.

## Where the series stands

The tickets in [issues/](issues/) are the state; this file is not. Each ticket is one PR, and its `Status:` line says where it is:

- `ready-for-agent`: not merged. When work starts, a line under `## Comments` names the branch, and later the draft PR.
- `done`: its PR is merged into `1.0-rc`, and a line under `## Comments` links the PR.

Every PR is stacked on the one before, so the next PR is the lowest-numbered ticket from 01 to 22 that is not `done`, then 25 (PR 22). Between PR 20 and PR 22 comes the stack of `.scratch/1.0-stack/`, PRs 23 to 53 (decided on 2026-12-23, and from PR 40 on in the planning PR #441); it also holds the docs pages of tickets 23 and 24, and PR 21, rebuilt as PR 51. A ticket's `Blocked by:` line names the tickets that really gate it.

What waits for a decision of the series' author is in [open-points.md](open-points.md). A ticket also lists the open issues it touches.

## What to read

For the whole design, in this order:

1. [spec.md](spec.md): the problem, the solution, the user stories, what is out of scope.
2. [decisions.md](decisions.md): the settled decisions. The reasons for the hardest ones are the ADRs in [.agents/adr/](../../.agents/adr/).
3. [GLOSSARY.md](../../GLOSSARY.md): the terms, used the same way in prose and in code.
4. The module map, [docs/developer-guide/architecture.md](../../docs/developer-guide/architecture.md), the architecture page of the developer docs: what a build does, the layers, the file-type contract, the diagram, and the import-linter contract, which is in `pyproject.toml`. Its planning notes, [module-map-notes.md](module-map-notes.md), hold the line counts, the PR sequence, the flags and where the specs changed the signed-off outline.
5. [open-points.md](open-points.md): what is accepted for now, what is open, what was not verified.

For one PR, read only:

1. Its ticket in [issues/](issues/).
2. The spec beside each module the ticket names, `sphinxcontrib/matlab/<module>.md`. The spec is the authority for the module's interface. Read the specs of lower layers only as far as the module uses them.
3. The rows of [characterization.md](characterization.md) for the scenarios the ticket names, and the issues it cites in [../characterization/issues/](../characterization/issues/). The fixtures and snapshots are in `tests/characterization/` on the branch `big-update-characterize`.
4. `big-update`'s code only to settle a question of behaviour, with `git show big-update:<path>`.

## How a PR is done

- Branch from the branch of the PR before it. PR 0 starts from `master` once `1.0-rc` is cut. The next PR may start while this one is in review, and its pull request then has this one's branch as its base. At most three PRs of the series are open at once.
- Merge, never rebase or squash. A PR merges into `1.0-rc` with a merge commit. A fix in a lower PR reaches the PRs above it when its branch is merged into theirs.
- Build the modules the ticket names to their specs, and bring the ticket's characterization scenarios over until they pass. Where a scenario pins a defect, the spec says what changes, and the snapshot changes with it.
- The checks, run in `matlabdomain/`: `uv run pytest` (100% line and branch coverage), `uv run ruff check`, `uv run ruff format`, `uv run pyright`, and from PR 1 on `uv run lint-imports`.
- A change to an interface changes its spec in the same PR. Docs go in the same PR as the code they describe.
- Once the code passes, rewrite the spec of each module the PR builds, as [spec-rewrite.md](spec-rewrite.md) says, with the skill `doc-rewrite-eval`. The specs were written before the code, for the design, and are too dense to review.
- Review, as [review.md](review.md) says: agents review the whole PR on another system and in another harness, round by round until no finding is open, then Jason reviews it and merges. The PR description opens with a path of 20 minutes for the other maintainers.
- A decision that looks wrong is raised with its reason, never changed quietly.
- About 400 package lines a PR, tests and docs not counted; a module is never cut in half (decision 4).

## Other files here

- [notes/](notes/): what subagents found on the points raised after the design (roadmap fit, navigation build time, build commands and publishing).
- [characterization.md](characterization.md): a copy of the suite's index, with one row per scenario.
