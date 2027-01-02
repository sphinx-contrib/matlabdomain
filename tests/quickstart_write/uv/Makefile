# Makefile for Sphinx documentation
# Written by scmd quickstart (sphinxcontrib-matlabdomain).

SPHINXOPTS    ?=
# The commands run in the project's uv environment, as locked in uv.lock.
# Not UV: uv run sets it to the path of uv.
UVRUN         ?= uv run --frozen --group docs
SPHINXBUILD   ?= $(UVRUN) sphinx-build
APIDOC        ?= $(UVRUN) scmd apidoc
SPHINXAUTOBUILD ?= $(UVRUN) sphinx-autobuild
SOURCEDIR     = .
BUILDDIR      = _build

help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help apidoc apidoc-check livehtml Makefile

# Write the API pages from conf.py (matlab_apidoc_*).
apidoc:
	$(APIDOC) "$(SOURCEDIR)"

# Exit 1 when the API pages are out of date.
apidoc-check:
	$(APIDOC) "$(SOURCEDIR)" --check

# Live rebuild on changes to the docs and the MATLAB code. It does not write
# the API pages: after adding, removing or renaming a file, run make apidoc.
# -M must be the first argument that goes to Sphinx.
livehtml:
	$(SPHINXAUTOBUILD) -M html "$(SOURCEDIR)" "$(BUILDDIR)" --watch ".." --ignore "*/.venv/*" --ignore "*/.git/*" $(SPHINXOPTS) $(O)

# Route all other targets to Sphinx's "make mode" (html, clean, ...), after
# writing the API pages (they are not committed).
%: Makefile
	@$(APIDOC) "$(SOURCEDIR)" --quiet
	@$(SPHINXBUILD) -M $@ "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)
