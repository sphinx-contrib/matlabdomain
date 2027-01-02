# Building the documentation

<!-- Written by scmd quickstart (sphinxcontrib-matlabdomain); edit
freely. -->

The documentation is built with [Sphinx](https://www.sphinx-doc.org/) and
[sphinxcontrib-matlabdomain](https://github.com/sphinx-contrib/matlabdomain), which reads the
MATLAB code directly. MATLAB is not needed to build it.

## Set up

You need [uv](https://docs.astral.sh/uv/), installed with one of its
installers, which put the program on `PATH` (`uv.exe` on Windows: `make.bat`
does not work with a `uv` that is a batch file). The `make` commands below run
everything with `uv run --frozen --group docs`, which creates `.venv` with
the packages locked in `uv.lock` on first use; no activation is needed. To
create it beforehand, run from the repository root:

```console
uv sync --group docs
```

## Commands

Run these from the `docs` folder. On Windows, write `.\make.bat` in
place of `make`: PowerShell does not run a file of the current folder by its
bare name, and `.\make.bat` works in `cmd.exe` as well.

| Command | What it does |
|---|---|
| `make html` | Builds the site into `docs/_build/html`; open `index.html` there. |
| `make livehtml` | Builds the site, serves it at <http://127.0.0.1:8000> and rebuilds when a MATLAB file or a page changes. Stop it with `Ctrl+C`. It does not write the API pages: run `make apidoc` before it, and again after adding, removing or renaming a file or a folder. |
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

- **New, moved, renamed or deleted files:** nothing to do for a build;
  `make` writes the API pages in `docs/API` before each build (they
  are not committed). `make livehtml` does not: run `make apidoc`, and a
  running `make livehtml` rebuilds with the new pages.
- **A new folder:** add it to `matlab_src_search_path` in `docs/conf.py`, at
  its place in MATLAB's search path, or to `matlab_src_off_path_folders` when it is
  not on that path. A file in a folder of neither list is not documented. A `+`, `@`
  or `private` folder comes with the folder it is in.
- **Help text:** write it in Google style (`Args:`, `Returns:`,
  `Examples:`). Put a blank line before a list, and indent a code example
  under a line ending in `::`.
- **Copyright block:** keep it after a blank line, so it is not part of the
  help.
- **Superclasses from other projects** are shown as text, not links, once
  they are in `matlab_external_names` in `docs/conf.py`.

## Layout

```text
docs/
├── conf.py            Sphinx configuration
├── index.rst          Home page
├── BUILDING_DOCS.md   This page
├── API/               Generated API pages (not committed)
├── _static/           Static files (CSS, images)
├── _build/            Build output (not committed)
├── .gitignore         Keeps _build/ and API/ out of git
├── .gitattributes     Keeps make.bat with CRLF line ends
├── Makefile           Build commands for Linux and macOS
└── make.bat           Build commands for Windows
```

## More

- [Sphinx documentation](https://www.sphinx-doc.org/)
- [sphinxcontrib-matlabdomain](https://github.com/sphinx-contrib/matlabdomain)
- [Napoleon (Google style)](https://www.sphinx-doc.org/en/master/usage/extensions/napoleon.html)
- [uv](https://docs.astral.sh/uv/)
