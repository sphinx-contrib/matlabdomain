# `file_text`

## Purpose

Turns the bytes of a **project** file into text the way MATLAB reads the file. A byte-order mark decides the encoding first, then the configured encoding, then a fallback. The `.m` file type calls it for the text of a `.m` file, and `sidecars` for the text of a **sidecar doc**.

It never fails on the bytes. What cannot be decoded is decoded another way or replaced, and the result says which, where and why. The caller words the warning from that; this module words none.

It hides the decoding order and the names of the encodings.

## Layer and imports

Layer 2.

- Imports: none; also the standard library (`codecs`, `dataclasses`, `sys`).
- Imports no Sphinx and no docutils.
- Called by: `filetypes.m.file_type` (the text of a `.m` file), `sidecars` (the text of a **sidecar doc**). Any file type that reads text may call it.
- Calls at run time: nothing that is passed in.

## Public interface

```python
def decode(data: bytes, encoding: str | None = None) -> Decoded: ...
```

`decode` returns the text of `data` in a `Decoded`, which also says how the text was decoded: clean, by the fallback, or with bytes replaced. It raises only `LookupError`, for an `encoding` that is not a text codec.

`encoding` is the configured encoding of project files (`matlab_src_encoding`); `None` means that none is configured. The steps:

1. A byte-order mark at the start decides the encoding, whatever `encoding` is, and is removed. The marks are tested in this order: UTF-32 LE, UTF-32 BE, UTF-8, UTF-16 LE, UTF-16 BE.
2. Without a mark, `encoding` decodes the file; without `encoding`, UTF-8 does.
3. When that fails and the encoding came from a mark or from `encoding`, the same encoding decodes again and each byte that cannot be decoded becomes U+FFFD. `idna` takes no error handler, and `punycode` refuses some bytes even with one; then every byte becomes U+FFFD.
4. When that fails and nothing was configured and there was no mark, the fallback decodes the whole file: ISO-8859-1, or on Windows the system's ANSI code page (`mbcs`). This is what MATLAB does with a file that is not UTF-8. A file that mixes UTF-8 and another encoding is read in the fallback as a whole.

One U+FEFF at the start of the decoded text is removed too, so a file that starts with two UTF-8 marks loses both. Line ends and NUL characters stay as they are.

```python
@dataclass(frozen=True)
class Decoded:
    text: str
    encoding: str
    fallback: str | None = None
    replaced: bool = False
    line: int | None = None
    reason: str = ""
```

- `text`: the decoded text.
- `encoding`: a label, for a message, of the encoding of step 1 or 2. It is `UTF-8`, `UTF-16-LE`, `UTF-16-BE`, `UTF-32-LE` or `UTF-32-BE` for a mark, `UTF-8` when nothing is configured, and for a configured encoding the name Python knows the codec by, in upper case (`codecs.lookup(encoding).name.upper()`): `utf8` and `UTF_8` both give `UTF-8`, and `latin-1` gives `ISO8859-1`.
- `fallback`: the label of the fallback when step 4 ran, `ISO-8859-1` or `Windows ANSI`; else `None`.
- `replaced`: step 3 ran, so the text holds U+FFFD where bytes could not be decoded.
- `line`: the line, from 1, of the first byte that `encoding` could not decode; `None` when it decoded everything. A line ends at LF, CRLF or a lone CR, as in MATLAB.
- `reason`: the decoder's words for that first byte, such as `invalid continuation byte`; empty when `line` is `None`.

Before Python 3.13, `idna` and `punycode` fail with a plain `UnicodeError`, which has no position: `line` is then 1, and `reason` is the error's first argument (`IDNA does not round-trip`).

So there are three outcomes, told apart by `line`, `fallback` and `replaced`:

| Outcome  | `line` | `fallback` | `replaced` | Example                                                                                                                      |
| -------- | ------ | ---------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------- |
| clean    | `None` | `None`     | false      | `b"caf\xe9"` with `latin-1` configured: `"café"`, `encoding` is `ISO8859-1`.                                                 |
| fallback | set    | set        | false      | `b"caf\xe9\n"` with nothing configured: `"café\n"`, `line` 1, `reason` `invalid continuation byte`, `fallback` `ISO-8859-1`. |
| replaced | set    | `None`     | true       | A UTF-8 mark, then `b"x\n\xff\n"`: `"x\n\ufffd\n"`, `encoding` `UTF-8`, `line` 2, `reason` `invalid start byte`.             |

## Invariants

- `decode` raises nothing for any `data` when `encoding` is `None` or names a text codec.
- `text` never starts with the byte-order mark that chose the encoding.
- A mark wins over `encoding`: UTF-16 bytes with a mark decode the same with any `encoding`.
- `fallback` is never set when `encoding` is given or a mark was found.
- `fallback` and `replaced` are never both set, and `line` is set exactly when one of them is.
- `encoding` has one spelling for one codec, whatever spelling the caller gave.
- Bytes that are valid in the encoding of step 1 or 2 decode clean, also when the text is not what the author meant: a UTF-8 file read as `latin-1` is clean (CHF-06).
- The result depends on `data`, `encoding` and, for the fallback alone, the operating system. Nothing is kept between calls.

## Errors and warnings

| Condition                                                                                                             | Type          | Message      |
| --------------------------------------------------------------------------------------------------------------------- | ------------- | ------------ |
| `encoding` is not the name of a text codec Python knows; checked before anything is decoded, also when a mark decides | `LookupError` | Python's own |

A build does not get there: `config` refuses such a `matlab_src_encoding` with a `ConfigError` that names the setting.

This module gives no warning. The caller words `mat.encoding` from `Decoded`, with the file's path and `line` as the location. The `.m` file type's two texts need every field:

| Outcome  | Message                                                                                               |
| -------- | ----------------------------------------------------------------------------------------------------- |
| fallback | `<reference> is not valid UTF-8 (line <line>: <reason>); decoded as <fallback> like MATLAB.`          |
| replaced | `<reference> is not valid <encoding> (line <line>: <reason>); undecodable bytes are shown as U+FFFD.` |

`encoding` is a label with one spelling, so both texts say `UTF-8` for UTF-8 (CHF-27).

## Scenarios

| Scenario       | What it shows of this module                                                                                                                                                                                                                                                                          | Status                                                                                       |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| CH-FAULT-04    | The seven byte forms. Latin-1, and UTF-8 with one latin-1 byte: fallback, line 2. UTF-8, UTF-16 LE and UTF-16 BE with a mark: clean. UTF-16 without a mark: clean as UTF-8, with NUL characters in the text, which the `.m` file type reports. A UTF-8 mark before an invalid byte: replaced, line 2. | Changes with CHF-27 (ready): the replaced case reports the encoding as `UTF-8`, not `utf-8`. |
| CH-CONFIG-11   | No configured encoding: a latin-1 file takes the fallback and a UTF-8 file is clean. `latin-1` configured: both are clean, and the UTF-8 file reads as mojibake.                                                                                                                                      | Stays (CHF-06, wontfix).                                                                     |
| CH-CLASSIFY-06 | `line` counts CR, CRLF and LF alike: the bad byte of a file with CR line ends is on line 5.                                                                                                                                                                                                           | As pinned.                                                                                   |
| CH-CLASSIFY-01 | A mark is removed, so the first line of code is seen behind it.                                                                                                                                                                                                                                       | As pinned.                                                                                   |

No scenario covers UTF-32 marks, a configured encoding that fails without a mark, the label of a configured encoding, `LookupError`, or the fallback on Windows (the snapshots hide its name). A unit-test table of bytes and encodings covers them. Its row with the byte 0x80 expects the text of the system's fallback: `€` on Windows, whose runners use cp1252, and U+0080 elsewhere.
