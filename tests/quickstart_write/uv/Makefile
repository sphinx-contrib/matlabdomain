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
	$(APIDOC) --conf-dir "$(SOURCEDIR)"

# Exit 1 when the API pages are out of date.
apidoc-check:
	$(APIDOC) --conf-dir "$(SOURCEDIR)" --check

# Live rebuild on changes to the docs and the MATLAB code.
livehtml:
	$(SPHINXAUTOBUILD) "$(SOURCEDIR)" "$(BUILDDIR)/html" -d "$(BUILDDIR)/doctrees" --watch ".." --ignore "*/.venv/*" --ignore "*/.git/*" --pre-build "$(APIDOC) --conf-dir . --quiet" $(SPHINXOPTS) $(O)

# Route all other targets to Sphinx's "make mode" (html, clean, ...), after
# writing the API pages (they are not committed).
%: Makefile
	@$(APIDOC) --conf-dir "$(SOURCEDIR)" --quiet
	@$(SPHINXBUILD) -M $@ "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)
