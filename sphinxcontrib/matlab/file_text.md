# `file_text`

## Purpose

Turns the bytes of a **project** file into text the way MATLAB reads the file. A byte-order mark decides the encoding first. Without one, bytes that are valid UTF-8 are UTF-8, and any others are read in a fallback encoding. The `.m` file type calls it for the text of a `.m` file, and `sidecars` for the text of a **sidecar doc**.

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
def decode(data: bytes, fallback_encoding: str | None = None) -> Decoded: ...
```

`decode` returns the text of `data` in a `Decoded`, which also says how the text was decoded: clean, by the default fallback, or with bytes replaced. It raises only `LookupError`, for a `fallback_encoding` that is not a text codec.

`fallback_encoding` is the configured encoding of the project files that are not valid UTF-8 (`matlab_src_fallback_encoding`); `None` means that none is configured. The steps:

1. A byte-order mark at the start decides the encoding, whatever `fallback_encoding` is, and is removed. The marks are tested in this order: UTF-32 LE, UTF-32 BE, UTF-8, UTF-16 LE, UTF-16 BE.
2. Without a mark, bytes that are valid UTF-8 are read as UTF-8, whatever `fallback_encoding` is. So a project whose files are partly UTF-8 and partly another encoding is read right with that other encoding configured.
3. Any other file is read in `fallback_encoding` as a whole, also one that mixes UTF-8 and another encoding.
4. With `None`, the default fallback reads it: ISO-8859-1, or on Windows the system's ANSI code page (`mbcs`).

A byte that the encoding of the mark or `fallback_encoding` cannot decode becomes U+FFFD. `idna` takes no error handler, and `punycode` refuses some bytes even with one; then every byte becomes U+FFFD. The default fallback decodes every byte.

One U+FEFF at the start of the decoded text is removed too, so a file that starts with two UTF-8 marks loses both. Line ends and NUL characters stay as they are.

**Why ISO-8859-1.** On Windows, MATLAB reads a file that is not valid UTF-8 in the ANSI code page (`tests/matlab_runs/windows-R2026b.md`, section 1). On Linux it guesses from the bytes, by a rule that is not known: it read ordinary sentences as ISO-8859-1, and lines of a few bytes with a curly quote or a dash as windows-1252 (`tests/matlab_runs/linux-R2026b.md`, section 1). No single codec does that. The default is the one MATLAB mostly uses, and the same for every file. A file saved as windows-1252 that has curly quotes or dashes so gets control characters (U+0080 to U+009F) in their place on Linux, and looks right on Windows; with `cp1252` configured it is right on both.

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
- `encoding`: a label, for a message. It is `UTF-8`, `UTF-16-LE`, `UTF-16-BE`, `UTF-32-LE` or `UTF-32-BE` for a mark, and for a file that `fallback_encoding` read the name Python knows the codec by, in upper case (`codecs.lookup(fallback_encoding).name.upper()`): `utf8` and `UTF_8` both give `UTF-8`, and `latin-1` gives `ISO8859-1`. Otherwise it is `UTF-8`.
- `fallback`: the label of the default fallback when step 4 ran, `ISO-8859-1` or `Windows ANSI`; else `None`.
- `replaced`: the text holds U+FFFD where bytes could not be decoded.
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

- `decode` raises nothing for any `data` when `fallback_encoding` is `None` or names a text codec.
- `text` never starts with the byte-order mark that chose the encoding.
- A mark, and valid UTF-8, win over `fallback_encoding`: such bytes decode the same with any `fallback_encoding`.
- `fallback` is never set when `fallback_encoding` is given or a mark was found.
- `fallback` and `replaced` are never both set, and `line` is set exactly when one of them is.
- `encoding` has one spelling for one codec, whatever spelling the caller gave.
- Bytes that are valid in the encoding that reads them decode clean, also when the text is not what the author meant: `latin-1` reads any byte.
- The result depends on `data`, `fallback_encoding` and, for the default fallback alone, the operating system. Nothing is kept between calls.

## Errors and warnings

| Condition                                                                                                                      | Type          | Message      |
| ------------------------------------------------------------------------------------------------------------------------------ | ------------- | ------------ |
| `fallback_encoding` is not the name of a text codec Python knows; checked before anything is decoded, also when it is not used | `LookupError` | Python's own |

A build does not get there: `config` refuses such a `matlab_src_fallback_encoding` with a `ConfigError` that names the setting.

This module gives no warning. The caller words `mat.encoding` from `Decoded`, with the file's path and `line` as the location. The `.m` file type's two texts need every field:

| Outcome  | Message                                                                                                    |
| -------- | ---------------------------------------------------------------------------------------------------------- |
| fallback | `<reference> is not valid UTF-8 (line <line>: <reason>); decoded as <fallback>, which MATLAB mostly uses.` |
| replaced | `<reference> is not valid <encoding> (line <line>: <reason>); undecodable bytes are shown as U+FFFD.`      |

`encoding` is a label with one spelling, so both texts say `UTF-8` for UTF-8 (CHF-27). A file that `fallback_encoding` reads clean gets no warning: the project said what it is. So the first text is given only for the default fallback, and what it says of MATLAB holds.

## Scenarios

| Scenario       | What it shows of this module                                                                                                                                                                                                                                                                          | Status                                                                                       |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| CH-FAULT-04    | The seven byte forms. Latin-1, and UTF-8 with one latin-1 byte: fallback, line 2. UTF-8, UTF-16 LE and UTF-16 BE with a mark: clean. UTF-16 without a mark: clean as UTF-8, with NUL characters in the text, which the `.m` file type reports. A UTF-8 mark before an invalid byte: replaced, line 2. | Changes with CHF-27 (ready): the replaced case reports the encoding as `UTF-8`, not `utf-8`. |
| CH-CONFIG-11   | No configured fallback: a latin-1 file takes the default fallback and a UTF-8 file is clean. `latin-1` configured: both are clean, and both read right.                                                                                                                                               | Changes with CHF-06 (done): the UTF-8 file no longer reads as mojibake.                      |
| CH-CLASSIFY-06 | `line` counts CR, CRLF and LF alike: the bad byte of a file with CR line ends is on line 5.                                                                                                                                                                                                           | As pinned.                                                                                   |
| CH-CLASSIFY-01 | A mark is removed, so the first line of code is seen behind it.                                                                                                                                                                                                                                       | As pinned.                                                                                   |

No scenario covers UTF-32 marks, a configured fallback that fails, the label of a configured fallback, `LookupError`, or the fallback on Windows (the snapshots hide its name). A unit-test table of bytes and encodings covers them. Its row with the byte 0x80 expects the text of the system's fallback: `€` on Windows, whose runners use cp1252, and U+0080 elsewhere.
