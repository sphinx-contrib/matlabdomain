# big-update-try-2: decisions

The settled decisions for restarting the 1.0 work. The reasons for the hardest-to-reverse ones are ADRs in `.agents/adr/`; the vocabulary is `GLOSSARY.md`.

## How the work lands

1. `big-update-try-2` starts from `master` plus the agent-skills setup. `big-update` and #373 stay untouched, as the reference for behaviour only (ADR 0001).
2. PRs go into the upstream branch `1.0-rc`, cut from `master` just before PR 0, which merges into `master` once at the end. A PR may leave the branch red only for a reason it states.
3. PR 0 is design only: the agent-skills setup, the glossary, the ADRs, the module map, the module specs, the import-linter contract and the tickets. Maintainers review the design before any code.
4. A PR aims at about 400 lines of package code. The target is soft: module boundaries come first, and a PR never cuts a module in half. Tests and docs do not count; docs go in the same PR as the code they describe, and a little drift on `1.0-rc` is fine, large drift is not. The foundation PR (the first code PR) may be as large as it needs to be.
5. Each PR's successor is opened as a draft stacked on it. The review window is about 3 working days; after it, the author reviews and merges into `1.0-rc`. Branches must be up to date with `1.0-rc` before merging; no merge queue.
6. One ticket per PR. A ticket lists its modules and their specs, the characterization tests it brings over, its estimated package lines, the upstream issues it really closes, and the reason for anything it leaves red.

## Scope

7. The feature target is `big-update`'s, without Simulink (which stays on its own branch until it is one more file type). PRs go core-first, so quickstart, skills and possibly api-check can slip past 1.0.0 without blocking it.
8. The foundation PR builds 1.0 behaviour directly: the layers, the file-type contract with `.m` as one file type, the project walk, MATLAB-native names and config. It does not rebuild 0.x behaviour first.

## Method

9. Not a port. `big-update`'s behaviour is first pinned by a characterization suite: end-to-end snapshot tests (normalized doctree text, `objects.inv`, warnings, generated `.rst`) over fixture projects grouped by feature, passing on `big-update`, with known defects tagged. Specs are extracted from it, and each PR brings its tests over and makes them pass.
10. The module map's permanent home is the architecture page of the developer docs, with a mermaid diagram. A test keeps the diagram and the import-linter contract in agreement. PR 0 moved the draft there: [docs/developer-guide/architecture.md](../../docs/developer-guide/architecture.md).
11. The feature spec and the tickets live in `.scratch/big-update-try-2/`.

## Design rules

12. Modules form acyclic layers, counting every import (also inside functions and under `TYPE_CHECKING`) and every run-time call. Sphinx event callbacks are connected only in `setup()`. No recursion: loops with an explicit stack, `os.walk` with pruning, the tree-sitter cursor and query API. The layer order is an import-linter contract in `pyproject.toml`, run in pre-commit and CI, starting from the contracts of commit `b8bf8fb` (ADR 0002).
13. `.m` is one file type among many. One file-type contract in a low layer; the file types are listed in one module of their own, and `setup()` passes the list in; no global registry and no registration on import. A file type has a project part and, when it brings its own kind of object, a page part (ADR 0003).
14. Each module `x.py` has a spec `x.md` beside it, left out of the wheel. Sections: purpose; layer and allowed imports; public interface; invariants; errors and warnings; the end-to-end scenarios that cover it. What has a spec section is public; helpers start with `_` and have none. The first `.md` brings in the Markdown formatter deferred by #377.
15. The code is one package, `sphinxcontrib/matlab/`. Its `__init__.py` holds `setup()`, which calls `extension.setup`. The [module-map notes](module-map-notes.md) give the options that were weighed. The extension name `sphinxcontrib.matlab` stays.

## Python practice

16. Follow standard Python practice and the tools' rules. Keep the current Ruff rule sets; use Ruff's `convention = "numpy"` for docstrings, with a one-line summary (no D205 exception); pyright in `standard` mode. Each TEMPORARY ignore from #377 goes when its module is replaced. A remaining suppression is one line, names the rule and gives the reason. No `from __future__ import annotations`.

## Standing decisions carried over from the 1.0 work

17. End-to-end coverage comes first, then unit tests; the slow real-project runs (the gauntlet) stay outside PR CI. The fast suite keeps a 100% line and branch gate, Windows and Linux combined, nothing faked; `# pragma: no cover` only with a reason; dead code is deleted. A fix's test goes into an existing table or scenario first.
18. A file type is an add: no module outside a file type's own names it.
19. Big files are fine; the connections between modules are what matter. Splitting files is not a goal.
20. A tool writes only where the user pointed it: a build writes only to its output and doctree folders; `scmd apidoc` and `scmd quickstart` are commands that write into the project.
21. Project files are trusted (`conf.py`, help text and sidecar docs are full reST); reader limits are for robustness, not security.
22. Each tool checks only the `matlab_*` values it uses; an unknown `matlab_*` name is an error everywhere. Every new config value starts with `matlab_`.
23. Clean break: path references and `mat-` anchors replace dotted names, no legacy anchors or aliases, and a removed option raises `ConfigError` naming its replacement (ADR 0004). `matlab_src_code_project_root` is relative to the Sphinx source directory. 0.x's `module` is replaced by two objects, and `mat:namespace` is the main one: it documents a namespace as one object, across all of its namespace folders. `mat:folder` documents a single folder by path (a plain folder, a private folder, or one folder of a namespace); it cannot stand for a namespace, because a namespace can span several folders.
24. Private folders are in scope; a class folder's `private/` items are not methods. `+internal` namespaces get no special handling.
25. Classes document attributes as flags, abstract methods, events and enumeration arguments; no `mat:classmethod`; `get.`/`set.` methods and dotted converters are not documented. A class's page lists its inherited members by name, one line for each superclass of the project, and describes them in full only with `:inherited-members:` or `matlab_inherited_members` (off by default). A member comes from the superclass that MATLAB takes it from (changed on 2026-12-26: [ADR 0007](../../.agents/adr/0007-list-inherited-members.md), [spec](../inherited-members/spec.md)).
26. Stay on Sphinx's class-based autodoc `Documenter` until Sphinx deprecates it. A deprecation warning raised by the package's own code fails the suite.
27. `data_version` is bumped on every change to the domain data or the cached objects.
28. tree-sitter and tree-sitter-matlab are pinned exactly; every bump is judged by reading the releases.
29. Support: Python 3.11 to 3.15 and Sphinx 8.0 or later; Linux and Windows on x86-64, macOS on arm64; case-insensitive file systems best effort. CI tests every supported Python on all three systems (for now, from 2026-12-21, the checks of a PR test macOS only through its file system: a Linux job on a casefold ext4 folder, since macOS runners held PRs up; the monthly run and a run by hand test macOS itself), plus the oldest dependencies on 3.11 and the last Sphinx 8 release on 3.12. The next Python prerelease (3.16) and Sphinx dev (on 3.15) run as experimental jobs: they may fail without failing CI, and their coverage is not counted.
30. `scmd apidoc` is a command that reads `conf.py`, not a build hook.
31. The docs build strictly, also with `-j`. LF line endings through `.gitattributes`. Breaking changes are listed in `CHANGES.rst`; 1.0.0 is proposed when the work is done.

## Review and release (2026-12-17)

32. The other maintainers have 20 minutes for a PR. The description opens with a path of at most four stops to what matters most ([review.md](review.md)).
33. Agents review each PR in full, on another system and in another harness than it was written in, with a model of another vendor, and prove each finding ([review-prompt.md](review-prompt.md)). Changed on 2026-12-27: where no other vendor is at hand, a model of the same vendor that is not the author's reviews. Then Jason reviews it in full and merges. `1.0-rc` requires no approval of another maintainer; reviews are welcome, also after the merge. The reports and their answers stay on the PR as the public record.
34. Each PR rewrites the specs of its modules with the skill `doc-rewrite-eval`, which has a copy in `.agents/skills/` ([spec-rewrite.md](spec-rewrite.md)).
35. PR 22, the last one, removes what does not last, such as every mention of `big-update`, and prepares 1.0.0 ([ticket 25](issues/25-pr-22-polish-for-1.0.0.md)).
