# Sphinx configuration of the Quickstart test documentation.
# Written by scmd quickstart (sphinxcontrib-matlabdomain); edit freely.
# Configuration values: https://www.sphinx-doc.org/en/master/usage/configuration.html

import configparser
import os
import shutil
import subprocess

# -- Project information -----------------------------------------------------

project = "Quickstart test"
copyright = "<year>, Test Author"
author = "Test Author"

# -- General configuration ---------------------------------------------------

extensions = [
    "sphinxcontrib.matlab",
    "sphinx.ext.napoleon",
    "myst_parser",  # Markdown pages and sidecar docs
]

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

primary_domain = "mat"
highlight_language = "matlab"
# Keep the straight quotes of the help text ('name', "text") as typed:
# smartquotes = False

# -- MATLAB domain -----------------------------------------------------------


def _submodule_paths(gitmodules):
    """Paths of the git submodules in a .gitmodules file, as git reads them."""
    git = shutil.which("git")
    if git is not None:
        try:
            done = subprocess.run(
                [git, "config", "--file", gitmodules, "-z", "--list"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except OSError:
            pass  # git cannot be started: read the file below
        else:
            # A key, a line break and the value, each ended by a NUL. Git
            # exits with 128 without the file, and for a file it refuses
            # after what it read before.
            if done.returncode != 0:
                return []
            paths = {}
            for entry in filter(None, done.stdout.split("\0")):
                key, _, value = entry.partition("\n")
                section, _, rest = key.partition(".")
                if section == "submodule" and rest.rpartition(".")[1:] == (".", "path"):
                    paths[key] = value  # as in git, the last value of a key counts
            return [path for path in paths.values() if path]
    # Without git: the path values, git's quotes and escapes left as they are.
    parser = configparser.ConfigParser(interpolation=None, default_section="\0")
    try:
        parser.read(gitmodules, encoding="utf-8")
        return [parser[s]["path"] for s in parser.sections() if parser[s].get("path")]
    except (configparser.Error, UnicodeDecodeError):
        return []


_GITMODULES = os.path.join(os.path.dirname(__file__), "../.gitmodules")


matlab_src_code_project_root = ".."
# The folders of MATLAB's search path, in its order: of two files of one name, the
# first is found. A folder brings its files and its +, @ and private folders, not
# its other subfolders: a new folder must be added here.
# Read from matlab.toml; start-up code may add folders or change the order.
matlab_src_search_path = [
    "/",
    "/src/",
]
# The folders to document that are not on the search path, such as "/examples/".
matlab_src_off_path_folders = []
matlab_src_exclude_patterns = [
    # The default list, which a project list replaces.
    "README.*",
    "CHANGES.*",
    "CHANGELOG.*",
    "LICENSE.*",
    "CONTRIBUTING.*",
    "CODE_OF_CONDUCT.*",
    "SECURITY.*",
    "**/node_modules",
    # Submodules are separate projects with their own docs.
    *_submodule_paths(_GITMODULES),
]
matlab_version = "R2024b"
# Markdown notes next to the code become part of the API pages.
matlab_src_sidecar_suffixes = [".md"]

# API pages: scmd apidoc --conf-dir docs (make apidoc)
matlab_apidoc_output_dir = "API"
matlab_apidoc_group = "namespace"
matlab_apidoc_page_size = 100

matlab_class_signature = True
matlab_add_namespace_names = False
matlab_auto_link = "basic"
autoclass_content = "class"
# Classes of other projects (submodules, toolboxes) as text, not as
# "reference target not found" warnings. A project list replaces the default
# list, so keep its entries:
# matlab_external_names = [
#     r"handle|dynamicprops",
#     r"(matlab|Simulink|event|meta)\..+",
#     r"double|single|u?int(8|16|32|64)|logical|char|string|cell|struct",
#     r"function_handle|table|timetable|datetime|duration|calendarDuration",
#     r"categorical|containers\.Map|dictionary|MException|missing|timeseries",
#     r"othernamespace\..+",
# ]

# The API check of the help text: make matlab-api-check. All rules warn at
# first.
matlab_api_check_rules = {
    "description": "warning",
    "method-description": "warning",
    "property-description": "warning",
    "event-description": "warning",
    "inputs": "warning",
    "outputs": "warning",
    "name-value": "warning",
    "example": "warning",
    "method-example": "warning",
    "sidecar-documented": "warning",
    "sidecar-links": "warning",
}

# -- Napoleon ----------------------------------------------------------------

napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_use_admonition_for_examples = False
napoleon_use_admonition_for_notes = False
napoleon_use_admonition_for_references = False
napoleon_use_rtype = True
# The project's own help headings, used in 10 or more files.
# Headings match ignoring case, and only if made of letters, digits, "_"
# and spaces. Under a "params_style" heading, "name - text" and
# "name: text" items become parameters. ("Input", "Inputs") makes "Input"
# an alias of "Inputs".
napoleon_custom_sections = [
    "Description",
    ("Outputs", "params_style"),
    ("Inputs", "params_style"),
    ("Input", "Inputs"),
]

# -- MyST --------------------------------------------------------------------

myst_enable_extensions = ["colon_fence", "deflist", "dollarmath"]
myst_heading_anchors = 6

# -- HTML output -------------------------------------------------------------

html_theme = "furo"
html_static_path = ["_static"]
