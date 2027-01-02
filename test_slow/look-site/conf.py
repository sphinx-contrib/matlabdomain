"""Sphinx configuration of the look site, a site to browse what the extension renders.

Not part of the package, and no test builds it. Serve it from ``matlabdomain/``
with the command in ``README.md``.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "_ext"))

project = "matlabdomain look site"
copyright = "the sphinxcontrib-matlabdomain team"

extensions = [
    "myst_parser",
    "sphinx.ext.napoleon",
    "sphinxcontrib.matlab",
    "look_example",
]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build", "README.md", "_ext"]
html_theme = "furo"
html_static_path = ["_static"]
html_css_files = ["look.css"]
html_title = "matlabdomain look site"

# -- The MATLAB project -------------------------------------------------------

matlab_src_code_project_root = "src"
# In MATLAB: addpath of each folder, the first one last, so /tools/scale.m
# shadows /extra/scale.m. /examples/ is documented but not on the path.
matlab_src_search_path = [
    "/",
    "/tools",
    "/extra",
    "/plant",
    "/scripts",
    "/apps",
    "/help_styles",
    "/my folder",
    "/_internal",
]
matlab_src_off_path_folders = ["/examples"]
# The defaults, and the drafts of /tools/.
matlab_src_exclude_patterns = [
    "README.*",
    "CHANGES.*",
    "CHANGELOG.*",
    "LICENSE.*",
    "CONTRIBUTING.*",
    "CODE_OF_CONDUCT.*",
    "SECURITY.*",
    "**/node_modules",
    "tools/draft_*.m",
]
matlab_src_sidecar_suffixes = [".rst", ".md"]
matlab_auto_link = "all"
matlab_warn_shadowed = False
