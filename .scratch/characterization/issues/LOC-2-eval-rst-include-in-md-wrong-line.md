# Warnings from .. include:: inside {eval-rst} in a Markdown sidecar doc are reported at the wrong place

Status: ready-for-agent
Scenarios: CH-SIDECAR-04

A known defect of `big-update`, recorded as LOC-2 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Inside an `{eval-rst}` block of a `.md` sidecar doc, a warning from an included file and one after the include are reported at lines of the `.md` file (`mdguide.md:13` for `inc.rst:3`). A fix: `SidecarRenderer.render_restructuredtext` lets the block bind the reporter, then restores it. Upstream: MyST-Parser issue #1249.

## Why it may be wrong

A warning must name the file and line it is about.

## Comments
