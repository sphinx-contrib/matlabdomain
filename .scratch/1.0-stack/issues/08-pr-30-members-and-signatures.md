# 08: PR 30: Members and signatures

**What to build:** A signature shows what a function returns, as MATLAB's `help` does: `[total, count] = f(x, y)`. Default values are shown as they are written, commas and brackets included. A property and a method file of one name are both documented. An autodoc event handler that looks for `method` sees static methods again.

Blocked by: 01 (PR 23): the baseline, since every signature with outputs changes; 05 (PR 27) and 07 (PR 29): the two addresses and the lookup of a property and a method of one name.

In the stack it follows PR 29, as every PR is stacked on the one before; the tickets named are the ones that really gate it.

Status: done

**Branch:** `1.0-pr-30-members-and-signatures`. The order of the stack and what holds for all of it are in [the spec](../spec.md), the files each entry touches in [the inventory](../inventory.md).

**Entries of the inventory:** E42 (C2), E52 (A1), E53 (D3), E55 (K6).

**Modules and their specs:** [`domain`](../../../sphinxcontrib/matlab/domain.md), [`documenters`](../../../sphinxcontrib/matlab/documenters.md), [`class_documenters`](../../../sphinxcontrib/matlab/class_documenters.md), [`model`](../../../sphinxcontrib/matlab/model.md), [`objects`](../../../sphinxcontrib/matlab/objects.md), [`page_records`](../../../sphinxcontrib/matlab/page_records.md), [`output_names`](../../../sphinxcontrib/matlab/output_names.md) (likely), [`api_check.rules`](../../../sphinxcontrib/matlab/api_check/rules.md).

**Outputs (A1).** A signature shows the outputs before the name, as the `function` line writes them: `[total, count] = f(x, y)`, `[r] = f(x)`, `varargout = f(varargin)`. A page and the first line of a help text go on writing `f(x) -> out`, which is shown in MATLAB's form too. What `arguments` blocks declare is not shown; that is a ticket for after 1.0.0 ([arguments-blocks 01](../../arguments-blocks/issues/01-document-arguments-blocks.md)).

**Commas and brackets (D3).** A comma separates arguments only outside MATLAB texts and outside `()`, `{}` and `[]` that hold a value. A `[` marks an optional argument, as in `f(x[, y])`, unless it is in a text or starts a value (`x=[1,2]`). `f(delimiter=",", x={1,2}, y='a[1]')` is three arguments, each as written. Today the comma in a text splits it.

**A property and a method file of one name (C2).** `@C/C.m` has the property `area`, and `@C/area.m` is a method. MATLAB has both, and has no winner: `o.area` is the property, `area(o)` the method, and `help C.area` shows the method (run in R2024b and R2026b).

- Both are documented. The property's path reference is `/@C/C.m.area` and the method's `/@C/area.m`, so their anchors and `mat/ref/` addresses differ.
- `C.area` finds the property for `:mat:attr:` and `:mat:const:`, and the method for `:mat:meth:` and for a role of any type. So `mat/name/C.area` is the method's.
- One `mat.property_and_method` warning, on by default.
- Without such a property, a method in a method file keeps the reference `/@C/C.m.run`.

These anchors and addresses freeze at 1.0.0.

**Autodoc events (K6).** `autodoc-process-signature` and `autodoc-process-docstring` get `method` for a static method, as from Sphinx's autodoc and from 0.x; today they get `staticmethod`. The page still writes `mat:staticmethod`. `autodoc-skip-member` gets the type of the class and does not change.

**Characterization snapshots that change:** every page that documents a function or method with outputs, CH-NAMES-01 and CH-FTYPE-07 above all. Likely for the default values: the CH-CLASS scenarios. A new scenario for the property and the method file.

**Decisions it rests on:** [ticket 04](../../1.0-open-issues/issues/04-rows-a-and-b.md) (A1), [ticket 06](../../1.0-open-issues/issues/06-rows-d-and-e.md) (D3), [ticket 21](../../1.0-open-issues/issues/21-what-the-recheck-found.md) (R1), [ticket 09](../../1.0-open-issues/issues/09-choices-frozen-at-1.0.md) (K6), [the lookup rules](../../1.0-open-issues/lookup-rules.md), section 6, rule 5.

**Acceptance criteria:**

- [x] A function with no output, one in brackets, one without, several, and `varargout` are each shown as their `function` line writes them, in an auto directive and in a hand-written one with `->`. Methods and static methods too.
- [x] The example of D3 is shown as three arguments, each as written, and `f(x[, y])` still marks an optional argument.
- [x] With a property and a method file of one name, a class page describes both, each role finds the object named above, both `mat/ref/` addresses work, and the build gives one `mat.property_and_method`, whose text says what to do.
- [x] The same class through `:inherited-members:`, in a class listing with `:members: area`, in the API check and in an incremental build after `area.m` is added or removed gives what a full build gives.
- [x] A handler of the two autodoc events gets `method` for a static method. `docs/user-guide/auto-directives.rst` says so.
- [x] `docs/reference/warnings.rst` has `mat.property_and_method`; the user guide says how a signature is shown and written.
- [x] `matlab-checks-12.md` moves to `tests/matlab_runs/`, and the tests name it and `matlab-checks-4.md`, section 3.
- [x] No spec still says that a signature shows the inputs only, and CHF-10 is `done`, with a pointer to arguments-blocks 01 for the rest.

For every PR of the stack:

- [x] The gauntlet is run by hand (`test_slow/gauntlet/`, about 11 minutes) and reports 0 problems. The PR explains each difference from the baseline.
- [x] Each changed module does what its spec says: the interface, the invariants, the errors and the warnings. A changed spec is edited in place and not rewritten. The rules above are stated in the specs of the modules that apply them, without a link to `.scratch/`.
- [x] New cases are rows of an existing table or scenario where there is one. A test of what MATLAB does names its recorded run in `tests/matlab_runs/`, and a run that moves there takes the links to it along; its own links to `.scratch/` become text.
- [x] A difference from MATLAB that this PR adds is on the page "Where matlabdomain differs from MATLAB", with its reason.
- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skill `setting-up-a-project`, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.
- [x] The docs build strictly, and `docs/CHANGES.rst` has the release notes of what this PR changes, and nothing else new.
- [x] The fast suite passes with 100% line and branch coverage on Linux and Windows. The import contract, the architecture test, Ruff, pyright and pre-commit pass, with no new suppression that lacks a reason.
- [ ] The PR description opens with the 20-minute path, the agent review is done and its findings answered, as [review.md](../../big-update-try-2/review.md) says, and the maintainer has reviewed the whole PR. It merges into `1.0-rc` with a merge commit.

## Comments

- 2026-12-27: merged into `1.0-rc`: https://github.com/sphinx-contrib/matlabdomain/pull/421.
- 2026-12-24: branch `1.0-pr-30-members-and-signatures`, from PR 29. Only planning files are changed; the package is not. The ticket cannot be built as written: it is blocked by ticket 07 (PR 29), which is not built and waits for the maintainer. Which object `C.area` finds for each role, and so which one has `mat/name/C.area`, is a rule of the lookup that PR 29 writes. The branch of PR 29 also lacks the code of PRs 25, 26 and 27, among it the path references `/@C/C.m.area` and `/@C/area.m`; it comes in when `1.0-rc` is merged into PR 28 and that into PR 29. The other three entries (E52, E53 and E55: outputs, commas and brackets, autodoc events) do not need PR 29, by the inventory's list of dependencies. PR 29 had no review, so there is no lesson to add; those of PR 27 are on `1.0-rc`.
- 2026-12-25: built. How the open points were read:
  - A property and a method file, tried in MATLAB R2024b and R2026b, are in [checks 24](../../../tests/matlab_runs/matlab-checks-24.md), which holds what `matlab-checks-12.md` held.
  - A class that inherits both follows the same rule as a class that has both: decided by the user on 2026-12-25 ("Reuse the decision."). Its page describes both, `Sub.area` finds the property for `:mat:attr:` and `:mat:const:` and the method for every other role, and `mat/name/Sub.area` is the method's. It holds for both from one superclass, from two, and for one of the class's own with the other inherited (checks 24, sections 4 and 5). Before, it showed the property alone.
  - The path of the second one, accepted by the user on 2026-12-25 ("Accept the path"); it freezes at 1.0.0. The class's own member has `/Sub.m.area`, else the property has it. The other, always inherited, is `/Sub.m.area@Base`, as MATLAB writes a superclass's method (`area@Base(obj)`). It changes when the member moves to another superclass.
  - `mat.property_and_method` is given for the class where the property and the method meet: the class with the method file beside the property, a class that gets the two from two superclasses, and a class that has one itself and inherits the other (both decided by the user on 2026-12-25: likely a mistake, and who wants it can turn the warning off). Not again for a class whose superclass has both already. A private one gives none, as in MATLAB (checks 24, section 8). It needs `matlab_inherited_members`, as the inherited members do.
  - For a constant property MATLAB code finds the constant by `C.area`, and `help` the method. The rule above is built as written: the method, and the constant for `:mat:attr:` and `:mat:const:`. It is on the page of differences.
  - `:mat:const:` finds the property (decided by the user on 2026-12-25): a constant is a property. `:mat:enum:` and `:mat:event:` need no rule, since MATLAB refuses a class in which an enumeration member or an event shares its name with another member ([checks 25](../../../tests/matlab_runs/matlab-checks-25.md)). `:mat:enum:` links an enumeration class and an enumeration member already.
  - Of the inherited pairs that MATLAB refuses (18 of 30, checks 25, section 3) the build says nothing. It shows one member of the name, so the links are right. A warning is not part of 1.0.
  - The glossary follows the words of the MathWorks documentation (asked for by the user on 2026-12-25). An enumeration member is an instance of its class and no property; a superclass is also the superclass of a superclass; where MathWorks uses a word for something else (object, attribute, project), the entry says so.
  - When a `methods` block declares the method too, MATLAB refuses the class. It gets `mat.invalid_matlab` in place of `mat.property_and_method`, and both are still described.
  - When `+C/area.m` exists too, every role finds that function by the name `C.area`, as PR 29 decided. The two members are found by path.
  - In `objects.inv` the property and the method both have the MATLAB name when a page describes both (changed on 2026-12-26 after round 3 of the review). So `:mat:attr:` and `:mat:const:` find the property from another project too. Before, the property had its path alone, and these roles linked the method.
  - A member that a superclass overrides comes from the class that overrides it, wherever that class stands after the `<` (found on 2026-12-26 while round 3 was answered, [checks 26](../../../tests/matlab_runs/matlab-checks-26.md)). Before, the first class of the walk gave it, also on `1.0-rc`: `Sub < Plain & Changed` showed the method of their common superclass, and its path would have been `/Sub.m.level@Base` for good. An abstract member gives way to one that is not. The rule agrees with R2026b on 6,009 random classes. `:inherited-members: Base` leaves out what comes from `Base` and puts nothing in its place.
  - `mat:automethod:: Sub.level` for an inherited member stays refused, as the user guide says; the warning gives the path of the member in the class that declares it.
  - A signature is written as the `function` line has it, in a hand-written directive and in an auto directive: `[total, count] = f(x, y)`. `f(x) -> r` is Python's form and is dropped, with a `mat.directive` warning that says what to write (decided by the user on 2026-12-25: "This is Pythonic. We use MATLAB. Drop it."). Before, `[total, count] = f(x, y)` was described under the name `[total, count] = f` without a warning, also on `1.0-rc`.
  - A help text never gives a signature (decided by the user on 2026-12-25: "There is no standardized way this works. We shall not support it."). `autodoc_docstring_signature` has no effect, and the first line stays in the help.
  - The gauntlet at `c2d90620` on Linux, with these rules: 0 problems in 15 projects, and 9 are identical to the run at `77ee0b07`. In the other 6 every changed paragraph is a signature that comes from the code now, or a first help line that is shown again; `test_slow/gauntlet/README.md` has the counts. This run is the baseline.
  - In the content of a class, a path with an `@` that names no inherited member, such as `/Sub.m.level@Tnak`, is refused with `mat.directive`, which gives the right paths (accepted by the user on 2026-12-25). The page showed `level()` without a warning before.
  - With `matlab_auto_link = "all"` a name right before an `@`, as in `Sub.level@Tank(obj)`, stays text (accepted by the user on 2026-12-25). reST allows no link there, and the page showed raw markup, also on `1.0-rc`.
  - For a MEX file or a P-file the docs recommend a **help-only file** beside it, and a description by hand only where no file can be added (the user's preference, 2026-12-25). Its signature is `fastflow()`, since it has no `function` line; the directive can give one. A `function` line in the `.m` file gives it too: tried in MATLAB R2026b on Linux, the MEX file and the P-file still run beside either kind of `.m` file, and `help` shows the text of the `.m` file.
  - A signature written with arguments and without outputs shows no output, as in Sphinx's autodoc, where a written signature wins as a whole.
  - A constructor shows its output, `obj = C(r)`. `matlab_class_signature` shows arguments only.
  - The index now parses the class file of a class folder that has method files, since only its code says which properties it has. The result is kept between builds.
  - A private property gives no warning: outside the class MATLAB finds the method alone. A protected one keeps the name in MATLAB, and warns (checks 24, section 1).
- 2026-12-25: with #424 merged (tree-sitter-matlab 1.3.6) and the rule for inherited members built, the gauntlet ran again at `77ee0b07` on Linux: 0 problems in 15 projects, and against the baseline of `1.0-rc` the same differences as before. With `--variant inherited`, chebfun documents 2 and mtex 21 members more. This run is the baseline.
- 2026-12-25: the gauntlet at `93cecef9` on Linux: 0 problems in 15 projects, and every difference is explained in the PR. On Windows it is not run; `test_slow/gauntlet/README.md` and the PR say what it should show. Building an API is 1 to 6% slower, and its peak memory up to 19% higher (fieldtrip, 303 to 360 MB): the pages hold the outputs. The index stage takes no more than before.
- 2026-12-26: **the inherited members of this PR change**, decided by the maintainer in [the design of inherited members](../../inherited-members/spec.md), whose section "PR 30" says what goes, what is added, and which tests and docs change. It replaces these notes above, all on a class that inherits: the path `/Sub.m.area@Base` and its refusal, the warning `mat.property_and_method` where the two meet by inheritance, and the need for `matlab_inherited_members`. The choice of the superclass stays and gets the rule for sealed methods. PR 32 merges first, then `1.0-rc` is merged into this branch. The agent review looks at the new part again.
- 2026-12-26: [the design of inherited members](../../inherited-members/spec.md) is built, after `1.0-rc` with PR 32 was merged into this branch. How its open points were read:
  - The list comes with `:members:`, as the class's own members do. A `mat:autoclass` without it shows neither.
  - The names of one kind in a line follow `:member-order:`, as the class's own members do. `()` follows `add_function_parentheses`. The name of the superclass is a link too, and text without a warning when no page describes the class.
  - Finished HTML is written for the `html` and `dirhtml` builders. The others (`singlehtml`, `epub`, `latex`, `text`) get Sphinx's nodes, because they change links after they are made. The paragraph of a line has the class `mat-inherited`, so a theme can style it.
  - The list goes through the page as a directive of its own, `mat:inheritedlist`. It is refused when a page writes it.
  - A sealed method is looked at after "a class that overrides another comes first" and before "an abstract member gives way". The runs of R2024b and R2026b are [checks 27](../../../tests/matlab_runs/matlab-checks-27.md).
  - A role finds an inherited member by what the code says, so it is looked up when the page is read. A page that links to a member of a class, or has a link in the content of a class, is read again when the file of that class or of a superclass changes. A page that links to a function or a class alone is not.
  - The path of an inherited member that no page describes under the class shows the name of what it links to: `/Boiler.m.drain` is shown as `Tank.drain()`.
  - The warning of an auto directive says `write Tank.drain`, or the path where that name does not find the member (a superclass that is shadowed or off the path).
  - `/Boiler.m.level@Tank` is like any path that finds nothing: a role stays text, and a directive warns `mat.not_found`.
  - With full descriptions, the second of a property and a method is written with `:no-index:`, so it has no "¶".
  - The stored data changed, so `DATA_VERSION` is 46.
  - CPU time, memory and size of the site on the finished code, and the gauntlet: (numbers: see the PR)
