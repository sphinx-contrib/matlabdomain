"""``container``: named parts of a zip container, and the XML texts in a part.

A file type whose files are zip containers with XML inside reads them through
here. Everything that is read is bounded, and every way a file can be
malformed reaches the caller as one `ContainerError` in words: no exception of
the zip and XML libraries leaves the module.
"""

import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

# The parser reads ASCII-compatible encodings and UTF-16 of either byte order;
# each form of the two declarations is a plain byte string.
_DECLARATIONS = tuple(
    declaration.encode(encoding)
    for declaration in ("<!DOCTYPE", "<!ENTITY")
    for encoding in ("ascii", "utf-16-le", "utf-16-be")
)

# The compression methods of a part that are read: the MATLAB containers
# deflate their parts.
_METHODS = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
_CHUNK_BYTES = 64 * 1024


@dataclass(frozen=True)
class Limits:
    """The most that is read.

    Attributes
    ----------
    file_bytes : int
        The size of the file: 1 GiB.
    entries : int
        The number of entries in the file: 100,000. A file with more is
        refused once its directory is read, which ``file_bytes`` bounds.
    part_bytes : int
        The size of one wanted part after decompression: 16 MiB.
    """

    file_bytes: int = 1024**3
    entries: int = 100_000
    part_bytes: int = 16 * 1024**2


class ContainerError(Exception):
    """A file that was opened but is not a container this module can read.

    Attributes
    ----------
    reason : str
        Words that complete a sentence that starts with the file, without a
        full stop: ``is not a zip container``. ``str(error)`` is ``reason``.
    part : str or None
        The name of the part the problem is in; `None` for the file as a
        whole.
    """

    reason: str
    part: str | None

    def __init__(self, reason: str, part: str | None = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.part = part


def read_parts(
    path: Path, wanted: Sequence[str], limits: Limits = Limits()
) -> dict[str, bytes]:
    """Return the bytes of each wanted part of the zip container at ``path``.

    No other part is read. The checks run in this order: the file's size,
    that it is a zip file, the number of entries, then each wanted part in
    the order given: that it is there, its declared size, its compression
    method (stored or deflate), its content.

    Parameters
    ----------
    path : Path
        The file.
    wanted : sequence of str
        The names of the parts to read; each must be there. Empty: the call
        only checks that the file is a zip container within the limits.
    limits : Limits
        The most that is read.

    Returns
    -------
    dict of str to bytes
        The bytes of each wanted part, by name.

    Raises
    ------
    ContainerError
        When the file is too large or is not a zip container, or a wanted
        part is missing, too large, neither stored nor deflated, or cannot be
        read.
    OSError
        When the operating system cannot find or open the file.
    """
    if path.stat().st_size > limits.file_bytes:
        raise ContainerError(f"is larger than {limits.file_bytes} bytes")
    with path.open("rb") as file:
        try:
            archive = zipfile.ZipFile(file)
        # zipfile raises more than BadZipFile for a damaged directory, such as
        # NotImplementedError and UnicodeDecodeError; the file is open, so
        # each is about the bytes.
        except Exception as error:
            raise ContainerError("is not a zip container") from error
        with archive:
            if len(archive.infolist()) > limits.entries:
                raise ContainerError(f"has more than {limits.entries} entries")
            return {name: _read_part(archive, name, limits) for name in wanted}


def _read_part(archive: zipfile.ZipFile, name: str, limits: Limits) -> bytes:
    """Return the bytes of one wanted part, within the limit of a part."""
    try:
        info = archive.getinfo(name)
    except KeyError:
        raise ContainerError(f"has no part {name}", name) from None
    # zipfile never returns more than the declared size: it cuts what it
    # decompresses there and then checks the checksum. So checking the declared
    # size bounds what is returned.
    if info.file_size > limits.part_bytes:
        raise ContainerError(
            f"has a part larger than {limits.part_bytes} bytes: {name}", name
        )
    # zipfile gives bz2 and lzma no bound on one step of decompression.
    if info.compress_type not in _METHODS:
        raise ContainerError(
            f"has a part that is neither stored nor deflated: {name}", name
        )
    chunks = []
    try:
        # Read in chunks: each step decompresses at most one chunk, where a
        # read of the whole part would decompress up to 2 GiB before the cut.
        with archive.open(info) as stream:
            while chunk := stream.read(_CHUNK_BYTES):
                chunks.append(chunk)
    # Damaged data, a wrong checksum or encryption: zipfile and zlib raise
    # BadZipFile, RuntimeError, NotImplementedError, EOFError, ValueError and
    # zlib.error.
    except Exception as error:
        raise ContainerError(f"has a part that cannot be read: {name}", name) from error
    return b"".join(chunks)


def xml_texts(data: bytes, tags: Sequence[str], part: str) -> dict[str, str]:
    """Return the text of the first child of the root element with each name.

    A name is compared without its XML namespace. The text is what stands
    directly inside the element, before its first child element; it is not
    stripped. XML with a DTD or an entity declaration is refused.

    Parameters
    ----------
    data : bytes
        The XML.
    tags : sequence of str
        The names of the children of the root element.
    part : str
        The part's name, for the words of a `ContainerError`.

    Returns
    -------
    dict of str to str
        The text of each name; ``""`` when the root has no such child.

    Raises
    ------
    ContainerError
        When the bytes hold a DTD or an entity declaration, are not
        well-formed XML, or name an encoding that cannot be used.
    """
    if any(declaration in data for declaration in _DECLARATIONS):
        raise ContainerError(f"has a DTD or entity declaration in {part}", part)
    try:
        root = ET.fromstring(data)
    # LookupError: the XML declaration names an unknown or non-text encoding;
    # ValueError: a multi-byte one (utf-7), or one that cannot decode (idna).
    except (ET.ParseError, LookupError, ValueError) as error:
        raise ContainerError(f"has invalid XML in {part} ({error})", part) from error
    texts: dict[str, str] = {}
    for child in root:
        texts.setdefault(child.tag.rpartition("}")[2], child.text or "")
    return {tag: texts.get(tag, "") for tag in tags}
