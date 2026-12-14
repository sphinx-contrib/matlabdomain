# `filetypes.mlapp`

## Purpose

The `.mlapp` **file type**: App Designer apps. It declares an **object type** of its own, `application`, and reads an app's **help text** from two metadata parts of the file, which is a zip container.

It is the second file type and the proof that a file type is an add (ADR 0003, decision 18): its objects are `model.FileObject` values, which the core's file documenter renders, so it has a project part and no page part. It hides the layout of an `.mlapp` file; no other module knows a part's name.

## Layer and imports

Layer 5.

- Imports: `filetype`, `model`, `naming`, `container`; also only the standard library.
- Imports no Sphinx and no docutils, and nothing of another file type.
- Called by: `file_type_list`, which makes the one instance; `index` and `objects`, only through the guarded calls of `filetype`.
- Calls at run time: nothing it does not import. It never calls up.

## Public interface

```python
APPLICATION: ObjectType
```

The object type of an app. No other module types its words in.

| `name`        | `object_class`     | `label`     | `role` | `section` | `noun` | `plural` | `index_text`             | `parentheses` |
| ------------- | ------------------ | ----------- | ------ | --------- | ------ | -------- | ------------------------ | ------------- |
| `application` | `model.FileObject` | application | `app`  | Apps      | app    | apps     | `%s (application in %s)` | no            |

So the core derives `mat:application`, `mat:autoapplication` and `:mat:app:` from it, and a signature and a link text without `()`.

```python
class MlappFileType(FileType):
    extensions = (".mlapp",)
    object_types = (APPLICATION,)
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

An app has no **members**. `member_separator` is `.` because the contract wants one; no reference to an app goes on after the file.

**`classify`** opens the file as a zip container and reads no part: `container.read_parts(file.path, ())`.

- A zip container within the limits is an app: `Classified(object_type=APPLICATION)`, with `listed` true, `folder_help` false and `help_only` false. Every app is shown in folder listings and on **API pages**; whether an app without help text is shown is the documenter's `:undoc-members:` rule, as for any object.
- A file that `container` refuses (`ContainerError`) is not an app: `Classified(object_type=None)` with one `mat.parse_error`.
- A file that cannot be opened is an `OSError`, which is not caught here; the guard of `filetype` reports it as "cannot be read".

On `big-update` every `.mlapp` file was an app without being opened, so `scmd quickstart` counted a file that is no zip container as an app and said nothing (CHF-45, ready).

**`name`** gives the app its **MATLAB name** by MATLAB's rules for an app, not by those of a `.m` file (FT1-R8, ready). It reads no file. With `stem` the file's name without `.mlapp` and `in_class_folder` true when the file's own folder is a **class folder**:

- `matlab_name`: `naming.matlab_name(file.placement, stem, version, is_class=in_class_folder)`.
- `callable`: that name is not `None`. `not_callable_reason`: `naming.not_callable_reason(...)` with the same arguments, or `""`.
- `class_member`: always false. An app is never a method of the class of its class folder.
- `warnings`: one `mat.not_callable` for an app that is not **callable**, unless `file.placement.private` is true.

| The app's folder                                     | MATLAB name                                                |
| ---------------------------------------------------- | ---------------------------------------------------------- |
| a **plain folder**: `apps/Viewer.mlapp`              | `Viewer`                                                   |
| a **namespace folder**: `+pkg/App.mlapp`             | `pkg.App`                                                  |
| a **private folder**: `tools/private/Dialog.mlapp`   | `Dialog`, seen from `tools/`                               |
| a class folder of its own name: `@Panel/Panel.mlapp` | `Panel`                                                    |
| another class folder: `@Cls/Panel.mlapp`             | none: `a class in @Cls must be named Cls`                  |
| a stem that is no identifier: `My App.mlapp`         | none: `its name 'My App' is not a valid MATLAB identifier` |

On `big-update` the core named every file by the `.m` rule for a function file, so `@Cls/Panel.mlapp` was `Cls.Panel`, the name of a method, though nothing made it one. Outside class folders the names are the same as there. MATLAB R2026b finds an app in each of the first four rows (`which`, also from a function of the folder above for the private folder) and finds no `Cls.Panel`.

**`parse`** reads the parts `metadata/appMetadata.xml` and `metadata/coreProperties.xml`, in this order, with `container.read_parts`, and the text of the `description` element of each with `container.xml_texts`. It returns `ParsedFile` with one `FileObject`:

- `object_type`: `APPLICATION`.
- `help_text`: the description of `coreProperties.xml` (the app's summary), then the description of `appMetadata.xml` (its description), with one empty line between them. A text that is empty is left out; both empty gives `""`. The texts are not stripped, and control characters stay in them: `help_text` removes those for every file type (CHF-26, ready).
- `help_line` and `line`: `None`. The text is not on lines of the file.
- `key` `""` and no members.

No other part is read: `matlab/document.xml`, which holds a copy of the app's code, may be missing. A `ContainerError` from either call gives `ParsedFile(APPLICATION.empty(), ...)` with one `mat.parse_error`; the first problem found is the one reported.

`settings`, the encoding and the classification do not change what `classify` and `parse` read.

## Invariants

- The module names no other file type and no extension but `.mlapp`.
- The file type keeps no state: the same file content and arguments give the same result.
- `classify`, `name` and `parse` raise no `ContainerError`. The only exception a file can cause is the `OSError` of a file that cannot be opened or read, which the guard catches.
- `classify` reads no part of the container. `parse` reads exactly the two metadata parts, each at most `container.Limits().part_bytes` long.
- The object of `parse` is a `FileObject` with the object type `APPLICATION`, no members, no `line` and no `help_line`.
- Every result has at most one warning, and each warning has the file's path and no line.
- `name` gives `matlab_name` `None` exactly when `callable` is false and `not_callable_reason` is not empty.
- Nothing here is recursive.

## Errors and warnings

The module raises nothing of its own.

Warnings, returned as data. `<reference>` is the file's **path reference**, `<reason>` is `ContainerError.reason`.

| Returned by | Condition                                | Subtype            | Message                                                                                                         | Location |
| ----------- | ---------------------------------------- | ------------------ | --------------------------------------------------------------------------------------------------------------- | -------- |
| `classify`  | `container` refuses the file             | `mat.parse_error`  | `<reference> <reason>; it is left out of folder listings and API pages.`                                        | the file |
| `parse`     | `container` refuses a metadata part      | `mat.parse_error`  | `<reference> <reason>; it is documented without content.`                                                       | the file |
| `name`      | not callable, not below a private folder | `mat.not_callable` | `<reference> is not callable in MATLAB <version> (<reason of naming>); it is documented by its path reference.` | the file |

The reasons are `container`'s, for example:

| File                             | Message                                                                                                                                    |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| not a zip file, or empty         | `broken/NotZip.mlapp is not a zip container; it is left out of folder listings and API pages.`                                             |
| a zip without the metadata parts | `broken/NoMetadata.mlapp has no part metadata/appMetadata.xml; it is documented without content.`                                          |
| a metadata part that is not XML  | `broken/BadXml.mlapp has invalid XML in metadata/appMetadata.xml (no element found: line 1, column 29); it is documented without content.` |

On `big-update` these read `cannot be parsed (BadZipFile: File is not a zip file)`, `(KeyError: "There is no item named ...")` and `(ContainerFileError: ...)`, and had no location. With CHF-22 (ready) they are in words and name the file.

Where each is reported follows the stage: a warning of `classify` and of `name` at `builder-inited` in every build, a warning of `parse` once when a page renders the app.

## Scenarios

| Scenario                                              | What it shows of this module                                                                                                                                     | Status                                                                                                                                                                                                                      |
| ----------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-FTYPE-01                                           | An app by path reference and by MATLAB name: help text is the summary, then the description; the inventory item is `mat:application`; the signature has no `()`. | Changes with CHF-12 (ready): `:mat:func:` to an app shows `Application`, not `Application()`, because `APPLICATION.parentheses` is false.                                                                                   |
| CH-FTYPE-02                                           | Apps in folder listings: `listed` is true for every app; an app whose two descriptions are empty has no help text.                                               | As pinned.                                                                                                                                                                                                                  |
| CH-FTYPE-03                                           | `thing.m` and `thing.mlapp` both have the MATLAB name `thing`.                                                                                                   | Changes with FT1-R8 and FT1-R10 (ready): the name stays shared, `mat:autofunction:: thing` finds the function and `mat:autoapplication:: thing` the app (`resolution`), and the folder listing shows both.                  |
| CH-FTYPE-04                                           | An app given to `mat:autofunction` and `mat:autoclass`, a function given to `mat:autoapplication`.                                                               | Changes with FT1-R8 (ready): the classification is `application`, and a directive of another object type warns (`documenters`).                                                                                             |
| CH-FTYPE-05                                           | Five malformed files. The file without `matlab/document.xml` gives no warning.                                                                                   | Changes with CHF-22 and CHF-45 (ready): the texts of the table above, each with the file as location. The file that is no zip and the empty file have no classification: the warning comes from `classify`, in every build. |
| CH-FTYPE-06                                           | `+pkg/App.mlapp` is `pkg.App`, `plain/App.mlapp` is `App`.                                                                                                       | As pinned.                                                                                                                                                                                                                  |
| CH-NAMES-08, CH-FAULT-01, CH-ANCHORS-01, CH-APIDOC-01 | An app at the project root among `.m` files: its name, anchor and API page section come from `name` and `APPLICATION`.                                           | As pinned.                                                                                                                                                                                                                  |
| CH-APICHECK-04                                        | A file that is no zip and one with broken XML are counted as not parsed.                                                                                         | Changes with CHF-22 (ready): the texts and the location. The file that is no zip is reported at the index stage.                                                                                                            |
| CH-QSTART-04                                          | A `.mlapp` that is no zip container, in the report of `scmd quickstart`.                                                                                         | Changes with CHF-45 (ready): it has no classification, is not counted as an app, and its `mat.parse_error` is printed.                                                                                                      |
| CH-QSTART-06                                          | An app without read permission.                                                                                                                                  | Changes with CHF-45 (ready): the `OSError` of `classify` becomes the guard's "cannot be read", as for a `.m` file.                                                                                                          |

No scenario has an app in a class folder or a private folder, an app whose name is no identifier, or a container over a limit. Unit tests cover the first three: the table of names above, and `classify` and `parse` on small containers made in the test. The limits are tested in `container`; here one test shows that any `ContainerError` becomes the warning of the table.
