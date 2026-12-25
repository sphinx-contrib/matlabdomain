"""``file_text``: the text of a project file, decoded the way MATLAB reads it.

A byte-order mark decides first, then UTF-8 when the bytes are valid UTF-8,
then a fallback. It never fails on the bytes: what cannot be decoded is decoded
another way or replaced, and the result says which, where and why. The caller
words the warning.
"""

import codecs
import sys
from dataclasses import dataclass, replace

# The byte-order marks, in the order they are tested: a UTF-32 LE mark starts
# with the UTF-16 LE mark.
_MARKS = (
    (codecs.BOM_UTF32_LE, "utf-32-le", "UTF-32-LE"),
    (codecs.BOM_UTF32_BE, "utf-32-be", "UTF-32-BE"),
    (codecs.BOM_UTF8, "utf-8", "UTF-8"),
    (codecs.BOM_UTF16_LE, "utf-16-le", "UTF-16-LE"),
    (codecs.BOM_UTF16_BE, "utf-16-be", "UTF-16-BE"),
)

# The fallback when none is configured. MATLAB reads a file that is not UTF-8 in
# the ANSI code page on Windows (tests/matlab_runs/windows-R2026b.md, section 1)
# and mostly as ISO-8859-1 elsewhere (linux-R2026b.md, section 1).
_FALLBACK_CODEC, _FALLBACK = (
    ("mbcs", "Windows ANSI") if sys.platform == "win32" else ("latin-1", "ISO-8859-1")
)


@dataclass(frozen=True)
class Decoded:
    """The text of a file, and how it was decoded.

    Attributes
    ----------
    text : str
        The decoded text, without the byte-order mark.
    encoding : str
        A label, for a message, of the encoding of the mark, or of the
        configured fallback when it was used; else ``UTF-8``.
    fallback : str or None
        ``ISO-8859-1`` or ``Windows ANSI`` when the file was not UTF-8 and no
        fallback was configured, so that the default one decoded it; else
        `None`.
    replaced : bool
        Whether bytes that could not be decoded are U+FFFD in ``text``.
    line : int or None
        The line, from 1, of the first byte that ``encoding`` could not
        decode; `None` when it decoded everything.
    reason : str
        The decoder's words for that byte; empty when ``line`` is `None`.
    """

    text: str
    encoding: str
    fallback: str | None = None
    replaced: bool = False
    line: int | None = None
    reason: str = ""


def _line(text: str) -> int:
    """Return the number of the line that starts after ``text``.

    A line ends at LF, CRLF or a lone CR, as in MATLAB.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n").count("\n") + 1


def _unmarked(text: str) -> str:
    """Return ``text`` without one U+FEFF at its start."""
    return text.removeprefix("\ufeff")


def _text_codec(encoding: str) -> str:
    """Return the label of a text codec: the name Python knows it by.

    Raises
    ------
    LookupError
        When Python knows no codec of that name, or it is no text codec; in
        Python's words.
    """
    info = codecs.lookup(encoding)
    if not getattr(info, "_is_text_encoding", True):
        raise LookupError(
            f"{encoding!r} is not a text encoding; "
            "use codecs.decode() to handle arbitrary codecs"
        )
    return info.name.upper()


def _replaced(data: bytes, codec: str) -> str:
    """Return ``data`` decoded, with U+FFFD for bytes that cannot be decoded.

    ``idna`` takes no error handler, and ``punycode`` refuses some bytes even
    with one; then every byte is U+FFFD.
    """
    try:
        return data.decode(codec, "replace")
    except UnicodeError:
        return "\ufffd" * len(data)


def _prefix(data: bytes, codec: str) -> str:
    """Return the bytes before the first that failed, decoded.

    They decode alone with most codecs; ``punycode`` decodes a text as a
    whole, so for it they are decoded as `_replaced` does.
    """
    try:
        return data.decode(codec)
    except UnicodeError:
        return _replaced(data, codec)


def _decoded(data: bytes, codec: str, label: str) -> Decoded:
    """Return ``data`` decoded, with U+FFFD for each byte that cannot be."""
    try:
        return Decoded(_unmarked(data.decode(codec)), label)
    except UnicodeError as error:
        # idna and punycode raise a plain UnicodeError before Python 3.13: it
        # has no position, so the first byte counts as the one that failed,
        # and its first argument is the reason.
        positioned = isinstance(error, UnicodeDecodeError)
        start = error.start if positioned else 0
        return Decoded(
            _unmarked(_replaced(data, codec)),
            label,
            replaced=True,
            line=_line(_prefix(data[:start], codec)),
            reason=error.reason if positioned else str((*error.args, error)[0]),
        )


def decode(data: bytes, fallback_encoding: str | None = None) -> Decoded:
    """Decode the bytes of a project file.

    1. A byte-order mark decides the encoding, whatever ``fallback_encoding``
       is, and is removed.
    2. Without a mark, bytes that are valid UTF-8 are read as UTF-8.
    3. Any other bytes are read in ``fallback_encoding``; without one, in the
       default fallback, which decodes every byte.
    4. Each byte that the encoding of the mark or ``fallback_encoding`` cannot
       decode becomes U+FFFD.

    One U+FEFF at the start of the text is removed too.

    Parameters
    ----------
    data : bytes
        The file's bytes.
    fallback_encoding : str or None
        The configured encoding of the files that are not valid UTF-8; `None`
        when none is configured.

    Returns
    -------
    Decoded
        The text, and how it was decoded.

    Raises
    ------
    LookupError
        When ``fallback_encoding`` is not the name of a text codec Python
        knows; also when it is not used.
    """
    configured = "" if fallback_encoding is None else _text_codec(fallback_encoding)
    for mark, codec, label in _MARKS:
        if data.startswith(mark):
            return _decoded(data[len(mark) :], codec, label)
    decoded = _decoded(data, "utf-8", "UTF-8")
    if not decoded.replaced:
        return decoded
    if fallback_encoding is not None:
        return _decoded(data, fallback_encoding, configured)
    text = _unmarked(data.decode(_FALLBACK_CODEC, "replace"))
    return replace(decoded, text=text, fallback=_FALLBACK, replaced=False)
