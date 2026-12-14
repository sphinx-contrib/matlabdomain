"""Sphinx configuration of the sphinxcontrib-matlabdomain documentation.

The 1.0 skeleton: the pages of each part arrive with the code they describe.
The extension is loaded; no ``matlab_*`` value is set, so it indexes no MATLAB
code. The Sphinx options are listed at
https://www.sphinx-doc.org/en/master/usage/configuration.html.
"""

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
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
nitpicky = True

# -- Options for HTML output -------------------------------------------------

html_theme = "furo"
