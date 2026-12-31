# 16: PR 38: Kinds of object and namespaces in "See also"

**What to build:** A hand-written directive of one kind no longer describes an object of another kind without a word. A namespace named in a "See also" line is a link.

Blocked by: 07 (PR 29): it changes which object a name finds, which both parts rest on.

In the stack it follows PR 37, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: done

**Branch:** `1.0-pr-38-kinds-and-namespaces`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E80, E81.

**Modules and their specs:** [`domain`](../../../sphinxcontrib/matlab/domain.md), [`help_text`](../../../sphinxcontrib/matlab/help_text.md), [`documenters`](../../../sphinxcontrib/matlab/documenters.md).

Both parts were found with a class and a namespace of one name, which users have on purpose, but neither needs one.

## A directive of the wrong kind (E80)

This is the more important part: the page is wrong, and nothing says so.

```matlab
% Cls.m
classdef Cls
    properties (Constant)
        f = 1
    end
end

% +Cls/f.m
function r = f()
```

```rst
.. mat:attribute:: Cls.f

   The factor.
```

- **MATLAB:** `Cls.f` runs the function of the namespace, not the constant ([checks 20](../../../tests/matlab_runs/matlab-checks-20.md), section 1; an enumeration member in section 2).
- **The extension today:** the directive describes `/+Cls/f.m`, the function, as an attribute. The page, the anchor `mat-/+Cls/f.m` and `objects.inv` (`mat:attribute`) all say so, and there is no warning. The constant has no description, so `` :mat:attr:`Cls.f` `` links the function too.
- **What works today:** the path, `.. mat:attribute:: /Cls.m.f`, and `f` in the content of the class.

**Which directives have it.** All four for a member: `mat:method`, `mat:staticmethod`, `mat:attribute` and `mat:event`. The other five have it too: `mat:function`, `mat:class`, `mat:script`, `mat:data` and `mat:application`. No hand-written directive compares its kind with the object it finds:

- without a namespace, `.. mat:attribute:: scale` describes the function file `/scale.m` as an attribute;
- by path, `.. mat:attribute:: /scale.m` does the same;
- in the content of a class, `.. mat:attribute:: run` describes the method `run` as an attribute.

An auto directive does compare: `.. mat:autoattribute:: Cls.f` warns `mat.directive`, "cannot document /+Cls/f.m, whose object type is function, not attribute".

**The rule** (decided by the maintainer on 2026-12-24):

1. **It refuses.** A hand-written directive that finds an object of another kind warns `mat.directive` and describes nothing, as the auto directive does. When the class has a member of the directive's kind, the message says what to write: `/Cls.m.f`. So one rule holds for both sorts of directive. It does not look for an object of its own kind instead: MATLAB does not choose by kind, and PR 29 decides the same for roles and auto directives (Q62).
2. **These count as the same kind:** `mat:method` and `mat:staticmethod`; `mat:script` and `mat:data`. Any directive is accepted for a file whose kind is not known.

## A namespace in "See also" (E81)

```matlab
function r = seer()
% SEER Look at things.
%
% See also Cls.f, Cls.sub
```

with a namespace `+Cls/+sub/` that a page describes, and `matlab_auto_link = "basic"`.

- **MATLAB:** `help Cls.sub` shows the contents of the namespace ([checks 20](../../../tests/matlab_runs/matlab-checks-20.md), section 5).
- **The extension today:** `Cls.f` is a link and `Cls.sub` stays text, without a warning. The lookup of help text accepts neither a folder nor a namespace object, so no namespace is ever linked, also without a class of its name (`geom`, `geom.sub`). A plain folder (`tools`) is not linked either, though `help_text.md` says that "See also" reads it.
- **What works today:** `` :mat:namespace:`Cls.sub` `` on a page.

The rule: when no step finds a file or a member, the namespace object of that name is linked, as PR 29's step 8 finds it. When a page describes the namespace's folder and not the namespace, the link goes to the folder. A namespace that no page describes stays text. A static method, a constant or an enumeration member `sub` of the class still comes first, and `Cls` is still the class.

**Acceptance criteria:**

- [x] Both questions are answered, and the answers are in "Comments".
- [ ] Each of the nine hand-written directives has a test row with an object of another kind, by name, by path and in the content of a class, that gives one `mat.directive` and no description, anchor or entry in `objects.inv`. The content of a refused class behaves as after any other refusal.
- [ ] `mat:attribute:: Cls.f`, with a constant and a function of the namespace, has a test that names `matlab-checks-20.md`. The message says to write `/Cls.m.f`, and that describes the constant. Without such a member the message names only the object found and its kind.
- [ ] `mat:method` describes a static method and `mat:staticmethod` an ordinary one, and `mat:script` and `mat:data` each other's files, without a warning.
- [ ] An object without a file (`mat:function:: Manual`), a member that the file does not declare in the content of its class, and a file whose kind is not known are described as before.
- [ ] "See also" links `Cls.sub`, `geom` and `geom.sub`, by the namespace or by its folder, whichever a page describes. The test of `Cls.sub` names `matlab-checks-20.md`.
- [ ] "See also Cls.sub" links the member when the class has a static method, a constant or an enumeration member `sub`.
- [ ] `help_text.md` and the code agree on a plain folder in "See also".
- [ ] The sentence on hand-written directives in "A class and a namespace of one name" and the entry "'See also' does not link a namespace" of the page of deviations are gone or say what still holds.

For every PR of the stack:

- [ ] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [ ] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [ ] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [ ] A difference from MATLAB that this PR adds is on the page "Where matlabdomain differs from MATLAB", with its reason.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [ ] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [ ] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-29: branch `1.0-pr-38-kinds-and-namespaces`, from PR 37 (#434), whose round 1 is answered. PR 35 (#429) merged, so ticket 13 is done. The lessons of round 1 of PR 37 are added to `lessons.md`.
- 2026-12-29: draft PR: https://github.com/sphinx-contrib/matlabdomain/pull/436, from `1.0-pr-38-kinds-and-namespaces` into `1.0-pr-37-docs-for-newcomers`.
- 2026-12-29, built. What came out differently than the ticket says, or what it left open, for the maintainer to check:
  - **The message is the auto directive's**, `mat:<directive> cannot document <reference>, whose object type is <label>, not <labels>`, with the kinds the directive takes (`method or static method`, `script or data`). The advice follows it: `; for the attribute c of Cls, write /Cls.m.c`. For an inherited member whose path under the class is another member's, it names the member by the class that declares it (`Tank.vent`), as the comment of 2026-12-26 asks. The auto directive's message is unchanged and gives no advice.
  - **`:reference:` is not compared, also when a person writes it** (open for the maintainer). An auto directive writes it for what it found and checked; a person who writes it names the object outright, so `.. mat:attribute:: f` with `:reference: /+Cls/f.m` still describes the function as an attribute, without a warning. The option's entry in `directives-and-roles.rst` says so. Comparing it too is a few lines in `ObjectDirective._object` (a hand-written `:reference:` is told apart by `_WRITTEN_AT`, as `_of_refused` does), but then nothing in the domain describes a member with a directive whose type has members, and the row "A member is no owner" of `test_domain.py`'s signatures loses its case. `tests/test_html_output.py` describes a function file as a class by `:reference:`, for its case twins of members, where it named the file by path before.
  - **"See also" `Cls.sub` finds any member `sub` of the class first**, an ordinary method and a property too, as the lookup of PR 29 has it. `matlab-checks-20.md` ran only a static method, a constant and an enumeration member beside a nested namespace; `help_text.md` says so.
  - **A plain folder in "See also" stays text**, as the code did: `help_text.md` now says so, and that the path `/tools` of step 2 is what finds it. Only a namespace object is linked, and only in "See also"; with `matlab_auto_link = "all"` a namespace elsewhere in the text stays text. Whether MATLAB's `help` shows a plain folder that "See also" names was not run; if it does, the difference is older than this PR, and the page of deviations does not list it.
  - **The entry "'See also' does not link a namespace" is gone** from the page of deviations: what it described now works as in MATLAB, and nothing of it still holds. The help-text page says how a namespace links.
  - **No spec is rewritten**: the PR builds no new module, and the stack edits a changed spec in place.
- 2026-12-30, round 1 of the agent review, finding 1 of the user pass: `help` links no namespace by a name without a dot, so "See also" leaves `geom` as text, unlike the criterion above; `geom.sub` and `Cls.sub` link. `See also PLOT` beside a namespace `plot` is MATLAB's function. Recorded in `tests/matlab_runs/matlab-checks-28.md`.
- 2026-12-30, round 1, finding 4 of the user pass: "See also" leaves a namespace off the search path as text, as `help` does (`matlab-checks-28.md`); a role still finds it.
- 2026-12-30, round 1, finding 2 of the user pass: a namespace that "See also" names and that stays text gives no warning under `-n`, so that API pages grouped by folder, which describe the two folders of a namespace and not the namespace, still build with `-n -W`. A `:mat:namespace:` written by hand in help text is quiet too.
- 2026-12-30, round 1, finding 3 of the contract pass: `help` links a plain folder in "See also" (`matlab-checks-28.md`), which the comment of 2026-12-29 left open. The extension leaves it text, as before this PR; the page of differences now lists it, and `help_text.md` says that `tools/`, not `/tools`, is what finds the folder.
- 2026-12-30, round 1, finding 4 of the contract pass: "kind" is under _Avoid_ in the glossary, so the code, `domain.md` and the docs say "object type", and "the object types a directive takes" for a method and a static method, a script and data. The advice says "for the member <key> of <class>", since the glossary says property or enumeration member, not attribute.
- 2026-12-30, round 1, finding 1 of the contract pass: after `.. mat:namespace:: Circle`, the refusal of `fit` alone says to write `/Circle.m.fit` too.
- 2026-12-30, round 2, finding 2 of the user pass: only the namespace links that "See also" makes are quiet; the help-text renderer hands them to the domain (`note_quiet_roles`). A `:mat:namespace:` written by hand in help text warns again, as on a page and as before this PR.
- 2026-12-30, round 2, finding 1 of the contract pass: the name by the class that declares an inherited member is read in the current namespace, where the directive stands, so after `.. mat:namespace:: Boiler` with a class `/+Boiler/Tank.m` the advice is `/Tank.m.level`, not `Tank.level`.
- 2026-12-30, round 1, findings 3, 5 and 6 of the user pass: the release note, the two entries of the page of differences and the row `mat.directive` of the Warnings page say that `:reference:` describes an object under another object type, such as a class folder without a `classdef` as a class. The release note says that only a MATLAB name gets advice: a path names the object outright.
- 2026-12-30, decided by the maintainer while reviewing the PR: a hand-written `:reference:` stays unchecked. "See also" leaves `geom` alone as text, as `help` does (`matlab-checks-28.md`), in place of the criterion above. `+geom`, `+geom/+util`, and `tools` in the help of `geom.area`, which `help` links, stay text too; the page of differences lists them.
- 2026-12-30, decided by the maintainer, on the issues that the reviews found on the base too: how a namespace is linked stays as it is. "See also" names a namespace only by its dotted name; it falls back to a folder when a page describes one, while `:mat:namespace:` and `:mat:obj:` find nothing once two folders are described; in the help of `/src/+geom/area.m`, `tools.helper` links `geom.tools.helper`, which `help` shows as text; and a role finds a namespace off the search path, which "See also" leaves as text. No design ticket follows. Accepted as they are: Sphinx's backslashes in the location of a help-text warning on Windows, the line of a "See also" over several lines, and no hint about letter case for `.. mat:class:: circle`. The runs of `tests/matlab_runs/` that need Java are not for this project.
- 2026-12-24: found in PR 28 ([its ticket](06-pr-28-refusals-and-hints.md)), when a class and a namespace of one name were compared with MATLAB. The maintainer decided that PR 28 fixes neither, and that both share one small PR. The number is the next free one: nothing in the stack waits for it, so it can be built any time after PR 29.
- 2026-12-24, decided by the maintainer, both as proposed. Question 1, what a hand-written directive does with an object of another kind: it refuses with `mat.directive`, describes nothing, and says what to write when the class has a member of that kind. Describing it with a warning, and looking for the directive's own kind first, were the other two. Question 2, which kinds count as the same: a method and a static method, a script and data, and any for a file whose kind is not known.
- 2026-12-26: rule 1 of E80 advises `/Cls.m.f`. That is wrong for a member that a class inherits beside one of the other kind: it has no path under the class. The message then names the member by the class that declares it, as [the design of inherited members](../../inherited-members/spec.md) does.

- 2026-12-30: done. PR 38 merged as #436.
