# The lookup rules: how a page names a file and how the tool finds it

Settled on 2026-12-22, from the grilling of ticket 02 on 2026-12-21 and its continuation on 2026-12-22. The questions are numbered as in that talk (Q1 to Q61); Q25 to Q40 answer [the second review](sources/lookup-rules-review.md), Q41 to Q55 [the third](sources/lookup-rules-review-3.md), Q56 to Q61 [the fourth](sources/lookup-rules-review-4.md). Each rule says where it was decided. It replaces the quoted references of triage P3 and the answer of [ticket 02](issues/02-files-left-out-of-the-index.md) where they differ. Tickets 02 and 03 point here; ADR 0006 "Follow MATLAB" takes it over.

The additions of 2026-12-23 come from [ticket 05](issues/05-rows-c.md) and say so.

The MATLAB facts are recorded runs of R2026b: [MATLAB checks 1](sources/matlab-checks.md), [2](sources/matlab-checks-2.md), [3](sources/matlab-checks-3.md) and [5](sources/matlab-checks-5.md). The breaks found in the first proposal are in [the first review](sources/path-marker-review.md).

## 1. Words

The words are those of `GLOSSARY.md`. Settled in this talk (Q1, Q9, Q17, Q19):

- **Path reference**: an object's identity, written from the project root with a leading `/`: `/tools/f.m`, `/Cls.m.area`, `/tools/`; the root is `/`.
- **Relative path**: what a page writes from the **current folder**, starting with `./` or `../`. It resolves to a path reference.
- **MATLAB name**: what MATLAB calls an object (`pkg.Cls.method`).
- **Lookup**: finding the object that a page's text names. **Lookup order**: the order in which lookup tries the text. **Precedence** stays MATLAB's choice between files of the same name, which the tool does not model, except the one case of section 7, step 3 (Q51).
- **Callable**, **Left out**, **Help-only file**: below.

## 2. What is in the index

The index is the quick sweep over the project: every file of a known **file type** below the project root, read for its classification and its names, without rendering anything.

A file or folder is **left out**, not in the index at all, only when (Q15):

1. it matches `matlab_src_exclude_patterns`; or
2. its name holds a tab, a line break or another control character, or, on Windows, ends in `.` or a space: it has no path reference that a page could write; or
3. it lies in a folder named like a code file (`tools.m/`), which is an error (`mat.folder_name`), and its contents are left out (Q8).

Everything else is in the index, callable or not. A file whose name MATLAB cannot call, such as `run-analysis.m`, is in the index (Q3).

## 3. Classification of a `.m` file

The `.m` file type gives each file its **classification** from its first line of code (Q6, Q7, Q13):

| The file                                                                                    | Classification                                                                                      |
| ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| first line of code starts with `function`                                                   | function                                                                                            |
| first line of code starts with `classdef`                                                   | class                                                                                               |
| any other first line of code                                                                | script                                                                                              |
| local functions first, then code at the top level after them (Q53)                          | script, as MATLAB runs it (run in R2024b, R2025b, R2026b)                                           |
| a **help-only file** (help text, no code) with a MEX file of the same name beside it        | function: the MEX file's documentation                                                              |
| a help-only file with a P-file (`.p`) of the same name beside it (Q36)                      | function: the P-file's documentation                                                                |
| a help-only file without either                                                             | script, valid                                                                                       |
| an empty file (no text at all)                                                              | script, with `mat.empty_code_file`                                                                  |
| a file whose first line of code says one object type but whose whole text parses as another | none: one `mat.invalid_matlab` warning; an auto directive documents it as an object without content |
| a syntax error elsewhere                                                                    | the first-line type, documented as far as it could be read (unchanged)                              |

A `.p` file beside a `.m` file of the same name: MATLAB runs the P-code, and `help` shows the `.m` file, which is documented as usual. A `.p` file alone has no help and is not documented (Q8). A help-only `.m` beside a `.p` file is a function even when the P-code is a class or a script, which the tool cannot read (Q36; a deviation).

## 4. Files MATLAB reads by name

Names compared with their case, as MATLAB does (Q14, Q35):

- `startup.m`, `finish.m`, `pathdef.m`, `matlabrc.m`, `slblocks.m`, `sl_customization.m` and `rtwmakecfg.m` are read by name only in a plain folder.
- `Contents.m` is the folder's help in a plain folder and the namespace's help in a namespace folder.

There they are in the index and found by path reference only, never by MATLAB name; they are not listed by apidoc, nor in a folder listing unless the page names them by their file name (`:members: Contents.m`, Q44), and never warned about, not even as not callable. In any other place they are ordinary files: `+pkg/startup.m` is the function `pkg.startup`, `@C/finish.m` and `@C/Contents.m` are methods, and `contents.m` or `Startup.m` is an ordinary file anywhere.

## 5. Callable

A file in the index is **callable** when MATLAB, at `matlab_version`, can call it by its MATLAB name. Each file type has its own rules (Q11); these are the rules of `.m` and, until its own run says otherwise, `.mlapp`.

### 5.1 The file's own name

1. The stem matches `^[A-Za-z][A-Za-z0-9_]{0,N-1}$`, where `N` is `namelengthmax` at `matlab_version`: 63 before R2025a, 2048 from R2025a (Q1, Q3).
2. **Keywords** (Q22). A stem that is a keyword is callable only:
   - as a **script in a namespace** (`+a/for.m` is `a.for`);
   - as a **function named `end`**, in a namespace (`+a/end.m` is `a.end`) or as a **method file** in a class folder (`@C/end.m`).

   Not callable: every keyword-named file at the top level (only `feval` reaches it), every keyword-named class, and every function with another keyword name, method files included (`@C/for.m` does not parse). The keyword rule depends on the classification, which the `.m` file type knows.

### 5.2 The folders above it

3. A `+` or `@` folder name follows rule 1 (characters and length). A file below a folder that breaks it is not callable (Q4).
4. A keyword as the **first** namespace of a run (`+for/g.m`: `for.g()` does not parse) makes every file below it not callable. A keyword later in the run is a normal namespace: `+a/+for/g.m` is `a.for.g`, `+a/+end/g.m` is `a.end.g` (Q5, Q10). A keyword class folder (`@for/`) is not callable, since `classdef for` does not parse.
5. The placement rules, unchanged from `naming.md`: a `+` or `@` folder inside a class folder (`@C/+p/f.m`, `@Outer/@Inner/`); a class in a plain subfolder of a class folder (`@C/sub/K.m`); a script or function in a plain subfolder of a class folder from R2026a (`@C/sub/x.m`); a class in `@C` whose name is not `C` (`@Bad/Other.m`).

### 5.3 Private files

6. A file in a `private/` folder has its MATLAB name (its stem) only for code in the parent folder or class. A page reaches it by its path reference, or by its MATLAB name when the current folder is the parent folder, or the private folder itself (Q8, Q30, Q31; already on HEAD, `resolution.md` step 2.4, CHF-20). A page with that current folder stands where the folder's code stands. MATLAB's command line cannot do this: with the parent as MATLAB's current folder, `g()` is `MATLAB:UndefinedFunction` (a deviation). apidoc lists private files only with `matlab_apidoc_private` (exists on HEAD and on `big-update`).

### 5.4 What a not-callable file gets

7. One `mat.not_callable` warning per file, in every Sphinx build, giving the reason (Q3). `mat.invalid_name` is dropped. A file below `private/` whose own name breaks rule 1 or 2 is warned about too; a private file with a valid name is never warned about for being private, as today (Q40).
8. It is in the index, so a page can document it by its path reference, with an auto directive or by hand (Q3, Q4).
9. apidoc writes no entry or page for it; `mat:autofolder :members:` does not list it unless the page names it; the API check does not check it; the quickstart report counts it on one line, "Not callable (N)" (Q4).
10. To silence one file, the user excludes it with `matlab_src_exclude_patterns`; there is no setting that keeps a file but hides its warning (Q12). A pattern of every setting that matches path references (`matlab_src_*`, `matlab_api_check_ignore_patterns`, `matlab_api_check_files`) may start with `/`, which is dropped, so the path a warning prints can be pasted (Q27, Q42).

## 6. Writing a reference on a page

The same in reST and MyST, in every directive argument, directive option and role of the `mat` domain (Q2):

1. Text starting with `/` is a path from the project root: `/tools/f.m`, `/f.m`, `/tools/`, `/@C/C.m`. It is the path reference itself (Q19).
2. Text starting with `./` or `../` is a relative path from the current folder. `../` above the project root is not found. With no current folder set, a relative path is read from the root; `mat:currentfolder:: /` sets the root on purpose (Q28).
3. Any other text is a MATLAB name. An **object without a file** is written by its MATLAB name only: a hand-written directive whose name finds nothing describes one, and a hand-written path that names no file in the index is refused with `mat.not_found` (Q29), and so is a hand-written `mat:folder` naming a folder the project does not have (Q45). A name that is a near miss of rule 8 is refused with its hint, not described as an object without a file (Q44), and so is a member written outside its class (rule 5, Q59). Any other name may be one, also one no MATLAB name could be: `.. mat:function:: my-tool` describes a command-line tool when no `my-tool.m` is in the index (Q49). After `mat:namespace:: geom`, `.. mat:function:: fastarea` describes `geom.fastarea`, such as a MEX function with no `.m`: that is its MATLAB name and its anchor is `mat-geom.fastarea`. A current folder adds nothing, since a plain folder has no MATLAB name: `Manual` stays `Manual`. Inside its content the current namespace and folder are what the page set (Q58).
4. A folder ends in `/`. A **namespace object** is written by its MATLAB name only (`a.b`); `/+a/+b/` is always a namespace folder, and `/+a/+b` without the final `/` is not found, with a hint to write `a.b` (Q20).
5. A member follows its file after the file type's member separator (`.` for `.m`): `/Cls.m.area`, `./Cls.m.area`. A method in a **method file** is a member of its class: its path reference is `/@C/C.m.run`, and `/@C/run.m` finds the same object (Q25). A hand-written member whose file is in the index but has no such member (`.. mat:method:: /@C/C.m.extra`) is refused with `mat.not_found`, with the hint to write `extra` inside the class's content, where a hand-written member is allowed (Q52). Written by MATLAB name outside the class, `.. mat:method:: C.extra` is refused the same way (Q59). A member written there is a **described object** with its path reference (`/@C/C.m.mx`), and lookup finds it as it finds a member of the file, by that path or by its MATLAB name (`C.mx`). This is how a page documents what no `.m` file declares: a method in a P-file or MEX file of the class folder, a member inherited from a MATLAB class such as `handle`, a dynamic property (Q54; sixth run of matlab-checks-3). Such methods are not listed by `:members:` on their own (Q55).
6. **Reading order** (Q18). A written path is read in this order:
   1. the file part, as today's `parse_reference` finds it: the shortest start of the text that ends in a file-type extension and is followed by the end, by `(`, by white space, or by the member separator and a member key;
   2. the member key, which for `.m` and `.mlapp` holds no `/` and runs to the first `(` or white space;
   3. in a signature, the argument list from `(`, and the result after `->`. A folder and a namespace take no arguments.
7. White space inside a name is kept as written. The text is stripped at its two ends only, which loses nothing, since a written file ends in its extension and a folder in `/`. Every `mat` directive takes its whole argument line, and the `mat` roles do not squeeze white space (Q23).
8. **Near misses**: when the lookup finds nothing, these are not found, each with a hint (Q32):

   | Written                                                           | Hint                                                            |
   | ----------------------------------------------------------------- | --------------------------------------------------------------- |
   | a MATLAB name that holds `/` or an extension (`tools/f.m`, `f.m`) | `/tools/f.m`, or `./f.m` when the current folder finds the file |
   | a folder without its final `/` (`tools`, `/tools`, `./tools`)     | `/tools/`                                                       |
   | a class folder (`/@C/`)                                           | the class                                                       |
   | a file with a final `/`                                           | the file                                                        |
   | the stem of a not-callable file                                   | its path reference                                              |
   | a private file's name from a folder that does not see it          | its path reference                                              |
   | the name of a file MATLAB reads by name (`startup`, `Contents`)   | its path reference                                              |
   | the path of a file that the patterns leave out (ticket 05)        | that the patterns leave it out                                  |

9. **What cannot be written** (accepted costs): a file whose own name holds a file-type extension before its own (`Odd.m.m`, `App.mlapp.m`) reads as a file and a member; such a file is not callable anyway. A folder whose name holds an extension right before `(` (`v.m(2)/`).
10. Help text is not a page: "See also" names files as MATLAB's `help` does, without a leading `/` (P9, unchanged). `Class/method` there is read as `Class.method`, as `help` links it (Q46). A name there that finds nothing is looked up once more without regard to case, and links when exactly one object matches: `See also SCALE` links `scale`, as `help` does (Q56).
11. **The items of `:members:` and `:exclude-members:`** are not read by this section (Q26). In a class they are member keys. In a folder listing or a namespace they are a file's name without its extension (`g`, also in a namespace, where the MATLAB name is `pkg.g`) or its file name (`run-analysis.m`), read in the listed folder. An item that holds `/` is refused, with a hint.
12. **What a role shows** without an explicit title: the object's **shown name**, its MATLAB name when it has one, else its path reference; `~` shows the last part. `` :mat:func:`/tools/f.m` `` shows `f` (Q34). A role written as a MATLAB name shows it as written: `` :mat:func:`scale` `` after `mat:namespace:: geom` shows `scale()` (Q43).
13. **Inside a class's content**, a directive's name is a member key, which never starts with `/`: `.. mat:method:: /tools/f.m` there is refused, with the hint to write it outside the class (Q48).
14. **Folder arguments.** `mat:currentfolder` takes a folder written as a path (`/tools/`, `./sub/`, `../`, `/` for the root), or the bare word `None`, which resets it; anything else is not found, with a hint (`tools` gives `/tools/`, `.` gives `./`). A namespace's MATLAB name where a folder is wanted (`mat:autofolder:: geom`) is refused, with the hint `/+geom/`. A sidecar doc's path also starts with `/`: `mat:autosidecar:: docs/notes.md` is not found, with the hint `/docs/notes.md` (Q50). `mat:currentfolder` naming a folder the project does not have gives `mat.not_found` and changes nothing, as `mat:folder` does (Q45); a folder that is left out, or that has no file of a known file type, is one the project does not have (ticket 05).

## 7. The lookup order

Today's order in `resolution.md`, with the leading `/`, `./` and `../` of section 6 (Q38, Q39). The first step that has a candidate decides: one candidate is found, more are ambiguous, which gives a chooser page or `mat.ambiguous` (P1's one exception).

1. **A path** (text starting with `/`, `./` or `../`): the path reference it names, read from the root (`/`) or from the current folder (`./`, `../`). Nothing else is tried.
2. **A MATLAB name**, where the text stands, each part only when the context has it. The current class is the class whose description the text stands in. Inside help text and inside a directive's content, the current folder is the folder of the object's file and the current namespace is its namespace, both at once, as MATLAB's `help` looks up "See also Circle" in a `+geom` function as `geom.Circle` (Q30, Q41). Elsewhere the current folder is what `mat:currentfolder`, `mat:folder` or `mat:autofolder` set, and the current namespace what `mat:namespace` or `mat:autonamespace` set: `./private/` after `mat:autofolder:: /tools/` is `/tools/private/` (Q60). Each of them clears the other, as today, so a page never has both set.
   1. a member of the current class, with the text as its key;
   2. the MATLAB name `<current namespace>.<text>`, among the rows that are not private and are no folders;
   3. the MATLAB name `text` among the files, and members of files, that the current folder sees: the files of its private folder included, and, when the current folder is a private folder, the files directly in it. With no current folder set, this step is skipped (Q28). A **class folder** or a **namespace folder** sees what the plain folder above its run of `@` and `+` folders sees, but not the files of that folder's private folder, and it sees its own private folder: `/v1/+a/+b/@C/` sees what `/v1/` sees, without `/v1/private/`, and `/v1/+a/+b/@C/private/` (ticket 05; matlab-checks-5, check 2).
3. **A MATLAB name anywhere**: `text` among the rows that are not private and are no folders; when there is none, among the namespace objects. Where MATLAB itself always picks one object, whatever the path order, the tool picks it too: `pkg.f` is the function `+pkg/f.m`, not the static method `f` of a class `pkg`, which is reached by its path reference or as `f` inside the class's description (Q51; matlab-checks-2, check 2).

Today's step 4, "a folder path" (`tools` finding `tools/`), goes: a plain folder has no MATLAB name, so a bare name never finds one. `tools` is not found, with `/tools/` as the hint (section 6, rule 8); a namespace `+tools/` is still found by its MATLAB name `tools` in step 3 (Q39).

An example. With `+geom/Circle.m` (a class with the method `scale`), `+geom/scale.m`, `tools/scale.m` and `tools/private/fit.m`: `scale` inside the description of `geom.Circle` is the method (2.1); after `mat:namespace:: geom` it is `geom.scale` (2.2); after `mat:currentfolder:: /tools/` it is `tools/scale.m` (2.3), and `fit` there is `tools/private/fit.m`; anywhere else `scale` is `tools/scale.m`, the one object whose MATLAB name is `scale` (3; a second `lib/scale.m` would make it ambiguous), and `fit` is not found.

**Superclasses** (ticket 05; matlab-checks-5). The name after `<` in a `classdef` line is a full MATLAB name. It is looked up among classes with steps 2.3 and 3, from the folder of the class's file, with no current class and no current namespace: `classdef C < Near` in `/v1/+a/+b/@C/C.m` is the `Near` outside every namespace, never `a.b.Near`. A class in a private folder is never found. A name that finds nothing (`handle`, a toolbox's class) gives no warning. A name that finds several classes is an **ambiguous superclass**:

- It gives one `mat.ambiguous_superclass` for each class and superclass name, at the `classdef` line, when a page uses `:show-inheritance:` or `:inherited-members:`. The text names the classes and says to exclude one or to suppress the type. There is no `mat.ambiguous` for it, so suppressing the type silences it whole.
- The "Bases:" line links its chooser page when `matlab_link_shadowed_files_to_chooser_pages` is on and the page lists every one of the classes; otherwise the name is text. The warning is given in both cases.
- `:inherited-members:` lists no member from it and keeps those from other superclasses. The page says "Members inherited from Near are not listed: several classes have this name", also on the page of a class that inherits through it (`Sub < Fold < Near`), and also when the warning is suppressed.

In help text only, a name that no step finds is tried once more without regard to case, through the same steps; as before, the first step with a match decides, and the name is found when that step has exactly one object (Q56).

## 8. Sidecar docs

`mat:autosidecar` and `:mat:sidecar:` take a sidecar doc's path, compared literally, never read as a file and a member: `.. mat:autosidecar:: /Cls.m.md` is the sidecar doc. In every other directive and role, `/Cls.m.md` is the member `md` of `/Cls.m` (Q17).

## 9. Anchors and addresses

- An object's anchor is `mat-` followed by its escaped path reference with its leading `/`: `mat-/tools/f.m`. A sidecar doc's anchor is `mat-sidecar-` followed by its escaped path. Since every path reference starts with `/`, the two never meet (Q17, Q33).
- A stable address is `mat/name/` followed by the MATLAB name, or `mat/ref` followed by the path reference, which starts with `/` (`mat/ref/tools/f.m`; Q33).
- An object without a file has no path reference: its anchor is `mat-` followed by its escaped MATLAB name (`mat-Manual`, `mat-geom.fastarea` under a namespace, Q58), and that text is its name in `objects.inv`. A path reference starts with `/` and a MATLAB name never does, so they cannot meet. A namespace object's anchor is `mat-/+a/+b`, a text no page writes (Q45). These freeze at 1.0.0.
- `mat.name_spacing` is dropped: white space in a written path is kept, and its ends cannot hold any. Every advice text, `help_text._ambiguous` included, prints path references with their leading `/`, without quotes (Q47).
- `objects.inv`, warnings, `:reference:` and the `mat/ref/` stable addresses use the path reference with its leading `/`, so text written on a page, the identity and the inventory are the same, and `:any:`, `:external:` and MyST `inv:` find it (Q19).

## 10. File types

Each file type decides through the file-type contract whether its files are callable and why not; the core asks and warns, and never names a file type (Q3, Q11). `.m` is settled by recorded runs. `.mlapp` gets a recorded run from `reference/GUI.mlapp`, kept as a script that can be run again on a new MATLAB release to see what changed (Q11; [ticket 14](issues/14-naming-rules-of-mlapp.md)). `.slx` and `.mdl` bring their own rules with Simulink, after 1.0. `.mlx` and `.ssc` are no file types yet.

## 11. Known issues

Places where markup outside matlabdomain changes the text first. Each is listed in the docs' known issues with what to do instead (Q21, Q23):

| Where                                                                                   | What happens                                                                       | Instead                                              |
| --------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------- |
| `,` in a name, in `:members:` and `:exclude-members:`                                   | Sphinx splits the list at every comma                                              | a directive of its own for that file                 |
| ` #` in a name, in a MyST option                                                        | YAML reads a comment: `a #b` arrives as `a`                                        | quote the whole value in YAML: `:members: "a #b, g"` |
| `%XX` in a name, in a Markdown link                                                     | MyST decodes it first, and may link to another object; `*` is a wildcard in `inv:` | a MyST role                                          |
| a Markdown link starting with `/`                                                       | MyST makes a download link when the file lies below the source folder              | `[x](#/tools/f.m)` or a role                         |
| a fragment-only link (`[x](#/tools/f.m)`, `[y](#geom.scale)`) in a Markdown sidecar doc | it points at the sidecar doc's own headings: a dead link, with no warning (Q57)    | a role, or a relative link (`[scale](scale.m)`)      |
| two spaces in a name, in `:any:`                                                        | Sphinx squeezes them to one                                                        | a `mat` role                                         |

## 12. Deviations from MATLAB

For the page "Where matlabdomain differs from MATLAB" (P6):

- No search path: a MATLAB name several files share gets a chooser page or `mat.ambiguous`, not MATLAB's winner by path order (P1). An ambiguous superclass gives `mat.ambiguous_superclass`, and its members are not listed (ticket 05).
- A keyword-named script at the top level is not callable, though `feval('while')` runs it (Q22).
- `what` lists files whose names are not callable; the tool warns about them and leaves them out of apidoc (Q3, Q4).
- A page whose current folder is a folder finds the files of its `private/` folder by MATLAB name; MATLAB's command line does not (Q31).
- A help-only `.m` beside a `.p` file is documented as a function, even when the P-code is a class or a script (Q36).
- A file MATLAB reads by name (section 4) is found by path reference only; MATLAB also runs it by its name (`startup`, `slblocks()`).
- A method in a method file has the MATLAB name `C.run`; MATLAB calls it `run`, dispatched on its first argument.
- A method in a P-file or MEX file of a class folder, with no `.m` file, is not listed among the class's members; MATLAB's `methods` lists it (Q55).

## 13. The glossary

When these rules are recorded (Q37): **Callable**, **Left out**, **Path reference**, **Object without a file**, **Anchor** and **Stable address** are rewritten to them; **Quoted reference** goes; **Relative path**, **Lookup** and **Lookup order** are added. Also (Q61): **Member** includes members no file declares (Q54); **Method file** includes P-file and MEX methods; **Inherited member** includes members inherited from MATLAB classes; **Current folder** covers help text, directive content and private files, with new entries **Current namespace** and **Current class**; **Precedence** notes the one case the tool models (Q51); **Folder listing** is added. The rules say "a leading `/`, `./` or `../`", never "marker", which the glossary keeps for the line that says the package wrote a file.
