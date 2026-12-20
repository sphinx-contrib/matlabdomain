"""``file_type_list``: the one list of shipped file types, by its spec."""

from sphinxcontrib.matlab import file_type_list
from sphinxcontrib.matlab.filetypes.m.file_type import MFileType
from sphinxcontrib.matlab.filetypes.mlapp import MlappFileType


def test_the_shipped_file_types_work_together():
    # FileTypes(...) raises FileTypeError for file types that clash.
    file_types = file_type_list.file_types()
    assert [type(file_type) for file_type in file_types] == [MFileType, MlappFileType]
    assert file_types.extensions() == (".m", ".mlapp")


def test_each_call_builds_new_file_types_of_equal_content():
    first, second = file_type_list.file_types(), file_type_list.file_types()
    assert first is not second
    assert all(a is not b for a, b in zip(first, second, strict=True))
    assert first.extensions() == second.extensions()
    assert first.object_types() == second.object_types()
    assert first.settings() == second.settings()


def test_the_module_has_one_public_name_and_no_state():
    module = file_type_list
    defined = [
        name
        for name, value in vars(module).items()
        if getattr(value, "__module__", None) == module.__name__
    ]
    assert defined == ["file_types"]
    assert [name for name in vars(module) if not name.startswith("__")] == [
        "FileTypes",
        "MFileType",
        "MlappFileType",
        "file_types",
    ]
