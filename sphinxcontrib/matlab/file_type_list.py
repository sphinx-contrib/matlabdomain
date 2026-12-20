"""``file_type_list``: the one list of the file types the package ships.

It is the only module that imports a file type, so adding a file type is its
own modules and one line here (ADR 0003). ``setup()`` and the ``scmd`` tools
take their file types from this list. It needs no Sphinx.
"""

from sphinxcontrib.matlab.filetype import FileTypes
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.filetypes.mlapp import MlappFileType


def file_types() -> FileTypes:
    """Return the file types the package ships, each a new instance.

    A test or another extension that wants other file types builds its own
    `FileTypes` and passes it to ``extension.setup_with``.

    Returns
    -------
    FileTypes
        A new value on every call: ``.m``, then ``.mlapp``. Nothing is kept in
        the module.
    """
    return FileTypes([MFileType(), MlappFileType()])
