"""The set-up that conftest.py gives every test."""

import os
import tempfile
from pathlib import Path


def test_output_has_no_color():
    assert os.environ["NO_COLOR"] == "1"


def test_temporary_files_land_in_the_tests_folder(tmp_path):
    with tempfile.NamedTemporaryFile(delete=False) as file:
        made = Path(file.name)
    assert made.parent == tmp_path
