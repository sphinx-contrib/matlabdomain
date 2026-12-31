# Syntax errors in a classdef are documented silently or lose the help

Status: done
Scenarios: CH-FAULT-02, CH-APICHECK-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Garbage in a methods block or unbalanced parentheses give no warning and keep help and members. A classdef missing its final `end` gives a `mat.invalid_matlab` warning without a line and is documented as an empty class (help and members lost). No malformed `.m` reaches `mat.parse_error` or api-check's "not parsed" count; `function [a, = fnbad(` gives no warning and its help is not found.

## Why it may be wrong

MATLAB refuses these files; the reader's tolerance hides them, or drops more than it must.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. Keep tolerating (the build completes) but warn, with a line, wherever the parser found an error; drop no more than the broken part.

2026-12-14, the review of PR 1 (foundation commit 5): two checks in MATLAB R2026b Update 3 for how `filetypes.m.parser` recovers. `checkcode` on `function demo(a, b)` / `arguments` / `a double` / `@@@ (` / `b char` / `end` / `end` reports "Invalid function argument syntax at '@'" at line 4, where the break starts, so `error_line` is now 4 (tree-sitter's innermost error node starts on line 5). A bodiless `pkg.Conv(o)` or `r = pkg.Conv(o)` in a `methods` block passes `checkcode`, but the class does not load ("External converter methods for namespace-qualified classes not supported"); in a `methods (Abstract)` block `r = pkg.Conv(o)` loads, with a method `pkg.Conv` in `meta.class`. tree-sitter reads none of the three as a signature, and recovery no longer makes declarations or methods `pkg` and `Conv` of the pieces: what shares a line with an error node is a fragment and gives nothing. So the abstract `pkg.Conv` gets no `MethodDeclaration`; as a dotted name it is no member either way (decision 25).

- 2026-12-30: set to `done`. PR 1 of big-update-try-2 (#381) lists it under "Ready issues it resolves" ([its ticket](../../big-update-try-2/issues/02-pr-01-foundation.md)), and the audit of 2026-12-21 ([the triage](../../1.0-open-issues/triage.md), "Sources") found a test or snapshot that pins the fix. The status line had not been changed.
