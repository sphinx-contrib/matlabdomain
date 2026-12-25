# 06: PR 28: Refusals and hints for near misses

**What to build:** A page that writes a name almost right is told what to write. A path that names nothing is refused instead of described as if it existed, and a wrong `mat:currentfolder` no longer changes every lookup after it without a word.

Blocked by: 03 (PR 25) and 04 (PR 26): the hints for a file MATLAB reads by name and for one that is not callable; 05 (PR 27): the hints print and read paths with a leading `/`.

In the stack it follows PR 27, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-28-refusals-and-hints`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E22 (P3), E45 (C5), E48 (E3).

**Modules and their specs:** [`domain`](../../../sphinxcontrib/matlab/domain.md), [`documenters`](../../../sphinxcontrib/matlab/documenters.md), [`folder_documenters`](../../../sphinxcontrib/matlab/folder_documenters.md), [`resolution`](../../../sphinxcontrib/matlab/resolution.md), [`page_records`](../../../sphinxcontrib/matlab/page_records.md).

**The hints.** When the lookup finds nothing, these are `mat.not_found`, each with a hint:

| Written                                                           | Hint                                                            |
| ----------------------------------------------------------------- | --------------------------------------------------------------- |
| a MATLAB name that holds `/` or an extension (`tools/f.m`, `f.m`) | `/tools/f.m`, or `./f.m` when the current folder finds the file |
| a folder without its final `/` (`tools`, `/tools`, `./tools`)     | `/tools/`                                                       |
| a class folder (`/@C/`)                                           | the class                                                       |
| a namespace folder without its final `/` (`/+a/+b`)               | the namespace's name, `a.b`                                     |
| a file with a final `/`                                           | the file                                                        |
| the stem of a not-callable file                                   | its path reference; each one, when several files have the stem  |
| a private file's name from a folder that does not see it          | its path reference                                              |
| the name of a file MATLAB reads by name (`startup`, `Contents`)   | its path reference                                              |

The hint for a path that the exclude patterns leave out comes with PR 27. Two more, for an off-path file's name and for a path that no list brings, need the search path and come with PR 29.

**What is refused:**

- A hand-written path that names no file in the index, and a hand-written `mat:folder` of a folder the project does not have.
- A name that is a near miss of the table. Any other name that finds nothing is an object without a file and is described, also one no MATLAB name could be: `.. mat:function:: my-tool` describes a command-line tool when no `my-tool.m` is in the index. After `mat:namespace:: geom`, `.. mat:function:: fastarea` describes `geom.fastarea`; a current folder adds nothing.
- A hand-written member that its file does not have, outside the class's content: `.. mat:method:: /@C/C.m.extra` and `.. mat:method:: C.extra`, with the hint to write `extra` inside the class's content. There it is allowed, and is a described object with its path reference (`/@C/C.m.extra`), found by that path and by `C.extra`. This is how a page documents what no `.m` file declares, such as a method in a MEX file or a member inherited from `handle`.
- Inside a class's content, a path that names no member of that class, such as `/tools/f.m`, with the hint to write it outside the class. A path that names one is accepted: `.. mat:method:: /@C/C.m.run` in the content of `/@C/C.m`, also when the file does not have the member. Changed on 2026-12-24, see the comments; before, every name that starts with `/` was refused there.
- **Folder arguments.** `mat:currentfolder` takes a folder written as a path (`/tools/`, `./sub/`, `../`, `/`) or the bare word `None`, which resets it. Anything else is not found, with a hint: `tools` gives `/tools/`, `.` gives `./`. `mat:autofolder:: geom` is refused with the hint `/+geom/`, and `mat:autosidecar:: docs/notes.md` with `/docs/notes.md`.
- **`mat:currentfolder` of a folder the project does not have (C5)** gives `mat.not_found` and changes nothing. A folder that is left out, or that has neither a file of a known file type nor a sidecar doc, is one the project does not have.

**What is read again (E3).** Whether a hand-written member is refused depends on its file now, so a page that describes a member by hand is read again when that file changes. A page that describes only the file itself is not: it shows nothing of the file's content.

**Characterization snapshots that change:** CH-REFS-02, 04 and 05, CH-NAMES-07 and 08, CH-NSPACE-02 and 04. Likely more of those with a `mat.not_found` (CH-CONFIG-08 and 09, CH-FTYPE-03 and 06, CH-NAMES-02, 03, 06, 09 and 12, CH-NSPACE-05 and 08), and a CH-INCR scenario for E3.

**Decisions it rests on:** [the lookup rules](../../1.0-open-issues/lookup-rules.md), section 6, rules 3, 4, 5, 8, 13 and 14; [ticket 05](../../1.0-open-issues/issues/05-rows-c.md) (C5); [ticket 06](../../1.0-open-issues/issues/06-rows-d-and-e.md) (E3).

**Acceptance criteria:**

- [x] Each row of the table and each refusal has a test for the directive and, where a role can write it, for the role. Text pasted from the hint into the page finds the object.
- [x] A refused description leaves no anchor, no address and no entry in `objects.inv`.
- [x] `.. mat:function:: my-tool` and, in a namespace, `.. mat:function:: fastarea` still describe objects without a file.
- [x] A member that no file declares is described in the class's content, by its key, its MATLAB name or its path, and linked by its path and by its MATLAB name. There, the path of anything but a member of that class is refused with the hint to write it outside.
- [x] After a wrong `mat:currentfolder`, the names below it are looked up as if the line were not there.
- [x] After an edit of the class file that adds or removes a member, an incremental build gives the page and the warnings of a full build for a page that describes the member by hand.
- [x] `docs/user-guide/directives-and-roles.rst`, `docs/user-guide/auto-directives.rst` and `docs/reference/warnings.rst` say what is refused and what to write.
- [x] This PR's tests name the recorded runs behind the members no file declares (`tests/matlab_runs/matlab-checks-3.md`, sixth run).

For every PR of the stack:

- [x] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [x] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [x] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [x] A difference from MATLAB that this PR adds is on the page "Where matlabdomain differs from MATLAB", with its reason.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [x] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-25: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/419.
- 2026-12-24, decided by the maintainer: the rule for a path in the content of a class is changed. PR 27 accepts there a path that names a member of that same class, and PR 28 keeps it: a page may write the path reference the build prints. Any other path stays refused with `mat.directive`, now with the path to write outside the content. The rules in [lookup-rules.md](../../1.0-open-issues/lookup-rules.md) (section 6, rule 13) are changed the same way.
- 2026-12-24: `.. mat:method:: /@C/C.m.extra` in the content of `/@C/C.m`, where the file has no `extra`, is accepted and described: this ticket and the code agree, and a row of `tests/test_domain.py` holds it.
- 2026-12-24, built. How points that the ticket leaves open were read, for the maintainer to check:
  - A bare folder name (`tools`) is a near miss when the folder is directly in the project root or in the current folder. A folder deeper down is not, so `sub` may still name an object without a file. A folder argument, which can be nothing else, also gets a folder found by the end of its path.
  - A dotted name whose last part is the stem of a file MATLAB cannot call (`pkg.bad-name`, `for.nm_kw`) is no row of the table: a directive describes it, and a role gives `ref.func`.
  - A path without its extension (`/tools/f`) is refused without a specific hint.
  - A folder argument takes a path only, so `/+a/+b` gives `/+a/+b/` there, and `a.b` in a role or a directive that takes a name.
  - Roles warn under `-n` only, as Sphinx's do, and get a hint only toward a described object. So CH-REFS-04 and 05 and CH-NSPACE-02 did not change.
  - `mat:autosidecar` keeps its subtype `mat.sidecar`.
  - In the content of a class that was refused, members describe nothing and give no warning of their own.
  - A page that describes a member by hand reads the class file, so it also reports the parse-stage warnings of that file.
  - `:reference:` written by a person is not checked against the file, as before.
- 2026-12-24, after the reviews of the code and the docs. For the maintainer to check:
  - A file and a namespace of one MATLAB name (`/geom.m` and `/+geom/`): a name that the file does not have as a member is an object without a file in the namespace, when that is the current namespace or the file's object type has no members. For a class and a namespace of one name, without `mat:namespace`, `Cls.mex` stays refused as a member the class does not have.
  - With a current namespace below that of a class (`/Cls.m` and `mat:namespace:: Cls.sub`), a name is no longer read as a member `sub.<name>` of the class. The lookup did so before for every directive, so `Cls` did not find `/Cls.m` there. (Extended below, after the MATLAB runs.)
  - In the content of a class, the message says what to write only when that finds something: a member of the class, or what to write outside the content.
  - A class folder without a class file has a message of its own and nothing to write.
- 2026-12-24, decided by the maintainer: a folder with sidecar docs alone counts as a folder of the project. So `mat:autofolder:: /docs/`, which `scmd apidoc` writes with `matlab_apidoc_group = "folder"`, gives no warning, and `mat:currentfolder:: /docs/` is accepted. The rule for C5 above is changed. As for files, a sidecar doc also counts for the folders above its own, and one that the patterns leave out does not count.
- 2026-12-24, a class and a namespace of one name, asked for by the maintainer: users have `/Cls.m` beside `/+Cls/` on purpose. MATLAB was run in R2024b and R2026b, see [checks 20](../../../tests/matlab_runs/matlab-checks-20.md). A name that starts with the first part of the current namespace is now looked up as a whole name first, by a directive and by a role: with the namespace `Cls` or one below it as the current one, a directive finds what MATLAB finds by `Cls`, `Cls.f` and `Cls.member`. Before, `Cls` after `mat:namespace:: Cls` was read as a member `Cls.Cls`, the constructor when the class has one, and `Cls.f` and `Cls.member` as objects without a file. A class `/+Cls/Cls.m` no longer hides the rest, and a whole name that a file has is never read as a short one, so `mat:automethod:: Cls.f` gives the warning it gives outside the namespace. The name of the namespace alone stays a short name too: with `/+geom/geom.m` and no `/geom.m`, `mat:class:: geom` describes that class. Other differences stay. The maintainer decided on 2026-12-24 that this PR fixes none of the first three: the first is [PR 29](07-pr-29-search-path.md)'s, the second and the third are [PR 38](16-pr-38-kinds-and-namespaces.md)'s. The last is how `mat:namespace` has worked before this PR too:
  - `:mat:obj:` gives `mat.ambiguous` for `Cls`, and for a `Cls.f` that the class and the namespace both have. MATLAB takes the class, and the function or class of the namespace. PR 29 plans the class before the namespace object, which also agrees with MATLAB for a static method or a constant beside a nested namespace. For `Cls.f` its ticket names the static method only; the same holds for a constant, an enumeration member and an ordinary method, and for a class of the namespace.
  - `mat:autoattribute:: Cls.fc` and `mat:automethod:: Cls.fq` find the function of the namespace, as MATLAB does, and warn `mat.directive`. The typed roles `:mat:attr:` and `:mat:meth:` link the member. A hand-written `mat:attribute:: Cls.fc` describes the function's file as an attribute without a warning.
  - "See also" does not link a namespace (`Cls.sub`), where `help` shows its contents. `Cls/member` is PR 29's.
  - The short name `run` finds the class's member after `mat:namespace:: Cls`. In MATLAB code a short name finds nothing there, nor the functions of the namespace.

- 2026-12-24: branch `1.0-pr-28-refusals-and-hints`, from PR 27. Only this file is changed; the package is not. The ticket cannot be built as written: it is blocked by ticket 05 (PR 27), which is not built and waits for the maintainer. Every hint here prints a path with a leading `/`, and what is refused follows from how PR 27 tells a path from a MATLAB name. The branch of PR 27 also lacks the code of PR 25 and PR 26, which the hints for a file MATLAB reads by name and for a not-callable file need. The tickets of the merged PRs are `done` on `1.0-rc` already, and reach this branch when it is merged in. PR 27 had no review, so there is no lesson to add.
- 2026-12-25: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/419.
