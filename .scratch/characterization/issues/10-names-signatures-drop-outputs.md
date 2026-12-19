# Function signatures drop outputs, and arguments blocks are not documented

Status: needs-triage
Scenarios: CH-NAMES-01, CH-FTYPE-07

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Signatures list inputs only (`[total, count] = f(x)` shows `f(x)`; also `varargout` and `[r]`). Defaults, sizes, validators, comments and name-value fields (`opts.Name`) of `arguments` blocks show nowhere; the parameter is just `opts`.

## Why it may be wrong

Possibly intended; recorded for a decision, since the help a user writes in an `arguments` block is lost.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): ask the maintainer. Recommendation: keep for 1.0 (arguments-block help is parked as P4). Showing outputs (`[a, b] = f(x)`) is a separate choice.
