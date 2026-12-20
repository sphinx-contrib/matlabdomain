"""``filetypes.mlapp``: the ``.mlapp`` file type, App Designer apps.

An app is a zip container. `MlappFileType` classifies a file as an app when it
is a container within the limits, names it by MATLAB's rules for an app, and
reads its help text from the descriptions of two metadata parts. It is the
only module that knows a part's name. Its objects are `model.FileObject`
values, which the core's file documenter renders, so it has no page part.
"""

from sphinxcontrib.matlab.container import ContainerError, read_parts, xml_texts
from sphinxcontrib.matlab.filetype import (
    Classified,
    FileName,
    FileType,
    ParsedFile,
    ProjectFile,
    ReadSettings,
)
from sphinxcontrib.matlab.model import FileObject, ObjectType, ProjectWarning
from sphinxcontrib.matlab.naming import (
    FolderKind,
    MatlabVersion,
    matlab_name,
    not_callable_reason,
)

APPLICATION = ObjectType(
    "application",
    FileObject,
    "application",
    "app",
    "Apps",
    "app",
    "apps",
    "%s (application in %s)",
)
"""The object type of an app: ``mat:application``, ``:mat:app:``, no ``()``."""

# The part with the app's description, then the one with its summary. The help
# text shows the summary first.
_APP_METADATA = "metadata/appMetadata.xml"
_CORE_PROPERTIES = "metadata/coreProperties.xml"
_PARTS = (_APP_METADATA, _CORE_PROPERTIES)
_DESCRIPTION = "description"

_PARSE_ERROR = "parse_error"
_NOT_CALLABLE = "not_callable"
_LEFT_OUT = "it is left out of folder listings and API pages."
_WITHOUT_CONTENT = "it is documented without content."


def _warning(file: ProjectFile, subtype: str, text: str) -> ProjectWarning:
    return ProjectWarning(subtype, f"{file.reference}{text}", file.path)


def _stem(file: ProjectFile) -> str:
    # The reference of a project file always names a file.
    return file.reference.stem or ""


class MlappFileType(FileType):
    """The ``.mlapp`` file type: App Designer apps.

    It takes no argument and holds nothing: two instances cannot be told
    apart by what they return.
    """

    extensions = (".mlapp",)
    object_types = (APPLICATION,)
    # An app has no members; the contract wants a separator all the same.
    member_separator = "."
    settings = ()

    def classify(
        self,
        file: ProjectFile,
        settings: ReadSettings,  # noqa: ARG002 - the contract's; an app reads none
    ) -> Classified:
        """Return `APPLICATION` for a zip container within the limits.

        No part of the container is read.

        Parameters
        ----------
        file : ProjectFile
            The file.
        settings : ReadSettings
            Not read: an app is classified the same way at any setting.

        Returns
        -------
        Classified
            `APPLICATION`, listed; no object type, with one
            ``mat.parse_error``, for a file that is not a container this
            package can read.

        Raises
        ------
        OSError
            When the file cannot be opened.
        """
        try:
            read_parts(file.path, ())
        except ContainerError as error:
            text = f" {error.reason}; {_LEFT_OUT}"
            return Classified(None, warnings=(_warning(file, _PARSE_ERROR, text),))
        return Classified(APPLICATION)

    def name(
        self,
        file: ProjectFile,
        classified: Classified,  # noqa: ARG002 - the contract's; every file is an app
        version: MatlabVersion,
    ) -> FileName:
        """Return the names of an app by MATLAB's rules for an app.

        It reads no file. In a class folder an app is named as a class: it is
        callable only with the folder's name, and never a method.

        Parameters
        ----------
        file : ProjectFile
            The file.
        classified : Classified
            Its classification.
        version : MatlabVersion
            The MATLAB version.

        Returns
        -------
        FileName
            Its names, with ``mat.not_callable`` for an app that is not
            callable and is not below a private folder.
        """
        stem = _stem(file)
        placement = file.placement
        last = placement.last
        in_class_folder = last is not None and last.kind is FolderKind.CLASS
        name = matlab_name(placement, stem, version, is_class=in_class_folder)
        reason = not_callable_reason(placement, stem, version, is_class=in_class_folder)
        warnings: tuple[ProjectWarning, ...] = ()
        if reason is not None and not placement.private:
            text = (
                f" is not callable in MATLAB {version} ({reason}); it is documented "
                "by its path reference."
            )
            warnings = (_warning(file, _NOT_CALLABLE, text),)
        return FileName(
            name,
            callable=name is not None,
            not_callable_reason=reason or "",
            warnings=warnings,
        )

    def parse(
        self,
        file: ProjectFile,
        classified: Classified,  # noqa: ARG002 - the contract's; every file is an app
        settings: ReadSettings,  # noqa: ARG002 - the contract's; an app reads none
    ) -> ParsedFile:
        """Return the app with its help text: the summary, then the description.

        Parameters
        ----------
        file : ProjectFile
            The file.
        classified : Classified
            Not read: every file this file type parses is an app.
        settings : ReadSettings
            Not read.

        Returns
        -------
        ParsedFile
            One `FileObject` of `APPLICATION`, without members and lines; an
            empty one with one ``mat.parse_error`` when a metadata part
            cannot be read.

        Raises
        ------
        OSError
            When the file cannot be found or opened.
        """
        try:
            parts = read_parts(file.path, _PARTS)
            texts = [
                xml_texts(parts[part], (_DESCRIPTION,), part)[_DESCRIPTION]
                for part in _PARTS
            ]
        except ContainerError as error:
            text = f" {error.reason}; {_WITHOUT_CONTENT}"
            warning = _warning(file, _PARSE_ERROR, text)
            return ParsedFile(APPLICATION.empty(), (warning,))
        description, summary = texts
        help_text = "\n\n".join(text for text in (summary, description) if text)
        return ParsedFile(FileObject(object_type=APPLICATION, help_text=help_text))
