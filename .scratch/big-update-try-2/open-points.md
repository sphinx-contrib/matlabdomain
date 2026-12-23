# Open points of the design

What the design session of 2026-12-13 left for the maintainer: what he accepted for now, what is still open, four points he raised afterwards, the smaller choices the specs made, and what was not verified. The decisions themselves are in [decisions.md](decisions.md), the [module-map notes](module-map-notes.md) and the module specs; this file only says which of them still wait for a word from him.

## Accepted for now

**Put to the maintainer on 2026-12-23**, with the smaller choices below: [ticket 09](../1.0-open-issues/issues/09-choices-frozen-at-1.0.md) says which stand and which changed.

The maintainer accepted these on 2026-12-13, "for now". The specs state them; nothing else changed.

1. The specs of issues 23 and 28 follow what MATLAB R2026b does, which changes their snapshots. Issue 31 stays as pinned. The MATLAB results are comments on the three issue files. Settled on 2026-12-13, after the design: 23 and 28 are `ready-for-agent`, 31 is `wontfix`, and two more differences from MATLAB found in the same checks follow MATLAB too, as the ready issues 67 and 68.
2. `matlab_src_dir = None` is an error. Every unknown `matlab_*` name is refused, also one that another extension registered (`config`).
3. The package offers no `DEFAULT_EXTERNAL_NAMES` to import. The `conf.py` that `scmd quickstart` writes lists the default expressions in a comment (`quickstart.write`).
4. CHF-44: anything unreadable fails the API check with exit status 1. CH-APICHECK-06 pins 0 (`api_check.rules`).
5. Three pinned behaviours change by design: a file is always documented as its classification, so `function = 1;` is a function without content; a page that only has roles is written again, not read again; parse-stage warnings are reported in every build.
6. `matlab_class_signature` alone decides the class signature. `mat:autofolder` reads its argument as `mat:folder` does, without the current folder. A name in `:members:` of a listing matches only a file directly in the folder.
7. `scmd quickstart` writes outside the docs folder without a question, as on `big-update`: lines in `.gitignore` and `.gitattributes`, `pyproject.toml` through `uv add --frozen --group docs`, and the answers file.
8. The new warning texts for CHF-04, CHF-05, CHF-33, CHF-42, E2E-F3 and the wrong-type "cannot document" warning stand as the specs word them.

## Still open

- **The approval for the merge into `master`.** Since 2026-12-17 the ruleset of `1.0-rc` requires no approval (decision 33). `master` keeps its required approval. Jason settles how the last merge gets it when the series is there.
- **Issues 10, 11, 19 and 38** say `needs-triage`. Each spec that cites one gives the issue's recommendation. None blocks a PR before the one named in its ticket.
- **Issue 66** says `needs-triage`: nested toctrees in `scmd apidoc`. The direction is decided; the pattern for deep and for wide levels is settled before PR 13 (below).
- **What a class folder or a namespace folder sees as the current folder** (raised by PR 2, 2026-12-19). `resolution` step 2.4 gives a current folder the files whose `visible_from` is that folder. A file directly in `v1/@Fold/` or `v1/+pkg/` is visible from `v1/`, so with `v1/@Fold/` as the current folder the step sees only `v1/@Fold/private/`. `objects.bases` looks a base class up from the folder of the class, as its spec says, and `domain` gives a name in help text the folder of its object. So when `v1/Near.m` and `v2/Near.m` both exist, `Plain < Near` in `v1/Plain.m` finds `v1/Near.m`, and `Fold < Near` in `v1/@Fold/Fold.m` finds none, without a warning: the class inherits nothing from it. A name that one file has is found in every case. To decide: whether such a current folder should see what the folder it is visible from sees (a change in `resolution`), or `bases` should look from `FileRecord.visible_from`. Nothing is changed until then.
- **The upstream issues in the tickets** are not verified (see below).

## Raised after the design

Four points the maintainer raised on 2026-12-13, after the three steps, and what he decided the same day. Subagents looked into each; what they found is in [notes/](notes/).

### 1. Does the design take the roadmap into account?

Yes: each feature of the roadmap is an add or a small edit inside one module ([notes/roadmap-fit.md](notes/roadmap-fit.md)).

- **Decided: the MATLAB code parser stays in the `.m` file type.** A live script (`.mlx`) or the code of an app (#132) may need it some day, and the design is adjusted then: the parser moves to the core and the tree-sitter contract follows. MATLAB Function blocks of Simulink are never read for help text.
- **Known for later, no change now:** only the builders named `html` and `dirhtml` write stable addresses, so a builder of another name that wants them has no way to ask for it (`domain.writes_stable_addresses`), which is decided for 1.0 (the agent review of #380); a new tool adds its rows to `config`; a second help format is a branch in `documenters`; a tool that runs another program needs a line in the `subprocess` contract.
- **The roadmap's "builder" that writes `arguments` comments into source files has to be an `scmd` command** (decision 20). The roadmap page says "file-type registry"; the design has none. Both are reworded when the page comes over.
- **Done:** `spec.md` names the rest of the roadmap under "Out of Scope".

### 2. Navigation and HTML build time

The slow build is confirmed and measured ([notes/navigation-build-time.md](notes/navigation-build-time.md)). Its cause is a theme that renders the site tree on every page, together with a wide toctree. A theme that collapses the tree is linear only when every level is narrow.

- **Decided: the pages `scmd apidoc` writes get nested toctrees.** Issue [CHF-66](../characterization/issues/66-apidoc-flat-root-toctree.md) holds the decision, a proposed pattern for namespaces six and seven deep, and what is open. Its status is `needs-triage` until the pattern is settled, before PR 13. The specs of `apidoc.pages` and `apidoc.command` and tickets 14 and 15 mark it open.
- **Decided: the quickstart suggests a theme by the project's size.** `furo` up to 1,000 files, `shibuya` above, with a row in the report that says why (`quickstart.detect`, `report`, `write`, `command`; tickets 18 to 20). No snapshot changes: no fixture is that large, and no scenario shows the questions.
- **To look at: shibuya itself.** It is the one theme of furo's look that measured near linear, with `toctree_collapse` on and narrow levels. Nobody looked at a rendered page. The name is one constant.
- **Decided: the problem with furo is documented, and the way of the Python standard library's documentation is the recommended layout for a large site** (no site tree in the sidebar, the tree in page bodies in narrow toctrees). Ticket [23](issues/23-docs-large-projects.md), a docs page after the series.

### 3. Doctrees outside the HTML folder

The make files the quickstart writes were right already. Some hand-written commands in the docs and in the skill `migrating-from-0x` were not ([notes/build-commands-and-publishing.md](notes/build-commands-and-publishing.md)).

- **Done:** `spec.md` has the rule under "Build commands", with a test that reads the docs, the skills and the templates. `quickstart/write.md` says where `livehtml` writes. Tickets 02, 19 and 22 have a line for it.

### 4. Publishing a site

- **Decided: a note for the documentation, done later.** Ticket [24](issues/24-docs-publishing-a-site.md): a page of the user guide on GitHub Pages with `ghp-import` and on Read the Docs. The quickstart goes on writing no CI file. The facts are in the same notes file.

## Smaller choices in the specs

Each is stated in the spec named. None was put to the maintainer one by one.

- `embedded`: one rule for a relative path in embedded text, the folder of the file the path is written in (E2E-F4). The image path of CH-SIDECAR-08 changes.
- `documenters`: autodoc events get the name of the written object type (`staticmethod`, not `method`). A bad option is a `mat.directive` warning. In `autodoc_default_options` the directive's own value wins and `False` means off. A listing hands its member options on by name; a class hands on `no-index` only.
- `folder_documenters`: a listing leaves out a file without a classification.
- `domain`: the index entry of a folder object is always `<path reference> (folder)` (CHF-37). The fix of CHF-41 is here.
- `resolution`: the hints of `mat.ambiguous` have new wording (E2E-F7, CHF-16).
- `html_output`: turning stable addresses off removes every file that carries the marker (CHF-32).
- `external`: E2E-F8 holds for the plain role too. The namespace name of a folder follows MATLAB's rules (G4-u).
- `model`: an `Access` value that is neither a level nor a list is public. On `big-update` the API check called it not public.
- `container`: no depth limit for XML. `big-update` had 500; the reader does not recurse.
- `filetypes.m.parser`: help after the code of a script follows MATLAB, which shows none (CHF-67, decided 2026-12-13).
- `filetypes.mlapp`: an app in a class folder that does not carry the folder's name has no MATLAB name (checked in R2026b).
- `apidoc.command`: a template that fails ends with exit status 2, a write that fails with 1. With `separate`, page names that collide are warned about. The template field `kind` of an item is `object_type`; the page's `kind` stays.
- `api_check.rules`: the JSON key `kind` stays, with the value `property`. A finding from an included file has no `file` key (E2E-F5).
- `api_check.builder`: a folder that can be read only in part is warned about by the walk and does not fail the check.
- `quickstart.detect`: the namespaces counted are those of the project index, not only those with a named file.
- `quickstart.write`: `git status` runs with `--no-optional-locks`, so a dry run writes nothing.
- `skills.command`: a link that points nowhere counts as existing. CH-SKILLS-05 and CH-SKILLS-06 pass with PR 21.
- Tickets: #339 closes with PR 1, #243 with PR 6, #246 with PR 8, #147 and #282 with PR 10, because their regression tests need what those PRs bring.

## Not verified

- The upstream issues and superseded PRs named in the tickets come from `big-update`'s `tests/test_upstream_issues.py`, `docs/CHANGES.rst` and the body of PR #373. No reproducer was built again.
- Three checks in MATLAB R2026b were run by a subagent and not repeated: "See also" counts only at the start of a line, the errors for `Access` values, and an app in a class folder.
- No test, type check or docs build ran: no package code exists yet.

## How the documents were checked

The checks were throwaway scripts and are not in the repository. What they compared, so that it can be done again after an edit:

- Each spec has the six sections of decision 14, and its "Imports" line equals the signed-off outline's and names only lower layers.
- A skeleton package with those imports and the import contract passes import-linter: 12 contracts kept.
- Each of the 136 scenarios is cited by a spec and is in exactly one ticket. Each of the 65 issues is cited by a spec; each of the 53 `ready-for-agent` issues is resolved by exactly one ticket. Issue 66 came after these checks; the two apidoc specs and tickets 14 and 15 cite it.

From PR 0 on the architecture test checks the diagram against the contract, and from PR 1 on import-linter checks the code.
