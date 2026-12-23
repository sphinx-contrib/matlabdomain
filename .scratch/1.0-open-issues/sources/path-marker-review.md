# Review: the path marker rule (`/`, `./`, `../`) against MATLAB, Sphinx and MyST

Run on 2026-12-22 for ticket 03. Checkout `1.0-unaddressed-issues` at `29a2e2d`; no tracked file changed. The job was to find where the rule breaks, so the breaks come first.

The rule under test: text that starts with `/` is a **path reference** from the **project root**; text that starts with `./` or `../` is a path from the **current folder**; any other text is a **MATLAB name**. A **member** follows its file after the file type's separator (`/Cls.m.area`). The file part ends at the first file-type extension after the last `/`. A signature's argument list starts at `(`. Known cost: `Odd.m.m` cannot be written.

## Verdict

The marker itself works. Text that starts with `/`, `./` or `../` reaches every role, directive argument and directive option unchanged, in reST and in MyST, with two old exceptions the rule does not cause (a backslash or backquote in a reST role, and Sphinx's own roles squeezing white space). It also fixes what quotes could not: MyST options keep the text, and a name that starts with `.`, `~`, `!` or a space no longer needs protection.

The rule breaks in its two grammar sentences, not in its marker:

1. "The argument list starts at `(`" and "the file part ends at the first extension after the last `/`" cannot both be applied. Whichever goes first misreads a real case (rows 1 to 3).
2. Quotes protected `(`, `,` and `->` in a name. The rule gives nothing in their place (rows 1, 2, 6).
3. The known cost is wider than `Odd.m.m`, and those files stay in the index (row 4).
4. The rule does not say which text goes into `objects.inv`, warnings and `:reference:`. If that text keeps no `/`, Sphinx's own lookups need a second spelling (row 9).

Nine rows break, fourteen read two ways, fifteen hold.

## What was run

- MATLAB R2026b Update 3 (`26.2.0.3476561`), the `matlab` MCP server. Layout in `<scratchpad>/pm1` (written `$D`), on ext4, which is case-sensitive.
- Sphinx 9.2.0, docutils 0.23.2, myst-parser 5.2.1, markdown-it-py 4.4.0, with `uv run --no-sync` in the checkout. Only myst-parser 5.2.1 was run, not the older releases `pyproject.toml` allows.
- A probe domain, `<scratchpad>/sx/ext/probe.py`, records the text each role, directive argument and option receives. Its projects are `sx/main` (pages made by `sx/gen.py`), `sx/main2`, and `sx/lib`, `sx/lib2` for intersphinx. The rule is not implemented, so the probe shows what Sphinx and MyST hand over, and `<scratchpad>/rule.py` reads each text by the rule's own words and by today's `naming.parse_reference` and `domain.split_signature`.
- Today's `scmd apidoc` over `$D` (`sx/odd`), to see which names today's code writes in quotes.

Evidence blocks E1 to E9 are below the tables.

## Breaks

| #   | Case                                                       | Layout or markup                                                                                            | What MATLAB, Sphinx or MyST does                                                                                                                                                                                                                                                                                                                                                                                                                                                     | Verdict                                                                                             |
| --- | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------- |
| 1   | `(` in a folder or file name                               | `v(2)/paren.m`, `f (1).m`, `f(1).m`; `.. mat:function:: /v(2)/paren.m(a)`, `.. mat:autofunction:: /f (1).m` | MATLAB: `addpath('$D/v(2)')`, `paren()` runs (E1). `f (1).m` and `f(1).m` exist (`exist`=2), are not callable, and stay in the index (E3). Sphinx and MyST hand the argument over unchanged (E5). By the rule the arguments start at the first `(`: name `/v`, arguments `(2)/paren.m(a)` (E9). Today's apidoc writes these in quotes: `"v(2)/paren.m"`, `"f (1).m"`, `"f(1).m"` (E8). A role is not hit: only a final `()` is cut (`/v(2)/paren.m()` gives target `/v(2)/paren.m`). | **Breaks** in every directive that reads a signature, the auto directives included                  |
| 2   | The two grammar sentences against each other               | `/v(2)/paren.m(a)` and `/tools/f.m(x = a/b)`                                                                | "`(` first" reads the second right and the first wrong (row 1). "Last `/` first" reads the first right and the second wrong: the last `/` is inside the arguments, so the file part is looked for in `b)`. Today `split_signature` goes `(` first and gives `None` for `/v(2)/paren.m(a)` (E9).                                                                                                                                                                                      | **Breaks**: no order of the two sentences reads both                                                |
| 3   | The wording "first file-type extension after the last `/`" | `/my.module.m`, `/data.mat.m`, `/f.mlx`; later `/lib.slx/Group/Gain`                                        | Read as written, `.m` is found inside `.module`: file `my.m`, member `odule.m`; `/f.mlx` is `f.m` plus `lx` (E9, column "literal"). The extension must be followed by the end, the separator or `(`. And "after the last `/`" is false for a member key that holds `/`, which a later file type has: the last `/` is inside the key. Today's `parse_reference` already has both right (`naming.py:358`).                                                                             | **Breaks** as worded; today's parser holds                                                          |
| 4   | The known cost is wider than `Odd.m.m`                     | `Odd.m.m`, `App.mlapp.m`, a sidecar doc `Cls.m.md` or `Cls.m.rst`                                           | MATLAB: `which('Odd.m.m')` finds the file, `run` gives `MATLAB:run:CannotExecute`, and `help Odd.m.m` and `help App.mlapp.m` show the file's help text (E3). Today both are in the index and apidoc writes `.. mat:autofunction:: Odd.m.m` (E8), which reads as member `m` of `Odd.m`. By the rule `/App.mlapp.m` is member `m` of `App.mlapp`, and `/Cls.m.md` is member `md` of `Cls.m` (E9).                                                                                      | **Breaks**: these stay in the index, so API pages, anchors and `:reference:` for them name a member |
| 5   | ` #` in a name, in a MyST option                           | folder `a #b/`; `:members: /a #b/hash2.m`                                                                   | MATLAB: `a #b` goes on the path and `hash2()` runs (E1). reST keeps the value. MyST gives `/a`, in the `:key:` form and in the `---` form, with only `myst.directive_comments` (E6). Quotes are free now, so the whole value can be quoted: `:members: "/a #b/hash2.m, g"`, `'…'` and a `\|-` block all arrive whole. `"/a #b/hash2.m", g` drops every option, and `g, "/a #b/hash2.m"` is cut to `g, "/a` (E6).                                                                     | **Breaks** in MyST options; a way out exists                                                        |
| 6   | `,` in a name, in a comma list                             | file `g,h.m`, folder `a,b/`; `:members: /a,b/comma.m, g`                                                    | MATLAB: `a,b` goes on the path, `comma()` runs; `g,h.m` is not callable and stays in the index (E1, E3, E8). The value arrives whole in reST and MyST (E6), then Sphinx's `members_option` splits at every comma (`sphinx/ext/autodoc/_directive_options.py:199`). The same was true with quotes; the rule adds no way out.                                                                                                                                                          | **Breaks** for `:members:` and `:exclude-members:`; not new                                         |
| 7   | `%XX` and `*` in a name, in a Markdown link                | folders `a%20b/`, `a b/`, `a*b/`; `[x](#/a%20b/pct.m)`, `[x](inv:lib#/a%20b/pct.m)`                         | MATLAB: `a%20b` goes on the path and `pct()` runs (E1). MyST decodes the link first (`normalizeLinkText`, `myst_parser/mdit_to_docutils/sphinx_.py:161`): it looks up `/a b/pct.m`, and links to that other object when both exist. `%2520` stays `%2520`, so the name cannot be written in a link at all. In `inv:`, `*` is a wildcard: `/a*b/star.m` gives `myst.iref_ambiguous` (E7). Roles and directives are not hit.                                                           | **Breaks** in Markdown links only, which are neither a directive nor a role                         |
| 8   | Two spaces in a name, in Sphinx's own roles                | folder `two  sp/`; `` :any:`/two  sp/h.m` ``, `:external:` with a role that keeps Sphinx's `process_link`   | MATLAB: `two  sp` goes on the path, `sp2()` runs (E1). `XRefRole.process_link` squeezes white space in the target (`sphinx/roles.py:165`): `/two sp/h.m`, not found (E7). A role that does not call it keeps both spaces. Today `_MatXRefRole` skips it only for quoted text (`domain.py:1298`); it must skip it for a path. MyST `[x](<#/two  sp/h.m>)` keeps both spaces.                                                                                                          | **Breaks** for `:any:`; not new. The `mat` roles need the change                                    |
| 9   | Which text is the path reference                           | `:external:mat:func:`, `` :any:`/tools/f.m` ``, `[x](inv:lib#/tools/f.m)` to another project                | Sphinx and MyST look up the text as written in the inventory. With an inventory name `noslash/g.m`, `/noslash/g.m` is not found and `noslash/g.m` is (E7). With names that start with `/`, all of them resolve, `lib:/tools/f.m` and `lib:/lib:x/c.m` included.                                                                                                                                                                                                                      | **Breaks** unless the path reference's own text starts with `/` in `objects.inv`                    |

## Ambiguities

| #   | Case                                                      | Layout or markup                                                           | What MATLAB, Sphinx or MyST does                                                                                                                                                                                                                                                                                                                                                                                     | Verdict                                                               |
| --- | --------------------------------------------------------- | -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| 10  | Namespace object against folder                           | `/+a/+b` and `/+a/+b/`; folders `+a/+b/` and `lib/+a/+b/`                  | MATLAB reads both spellings as the namespace: `what('+a/+b')` returns both folders, `help +a/+b/` lists `nb` and `nb2` (E4). The rule makes them two objects that differ by one character. And `/+a/+b` is no path from the project root when the namespace's only folder is `lib/+a/+b/` or `plain/+ns/`; today's apidoc page for `a.b` holds `+a/+b/nb.m` and `lib/+a/+b/nb2.m` (E8).                              | **Ambiguous**                                                         |
| 11  | `/` alone, `./` alone                                     | `mat:currentfolder:: /`, `` :mat:folder:`./` ``                            | Both reach unchanged (E5). The glossary says the root is `./`; the rule makes `./` the current folder and `/` the root. Today `_folder_argument` reads `.` and `./` as the root (`domain.py:1094`) while `resolve_relative` reads `./` as the current folder. In MATLAB both are names: `help ./` is `rdivide`, `help /` is `mrdivide` (E4).                                                                         | **Ambiguous**: the glossary and the rule disagree                     |
| 12  | `.` and `..` alone                                        | `mat:currentfolder:: ..`                                                   | By the rule they are MATLAB names: they do not start with `./` or `../`. Today `resolve_relative` reads them as `./` and `../` (`naming.py:476`).                                                                                                                                                                                                                                                                    | **Ambiguous**                                                         |
| 13  | `../` above the project root, `./` with no current folder | `../f.m` on a page that set none                                           | The rule is silent. Today `resolve_relative` returns `None` above the root, and reads from the root when no current folder is set.                                                                                                                                                                                                                                                                                   | **Ambiguous**                                                         |
| 14  | Names that are not normal                                 | `//f.m`, `/tools//f.m`, `/./f.m`, `/tools/../f.m`                          | All reach unchanged (E5). MATLAB takes them: `exist('twin/../twin/f.m','file')` is 2 (E4). Today `parse_reference` refuses an empty, `.` or `..` name. The rule does not say whether one object has one spelling.                                                                                                                                                                                                    | **Ambiguous**                                                         |
| 15  | A final `/` on a file                                     | `/tools/f.m/`                                                              | By the rule a folder named like a code file, which is never in the index: not found, with no hint. MATLAB is split: `exist('twin/f.m/','file')` is 2, `help twin/f.m/` is "not found" (E4).                                                                                                                                                                                                                          | **Ambiguous**: needs a hint                                           |
| 16  | A path with no extension, no final `/`, no `+`            | `/tools`, `/@C`, `/@C/`, `.. mat:function:: /tools/written`                | `/tools` is nothing by the rule; today step 4 finds the folder. `/@C/` is a class folder, which is no folder object; MATLAB reads `help @C` and `help @C/` as the class (E4). An **object without a file**, `/tools/written`, has no extension to end its file part, so its member `/tools/written.area` reads as a file named `written.area`.                                                                       | **Ambiguous**                                                         |
| 17  | Three meanings of a leading `/`                           | `/tools/f.m` in a role, in `literalinclude`, in a Markdown link, in MATLAB | The rule: the project root. Sphinx: the source folder (`relfn2path`, `sphinx/environment/__init__.py:465`), for `:doc:`, `:download:`, `literalinclude`. MATLAB: the disk root; `help /twin/f.m` is "not found" while `help twin/f.m` and `help ./twin/f.m` work (E4). In MyST `[x](/tools/local.m)` is a download link when that file lies below the source folder; only `[x](#/tools/local.m)` is the object (E7). | **Ambiguous** where the project root is not the source folder, or is  |
| 18  | A path reference and a page of the same name              | page `tools/page.md`, object `/tools/page`                                 | `` :any:`/tools/page` `` warns "more than one target found for 'any' cross-reference", and MyST warns `myst.xref_ambiguous` (E7). `:any:` tries `:doc:` first (`sphinx/transforms/post_transforms/__init__.py:201`). It needs a page named like the object, such as `tools/f.m.rst`, so it is rare.                                                                                                                  | **Ambiguous**, rarely                                                 |
| 19  | Bare text that is a path                                  | `tools/f.m`, `f.m`, `.hidden/hf.m`, `..x/dd.m`, `Cls/method`               | By the rule each is a MATLAB name. `f.m` is member `m` of `f`. MATLAB reads `help C.m` as "C/m is a property" when `C` has a property `m` (E3), and as the file when it has none (matlab-checks-2). MATLAB itself writes a method as `Cls/method`. Without a hint each is a silent "not found", or a link to the member.                                                                                             | **Ambiguous**: needs hints                                            |
| 20  | What comes before the marker                              | `~/tools/f.m`, `!/tools/f.m`, `~!/…`, `!~/…`, `lib:/tools/f.m`             | `!` works only as the first character (`sphinx/util/docutils.py:760`): `!~/tools/f.m` is not linked, `~!/tools/f.m` is looked up whole (E5). `lib:/tools/f.m` does not start with `/`, so by the rule it is a MATLAB name; intersphinx splits it at the first `:` and finds it (E7). `~/tools/f.m` looks like a home folder to a reader.                                                                             | **Ambiguous**: the rule must name the order `!`, `~`, `name:`, marker |
| 21  | A folder listing's `:members:`                            | `.. mat:autofolder:: /tools/` with `:members: /f.m, g` or `./thing.mlapp`  | The value arrives whole (E6). By the rule `/f.m` is the root's file, which a listing of `/tools/` does not hold, and `./thing.mlapp` is from the current folder, not from the listed folder. Today the option takes a stem or a file name of the listed folder (`folder_documenters.py:209`), and bare `thing.mlapp` would now be a MATLAB name.                                                                     | **Ambiguous**                                                         |
| 22  | Settings against pages                                    | `matlab_src_*` patterns in `conf.py`                                       | `walk.normalize_pattern` refuses a pattern that starts with `/` ("must be relative to") and reads a quoted pattern (`walk.py:166`). So `conf.py` must write `tools/f.m` where a page must write `/tools/f.m`.                                                                                                                                                                                                        | **Ambiguous**: outside the rule, but the two forms are opposite       |
| 23  | What a role shows                                         | `` :mat:func:`/tools/f.m` ``, `` :mat:func:`./f.m` ``                      | The title is the text as written (E5). With quotes the shown text had no quotes. The rule does not say whether the **shown name** keeps the `/`, or whether `./f.m` is shown as written or from the root.                                                                                                                                                                                                            | **Ambiguous**                                                         |

## Holds

| #   | Case                                    | Layout or markup                                                                      | What MATLAB, Sphinx or MyST does                                                                                                                                                                                                                                                                                                                                                                               | Verdict                                                   |
| --- | --------------------------------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| 24  | Names that start with `.`               | `.hidden/hf.m`, `.f.m`, `sub/.g.m`, `..x/dd.m`, `.../tri.m`                           | MATLAB: `genpath` lists `.hidden`, `..x` and `...`; each goes on the path and its function runs. `.f.m` has `exist`=2, `what` does not list it, and it is not callable (E1, E2). `/.hidden/hf.m`, `/.f.m`, `./.f.m`, `/..x/dd.m` reach unchanged, and the marker means no quotes are needed (today: `".f.m"`). Apart from the rule: today's walk does not enter a folder that starts with `.` (`walk.py:702`). | **Holds**                                                 |
| 25  | `.m` or `.mlapp` inside a folder name   | `a.m.b/amb.m`, `v1.mlapp.bak/vb.m`, `x.m.d/+p/q.m`                                    | MATLAB: each goes on the path and runs; `p.q()` runs from `x.m.d` (E1, E4). The rule reads all three right, because it looks after the last `/` (E9).                                                                                                                                                                                                                                                          | **Holds**                                                 |
| 26  | `..` inside a name                      | `a..b/ab.m`                                                                           | MATLAB runs it (E1). The rule reads `/a..b/ab.m` right.                                                                                                                                                                                                                                                                                                                                                        | **Holds**                                                 |
| 27  | Spaces                                  | `my tools/sp.m`, `/ lead/f.m`, `/trail /`                                             | MATLAB runs `sp()` (E1). Unchanged in a role, an argument and an option, in reST and MyST (E5, E6). A directive needs `final_argument_whitespace`: without it docutils and MyST both refuse `/my tools/` ("maximum 1 argument(s) allowed, 2 supplied").                                                                                                                                                        | **Holds**                                                 |
| 28  | `<` and `>`                             | `a<b>c/angle.m`; `` `t </a<b>c/angle.m>` ``                                           | The title pattern needs a text that ends in `>` (`sphinx/util/docutils.py:744`); `/a <b>` is split into title `/a` and target `b` (E5). No path reference ends in `>`: it ends in `/`, an extension, a member key or a `+` name. MATLAB: in `a<b/` a function runs; in `a>b/` and `a<b>c/` `which` finds it and the call fails (E2).                                                                           | **Holds**                                                 |
| 29  | `~` and `!` in a name                   | `~tilde/til.m`, `!bang/bang.m`                                                        | MATLAB runs both (E1). `/~tilde/til.m` and `/!bang/bang.m` reach unchanged, since neither character is first (E5). Today both need quotes (E8).                                                                                                                                                                                                                                                                | **Holds**, better than quotes                             |
| 30  | `#`, `:`, `*`, `\|`, `'`, `"`, `[`, `{` | `a#b/`, `a:b/`, `a*b/`, `a\|b/`, `a'b/`, `a"b/`, `a[b]/`, `a{b}/`                     | Unchanged in roles, arguments and options (E5, E6). `lib:/a:b/colon.m` resolves: the text before the first `:` must be an inventory's name, and a path starts with `/`. MATLAB: `a:b` and `a;b` cannot go on the path (`MATLAB:mpath:nameNonexistentOrNotADirectory`); in `a*b/` the call fails (E1, E2).                                                                                                      | **Holds**                                                 |
| 31  | Option values                           | `:members: /f.m, g`, `./f.m`, `../x/f.m`, `/+a/+b`, `/@C/C.m.area`, `/a: b/colon2.m`  | Of 38 path values, 35 are the same in reST, in MyST's `:key:` form and in its `---` form. The three that differ hold ` #` (row 5). A value that starts with `/` or `.` is never one of YAML's special starts (`\|` and `>` drop every option; `"` and `'` lose their quotes) (E6).                                                                                                                             | **Holds**: this is what the rule was made for             |
| 32  | Class folders and members               | `@C/C.m` (property `m`, method `area`), `@C/ext.m`, `@C/private/ph.m`, `plain/@K/K.m` | MATLAB: `methods('C')` is `C, area, ext`; `which C/area` is `@C/C.m`; `which @C/ext` is the method file (E3). `/@C/C.m.area`, `/@C/ext.m`, `/@C/private/ph.m`, `/plain/@K/K.m` reach unchanged and read right (E5, E9).                                                                                                                                                                                        | **Holds**                                                 |
| 33  | `+` and `@` below plain folders         | `plain/+ns/nf.m`, `+ns/plain2/inside.m`, `+plusfile.m`, `@atfile.m`                   | MATLAB: with `plain` on the path `ns.nf()` runs; `+ns/plain2` can be added to the path (E3). `/+plusfile.m` is a file, not a namespace: it has an extension (E9).                                                                                                                                                                                                                                              | **Holds**                                                 |
| 34  | Case twins                              | `twin/f.m`, `twin/F.m`                                                                | MATLAB: `what` lists both; `f()` and `F()` run their own file (E3). `/twin/f.m` and `/twin/F.m` are exact.                                                                                                                                                                                                                                                                                                     | **Holds**                                                 |
| 35  | Unicode                                 | folders `café/` in NFC and in NFD, file `été.m`                                       | MATLAB: both folders go on the path as two folders. `what` lists `été.m`, but `isvarname` is 0 and it is not callable (E1, E3). NFC and NFD text reach a role as written (E5); `naming` puts it in NFC. The walk documents one of the two folders and warns for the other (E8).                                                                                                                                | **Holds**                                                 |
| 36  | Extension case                          | `UP.M`                                                                                | MATLAB: `which UP` finds it, `feval('UP')` is `MATLAB:UndefinedFunction` (E3). Today it is not in the index (E8), so `/UP.M` names nothing.                                                                                                                                                                                                                                                                    | **Holds**                                                 |
| 37  | A file named `.m`                       | `.m`                                                                                  | MATLAB: `exist`=2, not callable (E3). Today it is in the index (E8) but `parse_reference('.m')` is `None`: it wants a character before the extension. The rule reads `/.m` as a file.                                                                                                                                                                                                                          | **Holds** by the rule; today's parser differs             |
| 38  | Old limits of the markup                | a backslash, a backquote, a name that ends in `_`                                     | A reST role removes a backslash (`/a\b/bs.m` arrives as `/ab/bs.m`), and a backquote before `/` ends the role; MyST keeps a backslash. A backtick fence cannot hold a backquote in its argument; `~~~` can. A field body is inline reST: `:rtype: /util_/f.m` is "Unknown target name: util". Several signature lines that start with `./` and `../` are read as signatures (E5, E7).                          | **Holds**: the same with quotes, the rule changes nothing |

## The smallest changes that fix each break

1. **Rows 1, 2, 3.** Replace the two grammar sentences with one order: find the file part first. The file part is the shortest start of the text that ends in a file-type extension and is followed by the end, by `(`, by white space, or by the member separator and a member key. A key for `.m` and `.mlapp` holds no `/` and runs to the first `(` or white space. Only then does `(` start the arguments and `->` the result. A folder (ends in `/`) and a namespace take no arguments. This is today's `parse_reference` with `(` added as an end, and it drops "after the last `/`". What stays unwritable is a folder whose name holds an extension right before `(`, such as `v.m(2)/`.
2. **Row 2, `->`.** Read `->` only after the file part and its arguments, so `/a -> b/arrow.m(x)` is a file.
3. **Row 4.** Say what happens to a name the rule cannot write, since it stays in the index: a code file whose stem holds a file-type extension followed by `.` or by the end (`Odd.m.m`, `App.mlapp.m`) is **left out** with a warning, as P2 did before ticket 02. For a **sidecar doc** `Cls.m.md`, the places that take only a path (`mat:autosidecar`, `:mat:sidecar:`) keep comparing the whole text and never read a member.
4. **Row 5.** No change to the rule. Document that a MyST option whose value holds ` #` is written in YAML quotes around the whole value, `:members: "/a #b/x.m, g"`. Quotes mean nothing to the rule, so this is free.
5. **Row 6.** Say that a list option cannot name a file with a comma, and that such a file is listed by `:members:` without a value or documented by its own auto directive.
6. **Row 7.** Say that the rule covers directives and roles, and that a Markdown link decodes `%XX` and, in `inv:`, reads `*` as a wildcard: write such a name with a role.
7. **Row 8.** The `mat` roles skip Sphinx's `process_link` for text that starts with a marker, after `~` and after an inventory's `name:`. `:any:` cannot be fixed; document it.
8. **Row 9.** Make the path reference's own text start with `/` wherever a person reads or writes it: `objects.inv`, `:reference:`, warnings, hints, API check findings. The root is `/`. Anchors and `mat/ref/` addresses can stay as they are. This also removes the "two texts for one reference" gap of the quotes review (G1, G7, G12).

For the ambiguities, one sentence each would settle them:

- Row 10: a **namespace object** is written by its MATLAB name only (`a.b`); `/+a/+b` without the final `/` is not found, with a hint.
- Rows 11 to 14: `/` is the project root and `./` the current folder, which is the root when the page set none; `.` and `..` alone are read as `./` and `../`; `../` above the root is not found, with a warning that says so; a path with an empty, `.` or `..` name inside is refused, so each object has one spelling. The glossary's "the root is `./`" changes.
- Rows 15, 16, 19: a hint for each near miss: bare text that holds `/` or ends in an extension ("write `/tools/f.m`"), a final `/` on a file, a folder without its `/`, a class folder.
- Row 17: the docs say once that `/` is the project root, not Sphinx's source folder and not the disk root, and that a Markdown link to an object needs `#`.
- Row 20: the order is `!`, `~`, an inventory's `name:`, then the marker.
- Row 21: in a listing's `:members:` and `:exclude-members:`, a bare item is the MATLAB name of a file of the listed folder, and `./name.ext` is read from the listed folder.
- Row 22: a pattern in `conf.py` may start with `/`, which is dropped.
- Row 23: a role shows the path reference from the root with its `/`, and `~` shows the last part.

## Evidence

Errors are written `[identifier]`. `$D` is the layout folder. HTML tags are stripped from `help` output.

### E1. Folders on the path

Each folder holds one function file. For each: `addpath`, `which`, `feval`, `what`.

```
.hidden        onpath=1  which hf -> $D/.hidden/hf.m          call -> hidden hf      what.m={hf.m}
...            onpath=1  which tri -> $D/.../tri.m            call -> three dots
..x            onpath=1  which dd -> $D/..x/dd.m              call -> dotdot-x dd
a..b           onpath=1  which ab -> $D/a..b/ab.m             call -> a..b ab
v1.mlapp.bak   onpath=1  which vb -> $D/v1.mlapp.bak/vb.m     call -> mlapp.bak vb
a.m.b          onpath=1  which amb -> $D/a.m.b/amb.m          call -> a.m.b amb
my tools       onpath=1  which sp -> $D/my tools/sp.m         call -> space
two  sp        onpath=1  which sp2 -> $D/two  sp/sp2.m        call -> two spaces
a,b            onpath=1  which comma -> $D/a,b/comma.m        call -> comma
v(2)           onpath=1  which paren -> $D/v(2)/paren.m       call -> paren
a`b            onpath=1  which tick -> $D/a`b/tick.m          call -> tick
~tilde         onpath=1  which til -> $D/~tilde/til.m         call -> tilde
!bang          onpath=1  which bang -> $D/!bang/bang.m        call -> bang
a#b            onpath=1  which hash -> $D/a#b/hash.m          call -> hash
a #b           onpath=1  which hash2 -> $D/a #b/hash2.m       call -> space hash
a:b            onpath=0  [MATLAB:mpath:nameNonexistentOrNotADirectory]
a: b           onpath=0  [MATLAB:mpath:nameNonexistentOrNotADirectory]
a|b            onpath=1  which pipe -> $D/a|b/pipe.m          call -> pipe
a%20b          onpath=1  which pct -> $D/a%20b/pct.m          call -> percent
a\b            onpath=1  which bs -> $D/a\b/bs.m              call -> backslash
café (NFC)     onpath=1  which nfc -> $D/café/nfc.m           call -> nfc folder
café (NFD)     onpath=1  which nfd -> $D/café/nfd.m           call -> nfd folder
genpath($D) lists $D/.hidden, $D/..., $D/..x; it is cut at "a:b" and "a: b" (the path separator)
what($D).m: été.m      what($D).packages: a | ns      what($D).classes: C
```

### E2. Folder names that MATLAB finds but cannot call into

Second run, a function with a name of its own in each folder; called from the path and from `cd` into the folder.

```
a<b>c    onpath=1 which -> $D/a<b>c/pm_angle.m | on path -> [MATLAB:UndefinedFunction] | from cd -> [MATLAB:UndefinedFunction]
a*b      onpath=1 which -> $D/a*b/pm_star.m    | on path -> [MATLAB:UndefinedFunction] | from cd -> [MATLAB:UndefinedFunction]
a -> b   onpath=1 which -> $D/a -> b/pm_arrow.m | on path -> [MATLAB:UndefinedFunction] | from cd -> [MATLAB:UndefinedFunction]
a>b      onpath=1 which -> $D/a>b/pm_gt.m      | on path -> [MATLAB:UndefinedFunction] | from cd -> [MATLAB:UndefinedFunction]
a<b      onpath=1 | pm_lt ran      a?b  onpath=1 | pm_q ran      a[b]  onpath=1 | pm_br ran
a'b      onpath=1 | pm_sq ran      a"b  onpath=1 | pm_dq ran     a&b   onpath=1 | pm_amp ran
a$b      onpath=1 | pm_dol ran     a{b} onpath=1 | pm_cb ran     a=b   onpath=1 | pm_eq ran     -dash onpath=1 | pm_dash ran
a;b      onpath=0 [MATLAB:mpath:nameNonexistentOrNotADirectory] | from cd -> pm_semi ran
exist('.f.m','file')=2  which('.f.m')=''  help .f.m -> "F help line."
sub: what.m={}  exist('.g.m','file')=2  run('.g.m') -> [MATLAB:run:FileNotFound]
```

### E3. File names, class folder, case twins

```
f (1).m      exist=2  which(name)=''            feval -> [MATLAB:feval:invalidFunctionName]  run(abs) -> [MATLAB:run:CannotExecute]
f(1).m       exist=2  which(name)=''            feval -> [MATLAB:feval:invalidFunctionName]
g,h.m        exist=2  which -> $D/g,h.m         feval -> [MATLAB:feval:invalidFunctionName]  run(abs) -> [MATLAB:UndefinedFunction]
+plusfile.m  exist=2  which -> $D/+plusfile.m   feval -> [MATLAB:feval:invalidFunctionName]
@atfile.m    exist=2  which -> $D/@atfile.m     feval -> [MATLAB:feval:invalidFunctionName]
v1.2.m       exist=2  which -> $D/v1.2.m        run(abs) -> [MATLAB:run:CannotExecute]
my.module.m  exist=2  which -> $D/my.module.m   run(abs) -> [MATLAB:run:CannotExecute]
App.mlapp.m  exist=2  which -> $D/App.mlapp.m   run(abs) -> [MATLAB:run:CannotExecute]   help App.mlapp.m -> "App help line."
Odd.m.m      exist=2  which -> $D/Odd.m.m       run(abs) -> [MATLAB:run:CannotExecute]   help Odd.m.m -> "Odd help line."
.m           exist=2  which(name)=''            feval('') -> [MATLAB:dispatcher:invalidFunctionName]
UP.M         exist=2  which(UP) -> $D/UP.M      feval -> [MATLAB:UndefinedFunction]
été.m        exist=2  which -> $D/été.m         isvarname=0  feval -> [MATLAB:feval:invalidFunctionName]  run -> [MATLAB:m_illegal_character]

methods(C): C,area,ext        which C/area -> $D/@C/C.m      which @C/ext -> $D/@C/ext.m     which @C/C.m -> $D/@C/C.m
help C.m      -> "C/m is a property."          (C has a property m)
help @C/C.m   -> "C is a class."
help +a/private/pv.m -> "pv not found."        help @C/private/ph.m -> "ph not found."
addpath($D/+ns/plain2): no warning; which inside -> $D/+ns/plain2/inside.m
addpath($D/plain): ns.nf() -> "plain/+ns nf"; which K -> $D/plain/@K/K.m
twin: what.m={F.m,f.m}  f() -> lower f ; F() -> upper F ; which f -> $D/twin/f.m ; which F -> $D/twin/F.m
```

### E4. How MATLAB itself reads `/`, `./`, a final `/` and `+a/+b`

```
help ./twin/f.m -> "f help line."      help twin/f.m -> "f help line."      help /twin/f.m -> "/twin/f.m not found."
exist('./twin/f.m','file')=2   exist('twin/f.m/','file')=2   exist('twin/../twin/f.m','file')=2   help twin/f.m/ -> "twin/f.m/ not found."
help ./ -> "./ Right array division"   help / -> "/ Solve systems of linear equations xA = B for x"
which('./') -> built-in (.../ops/rdivide)   which('/') -> built-in (.../ops/mrdivide)
help @C -> "C is a class."   help @C/ -> "C is a class."   help @C/C.m.area -> "@C/C.m.area not found."
after addpath($D/lib):  what('+a/+b') -> 2 results: $D/+a/+b ; $D/lib/+a/+b      what('a/b') -> the same 2
help a.b, help +a/+b, help +a/+b/ -> "Contents of a.b namespace:  nb - help line.  nb2 - a.b.nb2 is a function."
exist('+a/+b')=7  exist('+a/+b/')=7
x.m.d on path: p.q() -> "x.m.d p.q"      help a.m.b/amb.m -> "amb help line."    help('v(2)/paren.m') -> "paren help line."
help .hidden/hf.m -> "hf help line."     help ..x/dd.m -> "dd help line."        help('a,b/comma.m') -> "comma help line."
```

### E5. Roles and directive arguments (`sx/main/roles.rst`, `roles_md.md`, `args.rst`, `args_md.md`)

A role that keeps its target, in reST and in MyST (`` {probe:raw}`…` ``). "Same" means text, title and target are the text as written.

```
same in both: /tools/f.m  ./f.m  ../x/f.m  /  ./  ../  .  ..  /+a/+b  /+a/+b/  /@C/C.m.area  /@C/C.m.area()
              /two  sp/h.m  /my tools/sp.m  /a<b>c/angle.m  /dir <v2>/  /x <y>.m  /a`b/tick.m  /a*b/star.m  /a|b/pipe.m
              /a:b/colon.m  /a#b/hash.m  /~tilde/til.m  /!bang/bang.m  /v(2)/paren.m  /f (1).m  /f(1).m  /a,b/comma.m
              /a -> b/arrow.m  /a%20b/pct.m  /café/nfc.m (NFC, NFD)  /.hidden/hf.m  /.f.m  ./.f.m  /..x/dd.m  /.../tri.m
              lib:/tools/f.m  /Odd.m.m  /tools/f.m/  //f.m  /tools//f.m  /tools/../f.m  /./f.m
title </tools/f.m>      -> title 'title', target '/tools/f.m'        h </two  sp/h.m>  -> target '/two  sp/h.m'
t </a<b>c/angle.m>      -> title 't', target '/a<b>c/angle.m'        /a <b>            -> title '/a', target 'b'
~/tools/f.m             -> target '~/tools/f.m' (the role drops ~)   ~./f.m            -> target '~./f.m'
!/tools/f.m, !~/tools/f.m, !./f.m, !../f.m -> not linked             ~!/tools/f.m      -> looked up as '~!/tools/f.m'
/a\b/bs.m               -> reST '/ab/bs.m'; MyST '/a\b/bs.m'         /a\\b/bs.m        -> reST '/a\b/bs.m'; MyST '/a\\b/bs.m'
:probe:raw:`/a`/x.m`    -> reST target '/a', then the text "/x.m`"   :probe:raw:`/a\`/x.m` -> '/a`/x.m'
Sphinx's own process_link (role probe:ref): /two  sp/h.m -> target '/two sp/h.m'; every other row as above
fix_parens: /tools/f.m() -> target '/tools/f.m'; /v(2)/paren.m() -> target '/v(2)/paren.m'
```

Directive arguments, an `ObjectDescription` and a plain directive with `final_argument_whitespace`, in reST and in MyST: every one of these arrives as written.

```
/tools/f.m  /Odd.m.m(a) -> out  /v(2)/paren.m(a)  /two  sp/h.m  /a\b/bs.m  ./f.m  ../g.m  /  ./  ../  .  ..  /a,b/comma.m
/a -> b/arrow.m(x)  /f (1).m  /a*b/star.m  /a|b/pipe.m  /a:b/colon.m  /a#b/hash.m  /a #b/hash2.m  /a: b/colon2.m  /+a/+b
/@C/C.m.area(o)  /~tilde/til.m  /!bang/bang.m  /a<b>c/angle.m  /tools/f.m(x = a/b)  / lead/f.m  /trail /
reST, three lines in one argument: signatures ['/multi/one.m', './two.m', '../three.m']
/a`b/tick.m: reST as written; a MyST backtick fence does not parse; a ~~~ fence gives it as written
a directive without final_argument_whitespace, "/my tools/": "maximum 1 argument(s) allowed, 2 supplied" in reST and MyST
{eval-rst}: argument, :members: /f.m, g and a role with two spaces arrive as written
```

### E6. Directive options (`sx/main/opts.rst`, `opts_md.md`, `sx/main2/md.md`)

`:members:` with `directives.unchanged`. Columns: reST, MyST `:members: value`, MyST `---` block.

```
same in all three (35 values): /f.m, g | /f.m | ./f.m | ../x/f.m | /my tools/sp.m | /two  sp/h.m | /a#b/hash.m | /a: b/colon2.m
  /a:b/colon.m | /+a/+b | /@C/C.m.area | /a,b/comma.m, g | / | ./ | . | .. | ../ | ~/x.m | !/x.m | /a*b/star.m | /a|b/pipe.m
  /a`b/tick.m | /a\b/bs.m | /a<b>c/angle.m | /v(2)/paren.m | /a[b]/x.m, /a{b}/y.m | /a'b/x.m | /a"b/x.m | g, /f.m | g, ./f.m
  /a -> b/arrow.m | /a%20b/pct.m | /f.m, /g.m, ./h.m | /trail / | / lead/x.m
'/a #b/hash2.m'   rst=same   md-colon='/a'     md-yaml='/a'       WARNING ... Directive options has # comments [myst.directive_comments]
'/x.m #note'      rst=same   md-colon='/x.m'   md-yaml='/x.m'
'/a/ # b/'        rst=same   md-colon='/a/'    md-yaml='/a/'
bare values: on, yes, null, ~, 1e3, true, f.m, g, @C/C.m, +a/+b, *star, &amp, %pct, [a], {a}: same in all three
'|pipe', '>gt'    rst=same   MyST: every option dropped: "Invalid options format: expected chomping or indentation indicators"
'#hash'           rst=same   MyST: ''

ways to write ' #' in MyST:
:members: "/a #b/hash2.m"        -> '/a #b/hash2.m'
:members: "/a #b/hash2.m, g"     -> '/a #b/hash2.m, g'
:members: '/a #b/hash2.m, g'     -> '/a #b/hash2.m, g'
---  members: |-  /a #b/hash2.m, g  ---  -> '/a #b/hash2.m, g'
:members: "/a #b/hash2.m", g     -> every option dropped: "Invalid options format: expected key to start at column 0"
:members: g, "/a #b/hash2.m"     -> 'g, "/a'
:members: /a\ #b/hash2.m         -> '/a\'
```

### E7. `:any:`, intersphinx and Markdown links (`sx/main2`, `sx/main/links_md.md`, `local.rst`)

The inventory `sx/lib2` holds `/tools/f.m`, `/+a/+b`, `/two  sp/h.m`, `/two sp/h.m`, `/a[b]/x.m`, `/a?b/x.m`, `/a*b/star.m`, `/axb/star.m`, `/a%20b/pct.m`, `/a b/pct.m`, `/lib:x/c.m` and `noslash/g.m`. `sphinx.ext.intersphinx` prints the names with their `/` and with both spaces.

```
:external:probe:raw:`/tools/f.m`        -> lib probe-0        :external+lib:probe:raw:`/two  sp/h.m` -> lib "/two  sp/h.m"
:probe:raw:`lib:/tools/f.m`             -> lib probe-0        :probe:raw:`lib:/lib:x/c.m`            -> lib "/lib:x/c.m"
:any:`/tools/f.m`                       -> lib probe-0        :any:`/two  sp/h.m`                    -> lib "/two sp/h.m" (the other object)
:external:probe:raw:`/noslash/g.m`      -> WARNING: external probe:raw reference target not found: /noslash/g.m
:external:probe:raw:`noslash/g.m`       -> lib "noslash/g.m"
with only "/two  sp/h.m" in the inventory (sx/lib): :any: and :external:probe:ref: -> "reference target not found: /two sp/h.m"

[x](inv:lib#/tools/f.m), [x](inv:lib#/+a/+b), [x](inv:lib:probe:obj#/tools/f.m), <inv:lib#/tools/f.m> -> linked
[x](inv:lib#/a[b]/x.m), [x](inv:lib#/a?b/x.m), [x](<inv:lib#/two  sp/h.m>)                           -> linked
[x](inv:lib#/a*b/star.m)   -> WARNING: Multiple matches for 'lib:*:*:/a*b/star.m': ...:/a*b/star.m, ...:/axb/star.m [myst.iref_ambiguous]
[x](inv:lib#/a%20b/pct.m)  -> links to "/a b/pct.m"
[x](inv:lib#/a%2520b/pct.m)-> WARNING: No matches for 'lib:*:*:/a%2520b/pct.m' [myst.iref_missing]
[x](#/a%20b/pct.m)         -> WARNING: 'myst' cross-reference target not found: '/a b/pct.m' [myst.xref_missing]
[x](#/local%20pct/x.m)     -> links to the object "/local pct/x.m", not to "/local%20pct/x.m"
[x](#/tools/f.m), [x](#/+a/+b), [x](#/a:b/colon.m), [x](#/a#b/hash.m), [x](#/), [x](<#/local  sp/h.m>) -> the object
[x](#/local  sp/h.m)       -> no link: the text stays "[x](#/local  sp/h.m)"
[x](/tools/f.m)            -> the object, when no such file lies below the source folder
[x](/tools/local.m)        -> <a class="reference download internal" href="_downloads/.../local.m">   (the file exists there)
[x](#/tools/local.m)       -> the object "/tools/local.m"
[x](/tools/page)           -> WARNING: more than one target found for 'myst' cross-reference /tools/page: could be :std:doc:`x` or :probe:ref:`/tools/page` [myst.xref_ambiguous]
:any:`/tools/page`         -> WARNING: more than one target found for 'any' cross-reference '/tools/page': could be :doc:`A page at tools/page` or :probe:ref:`/tools/page` [ref.any]
```

Field lists, from the sources and a docutils run: `:param /my tools/C.m x:` is split from the right (`sphinx/util/docfields.py:452`), so the type is `/my tools/C.m`. `:rtype: /util_/f.m` gives `(ERROR/3) Unknown target name: "util"`; `:rtype: /a*b*/C.m`, `/+a/+b`, `./f.m`, `/a|b|/C.m` stay text.

### E8. What today's code writes in quotes (`scmd apidoc -c sx/odd`, project root `$D`)

```
quoted:   ".f.m"  ".m"  "a<b>c/angle.m"  "a -> b/arrow.m"  "!bang/bang.m"  "a,b/comma.m"  "f (1).m"  "f(1).m"  "g,h.m"
          "v(2)/paren.m"  "a""b/pm_dq.m"  "a>b/pm_gt.m"  "a<b/pm_lt.m"  "two  sp/sp2.m"  "~tilde/til.m"
unquoted: +plusfile.m  @atfile.m  a..b/ab.m  a.m.b/amb.m  App.mlapp.m  a\b/bs.m  a:b/colon.m  a: b/colon2.m  twin/F.m  twin/f.m
          a#b/hash.m  a #b/hash2.m  +ns/plain2/inside.m  my.module.m  café/nfd.m  Odd.m.m  a%20b/pct.m  a|b/pipe.m  a[b]/pm_br.m
          a*b/star.m  my tools/sp.m  sub/.g.m  a`b/tick.m  v1.2.m  v1.mlapp.bak/vb.m  été.m  @C/C.m  plain/@K/K.m
page a.b: .. mat:namespace:: a.b, then +a/+b/nb.m and lib/+a/+b/nb2.m
not in the index: .hidden/hf.m, ..x/dd.m, .../tri.m, UP.M
WARNING: café/: the names 'cafe\u0301' and 'caf\xe9' in its folder differ only by Unicode form; 'caf\xe9' is not documented. [mat.parse_error]
WARNING: .m is not callable in MATLAB R2026a (its name '' is not a valid MATLAB identifier); it is documented by its path reference. [mat.not_callable]
```

Of the fifteen quoted names, the marker covers nine on its own (`.`, `!`, `~` first, two spaces, `"`, `<`, `>`). The six left are the ones with `(`, `,` and `->`: rows 1, 2 and 6.

### E9. The rule read by its own words (`rule.py`)

"literal" finds the first `.m` or `.mlapp` anywhere after the last `/`; "boundary" wants the end or the separator after it; "today" is `split_signature` and `parse_reference` on the text without its first `/`. All three cut the arguments at the first `(`.

```
/my.module.m         literal: file /my.m, member odule.m       boundary: file /my.module.m        today: file my.module.m
/data.mat.m          literal: file /data.m, member at.m        boundary: file /data.mat.m         today: file data.mat.m
/f.mlx               literal: file /f.m, member lx             boundary: nothing                  today: None
/App.mlapp.m         all three: file App.mlapp, member m
/Odd.m.m, /Cls.m.md  all three: file Odd.m, member m; file Cls.m, member md
/a.m.b/amb.m         all three: folder a.m.b, file amb.m       /x.m.d/+p/q.m: folders x.m.d/+p, file q.m
/v(2)/paren.m        rule: name /v, arguments (2)/paren.m      today: split_signature None; parse_reference: folder v(2), file paren.m
/v(2)/paren.m(a)     rule: name /v, arguments (2)/paren.m(a)   today: None
/f (1).m             rule: name '/f ', arguments (1).m         today: split_signature None
/tools/f.m(x = a/b)  "( first": file /tools/f.m, arguments (x = a/b); "last / first" would look for the file in "b)"
/a -> b/arrow.m(x)   rule: file /a -> b/arrow.m, arguments (x)   today: name '/a' (the -> is read first)
/lib.slx/Group/Gain  rule: nothing after the last /            today, with .slx and separator /: file lib.slx, key Group/Gain
/+a/+b: namespace    /+a/+b/: folder    /+plusfile.m: file    /tools, /@C: nothing    /.m: rule file, today None
```
