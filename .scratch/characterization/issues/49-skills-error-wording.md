# scmd skills install error wording for unknown names and existing files

Status: ready-for-agent
Scenarios: CH-SKILLS-03, CH-SKILLS-04

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

Unknown names give exit 2 and "unknown skill nope, nada (the skills: ...)" with no usage line, unlike argparse's own usage errors with the same code. A skill name that exists as a file is reported with the folder wording ("--force replaces these folders."); seen in a manual run, not in a snapshot.

## Why it may be wrong

Minor wording.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): defect. G (minor)
