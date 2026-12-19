"""``container``: the tables and invariants of its spec, ``container.md``."""

import io
import re
import struct
import tracemalloc
import zipfile
from pathlib import Path

import pytest

from sphinxcontrib.matlab.container import (
    ContainerError,
    Limits,
    read_parts,
    xml_texts,
)

APP = "metadata/appMetadata.xml"
CORE = "metadata/coreProperties.xml"


def zip_bytes(parts: dict[str, bytes], method: int = zipfile.ZIP_DEFLATED) -> bytes:
    """Return a zip container that holds ``parts``."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", method) as archive:
        for name, data in parts.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def patched(data: bytes, field: int, value: bytes) -> bytes:
    """Return ``data`` with a field of its first central directory header set.

    ``field`` is the offset in the header: 6 the version needed, 8 the flags,
    10 the method, 16 the checksum, 24 the size after decompression.
    """
    start = data.index(b"PK\x01\x02") + field
    return data[:start] + value + data[start + len(value) :]


def damaged(data: bytes) -> bytes:
    """Return ``data`` with the first byte of its first part's data changed."""
    name_length, extra_length = struct.unpack_from("<HH", data, 26)
    start = 30 + name_length + extra_length
    return data[:start] + bytes([data[start] ^ 0xFF]) + data[start + 1 :]


def file_of(tmp_path: Path, data: bytes) -> Path:
    """Return a file in ``tmp_path`` that holds ``data``."""
    path = tmp_path / "app.mlapp"
    path.write_bytes(data)
    return path


# --- read_parts -------------------------------------------------------------


def test_the_wanted_parts_are_read(tmp_path):
    parts = {APP: b"<a/>", CORE: b"<c/>", "other.bin": b"\x00" * 100}
    path = file_of(tmp_path, zip_bytes(parts))
    assert read_parts(path, [CORE, APP]) == {CORE: b"<c/>", APP: b"<a/>"}


@pytest.mark.parametrize(
    "data",
    [b"", b"<a>x</a>" * 50, bytes(range(256)) * 1000],
    ids=["empty", "small", "chunks"],
)
@pytest.mark.parametrize("method", [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
def test_a_stored_or_deflated_part_is_read(tmp_path, method, data):
    path = file_of(tmp_path, zip_bytes({APP: data}, method))
    assert read_parts(path, [APP]) == {APP: data}


def test_a_part_is_decompressed_in_chunks(tmp_path):
    # 64 MiB of zeros deflate to 64 KiB; the part declares 10 bytes. A read
    # of the whole part would decompress all of it before cutting at 10.
    buffer = io.BytesIO()
    with (
        zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive,
        archive.open(APP, "w") as stream,
    ):
        for _ in range(64):
            stream.write(bytes(1024**2))
    path = file_of(tmp_path, patched(buffer.getvalue(), 24, struct.pack("<I", 10)))
    tracemalloc.start()
    try:
        with pytest.raises(ContainerError, match="cannot be read"):
            read_parts(path, [APP])
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 4 * 1024**2


def test_no_wanted_part_only_checks_the_container(tmp_path):
    assert read_parts(file_of(tmp_path, zip_bytes({})), []) == {}
    # A zip that lacks only a part that is not wanted is read.
    assert read_parts(file_of(tmp_path, zip_bytes({APP: b"x"})), [APP]) == {APP: b"x"}


ZIP = zip_bytes({APP: b"<a>x</a>" * 10, CORE: b"<c/>"})

# Each row: the bytes of the file, the wanted parts, the limits, the reason and
# the part.
BZIP2 = zip_bytes({CORE: b"<c/>", APP: b"<a/>"}, zipfile.ZIP_BZIP2)
FAILURES = [
    (
        "larger-than-the-file-limit",
        ZIP,
        [APP],
        Limits(file_bytes=10),
        "is larger than 10 bytes",
        None,
    ),
    (
        "not-a-zip",
        b"<?xml version='1.0'?>",
        [APP],
        Limits(),
        "is not a zip container",
        None,
    ),
    ("empty", b"", [], Limits(), "is not a zip container", None),
    ("damaged-directory", ZIP[:-30], [], Limits(), "is not a zip container", None),
    (
        "zip-version-not-supported",
        patched(ZIP, 6, b"\xff\x00"),
        [],
        Limits(),
        "is not a zip container",
        None,
    ),
    ("more-entries", ZIP, [], Limits(entries=1), "has more than 1 entries", None),
    ("missing-part", ZIP, [CORE, "x.xml"], Limits(), "has no part x.xml", "x.xml"),
    (
        "larger-part",
        ZIP,
        [CORE, APP],
        Limits(part_bytes=79),
        f"has a part larger than 79 bytes: {APP}",
        APP,
    ),
    (
        "damaged-data",
        damaged(ZIP),
        [APP],
        Limits(),
        f"has a part that cannot be read: {APP}",
        APP,
    ),
    (
        "wrong-checksum",
        patched(ZIP, 16, b"\x00\x00\x00\x00"),
        [APP],
        Limits(),
        f"has a part that cannot be read: {APP}",
        APP,
    ),
    (
        "encrypted",
        patched(ZIP, 8, b"\x01\x00"),
        [APP],
        Limits(),
        f"has a part that cannot be read: {APP}",
        APP,
    ),
    (
        "bzip2",
        BZIP2,
        [APP],
        Limits(),
        f"has a part that is neither stored nor deflated: {APP}",
        APP,
    ),
    (
        "declared-size-smaller-than-the-data",
        patched(ZIP, 24, struct.pack("<I", 10)),
        [APP],
        Limits(),
        f"has a part that cannot be read: {APP}",
        APP,
    ),
    (
        "unknown-method",
        patched(ZIP, 10, b"\x63\x00"),
        [APP],
        Limits(),
        f"has a part that is neither stored nor deflated: {APP}",
        APP,
    ),
]


@pytest.mark.parametrize(
    ("data", "wanted", "limits", "reason", "part"),
    [pytest.param(*row[1:], id=row[0]) for row in FAILURES],
)
def test_a_file_that_is_not_a_readable_container_says_why(
    tmp_path, data, wanted, limits, reason, part
):
    with pytest.raises(ContainerError) as raised:
        read_parts(file_of(tmp_path, data), wanted, limits)
    assert (raised.value.reason, raised.value.part, str(raised.value)) == (
        reason,
        part,
        reason,
    )
    assert "Error" not in reason


def test_the_limits_are_reached_but_not_passed(tmp_path):
    path = file_of(tmp_path, ZIP)
    limits = Limits(file_bytes=len(ZIP), entries=2, part_bytes=80)
    assert read_parts(path, [APP, CORE], limits) == {
        APP: b"<a>x</a>" * 10,
        CORE: b"<c/>",
    }


def test_the_default_limits():
    assert Limits() == Limits(1024**3, 100_000, 16 * 1024**2)


def test_the_checks_run_in_their_order(tmp_path):
    path = file_of(tmp_path, ZIP)
    with pytest.raises(ContainerError, match=re.escape("has no part x.xml")):
        read_parts(path, ["x.xml", APP], Limits(part_bytes=1))
    with pytest.raises(ContainerError, match="more than 1 entries"):
        read_parts(path, ["x.xml"], Limits(entries=1))


@pytest.mark.parametrize("name", ["missing.mlapp", "folder"])
def test_a_file_the_system_cannot_open_passes_its_error(tmp_path, name):
    (tmp_path / "folder").mkdir()
    with pytest.raises(OSError):
        read_parts(tmp_path / name, [APP])


def test_an_error_reads_as_a_sentence_about_the_file():
    error = ContainerError("has no part x.xml", "x.xml")
    assert f"app.mlapp {error}; skipped." == "app.mlapp has no part x.xml; skipped."
    assert ContainerError("is not a zip container").part is None


# --- xml_texts --------------------------------------------------------------

METADATA = b"""<?xml version="1.0" encoding="UTF-8"?>
<appMetadata xmlns="http://schemas.mathworks.com/appDesigner/app/2017/appMetadata">
  <description> An app.
    Two lines. <b>bold</b> after</description>
  <summary>One line</summary>
  <summary>Second summary</summary>
  <empty/>
  <group><title>Nested title</title></group>
</appMetadata>"""


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        (["description"], {"description": " An app.\n    Two lines. "}),
        (["summary", "empty"], {"summary": "One line", "empty": ""}),
        (["title", "missing"], {"title": "", "missing": ""}),
        ([], {}),
    ],
)
def test_the_texts_of_the_children_of_the_root(tags, expected):
    assert xml_texts(METADATA, tags, APP) == expected


def test_a_name_with_a_prefix_is_compared_without_its_namespace():
    data = b'<x:root xmlns:x="urn:x"><x:a>1</x:a><a>2</a></x:root>'
    assert xml_texts(data, ["a"], APP) == {"a": "1"}


def test_utf_16_xml_is_read():
    data = '<?xml version="1.0" encoding="UTF-16"?><r><a>é</a></r>'.encode("utf-16")
    assert xml_texts(data, ["a"], APP) == {"a": "é"}


def test_deep_xml_is_read():
    depth = 100_000
    data = b"<r><a>t</a>" + b"<d>" * depth + b"</d>" * depth + b"</r>"
    assert xml_texts(data, ["a", "d"], APP) == {"a": "t", "d": ""}


DTD = "has a DTD or entity declaration in metadata/appMetadata.xml"


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        pytest.param(b'<!DOCTYPE r [<!ENTITY e "x">]><r>&e;</r>', DTD, id="dtd"),
        pytest.param(b"<r><a>x</a></r><!ENTITY e 'x'>", DTD, id="entity"),
        pytest.param("<!DOCTYPE r><r/>".encode("utf-16-le"), DTD, id="utf-16-le"),
        pytest.param("<!DOCTYPE r><r/>".encode("utf-16-be"), DTD, id="utf-16-be"),
        pytest.param(
            b"<r><a>x</a>",
            f"has invalid XML in {APP} (no element found: line 1, column 11)",
            id="unclosed",
        ),
        pytest.param(
            b"",
            f"has invalid XML in {APP} (no element found: line 1, column 0)",
            id="empty",
        ),
        pytest.param(
            b'<?xml version="1.0" encoding="bogus"?><r/>',
            f"has invalid XML in {APP} (unknown encoding: bogus)",
            id="unknown-encoding",
        ),
        pytest.param(
            b'<?xml version="1.0" encoding="utf-7"?><r/>',
            # The reason is pyexpat's, and its wording depends on the version.
            re.compile(
                rf"^has invalid XML in {re.escape(APP)} "
                r"\((multi-byte encodings are not supported"
                r"|encoding 'utf-7' is not supported)\)$"
            ),
            id="multi-byte-encoding",
        ),
    ],
)
def test_xml_that_cannot_be_read_says_why(data, reason):
    if isinstance(reason, str):
        reason = re.compile(f"^{re.escape(reason)}$")
    with pytest.raises(ContainerError, match=reason) as raised:
        xml_texts(data, ["a"], APP)
    assert raised.value.part == APP
