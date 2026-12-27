"""The fields of the stored classes, kept beside the data version (decision 27).

Sphinx keeps the project index and the page records between builds, and reads
them again only when the domain's data version is the one they were written
with. So the version rises with every change to a stored class: every
dataclass and enum reachable through the fields of `ProjectIndex` and
`PageRecords`. This test lists their fields beside the version they belong to,
and fails when the fields change and the version does not.
"""

import dataclasses
import enum
import typing
from pathlib import Path

from sphinxcontrib.matlab.domain import DATA_VERSION
from sphinxcontrib.matlab.index import ProjectIndex
from sphinxcontrib.matlab.page_records import PageRecords

# The data version these fields belong to. When a field changes, raise the
# data version and write the new fields and version here.
STORED_AT = 47

STORED_FIELDS = {
    "index.FileRecord": (
        "reference",
        "path",
        "stamp",
        "siblings",
        "member_separator",
        "object_type",
        "listed",
        "folder_help",
        "help_only",
        "unreadable",
        "refused",
        "warnings",
        "matlab_name",
        "callable",
        "not_callable_reason",
        "class_member",
        "method_of",
        "private",
        "reads_as_member",
        "name_warnings",
        "properties",
    ),
    "index.FolderRecord": (
        "reference",
        "path",
        "namespace",
        "private",
        "unreadable",
        "sphinx_project",
        "class_file",
        "help_file",
    ),
    "index.NamespaceRecord": ("reference", "matlab_name", "folders"),
    "index.ProjectIndex": (
        "settings",
        "files",
        "folders",
        "namespaces",
        "sidecars",
        "walk_warnings",
        "missing",
    ),
    "index.SidecarRecord": ("reference", "path", "stamp"),
    "index.Stamp": ("mtime_ns", "size"),
    "model.ProjectWarning": ("subtype", "message", "path", "line"),
    "naming.MatlabVersion": ("year", "half"),
    "naming.PathReference": (
        "folders",
        "file",
        "member",
        "separator",
        "namespace",
        "name",
    ),
    "page_records.Described": (
        "reference",
        "matlab_name",
        "object_type",
        "page",
        "anchor",
        "path",
        "line",
        "title",
        "synopsis",
        "platform",
        "deprecated",
        "inherited",
    ),
    "page_records.MissingTarget": ("sidecar", "image", "target", "path", "line"),
    "page_records.Output": ("builder", "folder"),
    "page_records.PageRecords": (
        "described",
        "rendered",
        "lookups",
        "linking",
        "missing",
        "in_step",
        "output_pages",
        # Emptied before the records are stored.
        "_noted",
    ),
    "page_records.RenderedFile": ("stamp", "warnings"),
    "walk.MissingFolder": ("setting", "folder"),
    "walk.ProjectSettings": (
        "root",
        "search_path",
        "off_path_folders",
        "search_path_changes",
        "exclude",
        "sidecar_suffixes",
        "source_folder",
        "fallback_encoding",
        "version",
        "own",
    ),
    "walk.SearchPathChange": ("top", "bottom", "current_folder"),
}


def _name(stored: type) -> str:
    return f"{stored.__module__.rsplit('.', 1)[-1]}.{stored.__qualname__}"


def stored_fields(*roots: type) -> dict[str, tuple[str, ...]]:
    """Return the fields of the dataclasses reachable from ``roots``.

    Every dataclass and enum reachable through the field types of ``roots``,
    by module and class; an enum gives its members.
    """
    found: dict[str, tuple[str, ...]] = {}
    stack: list[object] = list(roots)
    while stack:
        hint = stack.pop()
        if isinstance(hint, type) and dataclasses.is_dataclass(hint):
            if _name(hint) not in found:
                fields = dataclasses.fields(hint)
                found[_name(hint)] = tuple(field.name for field in fields)
                hints = typing.get_type_hints(hint)
                stack.extend(hints[field.name] for field in fields)
        elif isinstance(hint, type) and issubclass(hint, enum.Enum):
            found[_name(hint)] = tuple(member.name for member in hint)
        else:
            stack.extend(typing.get_args(hint))
    return dict(sorted(found.items()))


def test_the_stored_fields_are_those_of_the_data_version():
    assert stored_fields(ProjectIndex, PageRecords) == STORED_FIELDS, (
        "A stored class changed: raise DATA_VERSION, then write the new fields "
        "and version in this test."
    )
    assert DATA_VERSION == STORED_AT


def test_the_spec_of_the_domain_states_the_data_version():
    root = Path(__file__).resolve().parent.parent
    spec = root / "sphinxcontrib" / "matlab" / "domain.md"
    line = f"\nDATA_VERSION: int = {DATA_VERSION}\n"
    assert line in spec.read_text(encoding="utf-8")


class _Colour(enum.Enum):
    RED = 1


@dataclasses.dataclass
class _Inner:
    colour: _Colour


@dataclasses.dataclass
class _Outer:
    inner: dict[str, tuple[_Inner, ...]] | None
    again: "_Inner"


def test_the_walk_reaches_dataclasses_and_enums_inside_generics():
    assert stored_fields(_Outer) == {
        "test_stored_data._Colour": ("RED",),
        "test_stored_data._Inner": ("colour",),
        "test_stored_data._Outer": ("inner", "again"),
    }
