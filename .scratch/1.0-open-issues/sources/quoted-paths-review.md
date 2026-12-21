# Review: "paths in quotes, names without" (P2 + P3) against the 1.0 code

Checkout `1.0-unaddressed-issues` at `8c8b6bd`. Read-only; no repo file changed. Experiments are in `/tmp/claude-1000/s/291969294072/scratchpad/exp/` (a Sphinx build with today's code) and `/tmp/claude-1000/s/291969294072/scratchpad/mlcheck/` (MATLAB files).

## Verdict

**Sound with changes.** Double quotes clash with nothing in reST, Sphinx roles or MyST roles, directive arguments and links. They do clash with **MyST directive options**, so options need their own rule (G3). The rule as stated leaves 14 gaps; none is a blocker, but G1, G2, G3 and G6 change the size of the work and should be decided first.

## What was run

Sphinx 9.2.0, docutils 0.23.2, myst-parser 5.2.1, today's code:

| Written                                                                                    | Result today                                                          |
| ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------- |
| `` :mat:func:`"tools/f.m"` ``, `~"…"`, `!"…"`, `title <"…">`, `"…"()`, `x <"two  sp/h.m">` | all work; white space kept; shown text has no quotes                  |
| `{mat:func}` role, `[f](#"tools/f.m")`, `[h](<#"two  sp/h.m">)` in Markdown                | all link                                                              |
| `:type x: "Cls.m"`, `:param "Cls.m" y:`, `:rtype: "tools/f.m"`                             | all link                                                              |
| `` :any:`"tools/f.m"` ``                                                                   | links, but **shows the quotes**                                       |
| `` :any:`"two  sp/h.m"` ``                                                                 | not found: Sphinx's own role squeezes the spaces                      |
| `` :mat:meth:`"Cls.m".area` ``                                                             | not found (the new form)                                              |
| `` :mat:attr:`Cls.m` `` vs `` :mat:obj:`Cls.m` ``                                          | property `m` of `Cls` vs the class file: one text, two objects, today |
| MyST option `:annotation: "x"`                                                             | shows `x`: **MyST strips the quotes of an option value**              |
| MyST option `:members: "f.m", g`                                                           | `Invalid options format` (`myst.directive_option`), directive not run |
| `"quoted :mat:func:`f`"` in prose                                                          | works; smartquotes leaves the role alone                              |

MATLAB R2026b Update 3, files `run-analysis.m`, `Odd.m.m`, `for.m`, `good_one.m` in one folder:

| Call                         | `run-analysis.m`               | `Odd.m.m`                            | `for.m`                |
| ---------------------------- | ------------------------------ | ------------------------------------ | ---------------------- |
| `what(pwd).m` lists it       | no                             | no                                   | yes                    |
| `which`, `exist(...,'file')` | found, 2                       | found, 2                             | built-in wins          |
| `help`                       | "is a script"                  | "Odd is a script"                    | –                      |
| `run(...)`                   | error (reads `run - analysis`) | "RUN requires a valid MATLAB script" | "shadowed by built-in" |
| `feval`                      | "Invalid function name"        | –                                    | runs                   |

So "MATLAB can't see it" is not exact: `which`, `exist` and `help` see the file. What holds is: **MATLAB cannot run or call it, and `what` does not list it.** Word P2 that way.

## Place by place

| Place                                                                                 | Works as is? | What must change                                                                                                                                                                                                                                                    |
| ------------------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `naming.read_quoted` (617)                                                            | yes          | Add one reader for the page form: quoted path, optional separator and key, rest (G1).                                                                                                                                                                               |
| `naming.quote` (590)                                                                  | no           | Callers need "always quoted", and a member needs `"Cls.m".area`. Add `written(reference)`; keep today's `quote` only for options (G3).                                                                                                                              |
| `naming.parse_reference` (358)                                                        | yes          | Stays for identity text: inventory names, `:reference:`, anchors. No longer reads a role's text under the strict reading (G1).                                                                                                                                      |
| `naming.resolve_relative` (447)                                                       | yes          | Runs only for quoted text. `./` from the root still wins over the current folder (G8).                                                                                                                                                                              |
| `naming.written_reference` (526)                                                      | no           | Can make `Odd.m.m` and `+a/+b` by hand: the collision comes back (G5).                                                                                                                                                                                              |
| `resolution._lookup_text` / `_steps` (435, 382)                                       | no           | Split in two: quoted runs steps 1, 2.2, 4; unquoted runs 2.1, 2.3, 2.4, 3. Simpler than today.                                                                                                                                                                      |
| `resolution.advice` (487-498)                                                         | no           | "use a path reference" lists `alpha/f.m`; must list what to write: `"alpha/f.m"` (G7).                                                                                                                                                                              |
| `domain.split_signature` (559)                                                        | partly       | `"tools/f.m"(a, b)` works. `"Odd.m".m(a) -> out` does not: the rest after the quote must start with `(` or `->`.                                                                                                                                                    |
| `domain._looked_up` (985)                                                             | no           | `path = quoted or "/" in text or endswith(extensions)` becomes `path = quoted`. Unquoted text with `/` needs a hint (G6).                                                                                                                                           |
| `domain._member` (968)                                                                | no           | In a class's content a quoted path becomes a member key (`with_member("Other.m.run")`). Decide (G9).                                                                                                                                                                |
| `domain._given_reference` (`:reference:`, 946)                                        | yes          | Keep quotes optional there (G3). The test `signature.text == str(reference)` (945) must compare references, not texts.                                                                                                                                              |
| `domain._folder_argument` (1088): `mat:folder`, `mat:currentfolder`, `mat:autofolder` | no           | Calls `resolve(table, text, …)`; unquoted `tools` must stop finding `tools/`. `.`, `./` and `None` are special words (G10).                                                                                                                                         |
| `_NamespaceDirective` (1236)                                                          | yes          | Takes a MATLAB name only; `"+a/+b"` already gets a good error.                                                                                                                                                                                                      |
| `_MatXRefRole` (1284)                                                                 | partly       | `_shown` drops everything after the closing quote; `_last_part` parses identity text. Both need the page form.                                                                                                                                                      |
| `domain._sidecar`, `sidecars._wanted` (72)                                            | lenient      | Take text with or without quotes. Path-only places: require quotes or not (G11).                                                                                                                                                                                    |
| `domain.excluded_target` (1765)                                                       | yes          | Add the same hint for a file left out by P2 (G4).                                                                                                                                                                                                                   |
| `domain.get_objects` (1652)                                                           | yes          | Writes `str(reference)`: no quote reaches `objects.inv`.                                                                                                                                                                                                            |
| `documenters.format_name` (801), header (848)                                         | no           | Nameless objects are written `quote(str(reference))`, quoted only when needed. Must be `written()`.                                                                                                                                                                 |
| `class_documenters._class_link` (144)                                                 | no           | `<{quote(...)}>` must always quote.                                                                                                                                                                                                                                 |
| `folder_documenters._header` (131)                                                    | no           | Same. `_AutoFolder.split` (340) can lose its resolve-first trick: `"v(2)/"` is unambiguous.                                                                                                                                                                         |
| folder `:members:` / `:exclude-members:` (209)                                        | no           | Accept a stem or a file name (`f.m`). A quoted file name cannot be written in MyST (G3).                                                                                                                                                                            |
| `external` (215, 256, 300)                                                            | partly       | `lib:"tools/f.m"` works. Labels in "write one of them" are `lib:alpha/f.m`; must be `lib:"alpha/f.m"`. `:any:` and MyST `inv:` stay raw identity text (G12).                                                                                                        |
| `html_output`, `output_names`                                                         | yes          | URLs, anchors and chooser pages use identity text. Only the CHF-19 rows go.                                                                                                                                                                                         |
| `help_text._link` (550), `_ambiguous` (558), `embedded` (408)                         | no           | 550 and 408 must always quote and split a member. 558 quotes a MATLAB name: with "always quote" that becomes a bug; it must stay bare.                                                                                                                              |
| `help_text` "See also" and auto-link                                                  | changes      | `scale.m` in prose links to the file today; under the rule it is member `m` of `scale` (G13).                                                                                                                                                                       |
| `apidoc/pages.py` (258, 287, 611, 615)                                                | no           | Four `quote()` calls become always-quote. Templates take `ref` ready-made: no template change, but every API page changes.                                                                                                                                          |
| `api_check/rules.py` (431)                                                            | text         | `Why.NOT_INDEXED` should name the P2 case. Findings keep identity text.                                                                                                                                                                                             |
| `filetypes/m/file_type.py` (264), `mlapp.py` (143)                                    | text         | "documented by its path reference" stays for placement quirks; the invalid-name case moves to the index (G4).                                                                                                                                                       |
| `walk.normalize_pattern`, `split_patterns`                                            | yes          | Config patterns are always paths. Say in the ADR that P3 does not cover them. `mat.name_spacing` (805) loses its purpose.                                                                                                                                           |
| quickstart templates                                                                  | yes          | No reference in them. `CH-QSTART-01` changes through apidoc.                                                                                                                                                                                                        |
| `rewrite_pages.py`                                                                    | no           | Writes `target/+pkg/Cls.m.area`. Must write `"target/+pkg/Cls.m".area`. "Already 1.0" becomes "is quoted", which removes the `ping.m` to `ping.m.m` defect (I1) by construction. `RST_DIRECTIVE`'s `(?P<name>\S*)` cuts a quoted name with a space on a second run. |

## Gaps and proposed resolutions

**G1. Two texts for one reference.** Under the strict reading, a page writes `"Cls.m".area`, while the anchor, `objects.inv`, `mat/ref/…`, `:reference:` and every warning say `Cls.m.area`. A user who copies `Cls.m.area` from a warning into quotes gets "not found". Two ways out:

- **S (as proposed):** quotes hold a file or folder only. Then: one function `naming.written(reference)` makes the page form, and one reader takes it apart; every advice text prints the page form (G7); `"Cls.m.area"` not found adds `for the member, write "Cls.m".area`.
- **L (cheaper):** quotes hold the identity text, read by `parse_reference` as today, so `"Cls.m.area"` is the member. P2 makes that unambiguous (answer a). No new grammar; `"Odd.m".m` is not needed. But `"Odd.m.m"` then means the member, against the P3 text.

Recommendation: S, because "inside the quotes is what is on disk" is the simpler thing to teach, with the hint above. This is the first thing to decide: it sets the size of `naming`, `resolution` and `domain`.

**G2. The grammar after the closing quote is not stated.** Needed: `"<path>"[<separator><key>][()]` in a role; `"<path>"[<separator><key>][(args)][-> text]` in a signature. The separator is that of the quoted file's extension, from `ReferenceSyntax`, not a fixed `.`: a later file type with `/` gives `"lib.slx"/Group/Gain`. The key runs to the first `(` or the end. A key with white space or `(` (Simulink block names) then cannot be written; either allow a quoted key (`"lib.slx"/"My  Gain"`) or say now that such a file type writes the whole member in quotes. A key after a folder (`"tools/".f`) is not found.

**G3. MyST option values.** MyST reads option values as YAML: it strips the quotes of `:reference: "tools/f.m"` and refuses `:members: "f.m", g`. Single quotes fare the same. So no option may depend on quotes:

- `:reference:` stays "always a path, quotes optional", read by `parse_reference` (identity text, `Cls.m.area`). It is documented for users (`docs/user-guide/directives-and-roles.rst:93`).
- `:members:` and `:exclude-members:` of a folder listing take names without extension only. To pick `thing.mlapp` beside `thing.m`, keep the file name unquoted in this one option (it is never a MATLAB name lookup), or drop the form and use `:exclude-members:` plus a separate auto directive.

**G4. P2 needs a definition and a warning.** Decide each:

- Not an identifier (`run-analysis.m`, `Odd.m.m`, `1x.m`): left out. Clear.
- Longer than `namelengthmax`: left out at R2024a/b only, so index membership depends on `matlab_version`. Say so.
- A keyword (`for.m`, `end.m`): `what` lists it and `feval` runs it. Keep it in the index as not callable; `@C/end.m` stays callable.
- A valid file in a `+1bad/` or `@9x/` folder: its reference cannot collide. Keep as not callable unless a MATLAB run says the folder is invisible.
- `.mlapp` with a bad name (`My App.mlapp`, used in `naming.md`): needs a MATLAB run.
- Sidecar docs are no MATLAB files: exempt.

Give one warning per file left out (today's `mat.not_callable` covers it; silence would hide scripts such as `run-analysis.m` from the API check too). A quoted path that names such a file should say why it is not found, as `excluded_target` does for patterns. Put the test in one place for all file types (walk or index), not in each file type.

**G5. A hand-written object can bring the collision back.** `.. mat:function:: "Odd.m.m"` finds nothing, so `written_reference` makes the file `Odd.m.m`, with the text of the member `m` of `Odd.m`. `"+a/+b"` makes a file with the text of the namespace `a.b`. Resolution: refuse (`mat.directive`) a hand-written path whose text `parse_reference` reads as another reference. Then every reference in every table reads back as itself or does not parse, and `index`'s `reads_as_member` goes. Under S, `.. mat:method:: "Ghost.m".run` with no `Ghost.m` should make file `Ghost.m` plus member `run`, not a file named `Ghost.m.run`. Note the useful side: by-hand `.. mat:script:: "run-analysis.m"` is how a user documents a file P2 left out.

**G6. Unquoted text that looks like a path must fail loudly.** 1.0-rc pages, the docs and old habits write `tools/f.m`. A text with `/` can never be a MATLAB name: give `mat.not_found` with `write "tools/f.m"`. For `f.m` (no `/`), when the name finds nothing and the quoted text would find a row, add the same hint. Without it, `` :mat:attr:`Cls.m` `` and `` :mat:obj:`Cls.m` `` change meaning silently where a class has a member named `m`.

**G7. Advice texts print identity text.** They tell users what to write, so they need the page form: `resolution` hints (487-498), `domain.NO_PATH` (685), `_NO_FOLDER` (693), `_LEADING_DOT` (697), `documenters._ADVICE` (244), `folder_documenters` (59, 279), `sidecars` (152), `external` (300), `help_text` (787). Texts that only identify an object (duplicates, API check findings, chooser pages, shown names, index entries) keep identity text without quotes.

**G8. A quoted relative path is read from the root first.** With current folder `alpha/`, `"f.m"` is the root's `f.m` when there is one, else `alpha/f.m`; `"./f.m"` too, because `resolve_relative` drops `./` from the root as well (checked in a build: both link to the root's file). Existing behaviour, but P3 is the moment to settle it. Proposal: keep "root, then current folder" for a plain path; make `"./…"` and `"../…"` current-folder only when a current folder is set.

**G9. A quoted path inside a class's content.** `ObjectDirective._member` takes any signature there as a member key. Proposal: a quoted path there describes that path's object and is not a member of the owner.

**G10. Folder arguments.** `mat:folder:: tools` today describes `+tools/` when both `+tools/` and `tools/` exist (step 3 before step 4; checked in a build), silently. Under P3: `tools` is the namespace's folder, `"tools/"` the plain folder, which is better. To state: `None` stays a bare word; the root is `"./"`; whether `.` and `./` stay accepted bare; whether `"tools"` without the final `/` finds the folder (keep step 4 for quoted text: a file and a folder cannot share a name).

**G11. Path-only places.** `mat:autosidecar`, `:mat:sidecar:`, `mat:currentfolder` never take a MATLAB name. "ALWAYS" says quotes are required; then unquoted text needs the G6 hint. Recommendation: require them, for one rule everywhere.

**G12. Where a path is still written bare.** Intersphinx's own lookups use the inventory name: `` :any:`tools/f.m` `` to another project, MyST `[x](inv:lib#tools/f.m)`, and the fallback of `:external:`. In the project, `` :any:`"tools/f.m"` `` links but shows the quotes and loses doubled spaces. Fix the first in `resolve_any_xref` (retitle when not explicit); document the rest. `nitpick_ignore` targets carry the quotes; document it.

**G13. Help text.** "See also" entries are bare names and work. A quoted entry is already read. But `scale.m` in prose and in "See also" links to the file today (the path steps) and will not under P3. P1 says: check what MATLAB's `help` links for `See also scale.m`, then follow it. In a help text the advice "use a path reference" means a role: say `` :mat:func:`scale <"tools/scale.m">` ``.

**G14. Namespace by path.** `"+a/+b"` is the namespace object's reference; `"+a/+b/"` is one folder; `a.b` is the name. With step 4, `"+a/+b"` finds the namespace object when it is in the table and else the root folder `+a/+b/`. Proposal: a quoted text never means a namespace object; `"+a/+b"` is the folder. Generated links to a namespace use `` :mat:namespace:`a.b` ``.

Smaller: a sidecar doc `Cls.m.md` has the text, anchor and `mat/ref` address of the member `md` of `Cls.m`; the G5 check should cover sidecars. `mat.name_spacing` can go, since every path is quoted. A role refuses `"f.m" (a)` (space before `(`) and a directive takes it. A backslash or backquote in a role still needs `\`, quoted or not.

## Answers

**(a) Does P2 remove every file/member collision?** Yes for files on disk, with `.m` and `.mlapp` (both separator `.`). A file kept by P2 has a stem `[A-Za-z][A-Za-z0-9_]*`, so the last segment of its reference holds exactly one `.`. A member's text is `<file><.><key>` with a key that holds no `/`, so its last segment holds at least two. The texts differ. `App.mlapp` is not `App.m` + `lapp`: no separator follows `.m`. A folder ends in `/` and a key never does; a namespace reference holds no `.`; `walk` already leaves out a folder named like a file (`mat.folder_name`). The argument needs "no `.` in the stem" and "no `/` in the key", not all of P2. Three things outside it still collide: hand-written objects (G5), a sidecar doc `X.m.md`, and a later file type whose keys hold `/` only if G5's check is skipped.

**(b) Can one written text still mean two objects?** Beyond a shared MATLAB name:

1. `pkg.f`: the function `+pkg/f.m` and the member `f` of a class `pkg.m`. A row wins over a split, silently, with no chooser page and no `mat.ambiguous` (`resolution._by_name`). P3 gives the way out (`"pkg.m".f`), but the silence should be a decision (P1: what does MATLAB call?).
2. A method file `@C/helper.m` (name `C.helper`) beside a member `helper` declared in the class (triage C2).
3. `"f.m"` and `"./f.m"` from a current folder (G8).
4. `"+a/+b"` (G14) and `"tools"` (folder or a hand-written object named `tools`).
5. `None` in `mat:currentfolder` beside a namespace `+None` (write `"+None/"`).
6. Context: `Circle` after `mat:namespace:: geom`, or seen from a current folder. By design; each object keeps one spelling that context cannot change, its quoted path from the root.

Today's worst case, `Cls.m` as class file or as property `m` by role, goes away.

**(c) Size.** Rough, for S:

| Part                                            | Code lines | Tests and specs                                                                           |
| ----------------------------------------------- | ---------- | ----------------------------------------------------------------------------------------- |
| `naming`                                        | 80-120     | `test_naming.py` ~120 lines; `naming.md` ~60                                              |
| `resolution`                                    | 50-70      | `test_resolution.py` ~100 (94 lines hold a `.m` text)                                     |
| `domain`                                        | 100-150    | `test_domain.py` ~200 (97 unquoted paths)                                                 |
| `documenters`, `class_`, `folder_`              | 50-60      | ~150 across three test files                                                              |
| `sidecars`, `external`, `help_text`, `embedded` | 40-50      | ~100 (`test_sidecars.py` 26, `test_external.py` ~40)                                      |
| `index`, `walk`, file types, stored data        | 60-80      | ~150 (`Odd.m.m`, `bad-name.m` and the like: 87 lines; 18 test files mention not callable) |
| `apidoc`, `api_check`                           | 10         | `test_apidoc_pages.py` ~100                                                               |
| `rewrite_pages.py`, `SKILL.md`                  | 40-60      | `test_skills.py` ~80 (27 unquoted paths)                                                  |
| `html_output`, `output_names`, quickstart       | 0          | CHF-19 rows only                                                                          |

Counted occurrences of an unquoted path in a `mat` directive argument or role:

- `tests/characterization/projects`: 228 in 62 files (130 directive arguments, 98 roles).
- `tests/characterization/snapshots`: 122 generated directive lines in 32 apidoc snapshot files; 29 files hold an advice text; 25 mention "not callable". Of 730 snapshot files, expect 100-150 to be regenerated.
- `tests/*.py`: 281 in 16 files (`test_domain.py` 97, `test_skills.py` 27, `test_sidecars.py` 26, `test_folder_documenters.py` 25, `test_html_output.py` 21).
- `docs/`: 13 in 3 files, plus the "Quoted references" and lookup sections of `directives-and-roles.rst` to rewrite (~150-200 lines with `warnings.rst`, `auto-directives.rst`, `sidecars.rst`, `CHANGES.rst`).
- Specs beside the modules: 10 in 5 files; `GLOSSARY.md`: six terms (Path reference, Quoted reference, Object without a file, Callable, Anchor, Shown name).

Total: about 450-600 lines of package code, 250 of specs, 1,000-1,400 of mechanical test edits. L instead of S saves roughly a third of the `naming`, `resolution` and `domain` code and the G2 grammar.

## Examples to decide explicitly

| #   | Written                                                             | Proposed meaning                                              |
| --- | ------------------------------------------------------------------- | ------------------------------------------------------------- |
| 1   | `"Cls.m.area"`                                                      | S: no such file, with the hint `"Cls.m".area`. L: the member. |
| 2   | `"Odd.m".m(a, b) -> out` in a signature                             | member `m` of the file, with arguments                        |
| 3   | `.. mat:function:: "Odd.m.m"`, `"+a/+b"` by hand                    | refused: reads as another reference                           |
| 4   | `.. mat:script:: "run-analysis.m"` by hand                          | an object without a file at that path                         |
| 5   | `.. mat:method:: "Ghost.m".run`, no `Ghost.m`                       | file `Ghost.m`, member `run`                                  |
| 6   | `.. mat:function:: tools/written`, unquoted                         | error with the hint to quote                                  |
| 7   | `.. mat:function:: my-tool`, unquoted, no `/`                       | accept as a name, or refuse as no MATLAB name                 |
| 8   | `:reference: Cls.m.area`, `:reference: "two  sp/C.m"`               | identity text, quotes optional                                |
| 9   | `:members: thing.mlapp` on a folder listing                         | keep bare, or drop the file-name form                         |
| 10  | `mat:currentfolder:: tools` / `"tools"` / `"tools/"` / `.` / `None` | namespace folder / plain folder / plain folder / ? / clears   |
| 11  | `mat:autosidecar:: docs/notes.md`, unquoted                         | error with the hint, or still accepted                        |
| 12  | `"f.m"` and `"./f.m"` with current folder `alpha/`                  | root first; `./` current folder only                          |
| 13  | `"+a/+b"`                                                           | the folder, never the namespace object                        |
| 14  | `pkg.f` with `+pkg/f.m` and class `pkg.m`                           | today the function, silently                                  |
| 15  | `Cls.m` in a help text's prose or "See also"                        | member `m` of `Cls`, so usually no link                       |
| 16  | `for.m`, `+1bad/f.m`, a 70-character name at R2024b, `My App.mlapp` | in the index or not, each                                     |
| 17  | `` :mat:func:`~"tools/f.m"` `` and `` :mat:meth:`~"Cls.m".area` ``  | show `f.m()` (today) and `area()`                             |
| 18  | `` :any:`"tools/f.m"` ``                                            | link without the quotes in the shown text                     |
| 19  | the advice of `mat.ambiguous`                                       | `…: "alpha/f.m", "beta/f.m"; write one of them`               |
| 20  | `"lib.slx"/Group/My  Gain` (later file type)                        | quoted key, or the whole member in quotes                     |
