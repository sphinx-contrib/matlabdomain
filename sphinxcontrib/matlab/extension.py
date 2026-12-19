"""``extension``: where everything is put together for Sphinx.

`setup_with` takes the file types, registers the config table and connects
every callback. It is the only module that knows all the modules Sphinx calls,
and it holds no behaviour of its own: each thing it registers is made by the
module that owns it. It hides the order in which Sphinx must be told things,
and it is where a file type that does not fit is refused.

Until ``domain`` arrives, the index stage is a callback made here: it builds
the index of the project and reports its warnings, and keeps nothing.
"""

from collections.abc import Callable
from pathlib import Path

from sphinx.application import Sphinx
from sphinx.errors import ExtensionError

from sphinxcontrib.matlab import config, file_type_list, index, package_version
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes
from sphinxcontrib.matlab.reporting import warn_all

_PREFIX = "sphinxcontrib.matlab: "


def _index_stage(file_types: FileTypes) -> Callable[[Sphinx], None]:
    """Return the ``builder-inited`` callback of the index stage.

    It walks the project, classifies and names every file, and gives every
    warning of the index stage to `reporting`, once in every build.
    """

    def index_stage(app: Sphinx) -> None:
        settings = config.project_settings(app.config, Path(app.srcdir), file_types)
        warn_all(index.build(settings, file_types).warnings())

    return index_stage


def setup(app: Sphinx) -> dict[str, object]:
    """Set up the extension with the file types the package ships.

    Parameters
    ----------
    app : Sphinx
        The application.

    Returns
    -------
    dict
        The extension's metadata (see `setup_with`).
    """
    return setup_with(app, file_type_list.file_types())


def setup_with(app: Sphinx, file_types: FileTypes) -> dict[str, object]:
    """Register everything for one application, with the given file types.

    Nothing is kept in a module: the file types reach the callbacks through
    the functions that make them.

    Parameters
    ----------
    app : Sphinx
        The application.
    file_types : FileTypes
        The file types of the build, exactly.

    Returns
    -------
    dict
        ``version`` (the package's version), ``parallel_read_safe`` and
        ``parallel_write_safe``.

    Raises
    ------
    ExtensionError
        When the file types do not fit the package, before anything is
        registered. The message starts with ``sphinxcontrib.matlab: ``.
    """
    try:
        table = config.table(file_types)
    except FileTypeError as error:
        raise ExtensionError(f"{_PREFIX}{error}") from error
    app.setup_extension("sphinx.ext.autodoc")
    config.register(app.add_config_value, table)
    config_inited, builder_inited = config.checks(file_types)
    app.connect("config-inited", config_inited)
    app.connect("builder-inited", builder_inited)
    app.connect("builder-inited", _index_stage(file_types))
    return {
        "version": package_version.version(),
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
