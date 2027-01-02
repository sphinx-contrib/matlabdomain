# Building the documentation

<!-- Written by scmd quickstart (sphinxcontrib-matlabdomain); edit
freely. -->

The documentation is built with [Sphinx](https://www.sphinx-doc.org/) and
[sphinxcontrib-matlabdomain](https://github.com/sphinx-contrib/matlabdomain), which reads the
MATLAB code directly. MATLAB is not needed to build it.

## Set up

Install the documentation dependencies into a Python environment (3.11 or
newer) and activate it before running `make`:

```console
pip install "sphinx>=8.0" "sphinxcontrib-matlabdomain>=<version>" "myst-parser>=5.2,<6" furo "sphinx-autobuild>=2024.9.19"
```

The git submodules do not need to be checked out: the documentation skips
them (`docs/conf.py` reads their paths from `.gitmodules`).

## Commands

Run these from the `docs` folder. On Windows, write `.\make.bat` in
place of `make`: PowerShell does not run a file of the current folder by its
bare name, and `.\make.bat` works in `cmd.exe` as well.

| Command | What it does |
|---|---|
| `make html` | Builds the site into `docs/_build/html`; open `index.html` there. |
| `make livehtml` | Builds the site, serves it at <http://127.0.0.1:8000> and rebuilds when a MATLAB file or a page changes. Stop it with `Ctrl+C`. It does not write the API pages: after adding, removing or renaming a file or a folder, run `make apidoc`, and a running `make livehtml` rebuilds with the new pages. |
| `make apidoc` | Writes the API pages in `docs/API` from the MATLAB code. |
| `make apidoc-check` | Fails when the API pages in `docs/API` are out of date. |
| `make matlab-api-check` | Lists gaps in the MATLAB help text in `docs/_build/matlab-api-check/api-check.txt`. |
| `make clean` | Deletes `docs/_build`. |

A strict build from scratch, which treats every warning as an error:

```console
make clean html SPHINXOPTS="-n -W"
```

On Windows `make.bat` runs only its first target and reads `SPHINXOPTS` from
the environment. In `cmd.exe`:

```bat
set SPHINXOPTS=-n -W
call .\make.bat clean
call .\make.bat html
set SPHINXOPTS=
```

In PowerShell:

```powershell
$env:SPHINXOPTS = "-n -W"
.\make.bat clean
.\make.bat html
Remove-Item Env:SPHINXOPTS
```

The last line clears `SPHINXOPTS` again, so that `-W` does not apply to the
other commands, such as `.\make.bat matlab-api-check`. `call` makes the
`cmd.exe` lines work in a batch file too, such as a step of CI; there, leave
out the last line, which can make the batch file end with exit code 0 after a
failed build.

## When you change the MATLAB code

- **New, moved, renamed or deleted files:** run `make apidoc` and commit the
  changes in `docs/API`. `make apidoc-check` tells you whether this is
  needed. An edit inside an existing file needs no new API pages, unless it
  changes what the file defines (a script that becomes a function, a function
  that becomes a class) or whether MATLAB can call the file.
- **A new folder:** add it to `matlab_src_search_path` in `docs/conf.py`, at
  its place in MATLAB's search path, or to `matlab_src_off_path_folders` when it is
  not on that path. A file in a folder of neither list is not documented. A `+`, `@`
  or `private` folder comes with the folder it is in.
- **A new folder, or another order of `matlab_src_search_path`:** run
  `make apidoc` and commit the changes in `docs/API`. As in MATLAB, the
  order decides which file a name in two folders finds, and so what its API
  page shows.
- **Help text:** write it in Google style. Besides `Args:` and `Returns:`,
  the project's own headings work: `Description:`, `Outputs:`, `Inputs:`, `Input:`
  (`napoleon_custom_sections` in `docs/conf.py`). Put a blank line
  before a list, and indent a code example under a line ending in `::`.
- **Copyright block:** keep it after a blank line, so it is not part of the
  help.
- **Superclasses from other projects** are shown as text, not links, once
  they are in `matlab_external_names` in `docs/conf.py`.
- **Notes in Markdown:** a `.md` file next to the MATLAB code becomes part
  of the API pages after `make apidoc`.

## Layout

```text
docs/
├── conf.py            Sphinx configuration
├── index.rst          Home page
├── BUILDING_DOCS.md   This page
├── API/               Generated API pages (committed)
├── _static/           Static files (CSS, images)
├── _build/            Build output (not committed)
├── .gitignore         Keeps _build/ out of git
├── .gitattributes     Keeps make.bat with CRLF line ends
├── Makefile           Build commands for Linux and macOS
└── make.bat           Build commands for Windows
```

## More

- [Sphinx documentation](https://www.sphinx-doc.org/)
- [sphinxcontrib-matlabdomain](https://github.com/sphinx-contrib/matlabdomain)
- [Napoleon (Google style)](https://www.sphinx-doc.org/en/master/usage/extensions/napoleon.html)
- [MyST Markdown](https://myst-parser.readthedocs.io/)
