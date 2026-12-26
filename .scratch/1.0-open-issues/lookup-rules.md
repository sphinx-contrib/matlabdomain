# The lookup rules: how a page names a file and how the tool finds it

Settled on 2026-12-22, from the grilling of ticket 02 on 2026-12-21 and its continuation on 2026-12-22. The questions are numbered as in that talk (Q1 to Q61); Q25 to Q40 answer [the second review](sources/lookup-rules-review.md), Q41 to Q55 [the third](sources/lookup-rules-review-3.md), Q56 to Q61 [the fourth](sources/lookup-rules-review-4.md). Each rule says where it was decided. It replaces the quoted references of triage P3 and the answer of [ticket 02](issues/02-files-left-out-of-the-index.md) where they differ. Tickets 02 and 03 point here; [ADR 0006 "Follow MATLAB"](../../.agents/adr/0006-follow-matlab.md) records the decision and its reasons; the rules in full are here until the specs hold them.

The additions of 2026-12-23 come from [ticket 05](issues/05-rows-c.md) and say so. On the same day [ticket 16](issues/16-search-path-into-the-lookup-rules.md) brought in [the search path](search-path.md) (Q62 to Q65 are its questions), and [ticket 17](issues/17-classes-matlab-refuses.md) settled the classes MATLAB refuses. That file says how the settings are written, how the user gets the lists and what each warning is; this one says what is in the index and how a name is looked up.

The MATLAB facts are recorded runs of R2026b: [MATLAB checks 1](../../tests/matlab_runs/matlab-checks.md), [2](../../tests/matlab_runs/matlab-checks-2.md), [3](../../tests/matlab_runs/matlab-checks-3.md), [5](../../tests/matlab_runs/matlab-checks-5.md) and [6](../../tests/matlab_runs/matlab-checks-6.md). The breaks found in the first proposal are in [the first review](sources/path-marker-review.md).

## 1. Words

The words are those of `GLOSSARY.md`. Settled in this talk (Q1, Q9, Q17, Q19):

- **Path reference**: an object's identity, written from the project root with a leading `/`: `/tools/f.m`, `/Cls.m.area`, `/tools/`; the root is `/`.
- **Relative path**: what a page writes from the **current folder**, starting with `./` or `../`. It resolves to a path reference.
- **MATLAB name**: what MATLAB calls an object (`pkg.Cls.method`).
- **Lookup**: finding the object that a page's text names. **Lookup order**: the order in which lookup tries the text. **Precedence** is MATLAB's choice between files of the same name, which the tool makes too: by the order of the **search path**, and within one folder by the kind of file. The file it picks **shadows** the others.
- **Search path**, **Off-path file**: [the search path](search-path.md), section 1. "The two lists" below are `matlab_src_search_path` and `matlab_src_off_path_folders`.
- **Callable**, **Left out**, **Help-only file**: below.

## 2. What is in the index

The index is the quick sweep over the project: every file of a known **file type** that a folder of the two lists brings, read for its classification and its names, without rendering anything. A listed folder brings its own files and what is in its `+`, `@` and `private/` folders, never a plain subfolder.

A file or folder is **left out**, not in the index at all, only when (Q15):

1. no folder of the two lists brings it; the build does not report it; or
2. it matches `matlab_src_exclude_patterns`, which apply before the path chooses: the next file of that name is found; or
3. its name holds a tab, a line break or another control character, or, on Windows, ends in `.` or a space: it has no path reference that a page could write; or
4. it lies in a folder named like a code file (`tools.m/`), which is an error (`mat.folder_name`), and its contents are left out (Q8). The error is given when one of the two lists names the folder or a listed folder brings it (`+pkg.m/`).

Everything else is in the index, callable or not, on the search path or off it. A file whose name MATLAB cannot call, such as `run-analysis.m`, is in the index (Q3).

## 3. Classification of a `.m` file

The `.m` file type gives each file its **classification** from its first line of code, and for a file that starts with `function` or `classdef` also from what the whole text parses as (Q6, Q7, Q13, Q53):

| The file                                                                                    | Classification                                                                                      |
| ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| first line of code starts with `function`                                                   | function                                                                                            |
| first line of code starts with `classdef`                                                   | class                                                                                               |
| any other first line of code                                                                | script                                                                                              |
| local functions first, then code at the top level after them (Q53)                          | script, as MATLAB runs it (run in R2024a to R2026b)                                                 |
| a **help-only file** (help text, no code) with a MEX file of the same name beside it        | function: the MEX file's documentation                                                              |
| a help-only file with a P-file (`.p`) of the same name beside it (Q36)                      | function: the P-file's documentation                                                                |
| a help-only file without either                                                             | script, valid                                                                                       |
| an empty file (no text at all)                                                              | script, with `mat.empty_code_file`                                                                  |
| a file whose first line of code says one object type but whose whole text parses as another | none: one `mat.invalid_matlab` warning; an auto directive documents it as an object without content |
| a syntax error elsewhere                                                                    | the first-line type, documented as far as it could be read (unchanged)                              |

A file that fits both the row on local functions and the row on a text that parses as another type is a script: MATLAB runs it. Its help text is the comment block at its top; without one it has none, though MATLAB's `help` then shows the help of the first local function, a bug of MATLAB ([ticket 21](issues/21-what-the-recheck-found.md)). The index asks the parser only for a file that starts with `function` or `classdef`, and may skip one whose type the parse cannot change, such as a function file with no line of code after an `end`. That costs up to about 2 s in the first build of the largest projects looked at; the classification is kept between builds.

A `.p` file beside a `.m` file of the same name: MATLAB runs the P-code, and `help` shows the `.m` file, which is documented as usual. A `.p` file alone has no help and is not documented (Q8). A help-only `.m` beside a `.p` file is a function even when the P-code is a class or a script, which the tool cannot read (Q36; a deviation).

## 4. Files MATLAB reads by name

Names compared with their case, as MATLAB does (Q14, Q35):

- `startup.m`, `finish.m`, `pathdef.m`, `matlabrc.m`, `slblocks.m`, `sl_customization.m` and `rtwmakecfg.m` are read by name only in a plain folder.
- `Contents.m` is the folder's help in a plain folder and the namespace's help in a namespace folder.

There they are in the index and found by path reference only, never by MATLAB name; they are not listed by apidoc, nor in a folder listing unless the page names them by their file name (`:members: Contents.m`, Q44), and never warned about, not even as not callable. In any other place they are ordinary files: `+pkg/startup.m` is the function `pkg.startup`, `@C/finish.m` and `@C/Contents.m` are methods, and `contents.m` or `Startup.m` is an ordinary file anywhere.

## 5. Callable

A file in the index is **callable** when MATLAB, at `matlab_version`, can call it by its MATLAB name. Each file type has its own rules (Q11); these are the rules of `.m` and of `.mlapp`: an app is named as a class file is, in every case that was run ([ticket 14](issues/14-naming-rules-of-mlapp.md); [MATLAB checks 9](../../tests/matlab_runs/matlab-checks-9.md)). So no app with a keyword name is callable, in a namespace either.

A file's name, its place and its classification decide, never whether its code is valid ([ticket 17](issues/17-classes-matlab-refuses.md)). `Foo.m` that holds `classdef Other` is callable here, though MATLAB refuses it (`MATLAB:m_class_filename`): it keeps its MATLAB name `Foo`, shadows as in MATLAB, and gets `mat.invalid_matlab`. An app whose class has another name is treated the same but gets no warning, since the `.mlapp` file type does not read an app's code.

### 5.1 The file's own name

1. The stem matches `^[A-Za-z][A-Za-z0-9_]{0,N-1}$`, where `N` is `namelengthmax` at `matlab_version`: 63 before R2025a, 2048 from R2025a (Q1, Q3).
2. **Keywords** (Q22). A stem that is a keyword is callable only:
   - as a **script or a function directly in a namespace folder** (`+a/for.m` is `a.for`);
   - as a **script, a function or a method file directly in a class folder** (`@C/end.m`, `@C/for.m`).

   Not callable: every keyword-named file at the top level (only `feval` reaches it) and in a private folder, and every keyword-named class. MATLAB takes a keyword after a dot as a name ([MATLAB checks 19](../../tests/matlab_runs/matlab-checks-19.md), sections 2 and 2b). A file that declares the keyword (`function if`) does not parse; it is callable here all the same, and its syntax error is reported as that of any other file. The keyword rule depends on the classification, which the `.m` file type knows. Decided on 2026-12-24 in [PR 26](https://github.com/sphinx-contrib/matlabdomain/pull/414#issuecomment-8046436133); before, only `end` was accepted for a function.

### 5.2 The folders above it

3. A `+` or `@` folder name follows rule 1 (characters and length). A file below a folder that breaks it is not callable (Q4).
4. A keyword as the **first** namespace of a run (`+for/g.m`: `for.g()` does not parse) makes every file below it not callable. A keyword later in the run is a normal namespace: `+a/+for/g.m` is `a.for.g`, `+a/+end/g.m` is `a.end.g` (Q5, Q10). A keyword class folder (`@for/`) is not callable, since `classdef for` does not parse.
5. Being off the search path does not make a file not callable. The placement rules, unchanged from `naming.md`: a `+` or `@` folder inside a class folder (`@C/+p/f.m`, `@Outer/@Inner/`); a class in a plain subfolder of a class folder (`@C/sub/K.m`); a script or function in a plain subfolder of a class folder from R2026a (`@C/sub/x.m`), where MATLAB still runs some below a namespace folder (`@C/+q/x/f.m`, a deviation; [ticket 20](issues/20-private-folder-below-a-class-subfolder.md)); a class in `@C` whose name is not `C` (`@Bad/Other.m`).

### 5.3 Private files

6. A function or script in a `private/` folder has its MATLAB name (its stem) only for code in the parent folder or class. A page reaches it by its path reference, or by its MATLAB name when the current folder is the parent folder, or the private folder itself (Q8, Q30, Q31; already on HEAD, `resolution.md` step 2.4, CHF-20). A page with that current folder stands where the folder's code stands. MATLAB's command line cannot do this: with the parent as MATLAB's current folder, `g()` is `MATLAB:UndefinedFunction` (a deviation). apidoc lists private files only with `matlab_apidoc_private` (exists on HEAD and on `big-update`). A plain folder below a private folder that is on the search path is no private one for this: apidoc lists its files, and those of its `+` and `@` folders, without the setting (decided on 2026-12-24, for [PR 29](../1.0-stack/issues/07-pr-29-search-path.md)).

   A class or an app in a `private/` folder is not callable: MATLAB refuses it from the parent folder too (`MATLAB:m_mcos_private`; [matlab-checks-9](../../tests/matlab_runs/matlab-checks-9.md), sections 3 and 5). Section 5.4 holds for it, so apidoc does not list it with `matlab_apidoc_private` either ([ticket 17](issues/17-classes-matlab-refuses.md)).

   A private folder below a plain subfolder of a class folder (`@C/sub/private/y.m`) follows the version as that subfolder does: its functions and scripts have their names before R2026a, and are not callable from R2026a ([ticket 20](issues/20-private-folder-below-a-class-subfolder.md); [matlab-checks-18](../../tests/matlab_runs/matlab-checks-18.md), section 1).

   A file of a `+`, `@` or private folder in a private folder (`private/@Y/Y.m`, `private/+q/f.m`, `private/+q/@Y/Y.m`, `private/private/z.m`) is not callable: MATLAB finds no such folder, not even from a private function ([MATLAB checks 19](../../tests/matlab_runs/matlab-checks-19.md), sections 3 and 3b). An ordinary folder in between starts afresh (`private/x/+q/f.m` is `q.f`). Decided on 2026-12-24, with rule 2.

### 5.4 What a not-callable file gets

7. One `mat.not_callable` warning per file, in every Sphinx build, giving the reason (Q3). `mat.invalid_name` is dropped. This holds below `private/` too, whatever the reason: a wrong name of the file's own, a wrong folder above (`+for/private/y.m`, `private/x/+for/f.m`), a subfolder of a class folder from R2026a (`@C/sub/private/z.m`), a class or an app in a private folder ([ticket 17](issues/17-classes-matlab-refuses.md)), or a `+`, `@` or private folder in a private folder. A function or script that the code of the folder above can call is never warned about for being private (Q40). Decided on 2026-12-24 in [PR 26](https://github.com/sphinx-contrib/matlabdomain/pull/414); before, a private function or script with a valid name got no warning.
8. It is in the index, so a page can document it by its path reference, with an auto directive or by hand (Q3, Q4).
9. It shadows no other file, and neither does a file of section 4: precedence is among callable files (matlab-checks-6, check 6). For a private class this is a deviation (section 12). apidoc writes no entry or page for it; `mat:autofolder :members:` does not list it unless the page names it; the API check does not check it; the quickstart report counts it on one line, "Not callable (N)" (Q4).
10. To silence one file, the user excludes it with `matlab_src_exclude_patterns`; there is no setting that keeps a file but hides its warning (Q12). A pattern of every setting that takes patterns (`matlab_src_exclude_patterns`, `matlab_api_check_ignore_patterns`, `matlab_api_check_files`) may start with `/`, which is dropped, so the path a warning prints can be pasted (Q27, Q42). The two lists and `matlab_src_search_path_changes` take path references, not patterns, and there the `/` is required.

## 6. Writing a reference on a page

The same in reST and MyST, in every directive argument, directive option and role of the `mat` domain (Q2):

1. Text starting with `/` is a path from the project root: `/tools/f.m`, `/f.m`, `/tools/`, `/@C/C.m`. It is the path reference itself (Q19).
2. Text starting with `./` or `../` is a relative path from the current folder. `../` above the project root is not found. With no current folder set, a relative path is read from the root; `mat:currentfolder:: /` sets the root on purpose (Q28).
3. Any other text is a MATLAB name. An **object without a file** is written by its MATLAB name only: a hand-written directive whose name finds nothing describes one, and a hand-written path that names no file in the index is refused with `mat.not_found` (Q29), and so is a hand-written `mat:folder` naming a folder the project does not have (Q45). A name that is a near miss of rule 8 is refused with its hint, not described as an object without a file (Q44), and so is a member written outside its class (rule 5, Q59). Any other name may be one, also one no MATLAB name could be: `.. mat:function:: my-tool` describes a command-line tool when no `my-tool.m` is in the index (Q49). After `mat:namespace:: geom`, `.. mat:function:: fastarea` describes `geom.fastarea`, such as a MEX function with no `.m`: that is its MATLAB name and its anchor is `mat-geom.fastarea`. A current folder adds nothing, since a plain folder has no MATLAB name: `Manual` stays `Manual`. Inside its content the current namespace and folder are what the page set (Q58).
4. A folder ends in `/`. A **namespace object** is written by its MATLAB name only (`a.b`); `/+a/+b/` is always a namespace folder, and `/+a/+b` without the final `/` is not found, with a hint to write `a.b` (Q20).
5. A member follows its file after the file type's member separator (`.` for `.m`): `/Cls.m.area`, `./Cls.m.area`. A method in a **method file** is a member of its class: its path reference is `/@C/C.m.run`, and `/@C/run.m` finds the same object (Q25). When the `classdef` file has a property of the same name, both are documented, as MATLAB has both ([checks 1](../../tests/matlab_runs/matlab-checks.md), section 4; [checks 24](../../tests/matlab_runs/matlab-checks-24.md)): the property is `/@C/C.m.area` and the method `/@C/area.m`, with one `mat.property_and_method` warning. `C.area` finds the property for `:mat:attr:` and `:mat:const:`, and the method for `:mat:meth:` and for a role of any type, as `help C.area` does; so `mat/name/C.area` is the method's address ([ticket 21](issues/21-what-the-recheck-found.md)). A class that has both through its superclasses follows the same rule, whichever classes they come from (decided by the user on 2026-12-25): both are documented on its page, and `Sub.area` finds them as `C.area` does. The class's own member is `/Sub.m.area`, else the property is; the other is inherited and is written with the class that declares it, `/Sub.m.area@Base` (the form accepted by the user on 2026-12-25). A class in which the two meet, from two superclasses or one of its own and one inherited, gets the warning too, and one whose superclass has both already does not (decided by the user on 2026-12-25). A hand-written member whose file is in the index but has no such member (`.. mat:method:: /@C/C.m.extra`) is refused with `mat.not_found`, with the hint to write `extra` inside the class's content, where a hand-written member is allowed (Q52). Written by MATLAB name outside the class, `.. mat:method:: C.extra` is refused the same way (Q59). So a page that describes a member by hand is read again when the member's file changes ([ticket 06](issues/06-rows-d-and-e.md), E3). A member written there is a **described object** with its path reference (`/@C/C.m.mx`), and lookup finds it as it finds a member of the file, by that path or by its MATLAB name (`C.mx`). This is how a page documents what no `.m` file declares: a method in a P-file or MEX file of the class folder, a member inherited from a MATLAB class such as `handle`, a dynamic property (Q54; sixth run of matlab-checks-3). Such methods are not listed by `:members:` on their own (Q55).
6. **Reading order** (Q18). A written path is read in this order:
   1. the file part, as today's `parse_reference` finds it: the shortest start of the text that ends in a file-type extension and is followed by the end, by `(`, by white space, or by the member separator and a member key;
   2. the member key, which for `.m` and `.mlapp` holds no `/` and runs to the first `(` or white space;
   3. in a signature, the argument list from `(`. The outputs stand before the path, as in a `function` line: `[a, b] = /tools/f.m(x)`. A `->` is no MATLAB and gives `mat.directive` (decided by the user on 2026-12-25, in place of `-> out`). A folder and a namespace take no arguments.
7. White space inside a name is kept as written. The text is stripped at its two ends only, which loses nothing, since a written file ends in its extension and a folder in `/`. Every `mat` directive takes its whole argument line, and the `mat` roles do not squeeze white space (Q23).
8. **Near misses**: when the lookup finds nothing, these are not found, each with a hint (Q32):

   | Written                                                           | Hint                                                            |
   | ----------------------------------------------------------------- | --------------------------------------------------------------- |
   | a MATLAB name that holds `/` or an extension (`tools/f.m`, `f.m`) | `/tools/f.m`, or `./f.m` when the current folder finds the file |
   | a folder without its final `/` (`tools`, `/tools`, `./tools`)     | `/tools/`                                                       |
   | a class folder (`/@C/`)                                           | the class                                                       |
   | a file with a final `/`                                           | the file                                                        |
   | the stem of a not-callable file                                   | its path reference; each one, when several files have the stem  |
   | a private file's name from a folder that does not see it          | its path reference                                              |
   | the name of a file MATLAB reads by name (`startup`, `Contents`)   | its path reference                                              |
   | the name of an off-path file, on a page                           | its path reference; each one, when several files have the name  |
   | the path of a file that the patterns leave out (ticket 05)        | that the patterns leave it out                                  |
   | the path of a file or folder that no list brings                  | to add its folder to one of the two lists                       |

   The last two hints read the text as the lookup does. A bare MATLAB name of such a file gets none: that would mean searching the disk (ticket 05). In help text, and for a superclass, the name of an off-path file gives `mat.off_path` instead, with the entry to add to `matlab_src_search_path_changes`.

9. **What cannot be written** (accepted costs): a file whose own name holds a file-type extension before its own (`Odd.m.m`, `App.mlapp.m`) reads as a file and a member; such a file is not callable anyway. A folder whose name holds an extension right before `(` (`v.m(2)/`).
10. Help text is not a page: "See also" names files as MATLAB's `help` does, without a leading `/` (P9, unchanged). `Class/method` there is read as `Class.method`, as `help` links it (Q46). A name there that finds nothing is looked up once more without regard to case, as the end of section 7 says: `See also SCALE` links `scale`, as `help` does (Q56).
11. **The items of `:members:` and `:exclude-members:`** are not read by this section (Q26). In a class they are member keys. In a folder listing or a namespace they are a file's name without its extension (`g`, also in a namespace, where the MATLAB name is `pkg.g`) or its file name (`run-analysis.m`), read in the listed folder. An item that holds `/` is refused, with a hint. Since they are not looked up, the path does not choose among them: in the listing of a namespace whose folders both have `f.m`, `f` lists both, the shadowed one too.
12. **What a role shows** without an explicit title: the object's **shown name**, its MATLAB name when it has one, else its path reference; `~` shows the last part. `` :mat:func:`/tools/f.m` `` shows `f` (Q34). A role written as a MATLAB name shows it as written: `` :mat:func:`scale` `` after `mat:namespace:: geom` shows `scale()` (Q43).
13. **Inside a class's content**, a directive's name is a member of that class: its key (`run`), its MATLAB name (`C.run`) or a path that names it (`/@C/C.m.run`, or `/@C/run.m` of a method file). Any other path is refused there, with the hint to write it outside the class: `.. mat:method:: /tools/f.m` (Q48; changed on 2026-12-24, before that every name that starts with `/` was refused there).
14. **Folder arguments.** `mat:currentfolder` takes a folder written as a path (`/tools/`, `./sub/`, `../`, `/` for the root), or the bare word `None`, which resets it; anything else is not found, with a hint (`tools` gives `/tools/`, `.` gives `./`). A namespace's MATLAB name where a folder is wanted (`mat:autofolder:: geom`) is refused, with the hint `/+geom/`. A sidecar doc's path also starts with `/`: `mat:autosidecar:: docs/notes.md` is not found, with the hint `/docs/notes.md` (Q50). `mat:currentfolder` naming a folder the project does not have gives `mat.not_found` and changes nothing, as `mat:folder` does (Q45); a folder that is left out, or that has neither a file of a known file type nor a sidecar doc in or below it, is one the project does not have (ticket 05; sidecar docs count by the maintainer's decision of 2026-12-24). A folder above one that the project has is a folder of the project too, also when no list names it: with only `/src/tools/` listed, `/src/` and `/` can be described and set, and hold no files of their own (Q65).

## 7. The lookup order

The first step that has a match decides, and it has one object: where several files of the project share a name, **precedence** chooses. So no name of the project is ambiguous, and `mat.ambiguous` is left for names in other projects' docs.

1. **A path** (text starting with `/`, `./` or `../`): the path reference it names, read from the root (`/`) or from the current folder (`./`, `../`). In a file's text, `./` and `../` are read from the file's own folder, also when the file has no current folder for names. Nothing else is tried.
2. **A MATLAB name**, in this order, each step only where the text has what it needs:
   1. a member of the **current class**, with the text as its key;
   2. the MATLAB name `<current namespace>.<text>`, looked up through steps 2.4 to 2.7; before it the text itself, through steps 2.4 to 2.8, when both start with the same part, since code in a namespace writes `pkg.f` in full (PR 28; matlab-checks-20, section 1);
   3. the files of the **private folder** beside the text: for a file's text the `private/` in the file's own folder, or that folder itself when the file is private; on a page the same, for the current folder (Q31);
   4. the **current folder**;
   5. the folders of `top`;
   6. the **search path**, in its order;
   7. the folders of `bottom`;
   8. the **namespace object** of that name, wherever its folders are (Q64).

**What the text has.**

| The text                                                                        | Current class                                  | Current namespace                              | Current folder                                                | `top`, `bottom`                                   |
| ------------------------------------------------------------------------------- | ---------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------- |
| help text and directive content of a file on the search path (Q30, Q41)         | the class whose description the text stands in | the file's                                     | only the one its entry gives                                  | its entry's                                       |
| the same, of an off-path file                                                   | the same                                       | the file's                                     | its entry's; without one, its own folder                      | its entry's                                       |
| anywhere else on a page, the content of an object without a file included (Q58) | the same                                       | `mat:namespace` or `mat:autonamespace` sets it | `mat:currentfolder`, `mat:folder` or `mat:autofolder` sets it | none: a page takes no entry of the folder it sets |

An entry is one of `matlab_src_search_path_changes`. A folder in its `top` or `bottom` that is on the search path moves there and is not searched twice. On a page, setting the namespace clears the current folder and the other way round, as today, so a page never has both (Q60).

**What a folder has.**

- Its own files and those in its `+` and `@` folders, by their MATLAB names, and members of those files. Only callable files count, never one of a private folder: step 2.3 is for those. A plain folder below a private folder that the search path lists (`/private/x/`) counts as an ordinary folder: its files and those of its `+` and `@` folders are found as those of any listed folder. Decided on 2026-12-24, for [PR 29](../1.0-stack/issues/07-pr-29-search-path.md).
- A `+` or `@` folder as the current folder has what the plain folder above its run of `@` and `+` folders has: `/v1/+a/+b/@C/` has what `/v1/` has, without `/v1/private/`; step 2.3 still finds `/v1/+a/+b/@C/private/`. This holds for a page that sets one and for an off-path file that lies in one, as MATLAB runs a test there from the plain folder above (ticket 05; matlab-checks-6, check 1).
- A **private folder** as a page's current folder has the files directly in it (step 2.3) and no others. An off-path file in one has the plain folder above as its current folder, since the code there calls it.

**Precedence.**

- Between folders, the first one wins. Within one folder, MATLAB's fixed order: `f.mlapp`, `f.m`, `@f/f.mlapp`, `@f/f.m` (run with real apps, matlab-checks-9).
- The file is chosen first, then its member: when `/v1/Near.m` shadows `/v2/Near.m`, `Near.extra` is not found if only the second has `extra` (matlab-checks-6, check 3).
- **A class and a namespace of one name**, whatever step has each of them (Q51; matlab-checks-2, check 2; matlab-checks-6, check 5; [matlab-checks-20](../../tests/matlab_runs/matlab-checks-20.md), sections 1 and 2; decided on 2026-12-24, for [PR 29](../1.0-stack/issues/07-pr-29-search-path.md)):
  - `pkg` is the class. The namespace object is found last, in step 2.8.
  - `pkg.f` is the function or class `f` of the namespace `+pkg/`, not the member `f` of the class `pkg`: a static method, a constant, an enumeration member or an ordinary method. The type does not choose here either: `` :mat:meth:`pkg.f` `` links the function. The member is reached by its path reference (`/pkg.m.f`) or as `f` inside the class's description.
  - `` :mat:namespace:`pkg` `` finds the namespace object all the same, since it has no path and nothing else can link it. This is the one exception to Q62.
  - `pkg.sub` is the static method, the constant or the enumeration member `sub`, not the nested namespace `+pkg/+sub/`. What is in that namespace is still found: `pkg.sub.x`.
- **The type a role or directive names does not choose** (Q62). When `/v1/thing.m` is a class and `/v2/thing.m` a function, `` :mat:func:`thing` `` links the class, with the class's link text, and `.. mat:autofunction:: thing` warns that it is a class. The function is written `/v2/thing.m`. Between members of one class the type still chooses: `:mat:attr:` and `:mat:const:` find the property and `:mat:meth:` the method (triage C2).

**When the chosen file has no page.** The name stays text and never links a shadowed file. It gives `mat.undescribed` only when a shadowed file of that name is described; with none described, it is silent as today (Q63).

A plain folder has no MATLAB name, so a bare name never finds one. `tools` is not found, with `/tools/` as the hint (section 6, rule 8); a namespace `+tools/` is found by its MATLAB name `tools` in step 2.8 (Q39).

**An example.** The search path is `["/", "/tools/", "/lib/"]`, the off-path folder `/examples/`. The project has `+geom/Circle.m` (a class with the method `scale`), `+geom/scale.m`, `tools/scale.m`, `lib/scale.m`, `tools/private/fit.m`, `examples/scale.m` and `examples/demo.m`.

| Text    | Where                                   | Finds                                   | Step                                          |
| ------- | --------------------------------------- | --------------------------------------- | --------------------------------------------- |
| `scale` | inside the description of `geom.Circle` | its method                              | 2.1                                           |
| `scale` | after `mat:namespace:: geom`            | `/+geom/scale.m`                        | 2.2, then 2.6                                 |
| `scale` | after `mat:currentfolder:: /lib/`       | `/lib/scale.m`                          | 2.4                                           |
| `scale` | the help text of `lib/scale.m`          | `/tools/scale.m`                        | 2.6: a file on the path has no current folder |
| `scale` | the help text of `examples/demo.m`      | `/examples/scale.m`                     | 2.4                                           |
| `scale` | anywhere else                           | `/tools/scale.m`                        | 2.6                                           |
| `fit`   | after `mat:currentfolder:: /tools/`     | `/tools/private/fit.m`                  | 2.3                                           |
| `fit`   | anywhere else on a page                 | nothing; the hint is its path reference | section 6, rule 8                             |
| `demo`  | anywhere else on a page                 | nothing; the hint is `/examples/demo.m` | section 6, rule 8                             |
| `geom`  | anywhere                                | the namespace object                    | 2.8                                           |

**Superclasses** (ticket 05; matlab-checks-5). The name after `<` in a `classdef` line is a full MATLAB name. It is looked up with steps 2.4 to 2.7 of the class's file: with no current class, no current namespace and no private folder. `classdef C < Near` in `/v1/+a/+b/@C/C.m` is a `Near` outside every namespace, never `a.b.Near`. It is looked up when a page uses `:show-inheritance:` or `:inherited-members:`.

- When the chosen file is no class, the class has no such superclass, as MATLAB refuses it (matlab-checks-6, check 2). The "Bases:" line shows the name as text.
- A name that finds nothing (`handle`, a toolbox's class) gives no warning, unless an off-path file has it: then `mat.off_path`.

**Letter case.** In help text only, a name that no step finds is tried once more without regard to case, through the same steps (Q56). Precedence chooses here too: with `/v1/scale.m` and `/v2/Scale.m`, `SCALE` is the one in the earlier folder (matlab-checks-6, check 4). Two such files in one folder give no link.

## 8. Sidecar docs

`mat:autosidecar` and `:mat:sidecar:` take a sidecar doc's path, compared literally, never read as a file and a member: `.. mat:autosidecar:: /Cls.m.md` is the sidecar doc. In every other directive and role, `/Cls.m.md` is the member `md` of `/Cls.m` (Q17).

## 9. Anchors and addresses

- An object's anchor is `mat-` followed by its escaped path reference with its leading `/`: `mat-/tools/f.m`. A sidecar doc's anchor is `mat-sidecar-` followed by its escaped path. Since every path reference starts with `/`, the two never meet (Q17, Q33).
- A stable address is `mat/name/` followed by the MATLAB name, or `mat/ref` followed by the path reference, which starts with `/` (`mat/ref/tools/f.m`; Q33). Every object that has a path reference has the second.
- **Which names have an address.** A file's MATLAB name, and those of its members, have one only when the search path chooses that file and a page describes it. So a shadowed, off-path or private file has none, and a shared name has no chooser page; `matlab_link_shadowed_files_to_chooser_pages` goes. Chooser pages stay for case twins. A name of no file keeps its address: that of a namespace object, wherever its folders are, unless the search path chooses a file of that name, and that of an object without a file (Q64).
- **`objects.inv` follows the same rule**: another project that writes `Near` gets the file this project's search path chooses, and never an off-path file. An object's shown name in the inventory is its MATLAB name only when the search path finds that object by it; else it is its path reference. So one item at most is shown as `Near`, and there is no item with priority -1 for a shared name. A link from another project to an off-path file shows its path reference ([ticket 21](issues/21-what-the-recheck-found.md)).
- An object without a file has no path reference: its anchor is `mat-` followed by its escaped MATLAB name (`mat-Manual`, `mat-geom.fastarea` under a namespace, Q58), and that text is its name in `objects.inv`. A path reference starts with `/` and a MATLAB name never does, so they cannot meet. A namespace object's anchor is `mat-/+a/+b`, a text no page writes (Q45). These freeze at 1.0.0.
- `mat.name_spacing` is dropped: white space in a written path is kept, and its ends cannot hold any. Every advice text prints path references with their leading `/`, without quotes (Q47).
- `objects.inv`, warnings, `:reference:` and the `mat/ref/` stable addresses use the path reference with its leading `/`, so text written on a page, the identity and the inventory are the same, and `:any:`, `:external:` and MyST `inv:` find it (Q19).

## 10. File types

Each file type decides through the file-type contract whether its files are callable and why not; the core asks and warns, and never names a file type (Q3, Q11). `.m` is settled by recorded runs. So is `.mlapp`, which follows the rules of a `.m` class file (Q11; [ticket 14](issues/14-naming-rules-of-mlapp.md)); [the script of its run](../../tests/matlab_runs/mlapp_naming_rules.m) can be run again on a new MATLAB release to see what changed. `.slx` and `.mdl` bring their own rules with Simulink, after 1.0. `.mlx` and `.ssc` are no file types yet.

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

- The five of [the search path](search-path.md), section 6.
- A page whose current folder is a `+` or `@` folder finds what the plain folder above it has; with such a current folder MATLAB finds nothing (section 7).
- A name in help text that matches two files of one folder only without regard to case (`zqtwin.m`, `zqTwin.m`) is not linked; `help` links one of them (section 7).
- A namespace object off the search path is found by its name; MATLAB does not find it (Q64).
- A keyword-named script, or a function named `end`, at the top level is not callable, though `feval('while')` runs it (Q22). Nor is a file of `+for/`, though `feval('for.g')` runs `+for/g.m`, which can call the files of `+for/private/` ([MATLAB checks 19](../../tests/matlab_runs/matlab-checks-19.md), section 3c).
- A function in a `+` or `@` folder that declares a keyword as its name (`+pkg/if.m` with `function if`) has its MATLAB name; MATLAB cannot parse it (section 5.1).
- A script directly in a class folder has the name `C.x`; MATLAB lists it among the methods and refuses to run it ([MATLAB checks 19](../../tests/matlab_runs/matlab-checks-19.md), section 2b). It keeps the name, since a file with comments alone is a script too, and some toolboxes keep the help of a method in one.
- An `@` folder without a `classdef` (an old-style class) is no class: its files are documented as functions with dotted names (triage A2).
- A script whose local functions come first, without a comment block at its top, has no help text; `help` shows that of its first local function, a bug of MATLAB (section 3).
- A converter method whose name holds a dot (`pkg.Conv`) is no member of its class; MATLAB lists it.
- `help` in R2026b prints syntax lines from `arguments` blocks; a page does not ([ticket 04](issues/04-rows-a-and-b.md)).
- `what` lists files whose names are not callable; the tool warns about them and leaves them out of apidoc (Q3, Q4).
- A page whose current folder is a folder finds the files of its `private/` folder by MATLAB name; MATLAB's command line does not (Q31).
- A help-only `.m` beside a `.p` file is documented as a function, even when the P-code is a class or a script (Q36).
- A file MATLAB reads by name (section 4) is found by path reference only; MATLAB also runs it by its name (`startup`, `slblocks()`).
- A method in a method file has the MATLAB name `C.run`; MATLAB calls it `run`, dispatched on its first argument.
- A method in a P-file or MEX file of a class folder, with no `.m` file, is not listed among the class's members; MATLAB's `methods` lists it (Q55).
- A plain folder below a private folder (`private/x/`) is private too, with its `+` and `@` folders: a name finds its files only with that folder as the current folder, and apidoc lists them only with `matlab_apidoc_private`. In MATLAB any code calls them once the folder is on the path ([MATLAB checks 19](../../tests/matlab_runs/matlab-checks-19.md), section 3b); `genpath` leaves it out ([the runs on Linux](../../tests/matlab_runs/linux-R2026b.md), section 2). PR 29 changes both, the names and apidoc, for a folder that the search path lists.
- A class or an app directly in a `private/` folder shadows nothing: a name in the parent folder's text finds the callable file of that name. MATLAB stops at the private class with an error (section 5.4; matlab-checks-9, section 5).
- An app whose class has another name than its file gets no warning; MATLAB refuses to run it (section 5).
- From R2026a a function or script in a subfolder of a class folder is not callable, wherever the subfolder is; MATLAB still runs some below a namespace folder inside the class folder, such as `@C/+q/x/f.m` (section 5.2; matlab-checks-18, section 2).

## 13. The glossary

When these rules are recorded (Q37): **Callable**, **Left out**, **Path reference**, **Object without a file**, **Anchor** and **Stable address** are rewritten to them; **Quoted reference** goes; **Relative path**, **Lookup** and **Lookup order** are added. Also (Q61): **Member** includes members no file declares (Q54); **Method file** includes P-file and MEX methods; **Inherited member** includes members inherited from MATLAB classes; **Current folder** covers help text, directive content and private files, with new entries **Current namespace** and **Current class**; **Folder listing** is added. [Ticket 15](issues/15-model-the-matlab-path.md) added **Search path** and **Off-path file** and rewrote **Precedence**; ticket 16 changed **Current folder**, **Lookup order**, **Folder object** and **Stable address**. The rules say "a leading `/`, `./` or `../`", never "marker", which the glossary keeps for the line that says the package wrote a file.
