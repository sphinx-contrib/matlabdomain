# Open points of the design

What the design session of 2026-12-13 left for the maintainer: what he accepted for now, what is still open, four points he raised afterwards, the smaller choices the specs made, and what was not verified. The decisions themselves are in [decisions.md](decisions.md), the [module map](module-map.md) (section 8) and the module specs; this file only says which of them still wait for a word from him.

## Accepted for now

The maintainer accepted these on 2026-12-13, "for now". The specs state them; nothing else changed.

1. The specs of issues 23 and 28 follow what MATLAB R2026b does, which changes their snapshots. Issue 31 stays as pinned. The MATLAB results are comments on the three issue files.
2. `matlab_src_dir = None` is an error. Every unknown `matlab_*` name is refused, also one that another extension registered (`config`).
3. The package offers no `DEFAULT_EXTERNAL_NAMES` to import. The `conf.py` that `scmd quickstart` writes lists the default expressions in a comment (`quickstart.write`).
4. CHF-44: anything unreadable fails the API check with exit status 1. CH-APICHECK-06 pins 0 (`api_check.rules`).
5. Three pinned behaviours change by design: a file is always documented as its classification, so `function = 1;` is a function without content; a page that only has roles is written again, not read again; parse-stage warnings are reported in every build.
6. `matlab_class_signature` alone decides the class signature. `mat:autofolder` reads its argument as `mat:folder` does, without the current folder. A name in `:members:` of a listing matches only a file directly in the folder.
7. `scmd quickstart` writes outside the docs folder without a question, as on `big-update`: lines in `.gitignore` and `.gitattributes`, `pyproject.toml` through `uv add --frozen --group docs`, and the answers file.
8. The new warning texts for CHF-04, CHF-05, CHF-33, CHF-42, E2E-F3 and the wrong-type "cannot document" warning stand as the specs word them.

## Still open

- **Issues 23 and 28** say `needs-info`. They need a status before the parser commit of PR 1 (foundation commit 5). Issue 31 says `needs-info` too; MATLAB R2026b confirms what is pinned. The issues asked for R2025b; only R2026b was at hand.
- **Issues 10, 11, 19 and 38** say `needs-triage`. Each spec that cites one gives the issue's recommendation. None blocks a PR before the one named in its ticket.
- **The upstream issues in the tickets** are not verified (see below).

## Raised after the design

Four points the maintainer raised on 2026-12-13, after the three steps. Subagents looked into each; what they found is in [notes/](notes/). Where a line says "waits", nothing was changed for it.

### 1. Does the design take the roadmap into account?

Mostly: each feature of the roadmap is an add or a small edit inside one module ([notes/roadmap-fit.md](notes/roadmap-fit.md)). One point is cheaper to settle before code exists.

- **Waits: the MATLAB code parser belongs to the `.m` file type, and a file type may not import another.** A live script (`.mlx`), the code of an app (#132) and most likely a MATLAB Function block of Simulink hold MATLAB code. Recommended: the parser becomes a module of the core in layer 4 (it imports `model`, `naming` and tree-sitter), and `.m` becomes one module, `filetypes/m.py`, as `.mlapp` is. That changes the signed-off map (sections 1, 2, 4, 5, 6 and 7), two specs, the tree-sitter contract and the foundation ticket; the contract "the file type over its parser" goes.
- **No change now, known for later:** a builder that wants no stable addresses needs a way to say so (`domain`); a new tool adds its rows to `config`; a second help format is a branch in `documenters`; a tool that runs another program needs a line in the `subprocess` contract.
- **The roadmap's "builder" that writes `arguments` comments into source files has to be an `scmd` command** (decision 20). The roadmap page says "file-type registry"; the design has none. Both are reworded when the page comes over.
- **Done:** `spec.md` names the rest of the roadmap under "Out of Scope".

### 2. Navigation and HTML build time

The slow build is confirmed and measured ([notes/navigation-build-time.md](notes/navigation-build-time.md)). Its cause is a theme that renders the site tree on every page together with a wide toctree. It is not only a matter of the user's layout: the pages `scmd apidoc` writes and the theme `scmd quickstart` suggests are the slow case for a project with several hundred namespaces.

- **Waits: the root page of `scmd apidoc` is one flat toctree of every namespace page.** Recommended: a namespace page lists its child namespaces in a toctree of its own, and the root page lists only the top-level namespaces and Global; folder grouping does the same with subfolders. It changes `apidoc.pages`, the default templates of `apidoc.command` and the snapshot of every CH-APIDOC scenario that holds a root page (01, 02 and 05 at least), so it needs an issue that says why.
- **Waits: `scmd quickstart` suggests `furo`,** which renders the whole tree on every page and has no option against it: 323 s for 1,000 pages where sphinx_rtd_theme took 24 s. Recommended: the suggestion depends on what the survey counted, and the report says why; about 1,000 files is where furo starts to hurt.
- **Waits: a section of the user guide for large projects,** with the five practices of the notes. `toc_object_entries = False` is documented there, not written into `conf.py`: it takes the functions out of a page's own contents.

### 3. Doctrees outside the HTML folder

The make files the quickstart writes were right already. Some hand-written commands in the docs and in the skill `migrating-from-0x` were not ([notes/build-commands-and-publishing.md](notes/build-commands-and-publishing.md)).

- **Done:** `spec.md` has the rule under "Build commands", with a test that reads the docs, the skills and the templates. `quickstart/write.md` says where `livehtml` writes. Tickets 02, 19 and 22 have a line for it.

### 4. Publishing a site

Nothing about publishing exists but a Read the Docs snippet in the apidoc page. The facts for a recommendation (`ghp-import -n -p -f docs/_build/html`, why `.nojekyll`, a `.readthedocs.yaml` with uv) are in the same notes file.

- **Waits, a later task:** a page of the user guide on GitHub Pages with `ghp-import` and on Read the Docs; a section in the `BUILDING_DOCS.md` the quickstart writes, which changes the snapshot of CH-QSTART-01; a step in the skill `setting-up-a-project`. The quickstart goes on writing no CI file. No ticket holds this yet.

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
- `filetypes.m.parser`: help after the code of a script is kept as pinned, though MATLAB shows none.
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

- Each spec has the six sections of decision 14, and its "Imports" line equals the map's and names only lower layers.
- A skeleton package with those imports and the contract of the map's section 5 passes import-linter: 12 contracts kept.
- Each of the 136 scenarios is cited by a spec and is in exactly one ticket. Each of the 65 issues is cited by a spec; each of the 53 `ready-for-agent` issues is resolved by exactly one ticket.

From PR 0 on the architecture test checks the diagram against the contract, and from PR 1 on import-linter checks the code.
