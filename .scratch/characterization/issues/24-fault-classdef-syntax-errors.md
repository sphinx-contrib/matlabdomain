# Syntax errors in a classdef are documented silently or lose the help

Status: ready-for-agent
Scenarios: CH-FAULT-02, CH-APICHECK-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Garbage in a methods block or unbalanced parentheses give no warning and keep help and members. A classdef missing its final `end` gives a `mat.invalid_matlab` warning without a line and is documented as an empty class (help and members lost). No malformed `.m` reaches `mat.parse_error` or api-check's "not parsed" count; `function [a, = fnbad(` gives no warning and its help is not found.

## Why it may be wrong

MATLAB refuses these files; the reader's tolerance hides them, or drops more than it must.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. Keep tolerating (the build completes) but warn, with a line, wherever the parser found an error; drop no more than the broken part.
