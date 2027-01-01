# Research 15: What `.mlx` and `.ssc` files are, as file types

Ticket: [15](../issues/15-mlx-and-ssc-as-file-types.md). Facts only, no design and no recommendation.

## Summary

- **Precedence in one folder**, R2026b, from runs of every pair (R5, R6, R11): MEX (`.mexa64`) > `.slx` > `.mdl` > `.mlapp` > `.mlx` > `.p` > `.m` > `.sscp` > `.ssc`. `which -all` with all eight in one folder lists the same order (R6). Across folders the first folder on the search path wins whatever the file type: a `.ssc` in the first folder beats a `.m` in the second, and a `.mlx` beats a `.m` (R12).
- **`.mlx`** is a zip container. A live function, a live script and a class (`classdef`) all run from one. The naming matched `.m` in every case tried: a function or script in a **namespace folder**, a function as a **method file** (declared in the class or not), a function in a **private folder** (callable from the folder above), a class in a **class folder**; no class in a private folder; no bad file name; a function whose code has another name is called by its file name (R7, R8).
- **Help text of a `.mlx`** is not in the code. `help` reads only the part `documentation/doc.xml`, which the Live Editor writes on save for a live function (title, syntax, purpose, description), made from the text before the `function` line or, without such text, from the comments after it. Without that part, and for every live script and class tried, `help` shows only "is a live function/script" (R2, R3, R4). A help-only `.m` file beside a `.mlx` is not used (R13), unlike beside a MEX file or P-file.
- **Plain-text live code** is a `.m` file: it has `.m`'s precedence and names. MATLAB treats it as live code when it has the `%[appendix]` line (true for the five such files, false for the two without it, R9). `help` then composes "name - purpose", Syntax and Description from the `%[text]` lines (or the comments), also for a live script. The `.m` **file type** of this branch reads these files as plain `.m`: right **classification**, but help text that keeps the `[text] ` and `# ` markers (R16).
- **`.ssc`** is a text file in the Simscape language, whose first word is `component`, `domain` or `function` (after optional `import` lines). MATLAB finds and calls it by name: a component gives a `simscape.ComponentModel`, a domain a `simscape.Domain`, a Simscape function an error (R10, R14). Namespaces work as for `.m`; a private one is callable from the folder above; in a class folder it is no method and not callable at all (R14). Its help text is the comment block after the first line: the first comment line is the title, which also names the library block, and the rest is the description (R10).
- **Simscape library**: `ssc_build('zqlib')` in the folder above `+zqlib` writes `zqlib_lib.slx` there, with a block for each component, named by its title, and a subsystem for each inner `+` folder, named by that folder's `lib.m`. Domain and function files get no block (R10).
- **Against the contract** (details in section 3): an `.mlx` file type needs a `precedence` between `.m` (0) and `.mlapp` (1), but the field is an `int`. It needs to read nested XML, which `container.xml_texts` does not do. It also needs a parser for the code in `matlab/document.xml`, and a file type may not import the `.m` parser. An `.ssc` file type needs object types of its own (component, domain, Simscape function) and their members. `naming.matlab_name` gives `@ZqK/zqkm.ssc` the name `ZqK.zqkm`, where MATLAB has none. If one file type takes both `.ssc` and `.sscp`, the core breaks a tie of equal precedence by path, which puts `.ssc` first, where MATLAB runs `.sscp`.

## Method and sources

- MATLAB R2026b Update 4 (26.2.0.3491903), Simscape 26.2, on Linux (`glnxa64`), through the `matlab` MCP server, on 2026-12-31. Only R2026b was run. Every file was made in a new folder under the session's scratchpad (`<R>` below), put on the path with `addpath`, and taken off with `rmpath`. Models were closed, the current folder set back, and the variables the runs made were cleared.
- `.mlx` files were made by the hidden Live Editor (`matlab.desktop.editor.openDocument(..., 'Visible', 0)` and `saveAs`), from plain-text live code, by the helper `mkmlx` (R1). R2 and R3 also used `matlab.internal.liveeditor.openAndSave`, which makes an `.mlx` _without_ the documentation part.
- Where a run left a question open, MATLAB's own shipped `.m` sources were read: `toolbox/matlab/helptools/+help/mlxFile.m` (help of a `.mlx`) and `+help/mFile.m` (help of a `.m`, with `LiveCodeHelpParser` for live code). These explain results; no claim rests on them alone.
- The contract: this branch at `8efeb931`. Its `.m` file type, container reader and `naming` were run on the research files with `uv run python` (R16, R17). The MathWorks documentation pages were not fetched.
- Words: those of `GLOSSARY.md`. "Live function", "live script", "component", "domain", "Simscape function" and "library" are MathWorks's words.

## 1. What MATLAB does with each file

### 1.1 Precedence (R5, R6, R11, R12)

| In one folder                                         | MATLAB runs                                                                                                       | `exist` |
| ----------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ------- |
| `.m` + `.p`                                           | `.p`                                                                                                              | 6       |
| `.m` + `.mlx`, `.p` + `.mlx`                          | `.mlx`                                                                                                            | 2       |
| any of `.m .p .mlx .slx .mdl .mlapp .ssc` + `.mexa64` | `.mexa64`                                                                                                         | 3       |
| `.m/.p/.mlx` + `.slx` (or `.mdl`)                     | the model                                                                                                         | 4       |
| `.slx` + `.mdl`                                       | `.slx`                                                                                                            | 4       |
| `.mlapp` + `.m`, `.p`, `.mlx`, `.ssc`                 | `.mlapp` (error `MATLAB:m_class_filename`: the copied app's class is `GUI`, so MATLAB chose it and did not go on) | 2       |
| `.slx` or `.mdl` + `.mlapp`                           | the model                                                                                                         | 4       |
| `.m` + `.ssc`, `.p` + `.ssc`, `.mlx` + `.ssc`         | the other file                                                                                                    | 2 or 6  |
| `.sscp` + `.ssc`                                      | `.sscp`                                                                                                           |         |
| `.sscp` + `.m`, `.p`, `.mlx`, `.mexa64`, `.slx`       | the other file                                                                                                    |         |

So: MEX > `.slx` > `.mdl` > `.mlapp` > `.mlx` > `.p` > `.m` > `.sscp` > `.ssc`. `.sscp` was not paired with `.mdl` or `.mlapp`; its place follows from `.m` > `.sscp`. Across folders, the first folder on the search path gives the file, whatever its type (R12).

### 1.2 `.mlx`: what it can be, and its names (R2, R7, R8)

| File                                                     | Result in R2026b                                                                                                                                    |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `zqlf.mlx`, a live function                              | `zqlf(4)` gives 8; `exist` 2                                                                                                                        |
| `zqls.mlx`, a live script                                | runs, sets `zqa` in the caller                                                                                                                      |
| `ZqLC.mlx`, a `classdef` with a property                 | `ZqLC` makes an instance; `which` says `% ZqLC constructor`                                                                                         |
| `+zqns/zqf.mlx`, function; `+zqns/zqs.mlx`, script       | `zqns.zqf` and `zqns.zqs` run                                                                                                                       |
| `@ZqC/zqm.mlx`, declared in `ZqC.m`; `@ZqC/zqn.mlx`, not | `zqm(ZqC)` and `zqn(ZqC)` run: both are methods                                                                                                     |
| `@ZqD/ZqD.mlx`, the class, beside `@ZqD/zqd2.m`          | `hi(ZqD)` (a method in the class's `.mlx`) and `zqd2(ZqD)` run                                                                                      |
| `private/zqpriv.mlx`                                     | runs from `zqcaller.m` in the folder above; `zqpriv` at the prompt is `MATLAB:UndefinedFunction`                                                    |
| `private/ZqPC.mlx`, a class                              | `MATLAB:m_mcos_private`                                                                                                                             |
| `zq-bad.mlx`                                             | `feval('zq-bad')`: `MATLAB:feval:invalidFunctionName`                                                                                               |
| `zqmis.mlx` declaring `function r = otherName`           | `zqmis` runs                                                                                                                                        |
| `ZqMisC.mlx` declaring `classdef OtherC`                 | `MATLAB:m_class_filename`                                                                                                                           |
| `+zqk/for.mlx` and `+zqk2/for.m`                         | `feval('zqk.for')` and `feval('zqk2.for')` both give `MATLAB:m_illegal_reserved_keyword_usage`: the two file types behave the same under this probe |
| a text file (plain-text live code) named `zqpg.mlx`      | `help zqpg`: "zqpg not found."; calling it: "zqpg.mlx: Can't open file." (R3)                                                                       |

### 1.3 `.mlx`: help text (R2, R3, R4, R13, R15)

- `help` of a `.mlx` is built from the part `documentation/doc.xml` alone: its `purpose`, `syntax` and `descriptionText` elements (MATLAB's `+help/mlxFile.m`). Output for `zqpg.mlx`:

  ```text
   zqpg   zqpg
     y = zqpg(x)

      One-line purpose of zqpg.
      Syntax
      y = zqpg(x)
      Description
      y = zqpg(x) doubles x.
  ```

- The Live Editor writes that part on save for a live function. With text before the `function` line, its first paragraph is the purpose, or the title when there is one (`zqpg`: title `zqpg`, purpose `zqpg`), and the rest is the description. Without such text, the comments after the `function` line give them (`zqh2`: purpose `ZQH2  Summary in a comment.`, description `More.`). The syntax is made from the signature (`y = zqh1(x)`) or taken from a monospace line under a "Syntax" heading (`zqpg`).
- No documentation part, and so only a placeholder, for: a live script (`zqh3` with a title and text, `zqh4` with a leading comment), a class (`ZqLC`, `ZqD`, which `help` calls "a live function"), and a live function converted by `openAndSave` (`zqlf`). The placeholder:

  ```text
      zqlf is a live function.

      Open in Live Editor

      Documentation for zqlf
  ```

- `doc` renders the same part as HTML (`matlab.internal.doc.livecode.getMlxDoc`: 8771 characters for `zqpg.mlx`, 0 for `zqlf.mlx`).
- A help-only `zqy.m` beside `zqy.mlx`: `help zqy` shows the `.mlx`'s help, not the `.m` file's. A help-only `zqz.m` beside the live script `zqz.mlx`: `help zqz` shows the live-script placeholder.

### 1.4 Plain-text live code (`.m`, R9, R15)

- It is a `.m` file: MATLAB runs it as a `.m` file (`zqpf(5)` gives 10), and precedence is that of `.m`.
- MATLAB treats it as live code (`matlab.desktop.editor.EditorUtils.isLiveCodeFile`) in these runs exactly when the file has the `%[appendix]` line: true for `zqt1`, `zqt2`, `zqt3`, `zqt5` (appendix only, no `%[text]`) and `zqt6`; false for `zqt4` (`%[text]` lines, no appendix) and `zqt7` (plain).
- For live code, `help` composes from the `%[text]` lines before the `function` line, or from the comments after it when there are none: `name - purpose`, a Syntax section (the signature, or the script's name) and a Description section. Unlike a live script `.mlx`, a live script `.m` has help text (`zqt3`: purpose `ZQT3 title` from `%[text] # ZQT3 title`). For `zqt4`, not live, `help` shows the comment as it is: `[text] zqt4 summary, no appendix.`
- `help.mFile(..., "doc")` gives Markdown for `doc` (`# zqt1`, `## Syntax`, `## Description`). `getMlxDoc` gives nothing for a `.m` file.

### 1.5 `.ssc` (R6, R10, R11, R14)

| File                                                       | Result in R2026b                                                                                                                                                        |
| ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `zqx.ssc` (component) at the top of a path folder          | `which` finds it; `exist` 2; `zqx` gives a `simscape.ComponentModel`                                                                                                    |
| `+zqlib/zqres.ssc`, `+zqlib/+zqsub/zqsig.ssc` (components) | `zqlib.zqres`, `zqlib.zqsub.zqsig` give `simscape.ComponentModel`                                                                                                       |
| `+zqlib/zqdom.ssc` (domain)                                | `zqlib.zqdom` gives a `simscape.Domain`                                                                                                                                 |
| `+zqlib/zqfn.ssc` (Simscape function)                      | `which` finds it; calling it: `physmod:simscape:compiler:mli:lang:NoMATLABEvaluationForSimscapeFunction`                                                                |
| `private/zqpv.ssc`                                         | `zqpvcall.m` in the folder above gets a `ComponentModel`; `zqpv` at the prompt is undefined                                                                             |
| `@ZqK/zqkm.ssc` beside `@ZqK/ZqK.m`                        | `which zqkm` finds the file, but `zqkm` and `zqkm(ZqK)` are both `MATLAB:UndefinedFunction`                                                                             |
| `zqmm.ssc` declaring `component otherComp`                 | `zqmm` works, with the warning "Model name, otherComp, is inconsistent with the filename. In future releases, the model name and the base name of the file must match." |
| `zq-bad.ssc`                                               | `feval('zq-bad')`: `MATLAB:feval:invalidFunctionName`                                                                                                                   |
| `zqx.sscp` (from `ssc_protect`)                            | a binary file (starts `v01.00v01.00`); `which`, the call and `help` work as for the `.ssc`                                                                              |

- **Help text**: the comment lines after the first line. `help zqlib.zqres` shows the title line, then the description, with the empty comment line kept:

  ```text
  Zq Resistor
   A linear resistor, a second line of the description.

   Copyright line after a blank comment.
  ```

  The first comment line was `% Zq Resistor : 1.5`. `help` and the block name show `Zq Resistor`; the `ComponentModel` keeps `Zq Resistor : 1.5` as its `markup`. The description became the block's `MaskDescription`. For the domain and the function, `help` shows their single title line.

- `zqlib.lib` (a `lib.m`) is an ordinary function to `help`.

## 2. What is in the file

### 2.1 `.mlx` (R2, R3, R4, R15)

A zip container (Open Packaging Conventions, `file` says "Microsoft OOXML"). Parts, all deflated:

| Part                                                                                 | Holds                                                                                                                                                                                                                                                                                                                  |
| ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `[Content_Types].xml`, `_rels/.rels`                                                 | the content types; the relationships that name each part by type (`.../relationships/document`, `.../documentation`, `.../output`)                                                                                                                                                                                     |
| `matlab/document.xml`                                                                | the document, in WordprocessingML: `w:body` of `w:p` paragraphs, each with a `w:pStyle` of `title`, `heading`, `text` or `code`. Code is in a `code` paragraph's `w:t`, as CDATA, one paragraph for consecutive code lines. Rich text (monospace runs) is in `w:r` runs                                                |
| `documentation/doc.xml`                                                              | only when the Live Editor wrote it (section 1.3): `<documentation release="21a"><function><title/><syntaxes><syntax/></syntaxes><purpose/><description/><descriptionText/></function></documentation>`. `description` is escaped HTML with a `SOURCE BEGIN` comment holding the text in publish markup (`%% Syntax`, ` | y = zqpg(x) | `); `descriptionText` is plain text |
| `matlab/output.xml`                                                                  | `<embeddedOutputs>`: metadata, `outputArray` and `regionArray`. After a run (`executeAndSave`), an output of `zqo = 6*7` is an element of type `variableString` with `name` `zqo`, `value` `42` and its line numbers                                                                                                   |
| `metadata/coreProperties.xml`                                                        | created and modified dates (no description, unlike `.mlapp`)                                                                                                                                                                                                                                                           |
| `metadata/mwcoreProperties.xml`                                                      | content type `application/vnd.mathworks.matlab.code`, the release                                                                                                                                                                                                                                                      |
| `metadata/mwcorePropertiesExtension.xml`, `metadata/mwcorePropertiesReleaseInfo.xml` | a UUID; the version, release and update                                                                                                                                                                                                                                                                                |

A class `.mlx` (`ZqLC`) has the `classdef` in one `code` paragraph and no documentation part.

### 2.2 Plain-text live code (R9, R15)

A `.m` file. Text is `%[text] ` lines, with Markdown-like marks (`# ` title, `## ` heading, backticks for code, `**bold**`, numbered lists); code lines are ordinary lines, and `%%` breaks sections. At the end comes an appendix: `%[appendix]{"version":"1.0"}`, then blocks that each end with `%---`. Examples are `%[metadata:view]` with `%   data: {"layout":"inline"}`, and after a run `%[output:7c17a638]` with `%   data: {"dataType":"textualVariable","outputData":{"name":"zqo2","value":"42"}}`. The output's id is also written after its code line: `zqo2 = 6*7 %[output:7c17a638]`. Controls are marked the same way (`%[control:editfield:2352]{...}` in a shipped file). So every mark is a comment to a reader of `.m` files.

### 2.3 `.ssc` (R10, R11, shipped files)

- A text file in the Simscape language, MATLAB-like. The first line that is neither empty nor a comment is, in the 1212 `.ssc` files that ship under `toolbox/physmod`: `component` 742, `function` 415, `component(Hidden=true)` 29, `domain` 23, `component(Propagation=source)` 2, `import` 1 (import lines before the `component` line). 742 `.sscp` files ship too.
- The kinds tried: **component** (`component name`, optionally with attributes in parentheses), **domain** (`domain name`) and **Simscape function** (`function y = name(x)` with a `definitions` section; the names `in` and others are reserved).
- A component declares sections, each `name ... end`: `nodes` (`p = foundation.electrical.electrical; % +:left`), `parameters` (`R = {1, 'Ohm'}; % Resistance`), `variables`, `inputs`, `outputs`, `branches`, `equations`. The trailing comment of a declaration is its label, which MATLAB keeps as `markup` (`+:left`, `Resistance`). A domain declares `variables` and `variables(Balancing = true)`. What MATLAB reports of `zqlib.zqres` (its `disp`): nodes `p`, `n`; parameter `R`; variables `i`, `v`; one branch; two equations; description; markup (title).
- **A library** is built from a namespace folder: `ssc_build('zqlib')` writes `zqlib_lib.slx` in the current folder, which was the folder above `+zqlib`. In it: the block `Zq Resistor` (`BlockType` `SimscapeBlock`, `SourceFile` `zqlib.zqres`, `MaskType` the title), and the subsystem `Zq Sub` with the block `Zq Gain` (`SourceFile` `zqlib.zqsub.zqsig`). `Zq Sub` is the `libInfo.Name` of `+zqlib/+zqsub/lib.m`. `lib.m` is `function lib(libInfo)` and sets fields of `libInfo`, such as `Name`. The domain and the Simscape function have no block. One file that does not parse stops the build: `zqfn.ssc` with an input named `in` gave `Failed to generate 'zqlib_lib'`, caused by `Illegal use of reserved keyword "in".`
- `.sscp` is the protected form: binary, not readable as text.

## 3. Against the file-type contract of this branch

### 3.1 What the contract carries

- A file type declares `extensions`, `object_types`, `member_separator`, `precedence` and `settings`, and implements `classify`, `name` and `parse` (`sphinxcontrib/matlab/filetype.md:29-47`). `object_types` may be the core's or its own (`filetype.md:51`). `precedence` is an `int`, 0 for `.m` and 1 for `.mlapp` (`filetype.md:33`, `:53`; `filetypes/mlapp.py:69-70`).
- `ProjectFile` gives the path, the path reference, the `Placement` and `siblings`, the other files of the folder with the same stem (`filetype.md:108-116`). `Classified` carries `object_type`, `listed`, `folder_help`, `help_only`, `invalid` (`filetype.md:119-135`). `FileName` carries `matlab_name`, `callable`, `not_callable_reason`, `class_member` (`filetype.md:138-150`).
- An object has `object_type`, `key`, `help_text`, `help_line`, `line`, `members`, with members one level deep (`sphinxcontrib/matlab/model.py:209-214`, `:237-241`). `FileObject` is help text and nothing else (`model.py:308-313`).
- In one folder the order is a file before one of its class folder, then the higher `precedence` (`sphinxcontrib/matlab/resolution.md:281`). Equal precedence is broken by the path reference as a string (`sphinxcontrib/matlab/resolution.py:945`).
- `naming.matlab_name` and `not_callable_reason` take `defines`, a `Definition` of `FUNCTION`, `CLASS` or `SCRIPT`, or `None` for any other object type (`sphinxcontrib/matlab/naming.py:882-891`, `:935-986`, `:998-1042`).
- `container.read_parts` reads named parts of a zip container within limits; `container.xml_texts` returns the text of the first child of the root element with each name (`sphinxcontrib/matlab/container.py:71-118`, `:154-192`).
- A project part imports only layers 1 to 4 and its own parser library (`docs/developer-guide/architecture.md:134`); file types do not import each other (`architecture.md:285`). A page part is needed when a file type's objects are of a class the core does not render (`architecture.md:136`). Adding a file type is its own modules and one line in `file_type_list.file_types()` (`architecture.md:159`; `sphinxcontrib/matlab/file_type_list.py:25`).

### 3.2 What it does with these files today

- Neither `.mlx` nor `.ssc` nor `.sscp` is an extension of a file type (`file_type_list.py:25`), so the walk does not take them: "like any other file of no file type it is not taken" (`sphinxcontrib/matlab/walk.md:275`). The deviation (PR 29) says so: "A `.p`, `.mlx`, MEX or Simulink file in an earlier folder is what MATLAB runs for its name. The extension documents none of them, so the name finds the next file of the path that it does document" (`docs/user-guide/differences-from-matlab.rst:37-40`). It does not name `.ssc`. Since `.ssc` is below `.m` in one folder, a `.ssc` changes the choice only from an earlier folder on the path (R12).
- The **glossary** lists the file types as "`.m`, `.mlapp`, and later Simulink (`.slx` and `.mdl`)" (`GLOSSARY.md:17-18`).
- The rule on MEX files and P-files makes a help-only `.m` a function beside `.p` or a MEX file (`sphinxcontrib/matlab/filetypes/m/file_type.md:111`). `.mlx` is not in that list (`filetypes/m/file_type.py:110-121`), and MATLAB does not use such a `.m` file's help beside a `.mlx` (R13): the `.m` file type documents `zqy.m` as a script, while MATLAB runs `zqy.mlx`.
- **Plain-text live code** is read as any `.m` file. `classify` skips every line that starts with `%` (`filetypes/m/file_type.md:70`), so `%[text]` lines and the appendix are comments, and the classification matched MATLAB for all seven files (R16). The help text differs from MATLAB's `help` (R16 against R9): `zqt1` gives `[text] ZQT1 summary.\n[text] Second paragraph.`, `zqt3` gives `[text] # ZQT3 title\n[text] Script text.`, `zqt4` gives `[text] ZQT4 summary, no appendix.` (as MATLAB, which does not treat it as live). `zqt2`, `zqt5` and `zqt6`, whose help is in ordinary comments, give that text. No appendix line reaches the help text. No rule of the `.m` file type names live code (a search of `sphinxcontrib/` for `%[text]`, `appendix` and "live" finds none).

### 3.3 What a `.mlx` file type would need that the contract lacks

- **Precedence between `.m` and `.mlapp`.** MATLAB runs `.mlapp` > `.mlx` > `.m` (R5). The two numbers in use are 0 and 1 (`filetype.md:53`), and `precedence` is an `int` (`filetype.md:33`), so no value lies between them.
- **Nested XML.** The help text is in `documentation/doc.xml` under `documentation/function/` (`purpose`, `syntaxes/syntax`, `descriptionText`). `xml_texts` reads only children of the root: on `zqpg.mlx` it returned `''` for `function` and `purpose`, and on `matlab/document.xml` `''` for `body` (R16). `read_parts` read both parts without error.
- **The code.** The code of a live function or class is CDATA in the `code` paragraphs of `matlab/document.xml`. Its signature, its class members and whether it is a function, script or class come from that code. The parser for MATLAB code is `filetypes.m.parser`, a module of another file type. File types do not import each other (`architecture.md:285`), and a project part imports layers 1 to 4 and "its own parser library" (`architecture.md:134`).
- **Lines.** Neither the help text nor the code is on lines of the `.mlx` file, as for `.mlapp`, whose objects have `help_line` and `line` `None` (`sphinxcontrib/matlab/filetypes/mlapp.md:107`).
- **What it carries already.** The object types `FUNCTION`, `SCRIPT` and `CLASS` of `model` fit the three things an `.mlx` can define (`filetype.md:51`). The names followed the `.m` rules in every placement tried (R7, R8), and `naming.matlab_name` gives the same names for them with the matching `Definition`: `ZqC.zqm`, `ZqD`, `zqns.zqs`, and no name for `private/ZqPC.mlx`, "MATLAB allows no class in a private folder" (R17). A method file in an `.mlx` is carried by `FileName.class_member` (`filetype.md:149`). The index finds the class file of a class folder by stem and by an object class of `ClassObject`, whatever the file type (`sphinxcontrib/matlab/index.py:822-831`), so a class file in an `.mlx` fits that rule. A file that is not a zip container gets no classification in `.mlapp`'s way (`filetypes/mlapp.py:104-108`); MATLAB cannot open such an `.mlx` (R3).
- **A live script** has no help text in MATLAB's `help` (R4): a placeholder only.

### 3.4 What an `.ssc` file type would need that the contract lacks

- **Object types of its own.** A component, a domain and a Simscape function are none of `model`'s object types. The contract allows a file type to declare its own (`filetype.md:51`). Its members would be the declarations (nodes, parameters, variables, inputs, outputs) and, as MATLAB reports them, the branches and equations (R10). `model.Object.members` is one level deep (`model.py:236-240`), and the file type must declare a `member_separator` (`filetype.md:52`).
- **A definition for the naming rules.** `Definition` has `FUNCTION`, `CLASS` and `SCRIPT` and gives `None` for anything else (`naming.py:882-891`). With `None`, `matlab_name` gives the names MATLAB uses for `+zqlib/zqres.ssc` (`zqlib.zqres`), `+zqlib/+zqsub/zqsig.ssc`, `private/zqpv.ssc` (`zqpv`) and `zq-bad.ssc` (none). For `@ZqK/zqkm.ssc` it gives `ZqK.zqkm` and no reason (R17), where MATLAB neither calls it nor makes it a method (R14). In a class folder `matlab_name` names every non-class file as a member (`naming.py:978-986`).
- **Precedence below `.m`.** MATLAB puts `.ssc` and `.sscp` after `.m` (R5, R11). A negative `int` works in the sort key `-entry.precedence` (`resolution.py:945`); the contract states no bound (`filetype.md:33`, `:53`).
- **`.ssc` and `.sscp`.** MATLAB runs `.sscp` before `.ssc` (R11). `precedence` is one number per file type, not per extension (`filetype.md:33`). Within equal precedence the path string decides (`resolution.py:945`), and `/zqx.ssc` sorts before `/zqx.sscp`. `.sscp` is binary (R11), so only its name and place can be read.
- **Help text**: the comment block after the first line; its first line is the title, which is also the block's name (R10). The `ComponentModel` keeps the title's full line, `Zq Resistor : 1.5`, where `help` shows `Zq Resistor`. The contract has one `help_text` string per object (`model.py:211`).
- **The library.** The Simulink library that `ssc_build` writes is a `.slx` file (R10), and Simulink is not a file type of this branch (`GLOSSARY.md:17-18`). The `lib.m` files are `.m` functions, which the `.m` file type documents as such.

## What I could not establish

- Any release but R2026b. Plain-text live code needs R2025a or later; nothing here says when the `.mlx` rules or the documentation part changed.
- Why the Live Editor wrote a documentation part for `zqh1`, `zqh2` and `zqpg` but not for `zqlf`. `zqlf` was converted by `openAndSave`, the others saved by `saveAs`; the rule inside the Live Editor was not found.
- Whether the `%[appendix]` line is the only mark of plain-text live code. `isLiveCodeFile` calls a private function of `EditorUtils`, which was not read; only the seven files of R9 were tried.
- A keyword name for a function directly in a namespace folder. `feval('zqk.for')` failed for `.mlx` and `.m` alike, so this probe does not show the rule of `naming.valid_stem`; another call form was not tried.
- For `.mlx`: a function or class in a subfolder of a class folder, a namespace folder inside a class folder, name lengths, and `Contents`-like names.
- For `.ssc`: composite components (`components`, `connections`), `component(Hidden=true)` and its place in the library, `import` lines, the meaning of ` : 1.5` after the title, and a `.ssc` top-level (outside a namespace) in `ssc_build`.
- `.sscp` against `.mdl` and `.mlapp` (only through `.m`), and `.p` against `.mdl` and `.mlapp` directly (only through the table).
- What `doc` shows in the help browser; only the HTML and Markdown that MATLAB's functions return were read.
- The MathWorks documentation pages of R2026b, which were not fetched.

## The runs

`<R>` is the run folder `/tmp/claude-1000/s/824309320360/scratchpad/r15`. Outputs are cut to what the findings use; hot links of `help` are shown as MATLAB printed them.

### R1: the helper `mkmlx` (`<R>/tools/mkmlx.m`)

```matlab
function mkmlx(lines, dest)
%MKMLX  Save plain-text live code LINES as the zip live code file DEST.
[~, stem] = fileparts(dest);
tmp = fullfile(tempname, [stem '.m']);
mkdir(fileparts(tmp));
writelines(lines, tmp);
ed = matlab.desktop.editor.openDocument(tmp, 'Visible', 0);
ed.saveAs(dest);
ed.closeNoPrompt;
rmdir(fileparts(tmp), 's');
end
```

`app` below is the appendix `["" "%[appendix]{""version"":""1.0""}" "%---" "%[metadata:view]" "%   data: {""layout"":""inline""}" "%---"]`.

### R2: `.mlx` from `openAndSave`, its parts, running it, `help`

```matlab
% zqlf.m: function y = zqlf(x) / % ZQLF  One-line summary... / %   Y = ZQLF(X) doubles X. / % / %   See also zqls. / y = 2*x; / end
% zqls.m: % ZQLS  Summary of the live script. / %   More text. / zqa = 3; / disp('zqls ran')
matlab.internal.liveeditor.openAndSave(fullfile(S,'zqlf.m'), fullfile(A,'zqlf.mlx'));
matlab.internal.liveeditor.openAndSave(fullfile(S,'zqls.m'), fullfile(A,'zqls.mlx'));
unzip(...); addpath(A); which zqlf; exist('zqlf'); exist('zqls'); zqlf(4); zqls; help zqlf; help zqls; nargin('zqlf')
```

```text
parts: [Content_Types].xml, _rels/.rels, matlab/document.xml, matlab/output.xml,
       metadata/coreProperties.xml, metadata/mwcoreProperties.xml,
       metadata/mwcorePropertiesExtension.xml, metadata/mwcorePropertiesReleaseInfo.xml
<R>/a/zqlf.mlx   2   2   8   zqls ran   3
--- help zqlf
    zqlf is a live function.
    <a href="matlab:edit zqlf">Open in Live Editor</a>
    <a href="matlab:doc zqlf">Documentation for zqlf</a>
--- help zqls
    zqls is a live script. ...
nargin: 1
```

`document.xml` of `zqlf.mlx`: three `text` paragraphs ("One-line summary of the live function.", "Y = ZQLF(X) doubles X.", "See also zqls.") and one `code` paragraph `function y = zqlf(x)\ny = 2*x;\nend`. `zqls.mlx`: one `code` paragraph with the comments and code. `output.xml`: empty `outputArray`.

### R3: a plain-text live function, as `.m` and as `.mlx`

```matlab
txt = ["%[text] # zqpf" "%[text] One-line purpose of zqpf." "%[text] ## Syntax" "%[text] `y = zqpf(x)`" ...
       "%[text] ## Description" "%[text] `y = zqpf(x)` doubles `x`." "function y = zqpf(x)" ...
       "% ZQPF  Comment after the function line." "y = 2*x;" "end" app];
writelines(txt, fullfile(B,'zqpf.m')); addpath(B); zqpf(5); help zqpf
matlab.desktop.editor.EditorUtils.isLiveCodeFile(fullfile(B,'zqpf.m'))
% the same text with zqpg: openAndSave copied the text file to zqpg.mlx (309 bytes, "ASCII text")
help zqpg; zqpg(2)
% then: Live Editor saveAs (R1's method) to zqpg.mlx
```

```text
10
 <strong>zqpf</strong> - One-line purpose of zqpf.
  <strong>Syntax</strong>
    y = zqpf(x)
  <strong>Description</strong>
  <strong>Syntax</strong>
    `y = zqpf(x)`
  <strong>Description</strong>
    `y = zqpf(x)` doubles `x`.
isLiveCodeFile: 1
text zqpg.mlx: "zqpg not found." / "<R>/a/zqpg.mlx: Can't open file."
saveAs zqpg.mlx: 9 parts, documentation/doc.xml among them (doc.xml shown in 2.1);
help zqpg as in 1.3; zqpg(2) gives 4
```

### R4: which layouts get a documentation part (`mkmlx`)

```matlab
mkmlx(["%[text] ZQH1 summary sentence." "%[text] Second paragraph." "function y = zqh1(x)" "y = x;" "end" app], 'zqh1.mlx');
mkmlx(["function y = zqh2(x)" "% ZQH2  Summary in a comment." "%   More." "y = x;" "end" app], 'zqh2.mlx');
mkmlx(["%[text] # ZQH3 title" "%[text] Script text." "zqh3v = 1;" app], 'zqh3.mlx');
mkmlx(["% ZQH4  Comment help." "zqh4v = 1;" app], 'zqh4.mlx');
% list the parts of each, then help
```

```text
zqh1: documentation/doc.xml present   help: zqh1   zqh1 summary sentence. / y = zqh1(x) / Second paragraph.
zqh2: documentation/doc.xml present   help: zqh2   zqh2  Summary in a comment. / y = zqh2(x) / More.
zqh3: no documentation part           help: zqh3 is a live script.
zqh4: no documentation part           help: zqh4 is a live script.
doc.xml of zqh1: <purpose>ZQH1 summary sentence.</purpose> <syntax>y = zqh1(x)</syntax> <descriptionText>Second paragraph.</descriptionText>
doc.xml of zqh2: <purpose>ZQH2  Summary in a comment.</purpose> <syntax>y = zqh2(x)</syntax> <descriptionText>More.</descriptionText>
```

### R5: precedence, every pair in one folder

Sources in `<R>/kinds`: `zqx.m` (`r = 'm'`), `zqx.p` (`pcode` of the same returning `'p'`), `zqx.mlx` (`mkmlx`, returns `'mlx'`), `zqx.mexa64` (`mex` of a C file returning `"mex"`), `zqx.slx` and `zqx.mdl` (`new_system`, `save_system`), `zqx.mlapp` (a copy of the workspace's `reference/GUI.mlapp`), `zqx.ssc` (`component zqx` with one node).

```matlab
ext = [".m" ".p" ".mlx" ".mexa64" ".slx" ".mdl" ".mlapp" ".ssc"];
for i, j>i: copy zqx<ext(i)> and zqx<ext(j)> into a new folder; addpath; rehash path
  w = which('zqx'); ex = exist('zqx'); if w is .m/.p/.mlx/.mexa64/.mlapp, r = string(zqx) (or the error id)
  rmpath; bdclose('all')
```

```text
.m .p → .p 6 p          .m .mlx → .mlx 2 mlx     .m .mexa64 → .mexa64 3 mex   .m .slx → .slx 4
.m .mdl → .mdl 4        .m .mlapp → .mlapp 2 error MATLAB:m_class_filename    .m .ssc → .m 2 m
.p .mlx → .mlx 2 mlx    .p .mexa64 → .mexa64 3 mex   .p .slx → .slx 4   .p .mdl → .mdl 4
.p .mlapp → .mlapp 2 error MATLAB:m_class_filename   .p .ssc → .p 6 p
.mlx .mexa64 → .mexa64 3 mex   .mlx .slx → .slx 4   .mlx .mdl → .mdl 4
.mlx .mlapp → .mlapp 2 error MATLAB:m_class_filename .mlx .ssc → .mlx 2 mlx
.mexa64 with .slx, .mdl, .mlapp, .ssc → .mexa64 3 mex
.slx .mdl → .slx 4   .slx .mlapp → .slx 4   .slx .ssc → .slx 4   .mdl .mlapp → .mdl 4   .mdl .ssc → .mdl 4
.mlapp .ssc → .mlapp 2 error MATLAB:m_class_filename
```

### R6: `.ssc` alone; a model called; all eight in one folder

```matlab
% folder with zqx.ssc only
which zqx; exist('zqx'); zqx; help zqx
% folder with zqx.slx and zqx.mlapp
r = zqx; find_system('type','block_diagram')
% folder with all eight
which('zqx','-all')
```

```text
<R>/pairs/ssc_only/zqx.ssc   exist 2
ans = simscape.ComponentModel: <model><mpath>zqx</mpath> ... <markup>ZQX  A Simscape component.</markup></model>
help: zqx  A Simscape component.
r = 147.0006 (a model handle); loaded block diagrams: {'zqx'}
which -all: zqx.mexa64, zqx.slx, zqx.mdl, zqx.mlapp, zqx.mlx, zqx.p, zqx.m, zqx.ssc
```

### R7: `.mlx` in namespace, class, private folders; bad names; a class in an `.mlx`

```matlab
mkmlx(fn("zqf"), '+zqns/zqf.mlx'); mkmlx(["zqnsv = 'zqns.zqs ran';" app], '+zqns/zqs.mlx');
% @ZqC/ZqC.m: classdef ZqC / methods / r = zqm(obj) / end / end
mkmlx(["function r = zqm(obj)" "r = 'zqm method mlx';" "end" app], '@ZqC/zqm.mlx');
mkmlx(["function r = zqn(obj)" "r = 'zqn undeclared method mlx';" "end" app], '@ZqC/zqn.mlx');
mkmlx(fn("zqpriv"), 'private/zqpriv.mlx');  % zqcaller.m: function r = zqcaller / r = zqpriv; / end
mkmlx(fn("zq_bad"), 'zq-bad.mlx'); mkmlx(["function r = for" "r = 'for mlx';" "end" app], '+zqk/for.mlx');
mkmlx(["classdef ZqLC" "properties" "A = 1" "end" "end" app], 'ZqLC.mlx');
% +zqk2/for.m: function r = for / r = 'for m'; / end
```

```text
zqns.zqf → zqf mlx        zqns.zqs → zqns.zqs ran      zqm(ZqC) → zqm method mlx
zqn(ZqC) → zqn undeclared method mlx                   zqcaller → zqpriv mlx
zqpriv → error MATLAB:UndefinedFunction                feval('zq-bad') → error MATLAB:feval:invalidFunctionName
zqk.for, feval('zqk.for'), feval('zqk2.for') → error MATLAB:m_illegal_reserved_keyword_usage
ZqLC → class ZqLC, A=1;  which -all ZqLC: <R>/place/ZqLC.mlx  % ZqLC constructor
help ZqLC: ZqLC is a live function. ...   ZqLC.mlx parts: no documentation part
```

### R8: a class folder with its class in an `.mlx`; a private class; names that differ

```matlab
mkmlx(["classdef ZqD" "% ZQD  Class help in a comment." "methods" "function r = hi(obj)" "r = 'ZqD.hi';" "end" "end" "end" app], '@ZqD/ZqD.mlx');
% @ZqD/zqd2.m: function r = zqd2(obj) / r = 'zqd2 method m'; / end
mkmlx(["classdef ZqPC" "end" app], 'private/ZqPC.mlx');   % zqcall2.m: r = class(ZqPC);
mkmlx(["function r = otherName" "r = 'mismatch mlx';" "end" app], 'zqmis.mlx');
mkmlx(["classdef OtherC" "end" app], 'ZqMisC.mlx');
```

```text
hi(ZqD) → ZqD.hi    zqd2(ZqD) → zqd2 method m    zqcall2 → error MATLAB:m_mcos_private
zqmis → mismatch mlx    class(ZqMisC) → error MATLAB:m_class_filename
help ZqD: ZqD is a live function. ...
```

### R9: plain-text live code `.m` files

```matlab
s.zqt1 = ["%[text] ZQT1 summary." "%[text] Second paragraph." "function y = zqt1(x)" "y = x;" "end" app];
s.zqt2 = ["function y = zqt2(x)" "% ZQT2  Summary in a comment." "%   More." "y = x;" "end" app];
s.zqt3 = ["%[text] # ZQT3 title" "%[text] Script text." "zqt3v = 1;" app];
s.zqt4 = ["%[text] ZQT4 summary, no appendix." "function y = zqt4(x)" "y = x;" "end"];
s.zqt5 = ["function y = zqt5(x)" "% ZQT5  Plain .m with an appendix only." "y = x;" "end" "" "%[appendix]{""version"":""1.0""}" "%---"];
s.zqt6 = ["% ZQT6  Script comment help." "zqt6v = 1;" app];
s.zqt7 = ["function y = zqt7(x)" "% ZQT7  Plain .m, nothing live." "y = x;" "end"];
% write each as <name>.m; for each: isLiveCodeFile, exist, help
```

```text
zqt1 isLive=1 exist=2  zqt1 - ZQT1 summary. / Syntax: y = zqt1(x) / Description: Second paragraph.
zqt2 isLive=1 exist=2  zqt2 - ZQT2  Summary in a comment. / Syntax: y = zqt2(x) / Description: More.
zqt3 isLive=1 exist=2  zqt3 - ZQT3 title / Syntax: zqt3 / Description: Script text.
zqt4 isLive=0 exist=2  [text] zqt4 summary, no appendix.
zqt5 isLive=1 exist=2  zqt5 - ZQT5  Plain .m with an appendix only. / Syntax: y = zqt5(x)
zqt6 isLive=1 exist=2  zqt6 - ZQT6  Script comment help. / Syntax: zqt6
zqt7 isLive=0 exist=2  zqt7  Plain .m, nothing live.
```

(The first try used a variable name already in the workspace and also wrote four files `Name.m`, `Version.m`, `Release.m`, `Date.m` into the run folder; their rows are left out, and the files were deleted.)

### R10: a Simscape library

```matlab
% +zqlib/zqres.ssc: component zqres / % Zq Resistor : 1.5 / % A linear resistor, a second line of the description. / % /
%   % Copyright line after a blank comment. / nodes p, n (foundation.electrical.electrical; % +:left, % -:right) /
%   parameters R = {1, 'Ohm'}; % Resistance / variables i, v / branches i : p.i -> n.i; / equations v == p.v - n.v; v == i*R;
% +zqlib/+zqsub/zqsig.ssc: component zqsig / % Zq Gain / inputs u = 0; % u:left / outputs y = 0; % y:right / parameters k = 2; / equations y == k*u;
% +zqlib/zqdom.ssc: domain zqdom / % Zq Domain / variables v = {0,'V'}; / variables(Balancing = true) i = {0,'A'};
% +zqlib/zqfn.ssc: function out = zqfn(in) / % Zq function / definitions out = 2*in; end   (first try)
% +zqlib/lib.m: function lib(libInfo) / libInfo.Name = 'Zq Library';   +zqlib/+zqsub/lib.m: libInfo.Name = 'Zq Sub';
cd(S); ssc_build('zqlib')
% after the error, zqfn.ssc: function y = zqfn(x) / % Zq function / definitions y = 2*x; end
ssc_build('zqlib'); ls(S)
load_system('zqlib_lib.slx'); find_system(..., 'Type','block') with BlockType, SourceFile, MaskType, MaskDescription
for each of zqlib.zqres, zqlib.zqsub.zqsig, zqlib.zqdom, zqlib.zqfn, zqlib.lib: which, exist, call, help
disp(zqlib.zqres)
```

```text
Failed to generate 'zqlib_lib' — Caused by: File: zqfn.ssc Line: 1 Column: 21  Illegal use of reserved keyword "in".
Generating Simulink library 'zqlib_lib' in the current directory '<R>/ssc' ...   ls: +zqlib  zqlib_lib.slx
zqlib_lib/Zq Resistor | SimscapeBlock | zqlib.zqres | MaskType=Zq Resistor | MaskDescription=A linear resistor, a second line of the description.\n\nCopyright line after a blank comment.
zqlib_lib/Zq Sub | SubSystem | - | |
zqlib_lib/Zq Sub/Zq Gain | SimscapeBlock | zqlib.zqsub.zqsig | MaskType=Zq Gain |
zqlib.zqres  which=<R>/ssc/+zqlib/zqres.ssc exist=0  call → simscape.ComponentModel  help: Zq Resistor / A linear resistor... / Copyright line...
zqlib.zqsub.zqsig  exist=0  call → simscape.ComponentModel  help: Zq Gain
zqlib.zqdom  exist=0  call → simscape.Domain  help: Zq Domain
zqlib.zqfn   exist=0  call → error physmod:simscape:compiler:mli:lang:NoMATLABEvaluationForSimscapeFunction  help: Zq function
zqlib.lib    exist=0  call → error MATLAB:TooManyOutputs  help: zqlib.lib is a function. zqlib.lib(libInfo)
disp: nodes p (markup +:left), n (-:right); parameter R (Resistance, {1, 'Ohm'}); variables i (Current), v (Voltage);
      branch i : p.i -> n.i; equations v == p.v - n.v, v == i * R; description ...; markup Zq Resistor : 1.5
```

`exist` is 0 for a namespace name of any file type: `exist('zqns.zqf')` with `+zqns/zqf.m` is 0 too (R14).

### R11: `.sscp`

```matlab
cd(SP); ssc_protect('zqx.ssc')      % gives zqx.sscp beside it
% pair zqx.sscp with each of .m .p .mlx .ssc .mexa64 .slx in a new folder: which
% zqx.sscp alone: which, class(zqx), help zqx
```

```text
.sscp .m → .m   .sscp .p → .p   .sscp .mlx → .mlx   .sscp .ssc → .sscp   .sscp .mexa64 → .mexa64   .sscp .slx → .slx
alone: <R>/pairs/sscp_only/zqx.sscp   call → simscape.ComponentModel   help: zqx  A Simscape component.
file: data; first bytes 76 30 31 2e 30 30 76 30 31 2e 30 30 ("v01.00v01.00")
```

### R12: two folders on the path

```matlab
% first folder F1 (added last, so first), second folder F2
pairs = [".ssc" ".m"; ".mlx" ".m"; ".m" ".mlx"; ".m" ".ssc"];
```

```text
first .ssc, second .m   → which .ssc, call simscape.ComponentModel
first .mlx, second .m   → which .mlx, call mlx
first .m,   second .mlx → which .m,   call m
first .m,   second .ssc → which .m,   call m
```

### R13: a help-only `.m` beside a `.mlx`

```matlab
mkmlx(["function r = zqy" "% ZQY  Help of the live function." "r = 'zqy mlx';" "end" app], 'zqy.mlx');
writelines(["% ZQY  Help in the help-only .m file." "%   More of it."], 'zqy.m');
mkmlx(["zqzv = 1;" app], 'zqz.mlx'); writelines("% ZQZ  Help-only .m beside a live script.", 'zqz.m');
which zqy; zqy; help zqy; help zqz
```

```text
<R>/helpbeside/zqy.mlx | call: zqy mlx
help zqy:  zqy   zqy  Help of the live function. / r = zqy
help zqz:  zqz is a live script. ...
```

### R14: `.ssc` in private and class folders; names

```matlab
comp = @(name) ["component " + name "% " + name + " title" "  parameters" "    k = 1; % K" "  end" "end"];
private/zqpv.ssc (zqpvcall.m: r = class(zqpv);); @ZqK/ZqK.m (classdef ZqK / end) and @ZqK/zqkm.ssc;
zqmm.ssc with comp("otherComp"); zq-bad.ssc; +zqns/zqf.m
class(zqpvcall); zqpvcall; class(zqpv); class(zqkm(ZqK)); zqkm; class(zqmm); class(feval('zq-bad'))
which zqkm; which zqmm; exist('zqns.zqf')
```

```text
class(zqpvcall) → char    zqpvcall → simscape.ComponentModel
class(zqpv) → error MATLAB:UndefinedFunction
class(zqkm(ZqK)) → error MATLAB:UndefinedFunction (Undefined function 'zqkm' for input arguments of type 'ZqK'.)
zqkm alone → error MATLAB:UndefinedFunction
Warning: ... zqmm.ssc Line: 1  Model name, otherComp, is inconsistent with the filename. In future releases, the model name and the base name of the file must match.
class(zqmm) → simscape.ComponentModel
class(feval('zq-bad')) → error MATLAB:feval:invalidFunctionName
which zqkm: <R>/ssc2/@ZqK/zqkm.ssc   which zqmm: <R>/ssc2/zqmm.ssc   exist zqns.zqf: 0
```

### R15: outputs, and what `doc` gets

```matlab
mkmlx(["%[text] # ZQO title" "zqo = 6*7" app], 'zqo.mlx'); matlab.internal.liveeditor.executeAndSave('zqo.mlx')
% zqo2.m: %[text] # ZQO2 title / zqo2 = 6*7 / appendix;  executeAndSave('zqo2.m'); type zqo2.m
matlab.internal.doc.livecode.getMlxDoc on zqpg.mlx, zqlf.mlx, zqt1.m; help.mFile('zqt1.m', false, "doc")
```

```text
zqo.mlx output.xml: <element><type>variableString</type><outputData><name>zqo</name><value>42</value>...<lineNumbers>1</lineNumbers>
zqo2.m after the run:  zqo2 = 6*7 %[output:7c17a638]  ...  %[output:7c17a638] / %   data: {"dataType":"textualVariable","outputData":{"name":"zqo2","value":"42"}} / %---
getMlxDoc: zqpg.mlx 8771 characters (has the purpose); zqlf.mlx 0; zqt1.m 0
help.mFile(zqt1.m, doc): " # zqt1\nZQT1 summary.\n\n---\n\n\n## Syntax\n\n---\n<div ...><tt>y = zqt1(x)</tt></div><br>\n\n## Description\n\n---\n\n Second paragraph."
```

### R16: this branch's `.m` file type and container reader on the research files

`<R>/tools/m_on_live.py`, run from the worktree with `uv run python <R>/tools/m_on_live.py <R>/ptlc <R>/a/zqpg.mlx`: for each `.m` file, `MFileType().classify` and `parse` with `ReadSettings(None, DEFAULT_VERSION)`; then `container.read_parts(zqpg.mlx, ("documentation/doc.xml", "matlab/document.xml"))` and `xml_texts` on both.

```text
=== zqt1.m: function help_only=False warnings=[]   '[text] ZQT1 summary.\n[text] Second paragraph.'
=== zqt2.m: function                               'ZQT2  Summary in a comment.\n  More.'
=== zqt3.m: script                                 '[text] # ZQT3 title\n[text] Script text.'
=== zqt4.m: function                               '[text] ZQT4 summary, no appendix.'
=== zqt5.m: function                               'ZQT5  Plain .m with an appendix only.'
=== zqt6.m: script                                 'ZQT6  Script comment help.'
=== zqt7.m: function                               'ZQT7  Plain .m, nothing live.'
(no parse warnings)
=== container on zqpg.mlx
{'function': '', 'purpose': ''}
{'body': ''}
```

### R17: this branch's naming rules for the placements of the runs

`<R>/tools/naming_probe.py`, with `uv run python`: `naming.matlab_name` and `not_callable_reason` at `DEFAULT_VERSION` (R2026b).

```text
+zqlib/zqres.ssc         defines=None     name='zqlib.zqres'        reason=None
+zqlib/+zqsub/zqsig.ssc  defines=None     name='zqlib.zqsub.zqsig'  reason=None
private/zqpv.ssc         defines=None     name='zqpv'               reason=None
@ZqK/zqkm.ssc            defines=None     name='ZqK.zqkm'           reason=None
zq-bad.ssc               defines=None     name=None                 reason="its name 'zq-bad' is not a valid MATLAB identifier"
@ZqK/zqkm.ssc            defines=FUNCTION name='ZqK.zqkm'           reason=None
private/ZqPC.mlx         defines=CLASS    name=None                 reason='MATLAB allows no class in a private folder'
@ZqD/ZqD.mlx             defines=CLASS    name='ZqD'                reason=None
@ZqC/zqm.mlx             defines=FUNCTION name='ZqC.zqm'            reason=None
+zqns/zqs.mlx            defines=SCRIPT   name='zqns.zqs'           reason=None
```
