# `filetypes.mlapp`

## Purpose

`filetypes.mlapp` is the `.mlapp` **file type**: it documents App Designer apps. It declares one **object type**, `application`, from which the core derives `mat:application`, `mat:autoapplication` and `:mat:app:`. An app's **help text** is the summary and the description that App Designer keeps in two metadata parts of the file, which is a zip container.

It is the second file type, and the proof that a file type is an add (ADR 0003, and decision 18 of the series): adding it changed one list, in `file_type_list`, and no other module. An app is a `model.FileObject`, which the core's file documenter renders, so the file type has a project part and no page part. It hides the layout of an `.mlapp` file: no other module knows a part's name.

## Layer and imports

Layer 5.

- Imports: `filetype`, `model`, `naming`, `container`; also only the standard library.
- Imports no Sphinx and no docutils, and nothing of another file type.
- Called by: `file_type_list`, which makes the one instance; `index` and `objects`, only through the guarded calls of `filetype`.
- Calls at run time: nothing it does not import. It never calls up.

## Public interface

The module has two public names: the object type `APPLICATION` and the file type `MlappFileType`. The core calls `MlappFileType` only through the guarded calls of `filetype`:

- `classify` says whether a file is an app: any zip container within the limits is one.
- `name` gives an app its **MATLAB name**, by MATLAB's rules for an app.
- `parse` reads the app's help text: the summary, then the description.

None of them raises for a malformed file: each returns its warning as data. `name` reads no file, and `classify` and `parse` raise only for a file that cannot be found or opened (`OSError`).

### The object type

```python
APPLICATION: ObjectType
```

No other module types its words in.

| `name`        | `object_class`     | `label`     | `role` | `section` | `noun` | `plural` | `index_text`             | `parentheses` |
| ------------- | ------------------ | ----------- | ------ | --------- | ------ | -------- | ------------------------ | ------------- |
| `application` | `model.FileObject` | application | `app`  | Apps      | app    | apps     | `%s (application in %s)` | no            |

So the core derives `mat:application`, `mat:autoapplication` and `:mat:app:` from it, and an app's signature and link text have no `()`.

### The file type

```python
class MlappFileType(FileType):
    extensions = (".mlapp",)
    object_types = (APPLICATION,)
    precedence = 1
    member_separator = "."
    settings = ()

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified: ...
    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName: ...
    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile: ...
```

An app has no **members**. `member_separator` is `.` only because the contract wants one: no reference to an app goes on after the file.

`precedence` is 1, above the 0 of a `.m` file: of `thing.mlapp` and `thing.m` in one folder MATLAB runs the app (`tests/matlab_runs/matlab-checks-9.md`), so the name `thing` finds the app and the `.m` file is a **shadowed file**.

`settings`, the encoding and the classification do not change what `classify` and `parse` read.

### `classify`: is the file an app?

`classify` opens the file as a zip container and reads no part: `container.read_parts(file.path, ())`.

| The file                                                   | Result                                                                                                           |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| a zip container within the limits, with any parts          | `Classified(object_type=APPLICATION)`: `listed` true, `folder_help` false, `help_only` false                     |
| one that `container` refuses (`ContainerError`)            | `Classified(object_type=None)` with one `mat.parse_error`: it is not an app, and `index` gives it no MATLAB name |
| one that cannot be found or opened (`OSError`, not caught) | the guard of `filetype` reports it as "cannot be read"                                                           |

Every app is listed: folder listings and **API pages** show it. Whether an app without help text is shown is the documenter's `:undoc-members:` rule, as for any object.

### `name`: the MATLAB name of an app

`name` names an app by MATLAB's rules for an app, not by those of a `.m` file (FT1-R8, ready). It reads no file. An app defines a class, wherever it is, so it is named as a class. Let `stem` be the file's name without `.mlapp`:

- `matlab_name`: `naming.matlab_name(file.placement, stem, version, defines=Definition.CLASS)`.
- `callable`: that name is not `None`. `not_callable_reason`: `naming.not_callable_reason(...)` with the same arguments, or `""`.
- `class_member`: always false. An app is never a method of the class of its class folder.
- `warnings`: one `mat.not_callable` for an app that is not **callable**, below a **private folder** too.

| The app's folder                                      | MATLAB name                                                                                            |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| a **plain folder**: `/apps/Viewer.mlapp`              | `Viewer`                                                                                               |
| a **namespace folder**: `/+pkg/App.mlapp`             | `pkg.App`                                                                                              |
| a class folder of its own name: `/@Panel/Panel.mlapp` | `Panel`                                                                                                |
| another class folder: `/@Cls/Panel.mlapp`             | none: `a class in @Cls must be named Cls`                                                              |
| a subfolder of a class folder: `/@Cls/sub/App.mlapp`  | none, at every version: `below a subfolder of a class folder, a class needs a class folder of its own` |
| a **private folder**: `/tools/private/Dialog.mlapp`   | none: `MATLAB allows no class in a private folder`                                                     |
| in a private folder: `/private/+pkg/App.mlapp`        | none: `namespace folder +pkg is in a private folder, where MATLAB finds none`                          |
| a stem that is no identifier: `My App.mlapp`          | none: `its name 'My App' is not a valid MATLAB identifier`                                             |

MATLAB R2026b calls an app in each of the first three rows, and finds no `Cls.Panel`: an app in a class folder is no method of the class. It finds an app below a private folder with `which`, but calling it from a function of the folder above fails with `MATLAB:m_mcos_private`, "Class definition files cannot be contained in a private directory": an app there is not callable, as a `classdef` file is not, and a page can document it by its path reference. A function file in a subfolder of a class folder is callable before R2026a; an app there is a class, and is not.

### `parse`: the help text of an app

`parse` reads exactly two parts, in this order, with `container.read_parts`: `metadata/appMetadata.xml` and `metadata/coreProperties.xml`. From each it takes the text of the `description` element, with `container.xml_texts`. It returns `ParsedFile` with one `FileObject`:

- `object_type`: `APPLICATION`.
- `help_text`: the description of `coreProperties.xml` (the app's summary), then the description of `appMetadata.xml` (its description), with one empty line between them. A text that is empty is left out; both empty gives `""`. The texts are not stripped, and control characters stay in them: `help_text` removes those for every file type (CHF-26, ready).
- `help_line` and `line`: `None`. The text is not on lines of the file.
- `key` `""` and no members.

For example, an app whose summary is `Plots a signal.` and whose description is `Load a file, then press Plot.` has the help text:

```text
Plots a signal.

Load a file, then press Plot.
```

No other part is read: `matlab/document.xml`, which holds a copy of the app's code, may be missing.

A `ContainerError` from either call gives `ParsedFile(APPLICATION.empty(), ...)` with one `mat.parse_error`; the first problem found is the one reported.

## Invariants

- The module names no other file type and no extension but `.mlapp`.
- The file type keeps no state: the same file content and arguments give the same result.
- `classify`, `name` and `parse` raise no `ContainerError`. The only exception a file can cause is the `OSError` of a file that cannot be found or opened, which the guard catches. A failure while reading the container is a `ContainerError`, and so a warning.
- `classify` reads no part of the container. `parse` reads exactly the two metadata parts, each at most `container.Limits().part_bytes` long.
- The object of `parse` is a `FileObject` with the object type `APPLICATION`, no members, no `line` and no `help_line`.
- Every result has at most one warning, and each warning has the file's path and no line.
- `name` gives `matlab_name` `None` exactly when `callable` is false and `not_callable_reason` is not empty.
- Nothing here is recursive.

## Errors and warnings

The module raises nothing of its own.

It returns three warnings as data. `<reference>` is the file's **path reference**, `<reason>` is `ContainerError.reason`.

| Returned by | Condition                           | Subtype            | Message                                                                                                                                                                    | Location |
| ----------- | ----------------------------------- | ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| `classify`  | `container` refuses the file        | `mat.parse_error`  | `<reference> <reason>; it is left out of folder listings and API pages.`                                                                                                   | the file |
| `parse`     | `container` refuses a metadata part | `mat.parse_error`  | `<reference> <reason>; it has no help text.`                                                                                                                               | the file |
| `name`      | not callable                        | `mat.not_callable` | `<reference> is not callable in MATLAB <version> (<reason of naming>); it is left out of folder listings and API pages, and a page can document it by its path reference.` | the file |

Where each is reported follows the stage: a warning of `classify` and of `name` at `builder-inited` in every build, a warning of `parse` in every build while a page documents the app or a folder listing reads its help text. The words of `parse` say only that the app has no help text: a listing without `:undoc-members:` leaves it out, and a directive documents it without content.

The reasons are `container`'s words, and each warning names the file (CHF-22, ready), for example:

| File                             | Message                                                                                                                       |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| not a zip file, or empty         | `broken/NotZip.mlapp is not a zip container; it is left out of folder listings and API pages.`                                |
| a zip without the metadata parts | `broken/NoMetadata.mlapp has no part metadata/appMetadata.xml; it has no help text.`                                          |
| a metadata part that is not XML  | `broken/BadXml.mlapp has invalid XML in metadata/appMetadata.xml (no element found: line 1, column 29); it has no help text.` |

## Scenarios

| Scenario                                 | What it shows of this module                                                                                                                                     | Status                                                                                                                                                                                                                                                                                                                                |
| ---------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-FTYPE-01                              | An app by path reference and by MATLAB name: help text is the summary, then the description; the inventory item is `mat:application`; the signature has no `()`. | Changes with CHF-12 (ready): `:mat:func:` to an app shows `Application`, not `Application()`, because `APPLICATION.parentheses` is false.                                                                                                                                                                                             |
| CH-FTYPE-02                              | Apps in folder listings: `listed` is true for every app; an app whose two descriptions are empty has no help text.                                               | As pinned.                                                                                                                                                                                                                                                                                                                            |
| CH-FTYPE-03                              | `thing.m` and `thing.mlapp` in one folder both have the MATLAB name `thing`, and the name finds the app.                                                         | Changes with ADR 0006: the app shadows `thing.m` by its `precedence`, so `:mat:obj:`, `:mat:func:` and `:mat:app:` with `thing` link the app, `mat:autofunction:: thing` warns that it is an application, and `/twin/thing.m` is documented and linked by its path reference. The folder listing shows both.                          |
| CH-FTYPE-04                              | An app given to `mat:autofunction` and `mat:autoclass`, a function given to `mat:autoapplication`.                                                               | Changes with FT1-R8 (ready): the classification is `application`, and a directive of another object type warns (`documenters`).                                                                                                                                                                                                       |
| CH-FTYPE-05                              | Five malformed files. The file without `matlab/document.xml` gives no warning.                                                                                   | Changes with CHF-22 and CHF-45 (ready): the texts of the table above, each with the file as location. The file that is no zip and the empty file have no classification: the warning comes from `classify`, in every build, and they have no MATLAB name, so `:mat:app:` by name finds neither (round 1 of the agent review of #394). |
| CH-FTYPE-06                              | `/+pkg/App.mlapp` is `pkg.App`, `/plain/App.mlapp` is `App`.                                                                                                     | As pinned.                                                                                                                                                                                                                                                                                                                            |
| CH-FAULT-01, CH-ANCHORS-01, CH-APIDOC-01 | An app at the project root among `.m` files: its name, anchor and API page section come from `name` and `APPLICATION`.                                           | As pinned.                                                                                                                                                                                                                                                                                                                            |
| CH-REFS-09                               | An app named in "See also" and in help text, with `matlab_auto_link` "basic" and "all".                                                                          | Changes with FT1-R11 (ready): the app links to its description, as every documented kind does.                                                                                                                                                                                                                                        |
| CH-APICHECK-04                           | A file that is no zip and one with broken XML are counted as not parsed.                                                                                         | Changes with CHF-22 (ready): the texts and the location. The file that is no zip is reported at the index stage.                                                                                                                                                                                                                      |
| CH-QSTART-04                             | A `.mlapp` that is no zip container, in the report of `scmd quickstart`.                                                                                         | Changes with CHF-45 (ready): it has no classification, is not counted as an app, and its `mat.parse_error` is printed.                                                                                                                                                                                                                |
| CH-QSTART-06                             | An app without read permission.                                                                                                                                  | Changes with CHF-45 (ready): the `OSError` of `classify` becomes the guard's "cannot be read", as for a `.m` file.                                                                                                                                                                                                                    |

No scenario has an app in a class folder or a private folder, an app whose name is no identifier, or a container over a limit. Unit tests in `tests/test_mlapp_file_type.py` cover the first three: the table of names above, and `classify` and `parse` on small containers made in the test. The limits are tested in `container`; here two tests show that any `ContainerError` becomes the warning of the table, one for `classify` and one for `parse`.
