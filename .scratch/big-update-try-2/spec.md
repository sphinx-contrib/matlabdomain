# Spec: sphinxcontrib-matlabdomain 1.0 as a series of small PRs

Status: ready-for-agent

The decisions behind this spec are in `decisions.md`, the ADRs 0001 to 0004 and `GLOSSARY.md`. The design is the [module map](../../docs/developer-guide/architecture.md), the architecture page of the developer docs, and the module specs, one beside each planned module. The behaviour to reach is in `characterization.md`: 136 scenarios, each with a snapshot on the branch `big-update-characterize`, and 65 issues that say where the snapshot is a defect. The tickets are in `issues/`, one for each PR.

## Problem Statement

A person who documents a MATLAB **project** with Sphinx has, in 0.x, an extension that reads MATLAB as if it were Python. Names are dotted paths from a source folder and not **MATLAB names**. Two files of one name cannot both be documented. **Namespaces** that span folders, **class folders**, **private folders**, apps, events, enumerations and class attributes are missing or half there. A link breaks when a page moves. Writing the pages is manual work, and nothing tells the person which public **objects** have no documentation.

The branch `big-update` (PR #373) solves this. It cannot be reviewed: it is one change of about 14,000 package lines on a code base whose modules import each other in cycles, so no part of it can be read, tested or merged alone. The maintainers said so. The users therefore have no release, and the maintainers have no way to judge the work.

## Solution

The behaviour of `big-update`, without Simulink, built again as 23 PRs, PR 0 to PR 22, into the branch `1.0-rc`, each small enough to review and each leaving the branch in a state its ticket describes.

For the person who writes docs, 1.0.0 gives:

- **Objects** that are named as MATLAB names them, and linked by **MATLAB name** or by **path reference**.
- **Auto directives** for functions, scripts, classes and their **members**, apps, folders and **namespaces**, with the **help text** rendered as reST and its names linked.
- **Sidecar docs**: reST and Markdown files beside the code, rendered into pages.
- **Stable addresses** and **chooser pages**, so a link to an object survives a move, and an **ambiguous name** leads to a page that lists its objects.
- Links into other projects through intersphinx, by the same lookup order.
- `scmd apidoc`, which writes the **API pages** of a project; the **API check**, a builder that reports public objects without documentation; `scmd quickstart`, which sets up the docs of a project; and `scmd skills`, which installs agent skills for setting up and for moving from 0.x.
- Warnings that name the file and line they are about, and builds that read again only what changed.

For the maintainers, the series gives:

- A design they review before any code: PR 0 holds the glossary, the ADRs, the module map, the module specs, the import contract and the tickets.
- Forty modules in seventeen layers. A module imports and calls only lower layers; a contract in pre-commit and CI checks every import.
- One spec for each module, beside it, that states its interface, its invariants, its errors and warnings, and the scenarios that cover it.
- A **file type** as an add: `.m` is one file type among others, `.mlapp` is the second, and a new one is its own modules and one line in a list.
- A characterization suite that says, for every PR, which scenarios pass after it.

## User Stories

Writing documentation:

1. As a docs author, I want a function documented from its file with one directive, so that its help text is the documentation and I do not write it twice.
2. As a docs author, I want the signature of a function shown as MATLAB writes it, so that readers see how to call it.
3. As a docs author, I want a script documented from its first comment block, so that scripts are in the docs too.
4. As a docs author, I want a class documented with its properties, methods, events and enumeration members in sections, so that a reader finds a member by what it is.
5. As a docs author, I want class and member attributes such as `Abstract`, `Sealed`, `Constant`, `Dependent` and read-only shown as flags, so that readers know how a member may be used.
6. As a docs author, I want property sizes, types, validators and defaults shown, and to turn each off, so that the page shows what my project wants.
7. As a docs author, I want private, protected and hidden members left out unless I ask for them, so that the docs show the public interface.
8. As a docs author, I want the methods of a **class folder** that are in their own files listed with the class, so that the class page is complete.
9. As a reader, I want a subclass's page to list the members it inherits, each with the class it comes from and a link to its description, so that I see all that the class can do. As a docs author, I want them described in full there when I turn that on, so that the page can be read alone.
10. As a docs author, I want a **namespace** documented as one object across all of its **namespace folders**, so that the docs follow MATLAB and not the disk.
11. As a docs author, I want one folder documented by its path, so that a **plain folder** or a **private folder** has a page.
12. As a docs author, I want a listing of a folder or a namespace to render every file with the documenter of its **object type**, so that one directive documents a folder.
13. As a docs author, I want a MATLAB app documented like any other file, so that `.mlapp` files are not missing from the docs.
14. As a docs author, I want two files of one name both documented, so that a function shadowed by another is still in the docs.
15. As a docs author, I want a reST or Markdown file beside the code rendered into a page, so that longer explanations live next to the code.
16. As a docs author, I want relative paths in a **sidecar doc** and in help text to resolve from the file they are written in, so that an image beside the code is found.
17. As a docs author, I want names in help text linked without markup, and a "See also" line turned into links, so that existing MATLAB help becomes linked docs.
18. As a docs author, I want to write a description by hand with the directive of an object type, so that I can document what no file holds.

Linking:

19. As a docs author, I want to link an object by its **MATLAB name**, so that I write what I would type in MATLAB.
20. As a docs author, I want to link an object by its **path reference**, so that I can name one file exactly when its name is ambiguous.
21. As a docs author, I want a name looked up from the **current folder** and namespace first, so that short names work as they do in MATLAB.
22. As a docs author, I want a warning that lists the candidates when a name is ambiguous, with advice I can act on, so that I can fix the link.
23. As a docs author, I want an **ambiguous name** to link to a **chooser page** when I ask for that, so that readers pick the object themselves.
24. As a docs author, I want to link a sidecar doc by a role, so that pages refer to the longer texts.
25. As a docs author, I want links into another project's docs by the same names and the same lookup order, so that intersphinx works as local links do.
26. As a docs author, I want names of MATLAB's own functions to stay quiet under nitpicky builds, so that `-n` reports only my mistakes.
27. As a reader of the docs, I want a link to an object to keep working after its page moved, so that bookmarks and other sites do not break.
28. As a reader, I want the "¶" link of an object to be its **stable address**, so that the link I copy is the one that lasts.
29. As a reader, I want an old page address with an object's anchor to lead to the object's new page, so that a stale link still arrives.
30. As a maintainer of another project, I want an inventory with stable addresses and chooser items, so that my links into this project last.

Configuration and builds:

31. As a docs author, I want the **project root** set relative to the Sphinx source folder, so that the docs build from any working folder.
32. As a docs author, I want include and exclude patterns for the project walk, so that tests, examples and vendored code stay out.
33. As a docs author, I want an unknown `matlab_*` name to be an error that names the nearest valid one, so that a typing mistake is not silent.
34. As a user of 0.x, I want a removed option to raise an error that names its replacement, so that I know what to change.
35. As a docs author, I want a bad value of a setting reported with the setting's name and the reason, so that I can fix `conf.py` without reading code.
36. As a docs author, I want every warning to name the file and the line it is about, so that I can go there.
37. As a docs author, I want each warning to have a subtype I can turn off, so that I decide what my build reports.
38. As a docs author, I want a file with a syntax error documented as far as it can be read, with one warning, so that one bad file does not stop the docs.
39. As a docs author, I want a file that cannot be read or decoded reported and left out, so that the build goes on.
40. As a docs author, I want a second build to read again only the pages whose files changed, so that large projects build fast.
41. As a docs author, I want a page that links to an object written again when that object moves, so that an incremental build equals a clean one.
42. As a docs author, I want a parallel build to give the same output and the same warnings as a serial one, so that I can use `-j`.
43. As a docs author, I want a build to write only into its output and doctree folders, so that building never changes my project.
44. As a docs author, I want files that I put where the build writes to be left alone, with an error, so that the build never overwrites my work.

The tools:

45. As a docs author, I want one command that writes the **API pages** of my project from its folders, so that I do not write a page per folder by hand.
46. As a docs author, I want that command to read `conf.py`, so that it sees the same project as the build.
47. As a docs author, I want it to remove the pages it wrote for folders that are gone, and nothing else, so that the API folder stays in step with the code.
48. As a docs author, I want to see what it would write without writing, so that I can check before it touches the project.
49. As a docs author, I want my own templates for the API pages, so that the pages look as my project wants.
50. As a docs author, I want a check that lists every public **object** without help text, without a page, or with a missing section, so that I know what is left to document.
51. As a docs author, I want to choose which rules of the check are errors, warnings or off, so that it fits my project's standard.
52. As a docs author, I want the check's report as text and as JSON, and an exit code for CI, so that undocumented code fails a pull request.
53. As a docs author, I want the check to say which files it could not read or did not check, so that a clean report means what it says.
54. As a new user, I want one command that reads my project and writes a working docs setup, so that the first build works.
55. As a new user, I want that command to tell me what it found in my project and what it suggests, so that I understand the setup it wrote.
56. As a new user, I want it to stop before it changes a file outside the docs folder that has uncommitted changes, and to run without questions when I say so, so that its edits never mix with mine and it is usable in a script.
57. As a user with an AI coding agent, I want to install skills that know how to set up a project and how to move from 0.x, so that the agent does the work correctly.
58. As a user of 0.x, I want a migration skill that finds the directives, roles and settings of 0.x in my docs, so that moving to 1.0 is a list of edits and not a search.

Maintaining the package:

59. As a maintainer, I want the design reviewed before the code, so that I do not review code against a design I have not agreed to.
60. As a reviewer, I want each PR to be whole modules of about 400 package lines, with their specs, tests and docs, so that I can review one in a sitting.
61. As a reviewer, I want each module's spec beside it, so that I review code against a stated interface.
62. As a reviewer, I want a ticket to say which scenarios pass after its PR and why anything is left red, so that I know what "done" means for it.
63. As a maintainer, I want an import contract checked in pre-commit and CI, so that the layers stay acyclic without my attention.
64. As a maintainer, I want the low layers free of Sphinx, so that a project can be indexed and parsed in a test without a Sphinx application.
65. As a maintainer, I want one diagram of the modules that a test keeps in step with the contract, so that the architecture page is never wrong.
66. As a contributor, I want to add a **file type** by writing its own modules and one line in a list, so that I change no core module.
67. As a contributor, I want the contract of a file type to be two parts, a **project part** and a **page part**, so that a file type with its own kind of object can bring its documenters.
68. As a contributor, I want `setup()` to refuse a file type that is half added, so that the mistake shows at once and not as a missing page.
69. As a maintainer, I want the fast suite to keep its 100% line and branch gate on Linux and Windows, so that no code is untested.
70. As a maintainer, I want the tools to be able to slip past 1.0.0, so that the core can be released when it is ready.
71. As a maintainer, I want data kept between builds to carry a version that rises with every change of its shape, so that an old environment is never read as a new one.
72. As a maintainer, I want every breaking change listed in the change log, so that users of 0.x know what to expect.
73. As an agent that implements a ticket, I want the ticket, the module spec and the scenarios to be enough, so that I need not read `big-update` to know what to build.

## Implementation Decisions

- **Not a port.** The code is written new, module by module, against the specs. `big-update` is the reference for behaviour only and stays untouched, as does PR #373 (ADR 0001).
- **Where the work lands.** `big-update-try-2` starts from `master` plus the agent-skills setup. PRs go into the upstream branch `1.0-rc`, cut from `master` just before PR 0, which merges into `master` once at the end. While a PR is under review, its successor is open as a draft on top of it, and no more than that one.
- **The series.** PR 0 is design only. PR 1 is the foundation: seventeen modules in ten commits that are read in order, ending with a first `setup()`. PRs 2 to 12 are the core and the `.mlapp` file type, PRs 13 to 21 the tools. PR 22 adds no code: it removes what refers to the series and prepares 1.0.0. The PR table of the [module-map notes](module-map-notes.md) gives the modules, the estimated lines and the scenarios of each.
- **Layers.** Forty modules in seventeen layers. A module imports only lower layers, counting imports inside functions and under `TYPE_CHECKING`, and calls only what it imports or what `setup()` passed to it. Twelve import-linter contracts check it: the layers, the file types kept apart, tree-sitter in the `.m` parser alone, no Sphinx below the page layers, no page code in the commands, `subprocess` in one module (ADR 0002).
- **No state in modules.** No registry and no registration on import. `setup()` passes the file types and the page parts in; a module that needs them has one function that takes them and returns what Sphinx will call. Two Sphinx applications in one process share nothing.
- **No recursion.** Loops with an explicit stack, `os.walk` with pruning, and the tree-sitter cursor and query API.
- **The file-type contract.** A file type has a **project part** (its extensions, how a file is classified and named, how it is parsed, its settings) and, when it brings its own kind of object, a **page part** (its documenters and callbacks). `setup()` derives the directive, the role and the auto directive of every **object type** from the parts, and refuses parts that do not fit together. `.m` and `.mlapp` are the two file types of 1.0 (ADR 0003).
- **Stages.** The index stage classifies and names every file without parsing it. The parse stage parses a file on first request. The page records hold what each page described, rendered and looked up. A build reads a page again when a file it rendered changed, or when it asked the index and the answer may differ.
- **One lookup.** One module resolves a text to an object for roles, auto directives, help text and other projects' inventories. It is strict about the object types a caller accepts.
- **Warnings as data.** The modules below the page layers return warnings; one module gives them to Sphinx, with the package's prefix and a location. Each warning of the index stage and the parse stage is reported once in every build.
- **Config.** One table holds every `matlab_*` name, also the tools'. An unknown name is an error everywhere; each run checks only the values it uses. A removed option raises an error that names its replacement (ADR 0004).
- **Clean break from 0.x.** Path references and `mat-` anchors replace dotted names, with no legacy anchors and no aliases.
- **Sphinx's class-based `Documenter` stays** until Sphinx deprecates it. The documenters use a small, listed part of it and none of Sphinx's registry.
- **Specs.** Each module has a spec beside it, left out of the wheel, and the spec is the authority for the module's interface. What has a spec section is public inside the package; helpers start with `_`. The package documents no public Python interface.
- **Issues.** A snapshot records what `big-update` does. Where an issue marked ready says that is a defect, the spec states the intended behaviour and the PR that owns the module builds that. An issue marked `wontfix` is kept as pinned. Eight issues are open; each spec states the pinned behaviour and a recommendation, and none of them moves a module or an import.
- **Tooling.** Python 3.11 to 3.15 and Sphinx 8.0 or later. Ruff with the numpy docstring convention, pyright in standard mode, import-linter, and a Markdown formatter for the specs. tree-sitter and tree-sitter-matlab are pinned exactly.
- **Build commands.** The doctree folder is never inside the folder that is published. Every build command in the docs, in the skills and in the files the tools write, of `sphinx-build` and of `sphinx-autobuild`, has `-M`, or names a doctree folder outside the output folder with `-d`. One test reads those texts and fails on a command that does neither.
- **Simulink is out of 1.0.0.** It stays on its own branch until it is one more file type. The contract has a place for what it needed there.

## Testing Decisions

- **A good test checks behaviour from outside.** It builds a small project with `sphinx-build` or runs `scmd`, and compares what a user would see: pages, the inventory, warnings, written files, exit codes. A unit test calls a module's public interface, as its spec states it, on data made in the test. No test reaches into a module's helpers, and nothing is faked.
- **The highest seam is the characterization suite.** 136 scenarios over fixture projects grouped by feature, with snapshots taken on `big-update`. Each PR brings over the scenarios its ticket names and makes them pass against the snapshot, amended by the ready issues of that scenario. A scenario is never changed to fit the code without an issue that says why.
- **The second seam is each module's public interface.** Unit tests cover what no scenario reaches; each spec ends with that list. The modules below the page layers are tested without a Sphinx application.
- **The third seam is the file-type contract.** A made-up file type in the test suite, with a project part and a page part, is set up beside the shipped ones through the same function `setup()` uses. It shows that a file type is an add, and it tests each refusal of a half-added one.
- **The design is tested too.** One test runs the import contract, compares each module's imports with its spec's list, and keeps the diagram of the architecture page in step with the contract.
- **Gates.** The fast suite keeps 100% line and branch coverage, Linux and Windows combined; `# pragma: no cover` only with a reason. A deprecation warning raised by the package's own code fails the suite. A fix's test goes into an existing table or scenario before a new test is written. Printed paths are compared with `/` on every system.
- **Outside PR CI.** The slow runs over real projects (the gauntlet) stay outside PR CI. PR 9 also measures the cost of not keeping parsed objects between builds.
- **Prior art.** The characterization harness and its fixtures on `big-update-characterize`; the prototype that ran the parts passed in by `setup()`, the reuse of the stored index, warnings reported once with `-j 2` and a listing with handed-in documenters, on Sphinx 8.0 and 9.2; the import-linter contract, which was run on a skeleton of the forty modules with thirteen planted violations.

## Out of Scope

- Simulink, as a file type or in any tool.
- A documented public Python interface. The modules stay importable as they are.
- 0.x compatibility: no legacy anchors, no aliases for removed directives, roles or options.
- A rework of the documenters away from Sphinx's class-based `Documenter`.
- Splitting large modules for their size.
- The triage of the eight open issues, and any change to an issue marked `wontfix`.
- Changes to `big-update` or to PR #373.
- The release of 1.0.0 itself: it is proposed when the series is merged.
- Upstream requests that `big-update` did not build either: documenting the source code of an app (#132), autosummary (#37, of which `scmd apidoc` answers a part), a MATLAB-style help format (#140), documenting `arguments` blocks (#265), `properties` blocks as sections (#260) and a matlab-help builder (#374).
- The rest of the roadmap page of `big-update`: Simscape components (#371), live scripts (#372), `Contents.m` as the description of its folder (#363), MATLAB releases before R2024a (#365), a parser that knows the release (#366) and P-code (#367). [notes/roadmap-fit.md](notes/roadmap-fit.md) says where each would land in the design.

## Further Notes

- The foundation PR is large, about 4,700 package lines. It is one PR by decision, and its ten commits are whole modules in layer order.
- The line counts in the tickets are `big-update`'s lines for the matching code. The new code will be longer, with docstrings and types.
- A later PR may change a merged module and its spec; its ticket says so.
- The module specs decided some things differently from the signed-off map; the [module-map notes](module-map-notes.md) list them.
- The tickets name 28 open upstream issues that the series closes, each in the PR after which a user can build its reproducer, and four upstream PRs it supersedes. The list rests on `big-update`'s regression tests for upstream issues and its change log; no reproducer was built again for this spec.
- Tickets 23 and 24 are outside the series: a page of the user guide for large projects and one on publishing a site. They are documentation, bring no scenario, and can be done after 1.0.0.
- Each ticket's "Blocked by" names the tickets that really gate it. The series itself is linear: every PR is stacked on the one before.
- MATLAB R2026b was used to settle where MATLAB takes help text from. The results are comments on issues 23, 28 and 31. The maintainer set their status on 2026-12-13: 23 and 28 follow MATLAB, 31 is `wontfix`; issues 67 and 68, found in the same checks, follow MATLAB too.
