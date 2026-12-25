# Sphinx configuration of the Demo: a *toolbox* documentation.
# Written by scmd quickstart (sphinxcontrib-matlabdomain); edit freely.
# Configuration values: https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------

project = "Demo: a *toolbox*"
copyright = "2026, A. Person"
author = "A. Person"

# -- General configuration ---------------------------------------------------

extensions = [
    "sphinxcontrib.matlab",
    "sphinx.ext.napoleon",
]

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

primary_domain = "mat"
highlight_language = "matlab"
# Keep the straight quotes of the help text ('name', "text") as typed:
# smartquotes = False

# -- MATLAB domain -----------------------------------------------------------

matlab_src_code_project_root = ".."
# The folders of MATLAB's search path, in its order: of two files of one name, the
# first is found. A folder brings its files and its +, @ and private folders, not
# its other subfolders: a new folder must be added here.
# This order is a guess, the one of genpath. To print the real list, open the
# project in MATLAB, run its start-up code, then run this with the root filled in:
#
#     root = "<the project root>";
#     here = cd(root); root = string(pwd); cd(here);
#     folders = split(string(path), pathsep);
#     inside = startsWith(folders + filesep, root + filesep, IgnoreCase=ispc);
#     below = extractAfter(folders(inside), strlength(root));
#     for folder = below(~contains(below, filesep + "."))' + filesep
#         names = string({dir(root + folder).name});
#         if any(endsWith(names, [".m" ".mlapp"]) | startsWith(names, ["+" "@"]) ...
#                 | names == "private")
#             fprintf('    "%s",\n', strrep(folder, filesep, "/"))
#         end
#     end
matlab_src_search_path = [
    "/",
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
    # Not documented.
    "build",
]
matlab_version = "R2025a"

# API pages: scmd apidoc --conf-dir docs (make apidoc)
matlab_apidoc_output_dir = "API"
matlab_apidoc_group = "folder"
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

# -- HTML output -------------------------------------------------------------

html_theme = "shibuya"
html_static_path = ["_static"]
# Render only the part of the site tree a page is in: a theme that renders
# the whole tree on every page builds slowly for a large project.
html_theme_options = {
    "toctree_collapse": True,
    "toctree_maxdepth": 8,
}
