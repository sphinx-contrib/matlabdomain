# `container`

## Purpose

Reads named parts of a zip container, and the text of XML elements in a part. A **file type** whose files are zip containers with XML inside calls it; `.mlapp` does.

**Project** files are trusted, but a file may be damaged or huge. So the module promises two things:

- Everything it reads is bounded.
- Every way a file can be malformed reaches the caller as one exception, `ContainerError`, that says what is wrong in words. No exception of the zip or XML library leaves the module.

## Layer and imports

Layer 2.

- Imports: none; also the standard library (`zipfile`, `xml`, `collections.abc`, `dataclasses`, `pathlib`).
- Imports no Sphinx and no docutils.
- Called by: `filetypes.mlapp`. Any other file type may call it.
- Calls at run time: nothing that is passed in.

## Public interface

A file type reads a container with `read_parts`, which returns the bytes of the parts it wants, and `xml_texts`, which returns the text of named elements in one of them. `Limits` bounds what `read_parts` reads. A malformed file raises `ContainerError`, and the file type words its warning from the error's `reason`. For example, `.mlapp` makes these calls:

```python
# classify: is it a zip container within the limits? Reads no part.
read_parts(path, ())

# parse: the description of each of the two metadata parts.
APP = "metadata/appMetadata.xml"
CORE = "metadata/coreProperties.xml"
parts = read_parts(path, [APP, CORE])
# {"description": "<the app's description>"}
app = xml_texts(parts[APP], ["description"], APP)
# {"description": "<the app's summary>"}
core = xml_texts(parts[CORE], ["description"], CORE)
```

If the file has no part `metadata/appMetadata.xml`, `read_parts` in `parse` raises `ContainerError` with `reason` `has no part metadata/appMetadata.xml`, and the warning reads `broken/NoMetadata.mlapp has no part metadata/appMetadata.xml; it is documented without content.`

```python
def read_parts(
    path: Path, wanted: Sequence[str], limits: Limits = Limits()
) -> dict[str, bytes]: ...
```

Opens the zip container at `path` and returns the bytes of each part named in `wanted`, by name. No other part is read. Every wanted part must be there. `wanted` may be empty: the call then only checks that the file is a zip container within the limits.

The checks run in this order; the first that fails raises:

1. the file's size;
2. that it is a zip file;
3. the number of entries;
4. each wanted part, in the order given: that it is there, its declared size, its compression method, its content.

A part is read only when it is stored or deflated, the methods of MATLAB's containers. The zip library bounds each step of deflate, but not of `bz2` or `lzma`. A part is read in chunks of 64 KiB, so one step decompresses at most one chunk, and the zip library returns no more than the declared size.

```python
def xml_texts(data: bytes, tags: Sequence[str], part: str) -> dict[str, str]: ...
```

Reads `data` as XML and returns, for each name in `tags`, the text of the first child of the root element that has that name; `""` when there is none.

- A name is compared without its XML namespace.
- The text is what stands directly inside the element, before its first child element. It is not stripped.
- `part` is the part's name, for the words of a `ContainerError`.

XML with a DTD or an entity declaration is refused: `<!DOCTYPE` or `<!ENTITY` anywhere in the bytes, as ASCII or as UTF-16 of either byte order.

```python
@dataclass(frozen=True)
class Limits:
    file_bytes: int = 1024**3
    entries: int = 100_000
    part_bytes: int = 16 * 1024**2
```

The most that `read_parts` reads:

- `file_bytes`: the size of the file. Default 1 GiB.
- `entries`: the number of entries in the file. Default 100,000. A file with more is refused once the zip library has read its directory; `file_bytes` bounds what that reads.
- `part_bytes`: the size of one wanted part after decompression. Default 16 MiB.

The parts a file type reads are a few kilobytes in real files.

```python
class ContainerError(Exception):
    reason: str
    part: str | None

    def __init__(self, reason: str, part: str | None = None) -> None: ...
```

A file that was opened but is not a container this module can read.

- `reason`: words that complete a sentence that starts with the file, without a full stop: `is not a zip container`. `str(error)` is `reason`. It holds no name of a Python exception or class. A caller writes its warning as `<reference> <reason>; ...`.
- `part`: the name of the part the problem is in, or `None` when it is in the file as a whole. `reason` names the part too.

## Invariants

- `read_parts` raises only `OSError`, for a file the operating system cannot find or open, and `ContainerError`. `xml_texts` raises only `ContainerError`.
- The result of `read_parts` has exactly the keys of `wanted`.
- No part is decompressed beyond its declared size or beyond one chunk of 64 KiB, no part larger than `limits.part_bytes` is returned, and no part that is not wanted is read.
- The result of `xml_texts` has exactly the keys of `tags`.
- The depth of the XML has no limit and costs no stack: a part nested 100,000 elements deep is read. Nothing here is recursive.
- The same bytes give the same result or the same `reason`. Nothing is kept between calls.
- The module names no file type and no extension.

## Errors and warnings

The module raises `ContainerError` and gives no warning. The file type that calls it catches `ContainerError` and returns a `model.ProjectWarning` with the file's path, worded from `reason`.

`<name>` is a part's name as it was given.

| Condition                                                                                                 | Raised by    | `reason`                                                 | `part`   |
| --------------------------------------------------------------------------------------------------------- | ------------ | -------------------------------------------------------- | -------- |
| the file is larger than `limits.file_bytes`                                                               | `read_parts` | `is larger than <file_bytes> bytes`                      | `None`   |
| the file is not a zip file, or its directory cannot be read; an empty file is not one                     | `read_parts` | `is not a zip container`                                 | `None`   |
| it has more than `limits.entries` entries                                                                 | `read_parts` | `has more than <entries> entries`                        | `None`   |
| a wanted part is missing                                                                                  | `read_parts` | `has no part <name>`                                     | `<name>` |
| a wanted part declares more than `limits.part_bytes` bytes                                                | `read_parts` | `has a part larger than <part_bytes> bytes: <name>`      | `<name>` |
| a wanted part is compressed with another method than stored or deflate (`bz2`, `lzma`, an unknown one)    | `read_parts` | `has a part that is neither stored nor deflated: <name>` | `<name>` |
| a wanted part cannot be decompressed: damaged data, a wrong checksum, more data than declared, encryption | `read_parts` | `has a part that cannot be read: <name>`                 | `<name>` |
| the bytes hold a DTD or an entity declaration                                                             | `xml_texts`  | `has a DTD or entity declaration in <part>`              | `<part>` |
| the bytes are not well-formed XML, or name an encoding that cannot be used                                | `xml_texts`  | `has invalid XML in <part> (<the XML parser's message>)` | `<part>` |

Once the file is open, the zip library and its decompressor raise many types for damaged bytes; each of them becomes a `ContainerError`.

`OSError` passes through `read_parts` unchanged when the file cannot be found or opened: a missing file, no read permission, a folder. The guard of `filetype` turns it into "cannot be read".

## Scenarios

| Scenario     | What it shows of this module                                                                                                                                                                | Status                                                                                                                                                                                                                                                                                                                    |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-FTYPE-01  | The two metadata parts of an app are read, and the text of the `description` element of each is its help text.                                                                              | As pinned.                                                                                                                                                                                                                                                                                                                |
| CH-FTYPE-05  | A file that is not a zip, an empty file, a zip without the wanted parts and a zip with broken XML each fail with their own reason; a zip that lacks only a part that is not wanted is read. | Changes with CHF-22 (ready): the warning has a location, and its words are `reason`: `is not a zip container`, `has no part metadata/appMetadata.xml`, `has invalid XML in metadata/appMetadata.xml (no element found: line 1, column 29)`, in place of `BadZipFile: ...`, `KeyError: ...` and `ContainerFileError: ...`. |
| CH-QSTART-04 | A `.mlapp` that is not a zip container.                                                                                                                                                     | Changes with CHF-45 (ready): the file is reported and not counted as an app. `read_parts` with no wanted part is the check a file type's `classify` can make; a file that cannot be opened is an `OSError`, so the two cases stay apart.                                                                                  |

No scenario covers the three limits, a refused compression method, a part that cannot be decompressed or holds more than it declares, a DTD, deep XML or an XML namespace. Unit tests do, with small `Limits` in place of large files; one checks with `tracemalloc` that a part of 64 MiB that declares 10 bytes is not decompressed whole.
