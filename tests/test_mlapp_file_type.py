"""``filetypes.mlapp``: the tables and invariants of its spec.

The spec is ``mlapp.md``. Every test writes a small zip container in its
temporary folder, made here, and calls `MlappFileType`: a table of layouts
for `name`, a table of files for `classify`, a table of metadata for the help
text of `parse` and a table of containers for its warnings. The names of the
first three rows of the layout table are the ones MATLAB R2026b calls.
"""

import io
import pickle
import zipfile
from pathlib import Path

import pytest

from sphinxcontrib.matlab.container import ContainerError, Limits
from sphinxcontrib.matlab.filetype import (
    Classified,
    Failed,
    FileTypes,
    ProjectFile,
    ReadSettings,
    classify_file,
    name_file,
    parse_file,
)
from sphinxcontrib.matlab.filetypes import mlapp
from sphinxcontrib.matlab.filetypes.mlapp import APPLICATION, MlappFileType
from sphinxcontrib.matlab.model import FileObject, ProjectWarning
from sphinxcontrib.matlab.naming import (
    DEFAULT_VERSION,
    ROOT,
    Definition,
    MatlabVersion,
    not_callable_reason,
    placement,
)

APP = MlappFileType()
SETTINGS = ReadSettings(None, DEFAULT_VERSION)
V2026A = MatlabVersion.parse("R2026a")
LIMITS = Limits()

META = "metadata/appMetadata.xml"
CORE = "metadata/coreProperties.xml"
DOCUMENT = "matlab/document.xml"


def meta(description: str | None = None) -> str:
    """Return an ``appMetadata.xml``; `None` leaves the description out."""
    inner = "" if description is None else f"<description>{description}</description>"
    return (
        '<?xml version="1.0" encoding="UTF-8"?><metadata xmlns="http://schemas.'
        f'mathworks.com/appDesigner/app/2017/appMetadata">{inner}</metadata>'
    )


def core(summary: str | None = None) -> str:
    """Return a ``coreProperties.xml``; `None` leaves the summary out."""
    inner = "" if summary is None else f"<dc:description>{summary}</dc:description>"
    return (
        '<?xml version="1.0" encoding="UTF-8"?><cp:coreProperties xmlns:cp="http://'
        'schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        f'xmlns:dc="http://purl.org/dc/elements/1.1/">{inner}</cp:coreProperties>'
    )


def container(parts: dict[str, str | bytes]) -> bytes:
    """Return the bytes of a zip container of ``{part name: content}``."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts.items():
            archive.writestr(name, content)
    return data.getvalue()


def app(
    description: str | None = "Its description.", summary: str | None = "Sum."
) -> bytes:
    """Return an app with both metadata parts and a document part."""
    return container({META: meta(description), CORE: core(summary), DOCUMENT: "<d/>"})


def written(folder: Path, content: bytes, path: str = "Viewer.mlapp") -> ProjectFile:
    """Write a project file at ``path`` below ``folder`` and return it."""
    *folders, name = path.split("/")
    reference = ROOT
    for each in folders:
        reference = reference.with_folder(each)
    reference = reference.with_file(name)
    file = folder.joinpath(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(content)
    return ProjectFile(file, reference, placement(reference))


def parse_error(file: ProjectFile, text: str) -> ProjectWarning:
    return ProjectWarning("parse_error", f"{file.reference} {text}", file.path)


# --- the object type -----------------------------------------------------------


def test_the_object_type_of_an_app():
    assert APPLICATION.name == "application"
    assert APPLICATION.object_class is FileObject
    assert (
        APPLICATION.label,
        APPLICATION.role,
        APPLICATION.section,
        APPLICATION.noun,
        APPLICATION.plural,
        APPLICATION.index_text,
    ) == ("application", "app", "Apps", "app", "apps", "%s (application in %s)")
    assert not APPLICATION.parentheses
    assert not APPLICATION.has_members
    assert not APPLICATION.member
    assert APPLICATION.prefix == ""


def test_the_declarations():
    assert MlappFileType.extensions == (".mlapp",)
    assert MlappFileType.object_types == (APPLICATION,)
    assert (MlappFileType.member_separator, MlappFileType.settings) == (".", ())


def test_the_instance_holds_nothing():
    assert vars(MlappFileType()) == {}
    assert vars(pickle.loads(pickle.dumps(APP))) == {}


# --- classify --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (app(), None),
        # Only the container is checked: a zip without any part is an app.
        (container({}), None),
        (container({DOCUMENT: "<d/>"}), None),
        (b"This is not a zip file.\n", "is not a zip container"),
        (b"", "is not a zip container"),
    ],
    ids=["app", "empty-zip", "no-metadata", "not-zip", "empty"],
)
def test_classify_takes_every_zip_container(tmp_path, content, reason):
    file = written(tmp_path, content, "broken/Viewer.mlapp")
    result = APP.classify(file, SETTINGS)
    if reason is None:
        assert result == Classified(APPLICATION)
        assert (result.listed, result.folder_help, result.help_only) == (
            True,
            False,
            False,
        )
    else:
        text = f"{reason}; it is left out of folder listings and API pages."
        assert result == Classified(None, warnings=(parse_error(file, text),))
        assert result.warnings[0].message == (
            "/broken/Viewer.mlapp is not a zip container; it is left out of folder "
            "listings and API pages."
        )


def test_classify_reads_no_part(tmp_path, monkeypatch):
    asked: list[tuple[str, ...]] = []

    def read_parts(path, wanted, limits=LIMITS):
        asked.append(tuple(wanted))
        return {}

    monkeypatch.setattr(mlapp, "read_parts", read_parts)
    APP.classify(written(tmp_path, app()), SETTINGS)
    assert asked == [()]


def test_classify_reports_any_container_error(tmp_path, monkeypatch):
    def read_parts(path, wanted, limits=LIMITS):
        raise ContainerError("has more than 2 entries")

    monkeypatch.setattr(mlapp, "read_parts", read_parts)
    file = written(tmp_path, app())
    text = "has more than 2 entries; it is left out of folder listings and API pages."
    assert APP.classify(file, SETTINGS).warnings == (parse_error(file, text),)


@pytest.mark.parametrize("method", ["classify", "parse"])
def test_a_file_that_cannot_be_opened_is_an_os_error(tmp_path, method):
    file = written(tmp_path, app())
    file.path.unlink()
    with pytest.raises(OSError):  # any OSError; its text is the system's
        if method == "classify":
            APP.classify(file, SETTINGS)
        else:
            APP.parse(file, Classified(APPLICATION), SETTINGS)
    failed = classify_file(APP, file, SETTINGS)
    assert isinstance(failed, Failed)
    assert failed.unreadable


# --- name ------------------------------------------------------------------------

# (path, MATLAB name, warns): tests/matlab_runs/matlab-checks-9.md, section 4,
# where MATLAB calls an app exactly when it calls a class file in its place.
NAMES = [
    ("apps/Viewer.mlapp", "Viewer", False),
    ("+pkg/App.mlapp", "pkg.App", False),
    ("@Panel/Panel.mlapp", "Panel", False),
    ("+pkg/+for/App.mlapp", "pkg.for.App", False),
    ("tools/private/Dialog.mlapp", None, True),
    ("@Panel/private/Dialog.mlapp", None, True),
    ("@Cls/Panel.mlapp", None, True),
    ("My App.mlapp", None, True),
    ("+for/App.mlapp", None, True),
    ("@Cls/sub/App.mlapp", None, True),
    ("tools/private/My App.mlapp", None, True),
    ("for.mlapp", None, True),
    ("+pkg/for.mlapp", None, True),
    ("+pkg/end.mlapp", None, True),
    ("@Panel/end.mlapp", None, True),
    ("@for/for.mlapp", None, True),
    ("+1bad/App.mlapp", None, True),
    ("@Cls/+p/App.mlapp", None, True),
]


@pytest.mark.parametrize(("path", "matlab_name", "warns"), NAMES)
def test_the_names_of_an_app(tmp_path, path, matlab_name, warns):
    file = written(tmp_path, app(), path)
    result = APP.name(file, Classified(APPLICATION), V2026A)
    stem = path.rsplit("/", 1)[-1].removesuffix(".mlapp")
    reason = not_callable_reason(file.placement, stem, V2026A, defines=Definition.CLASS)
    assert result.matlab_name == matlab_name
    assert not result.class_member
    assert result.callable == (matlab_name is not None)
    assert result.not_callable_reason == (reason or "")
    assert bool(result.not_callable_reason) == (matlab_name is None)
    expected = ProjectWarning(
        "not_callable",
        f"{file.reference} is not callable in MATLAB {V2026A} ({reason}); it is left "
        "out of folder listings and API pages, and a page can document it by its "
        "path reference.",
        file.path,
    )
    assert result.warnings == ((expected,) if warns else ())


@pytest.mark.parametrize(
    ("path", "reason"),
    [
        ("@Cls/Panel.mlapp", "a class in @Cls must be named Cls"),
        ("My App.mlapp", "its name 'My App' is not a valid MATLAB identifier"),
        (
            "tools/private/Dialog.mlapp",
            "MATLAB allows no class in a private folder",
        ),
        ("+pkg/end.mlapp", "its name 'end' is a MATLAB keyword"),
        (
            "private/+pkg/App.mlapp",
            "namespace folder +pkg is in a private folder, where MATLAB finds none",
        ),
    ],
)
def test_the_reason_of_an_app_that_is_not_callable(tmp_path, path, reason):
    file = written(tmp_path, app(), path)
    assert APP.name(file, Classified(APPLICATION), V2026A).not_callable_reason == reason


def test_an_app_below_a_class_folder_is_not_callable_at_any_version(tmp_path):
    # A function file there is callable before R2026a; an app is a class.
    file = written(tmp_path, app(), "@Cls/sub/App.mlapp")
    names = [
        APP.name(file, Classified(APPLICATION), MatlabVersion.parse(version))
        for version in ("R2025b", "R2026a")
    ]
    assert [(name.matlab_name, name.not_callable_reason) for name in names] == [
        (
            None,
            "below a subfolder of a class folder, "
            "a class needs a class folder of its own",
        )
    ] * 2


def test_name_reads_no_file(tmp_path):
    file = written(tmp_path, app(), "+pkg/App.mlapp")
    file.path.unlink()
    assert APP.name(file, Classified(APPLICATION), V2026A).matlab_name == "pkg.App"


# --- parse -----------------------------------------------------------------------

# (description of appMetadata.xml, summary of coreProperties.xml, help text);
# None leaves the element out.
HELP_TEXTS = [
    ("Its description.", "Its summary.", "Its summary.\n\nIts description."),
    ("Its description.", None, "Its description."),
    (None, "Its summary.", "Its summary."),
    ("", "", ""),
    (None, None, ""),
    ("Line one\nline two", "  Spaced  ", "  Spaced  \n\nLine one\nline two"),
    # XML 1.0 allows no other control character than tab and the line ends.
    ("A\ttab\t", "Sum", "Sum\n\nA\ttab\t"),
    ("&#233;t&#233; &lt;b&gt;", "Sum", "Sum\n\nété <b>"),
]


@pytest.mark.parametrize(("description", "summary", "help_text"), HELP_TEXTS)
def test_the_help_text_is_the_summary_then_the_description(
    tmp_path, description, summary, help_text
):
    file = written(tmp_path, app(description, summary))
    result = APP.parse(file, Classified(APPLICATION), SETTINGS)
    assert result.object == FileObject(object_type=APPLICATION, help_text=help_text)
    assert result.warnings == ()


def test_the_object_of_an_app(tmp_path):
    result = APP.parse(written(tmp_path, app()), Classified(APPLICATION), SETTINGS)
    obj = result.object
    assert type(obj) is FileObject
    assert obj.object_type is APPLICATION
    assert (obj.key, obj.members, obj.line, obj.help_line) == ("", (), None, None)


def test_parse_reads_no_document_part(tmp_path):
    file = written(tmp_path, container({META: meta("D"), CORE: core("S")}))
    result = APP.parse(file, Classified(APPLICATION), SETTINGS)
    assert (result.object.help_text, result.warnings) == ("S\n\nD", ())


def test_parse_reads_the_two_metadata_parts_in_order(tmp_path, monkeypatch):
    asked: list[tuple[str, ...]] = []
    real = mlapp.read_parts

    def read_parts(path, wanted, limits=LIMITS):
        asked.append(tuple(wanted))
        return real(path, wanted, limits)

    monkeypatch.setattr(mlapp, "read_parts", read_parts)
    APP.parse(written(tmp_path, app()), Classified(APPLICATION), SETTINGS)
    assert asked == [(META, CORE)]


NO_HELP_TEXT = "it has no help text."

# (parts, reason): what the first problem found says.
BROKEN = [
    ({DOCUMENT: "<d/>"}, f"has no part {META}"),
    ({META: meta("D"), DOCUMENT: "<d/>"}, f"has no part {CORE}"),
    (
        {META: "<metadata><description>broken", CORE: core("S")},
        f"has invalid XML in {META} (no element found: line 1, column 29)",
    ),
    (
        {META: meta("D"), CORE: "<cp/><cp/>"},
        f"has invalid XML in {CORE} (junk after document element: line 1, column 5)",
    ),
    (
        {META: '<!DOCTYPE m [<!ENTITY e "x">]><m/>', CORE: core("S")},
        f"has a DTD or entity declaration in {META}",
    ),
]


@pytest.mark.parametrize(("parts", "reason"), BROKEN)
def test_a_metadata_part_that_cannot_be_read_gives_one_warning(tmp_path, parts, reason):
    file = written(tmp_path, container(parts), "broken/BadXml.mlapp")
    result = APP.parse(file, Classified(APPLICATION), SETTINGS)
    assert result.object == APPLICATION.empty()
    assert result.warnings == (parse_error(file, f"{reason}; {NO_HELP_TEXT}"),)


def test_parse_reports_any_container_error(tmp_path, monkeypatch):
    def read_parts(path, wanted, limits=LIMITS):
        raise ContainerError(f"has a part larger than 1 bytes: {META}", META)

    monkeypatch.setattr(mlapp, "read_parts", read_parts)
    file = written(tmp_path, app())
    result = APP.parse(file, Classified(APPLICATION), SETTINGS)
    text = f"has a part larger than 1 bytes: {META}; {NO_HELP_TEXT}"
    assert result.warnings == (parse_error(file, text),)


def test_a_file_that_is_no_zip_gives_the_warning_of_parse_too(tmp_path):
    file = written(tmp_path, b"not a zip")
    result = APP.parse(file, Classified(APPLICATION), SETTINGS)
    text = f"is not a zip container; {NO_HELP_TEXT}"
    assert result.warnings == (parse_error(file, text),)


# --- the contract ----------------------------------------------------------------


def test_the_settings_and_the_classification_change_nothing(tmp_path):
    file = written(tmp_path, app(), "+pkg/App.mlapp")
    other = ReadSettings("latin-1", MatlabVersion.parse("R2025b"))
    assert APP.classify(file, SETTINGS) == APP.classify(file, other)
    assert APP.parse(file, Classified(APPLICATION), SETTINGS) == APP.parse(
        file, Classified(None, listed=False), other
    )


def test_two_instances_give_equal_results(tmp_path):
    file = written(tmp_path, app(), "My App.mlapp")
    results = [
        (
            other.classify(file, SETTINGS),
            other.name(file, Classified(APPLICATION), V2026A),
            other.parse(file, Classified(APPLICATION), SETTINGS),
        )
        for other in (APP, MlappFileType())
    ]
    assert results[0] == results[1]


def test_the_file_type_keeps_the_contract_of_the_guard(tmp_path):
    assert FileTypes([APP]).for_file("App.mlapp") is APP
    file = written(tmp_path, app(), "+pkg/App.mlapp")
    classification = classify_file(APP, file, SETTINGS)
    assert isinstance(classification, Classified)
    assert classification == Classified(APPLICATION)
    names = name_file(APP, file, classification, V2026A)
    parsed = parse_file(APP, file, classification, SETTINGS)
    assert (getattr(names, "matlab_name", None), getattr(parsed, "warnings", None)) == (
        "pkg.App",
        (),
    )
