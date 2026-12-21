"""``file_text``: the tables and invariants of its spec, ``file_text.md``."""

import codecs
import random
import re
import sys
from dataclasses import replace

import pytest

from sphinxcontrib.matlab.file_text import Decoded, decode

# The fallback of this system: MATLAB reads a file that is not UTF-8 in the
# ANSI code page on Windows and as ISO-8859-1 elsewhere. The rows use bytes
# that the two read alike, except the row "fallback-of-the-system".
FALLBACK = "Windows ANSI" if sys.platform == "win32" else "ISO-8859-1"
# The byte 0x80 in that fallback: the ANSI code page of the Windows runners is
# cp1252.
FALLBACK_80 = "\u20ac" if sys.platform == "win32" else "\x80"

UTF8 = codecs.BOM_UTF8
UTF16LE = codecs.BOM_UTF16_LE
UTF16BE = codecs.BOM_UTF16_BE
UTF32LE = codecs.BOM_UTF32_LE
UTF32BE = codecs.BOM_UTF32_BE
BAD_START = "invalid start byte"
BAD_CONTINUATION = "invalid continuation byte"
ASCII_RANGE = "ordinal not in range(128)"

# Each row: the bytes, the configured encoding, and the result.
DECODES = [
    # Clean.
    ("utf-8", b"caf\xc3\xa9\r\nx\x00", None, Decoded("café\r\nx\x00", "UTF-8")),
    ("empty", b"", None, Decoded("", "UTF-8")),
    ("mark-utf-8", UTF8 + b"x = 1", None, Decoded("x = 1", "UTF-8")),
    (
        "mark-utf-16-le",
        UTF16LE + "é\n".encode("utf-16-le"),
        None,
        Decoded("é\n", "UTF-16-LE"),
    ),
    (
        "mark-utf-16-be",
        UTF16BE + "é\n".encode("utf-16-be"),
        None,
        Decoded("é\n", "UTF-16-BE"),
    ),
    (
        "mark-utf-32-le",
        UTF32LE + "é".encode("utf-32-le"),
        None,
        Decoded("é", "UTF-32-LE"),
    ),
    (
        "mark-utf-32-be",
        UTF32BE + "é".encode("utf-32-be"),
        None,
        Decoded("é", "UTF-32-BE"),
    ),
    ("mark-only", UTF16LE, None, Decoded("", "UTF-16-LE")),
    ("two-marks", UTF8 + UTF8 + b"x", None, Decoded("x", "UTF-8")),
    ("three-marks", UTF8 * 3 + b"x", None, Decoded("﻿x", "UTF-8")),
    (
        "utf-16-without-mark",
        "ab".encode("utf-16-le"),
        None,
        Decoded("a\x00b\x00", "UTF-8"),
    ),
    (
        "mark-wins",
        UTF16BE + "x".encode("utf-16-be"),
        "latin-1",
        Decoded("x", "UTF-16-BE"),
    ),
    ("configured-utf8", b"x", "utf8", Decoded("x", "UTF-8")),
    ("configured-UTF_8", b"x", "UTF_8", Decoded("x", "UTF-8")),
    ("configured-latin-1", b"caf\xe9", "latin-1", Decoded("café", "ISO8859-1")),
    ("configured-cp1252", b"\x80", "cp1252", Decoded("€", "CP1252")),
    # UTF-8 read as latin-1 is clean mojibake, without a warning.
    ("mojibake", b"caf\xc3\xa9", "latin-1", Decoded("cafÃ©", "ISO8859-1")),
    # Fallback.
    (
        "latin-1",
        b"caf\xe9\n",
        None,
        Decoded("café\n", "UTF-8", FALLBACK, line=1, reason=BAD_CONTINUATION),
    ),
    (
        "utf-8-with-one-latin-1-byte",
        b"caf\xc3\xa9\n\xe9t\xe9",
        None,
        Decoded("cafÃ©\nété", "UTF-8", FALLBACK, line=2, reason=BAD_CONTINUATION),
    ),
    (
        "cr-line-ends",
        b"a\rb\rc\rd\r\xff",
        None,
        Decoded("a\rb\rc\rd\rÿ", "UTF-8", FALLBACK, line=5, reason=BAD_START),
    ),
    (
        "crlf-line-ends",
        b"a\r\nb\r\n\r\xff",
        None,
        Decoded("a\r\nb\r\n\rÿ", "UTF-8", FALLBACK, line=4, reason=BAD_START),
    ),
    (
        "truncated",
        b"a\n\n\xc3",
        None,
        Decoded("a\n\nÃ", "UTF-8", FALLBACK, line=3, reason="unexpected end of data"),
    ),
    # Replaced.
    (
        "mark-before-a-bad-byte",
        UTF8 + b"x\n\xff\n",
        None,
        Decoded("x\n\ufffd\n", "UTF-8", replaced=True, line=2, reason=BAD_START),
    ),
    (
        "configured-utf-8",
        b"x\n\xff",
        "utf-8",
        Decoded("x\n\ufffd", "UTF-8", replaced=True, line=2, reason=BAD_START),
    ),
    (
        "configured-ascii",
        b"\r\n\xe9",
        "ascii",
        Decoded(
            "\r\n\ufffd",
            "ASCII",
            replaced=True,
            line=2,
            reason="ordinal not in range(128)",
        ),
    ),
    (
        "mark-utf-16-odd",
        UTF16LE + b"a\x00\n\x00b",
        None,
        Decoded(
            "a\n\ufffd", "UTF-16-LE", replaced=True, line=2, reason="truncated data"
        ),
    ),
    # idna takes no error handler: every byte is U+FFFD.
    (
        "configured-idna",
        b"a\n\xff",
        "idna",
        Decoded("\ufffd" * 3, "IDNA", replaced=True, line=2, reason=ASCII_RANGE),
    ),
    # A plain UnicodeError before Python 3.13: no position, so line 1. The
    # reason is Python's own words, which differ between versions.
    (
        "configured-idna-no-round-trip",
        b"xn--abc-",
        "idna",
        Decoded("\ufffd" * 8, "IDNA", replaced=True, line=1, reason="IDNA does not"),
    ),
    (
        "configured-punycode",
        b"abc-9999999",
        "punycode",
        Decoded("abc", "PUNYCODE", replaced=True, line=1, reason="incomplete pun"),
    ),
    # The system's fallback: cp1252 on Windows, ISO-8859-1 elsewhere.
    (
        "fallback-of-the-system",
        b"x\n\x80",
        None,
        Decoded("x\n" + FALLBACK_80, "UTF-8", FALLBACK, line=2, reason=BAD_START),
    ),
]


@pytest.mark.parametrize(
    ("data", "encoding", "expected"),
    [pytest.param(*row[1:], id=row[0]) for row in DECODES],
)
def test_the_bytes_of_a_file_are_decoded(data, encoding, expected):
    result = decode(data, encoding)
    # The rows hold a part of the reason: Python words some differently by
    # version.
    assert replace(result, reason="") == replace(expected, reason="")
    assert expected.reason in result.reason
    assert (result.reason == "") == (expected.reason == "")


@pytest.mark.parametrize(
    ("data", "encoding", "message"),
    [
        pytest.param(b"x", "bogus", "unknown encoding: bogus", id="unknown"),
        pytest.param(b"x", "", "unknown encoding: ", id="empty"),
        pytest.param(b"x", "rot13", "'rot13' is not a text encoding", id="not-text"),
        pytest.param(UTF8 + b"x", "bogus", "unknown encoding: bogus", id="with-a-mark"),
    ],
)
def test_an_encoding_python_does_not_know_is_refused(data, encoding, message):
    with pytest.raises(LookupError, match=re.escape(message)):
        decode(data, encoding)


ENCODINGS = [
    None,
    "utf-8",
    "latin-1",
    "cp1252",
    "ascii",
    "utf-16-le",
    "shift_jis",
    "utf-7",
]


@pytest.mark.parametrize("seed", range(20))
def test_the_invariants_over_random_bytes(seed):
    rng = random.Random(seed)
    marks = [b"", UTF8, UTF16LE, UTF16BE, UTF32LE, UTF32BE]
    for _ in range(200):
        data = rng.choice(marks) + rng.randbytes(rng.randint(0, 12))
        encoding = rng.choice(ENCODINGS)
        result = decode(data, encoding)
        assert not (result.fallback and result.replaced)
        assert (result.line is not None) == bool(result.fallback or result.replaced)
        assert (result.reason != "") == (result.line is not None)
        if encoding is not None or any(map(data.startswith, marks[1:])):
            assert result.fallback is None
        # One spelling for one codec.
        assert result.encoding == result.encoding.upper()
