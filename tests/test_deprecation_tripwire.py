"""A deprecation warning attributed to this package fails the suite.

See ``filterwarnings`` in ``pyproject.toml``. Python attributes a warning to
the module of the frame that ``stacklevel`` selects; ``warn_explicit`` names
that module directly.
"""

import warnings

import pytest
from sphinx import deprecation

PACKAGE_MODULES = ["sphinxcontrib.matlab", "sphinxcontrib.matlab.naming"]
OTHER_MODULES = ["sphinx.ext.autodoc", "sphinxcontrib.matlabfoo", "tests.test_x"]
CATEGORIES = [DeprecationWarning, PendingDeprecationWarning]


def warn_as(module: str, category: type[Warning]) -> None:
    warnings.warn_explicit("old thing", category, "x.py", 1, module=module)


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize("module", PACKAGE_MODULES)
def test_a_warning_of_the_package_is_an_error(module, category):
    with pytest.raises(category, match="old thing"):
        warn_as(module, category)


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize("module", OTHER_MODULES)
def test_a_warning_of_another_module_stays_a_warning(module, category):
    with pytest.warns(category, match="old thing"):
        warn_as(module, category)


def test_the_categories_cover_sphinxs_removal_warnings():
    removals = [
        value
        for name, value in vars(deprecation).items()
        if name.startswith("RemovedInSphinx")
    ]
    assert removals
    assert all(issubclass(removal, tuple(CATEGORIES)) for removal in removals)
