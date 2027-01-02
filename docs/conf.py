"""Sphinx configuration of the sphinxcontrib-matlabdomain documentation.

The docs use the extension itself: their live examples render the sample
project in ``src/``. The Sphinx options are listed at
https://www.sphinx-doc.org/en/master/usage/configuration.html.
"""

# -- Path setup --------------------------------------------------------------

import importlib
import sys
from pathlib import Path

# _ext/ holds extensions of these docs only, not part of the package.
sys.path.insert(0, str(Path(__file__).parent / "_ext"))
# Imported here without a bytecode cache: a build writes only to its output
# and doctree folders, so not to docs/_ext/__pycache__ either.
_dont_write_bytecode = sys.dont_write_bytecode
sys.dont_write_bytecode = True
importlib.import_module("glossary_tips")
sys.dont_write_bytecode = _dont_write_bytecode

# -- Project information -----------------------------------------------------

project = "sphinxcontrib-matlabdomain"
copyright = "the sphinxcontrib-matlabdomain team (see AUTHORS)"
author = "Jørgen Cederberg and contributors"

# -- General configuration ---------------------------------------------------

needs_sphinx = "8.0"
extensions = [
    "myst_parser",
    "sphinxcontrib.mermaid",
    "sphinxcontrib.matlab",
    # Hover tips for links to glossary terms.
    "glossary_tips",
]
# The architecture page is Markdown with its diagram in a fenced mermaid
# block, which GitHub renders too.
myst_fence_as_directive = ["mermaid"]
source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}
root_doc = "index"
language = "en"
# snippets/ holds the reST of the live examples, which pages both show and
# include.
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "snippets"]
nitpicky = True

# -- The sample project of the live examples ---------------------------------

# Only pages that include a snippet describe its objects; no API pages are
# generated from it.
matlab_src_code_project_root = "src"
matlab_src_search_path = ["/"]

# -- Options for HTML output -------------------------------------------------

html_theme = "furo"
