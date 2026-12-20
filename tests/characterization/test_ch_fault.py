"""CH-FAULT: fault tolerance; one bad file never stops a build.

The scenarios copy ``projects/fault-files`` (a conf.py and one good function,
``ft_ok.m``) and write their bad files at run time, as bytes where the bytes
matter, so no malformed file is committed: ``.gitattributes`` would change
its line ends.
"""

import codecs
import re
from pathlib import Path

from characterization.charsnap import build, copy_project, scenario


def _fault_build(tmp_path: Path, files: dict[str, bytes], body: str) -> dict[str, str]:
    """Build ``fault-files`` with ``files`` and an index of ``body``, with ``-n``.

    The index documents ``ft_ok`` before ``body``. Return the page, the
    inventory and the warnings, for the snapshot.
    """
    page = f"Fault files\n===========\n\n.. mat:autofunction:: ft_ok\n\n{body}"
    source = copy_project("fault-files", tmp_path, files={**files, "index.rst": page})
    result = build(source, tmp_path, nitpicky=True)
    return {
        **result.pages(),
        "objects.inv.txt": result.inventory(),
        "warnings.txt": result.warnings(),
    }


@scenario(
    "CH-FAULT-03",
    fixture="fault-files",
    intent="an empty .m file (0 bytes) and one of blank lines only: "
    "mat.empty_code_file at the file, 'documented as a script', for each; "
    "mat:autofunction of the blank one says it cannot document a script and "
    "writes nothing, so the mat:func and mat:scpt roles to it find nothing",
    defects=("CHF-22", "CHF-25", "FT1-R8"),
)
def test_ch_fault_03_empty_file(tmp_path, snapshot):
    """Two empty files, documented and linked.

    ``ft_zero.m`` has no bytes, ``ft_blank.m`` spaces, a tab and LF lines.
    """
    files = {"ft_zero.m": b"", "ft_blank.m": b"\n  \n\t\n\n"}
    body = (
        ".. mat:autoscript:: ft_zero\n\n"
        ".. mat:autofunction:: ft_blank\n\n"
        "Links: :mat:scpt:`ft_zero`, :mat:func:`ft_blank`,\n"
        ":mat:scpt:`ft_blank.m`.\n"
    )
    snapshot(_fault_build(tmp_path, files, body))


def _function(name: str, help_text: str) -> str:
    return f"function y = {name}(x)\n% {help_text}\ny = x;\nend\n"


# Bytes 0xA0-0xFF only where the fallback decodes: ISO-8859-1 and Windows
# ANSI (cp1252) agree on them, so the snapshot is the same on Windows.
_ENCODED = {
    "ft_latin1.m": _function("ft_latin1", "FT_LATIN1 Café in latin-1.").encode(
        "latin-1"
    ),
    "ft_bom8.m": codecs.BOM_UTF8
    + _function("ft_bom8", "FT_BOM8 Café in UTF-8 with a BOM.").encode(),
    "ft_utf16le.m": codecs.BOM_UTF16_LE
    + _function("ft_utf16le", "FT_UTF16LE Café in UTF-16 LE.").encode("utf-16-le"),
    "ft_utf16be.m": codecs.BOM_UTF16_BE
    + _function("ft_utf16be", "FT_UTF16BE Café in UTF-16 BE.").encode("utf-16-be"),
    "ft_utf16raw.m": _function("ft_utf16raw", "FT_UTF16RAW no BOM.").encode(
        "utf-16-le"
    ),
    # UTF-8 "é" and a latin-1 "é" in one help line
    "ft_mixed.m": _function("ft_mixed", "FT_MIXED Café and caf@ in one file.")
    .encode()
    .replace(b"@", b"\xe9"),
    "ft_bombad.m": codecs.BOM_UTF8
    + _function("ft_bombad", "FT_BOMBAD Café then a bad @ byte.")
    .encode()
    .replace(b"@", b"\xe9"),
}


@scenario(
    "CH-FAULT-04",
    fixture="fault-files",
    intent="help text with 'Café' in seven byte forms: latin-1 and UTF-8 with "
    "a latin-1 byte give mat.encoding 'decoded as <fallback>' (the mixed one "
    "shows mojibake), BOM files (UTF-8, UTF-16 LE/BE) decode silently, "
    "UTF-16 without a BOM is mat.invalid_matlab (NUL bytes), a script that "
    "mat:autofunction cannot document, a UTF-8 BOM before an invalid byte is "
    "mat.encoding with U+FFFD",
    defects=("CHF-27", "FT1-R8"),
    note="the fallback is <fallback>: ISO-8859-1, or Windows ANSI on Windows",
)
def test_ch_fault_04_encodings(tmp_path, snapshot):
    """Seven functions written as bytes, each documented.

    Each has "Café" in its help and is documented with ``mat:autofunction``.
    """
    body = "".join(f".. mat:autofunction:: {name[:-2]}\n\n" for name in _ENCODED)
    files = _fault_build(tmp_path, _ENCODED, body)
    files["warnings.txt"] = re.sub(
        "decoded as (ISO-8859-1|Windows ANSI) ",
        "decoded as <fallback> ",
        files["warnings.txt"],
    )
    snapshot(files)
