"""``extension``: where everything is put together for Sphinx.

`setup_with` takes the file types, registers the config table and connects
every callback. It is the only module that knows all the modules Sphinx calls,
and it holds no behaviour of its own: each thing it registers is made by the
module that owns it. It hides the order in which Sphinx must be told things,
and it is where a file type that does not fit is refused.

Until all the page modules arrive, the auto directives are those of the page
parts it is given.
"""

from collections.abc import Sequence
from typing import cast

from sphinx.application import Sphinx
from sphinx.errors import ExtensionError

from sphinxcontrib.matlab import (
    class_documenters,
    config,
    documenters,
    domain,
    external,
    file_type_list,
    folder_documenters,
    html_output,
    package_version,
    sidecars,
)
from sphinxcontrib.matlab.api_check import builder as api_check
from sphinxcontrib.matlab.documenters import AutoDirective, MatDocumenter, Pages
from sphinxcontrib.matlab.filetype import FileTypeError, FileTypes

_PREFIX = "sphinxcontrib.matlab: "
_AUTO = "auto"
_LISTINGS = ("autofolder", "autonamespace")
_SIDECAR = "autosidecar"


def pages() -> tuple[Pages, ...]:
    """Return the page parts the package ships.

    Returns
    -------
    tuple of Pages
        A new value on every call.
    """
    return (documenters.PAGES, class_documenters.PAGES)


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
    return setup_with(app, file_type_list.file_types(), pages())


def _owner(file_types: FileTypes, name: str) -> str:
    """Return the name of the class of the file type that declares a type."""
    for file_type in file_types:
        if any(object_type.name == name for object_type in file_type.object_types):
            return type(file_type).__name__
    return "?"  # pragma: no cover - every object type comes from a file type


def _checked(
    file_types: FileTypes, parts: Sequence[Pages]
) -> tuple[dict[str, type[AutoDirective]], tuple[type, ...]]:
    """Check the parts; return the auto directives by name, and the listings.

    Raises
    ------
    ExtensionError
        With the reason, when the parts do not fit.
    """
    try:
        config.table(file_types)
    except FileTypeError as error:
        raise ExtensionError(f"{_PREFIX}{error}") from error
    object_types = file_types.object_types()
    for object_type in object_types:
        owner = _owner(file_types, object_type.name)
        name = object_type.name
        if name in domain.OWN_DIRECTIVES or name.startswith(_AUTO):
            raise ExtensionError(
                f"{_PREFIX}the object type '{name}' of {owner} would take the "
                f"directive mat:{name}, which is taken."
            )
        if object_type.role in domain.OWN_ROLES:
            raise ExtensionError(
                f"{_PREFIX}the object type '{name}' of {owner} has the role "
                f"'{object_type.role}', which is the domain's own."
            )
    every = [d for part in parts for d in part.documenters]
    try:
        listings = folder_documenters.directives(every)
    except ValueError as error:
        raise ExtensionError(f"{_PREFIX}{error}") from error
    renders: set[type] = set()
    brought: dict[str, type[MatDocumenter]] = {}
    found: dict[str, type[AutoDirective]] = {}
    taken = {
        *domain.OWN_DIRECTIVES,
        *_LISTINGS,
        _SIDECAR,
        class_documenters.INHERITED_LIST,
        *(t.name for t in object_types),
    }
    for documenter in every:
        try:
            directives = documenters.auto_directives(documenter, object_types)
        except ValueError as error:
            raise ExtensionError(f"{_PREFIX}{error}") from error
        renders.add(cast(type, documenter.object_class))
        for name, directive in directives.items():
            if name in brought:
                raise ExtensionError(
                    f"{_PREFIX}{brought[name].__name__} and {documenter.__name__} "
                    f"both bring the directive mat:{name}."
                )
            if name in taken:
                raise ExtensionError(
                    f"{_PREFIX}{documenter.__name__} brings the directive "
                    f"mat:{name}, which is taken."
                )
            brought[name] = documenter
            found[name] = directive
    for object_type in object_types:
        object_class = object_type.object_class
        if object_class is not None and object_class not in renders:
            raise ExtensionError(
                f"{_PREFIX}the object type '{object_type.name}' of "
                f"{_owner(file_types, object_type.name)} has the object class "
                f"{object_class.__name__}, which no documenter renders; add its "
                "page part."
            )
    return found, listings


def setup_with(
    app: Sphinx, file_types: FileTypes, pages: Sequence[Pages]
) -> dict[str, object]:
    """Register everything for one application, with the given file types.

    Nothing is kept in a module: the file types reach the callbacks through
    the functions that make them.

    Parameters
    ----------
    app : Sphinx
        The application.
    file_types : FileTypes
        The file types of the build, exactly.
    pages : sequence of Pages
        The page parts of the build: `pages()` and those of other file types.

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
    auto_directives, listings = _checked(file_types, pages)
    app.setup_extension("sphinx.ext.autodoc")
    config.register(app.add_config_value, config.table(file_types))
    app.add_domain(domain.domain_class(file_types))
    object_types = file_types.object_types()
    for documenter in (d for part in pages for d in part.documenters):
        if documenter.described_by is not domain.ObjectDirective:
            for object_type in object_types:
                if object_type.object_class is documenter.object_class:
                    app.add_directive_to_domain(
                        "mat", object_type.name, documenter.described_by, override=True
                    )
    for name, directive in auto_directives.items():
        app.add_directive_to_domain("mat", name, directive)
    for name, directive in zip(_LISTINGS, listings, strict=True):
        app.add_directive_to_domain("mat", name, directive)
    app.add_directive_to_domain("mat", _SIDECAR, sidecars.AutoSidecar)
    app.add_directive_to_domain(
        "mat", class_documenters.INHERITED_LIST, class_documenters.InheritedList
    )
    app.add_post_transform(class_documenters.inherited_links(app))
    app.add_builder(api_check.ApiCheckBuilder)
    config_inited, builder_inited = config.checks(file_types)
    html = html_output.callbacks()
    app.connect("config-inited", config_inited)
    app.connect("config-inited", sidecars.exclusion(file_types))
    app.connect("builder-inited", builder_inited)
    app.connect("builder-inited", domain.index_stage)
    app.connect("builder-inited", html.builder_inited)
    app.connect("builder-inited", api_check.check_config)
    app.connect("env-get-outdated", domain.outdated)
    app.connect("env-get-outdated", html.outdated)
    app.connect("env-get-updated", html.updated)
    app.connect("env-updated", domain.updated)
    app.connect("doctree-read", sidecars.merge_slugs)
    app.connect("html-page-context", html.page_context)
    app.connect("html-collect-pages", html.collect_pages)
    app.connect("build-finished", html.finished)
    app.connect("build-finished", api_check.set_status)
    app.connect("warn-missing-reference", domain.missing_hint)
    links = external.resolvers()
    app.connect("missing-reference", links.resolve_missing, priority=400)
    app.connect("missing-reference", links.keep_quiet, priority=900)
    app.add_post_transform(links.role_resolver)
    for part in pages:
        for callback in part.callbacks:
            app.connect(callback.event, callback.function, callback.priority)
    return {
        "version": package_version.version(),
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
