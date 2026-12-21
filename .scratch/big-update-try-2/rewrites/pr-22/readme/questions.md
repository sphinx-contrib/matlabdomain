# Reader questions for README.rst

Reader: a MATLAB developer who finds sphinxcontrib-matlabdomain on GitHub or PyPI. They know MATLAB well, have heard of Sphinx, may have used 0.x of this extension, and want to know in a few minutes what it does, how to install and start, and, if they used 0.x, what changes and where to go.
Key points come from docs/index.rst, docs/user-guide/*.rst, docs/reference/configuration.rst, docs/CHANGES.rst (1.0.0), pyproject.toml and sphinxcontrib/matlab/cli.py, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does this extension do for my MATLAB code?

Key points:

- (a) It is a Sphinx extension that documents MATLAB code.
- (b) It adds a Sphinx domain, `mat`, whose directives describe MATLAB objects (functions, classes and their members, scripts, apps, folders, namespaces) and whose roles link to them.
- (c) Its auto directives (such as `mat:autofunction` and `mat:autoclass`) document a file from its code: they read its signature and its help text.

Source: (a) docs/index.rst, first paragraph; (b) docs/user-guide/directives-and-roles.rst, opening and "Describing an object"; (c) docs/user-guide/auto-directives.rst, opening.

## Q2. How do I install it, and what Python and Sphinx does it need?

Key points:

- (a) It is installed from PyPI as the distribution `sphinxcontrib-matlabdomain`, which also installs the command `scmd` (also named `sphinxcontrib-matlabdomain`).
- (b) It needs Python 3.11 or later and Sphinx 8.0 or later.
- (c) Markdown sidecar docs need the `markdown` extra, which installs myst-parser.

Source: (a) pyproject.toml, `[project]` name and `[project.scripts]`, and sphinxcontrib/matlab/cli.py; (b) pyproject.toml, `requires-python` and `dependencies`, and docs/CHANGES.rst, 1.0.0 breaking changes; (c) pyproject.toml, `[project.optional-dependencies]`, and docs/CHANGES.rst, 1.0.0.

## Q3. How do I set up documentation for a MATLAB project that has none?

Key points:

- (a) Run `scmd quickstart` in the project root; it asks one question for each choice, with what it found in the project as the default.
- (b) It writes a docs folder (with `conf.py`, `index.rst`, `Makefile` and `make.bat`) and the first API pages, and adds the docs dependencies and the lines for git.
- (c) It never changes the project's MATLAB code and never commits; `-n` shows what a run would do without writing the docs.

Source: (a), (b) and (c) docs/user-guide/quickstart.rst, opening and "What it writes".

## Q4. What do I write in conf.py to use it?

Key points:

- (a) Load the extension with `extensions = ["sphinxcontrib.matlab"]`.
- (b) `matlab_src_code_project_root` names the folder of the MATLAB code, relative to the folder of `conf.py`; without it the build reads no MATLAB file.
- (c) The extension's settings all start with `matlab_`, and a wrong `matlab_*` name or value stops the build with an error that says what to change.

Source: (a) docs/user-guide/building.rst, "Loading the extension"; (b) docs/user-guide/building.rst and docs/reference/configuration.rst, `matlab_src_code_project_root`; (c) docs/reference/configuration.rst, every `confval` (each name starts with `matlab_`), and docs/user-guide/building.rst, "A wrong setting".

## Q5. How do I document my functions and classes on a page and link to them?

Key points:

- (a) An auto directive such as `.. mat:autofunction:: geom.area` or `mat:autoclass` names a file by its MATLAB name (`geom.Circle`) or its path reference (`+geom/Circle.m`) and writes its description from the code.
- (b) Roles such as `:mat:func:` and `:mat:class:` link to a described object by its MATLAB name or path reference.
- (c) `scmd apidoc` writes the API pages, one for each namespace or folder with auto directives for its files, from the settings in `conf.py` (`matlab_apidoc_output_dir` names their folder).

Source: (a) docs/user-guide/auto-directives.rst, "What to write"; (b) docs/user-guide/directives-and-roles.rst, "Linking to an object"; (c) docs/user-guide/apidoc.rst, opening and "Set it up".

## Q6. I used 0.x: what breaks, and where do I read the rest?

Key points:

- (a) `matlab_src_dir` is removed: set `matlab_src_code_project_root` and select files with `matlab_src_include_patterns` and `matlab_src_exclude_patterns`; a removed setting stops the build with an error that says what to use instead.
- (b) `mat:module`, `mat:automodule` and `:mat:mod:` are replaced by folder and namespace forms (`mat:folder`, `mat:namespace`, `mat:autofolder`, `mat:autonamespace`, `:mat:folder:`, `:mat:namespace:`).
- (c) Every breaking change is listed in the 1.0.0 section of the changelog, and the agent skill `migrating-from-0x` (installed with `scmd skills install`) guides the move, with scripts that rewrite the pages.
- (d) The docs of 0.x stay in the `README.rst` of the 0.x releases on PyPI.

Source: (a) and (b) docs/CHANGES.rst, 1.0.0 breaking changes; (c) docs/index.rst, second paragraph, and docs/user-guide/skills.rst, "The skills"; (d) docs/index.rst, second paragraph.
