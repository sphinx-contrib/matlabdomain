# Every matlab_* config error is shown through Sphinx's crash report

Status: wontfix
Scenarios: CH-CONFIG-01, CH-CONFIG-02, CH-CONFIG-03, CH-CONFIG-04, CH-CONFIG-05, CH-CONFIG-06, CH-CONFIG-07, CH-CONFIG-11

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

An unknown `matlab_*` name, a removed value, a wrong type, a bad value, a missing project root and an unknown encoding each stop `sphinx-build` with exit 2 and Sphinx's crash report: "Configuration error!", a traceback section, a `sphinx-err-*.log` file and a request to report the problem to Sphinx's developers. `docs/reference/configuration.rst` documents this for Sphinx 8.2 and later.

## Why it may be wrong

The standing decision is a clear `ConfigError` without the crash report where that can be done cleanly; the crash report asks users to file a Sphinx bug for their own typo.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): intended. Standing rule: avoid Sphinx's crash report where that can be done cleanly, else document it; big-update documents it for Sphinx 8.2+. The spec keeps it and asks the designer to look for a clean route.
