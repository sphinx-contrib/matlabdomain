# Intersphinx links without their own text lose the xref classes

Status: ready-for-agent
Scenarios: CH-REFS-06

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A link into another project without explicit text is a bare `<literal>`; local links, links with text and folder links keep `xref mat mat-<role>`.

## Why it may be wrong

Styling differs between local and external links of the same role.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. D (minor)
