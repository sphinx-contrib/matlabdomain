"""``extension``: where everything is put together for Sphinx.

`setup_with` takes the file types, registers the config table and connects
every callback. It is the only module that knows all the modules Sphinx calls,
and it holds no behaviour of its own: each thing it registers is made by the
module that owns it. It hides the order in which Sphinx must be told things,
and it is where a file type that does not fit is refused.

Until the page modules arrive, it registers the config table and the domain
and connects their callbacks.
"""

from sphinx.application import Sphinx
from sphinx.errors import ExtensionError

from sphinxcontrib.matlab import config, domain, file_type_list, package_version
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes

_PREFIX = "sphinxcontrib.matlab: "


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
    app.add_domain(domain.domain_class(file_types))
    config_inited, builder_inited = config.checks(file_types)
    app.connect("config-inited", config_inited)
    app.connect("builder-inited", builder_inited)
    app.connect("builder-inited", domain.index_stage)
    app.connect("env-get-outdated", domain.outdated)
    app.connect("env-updated", domain.updated)
    app.connect("warn-missing-reference", domain.excluded_target)
    return {
        "version": package_version.version(),
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
