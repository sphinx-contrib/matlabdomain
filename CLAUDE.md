# matlabdomain

@AGENTS.md

## Current work: the 1.0 series

1.0 is built as a series of small PRs planned in `.scratch/big-update-try-2/`. Before any work on it, read `.scratch/big-update-try-2/README.md`: what to read, where the series stands, and how a PR is done. Remove this section when 1.0.0 is released.

## Agent skills

### Rewriting a document

To rewrite a module spec or a docs page and measure the result, read `.agents/skills/doc-rewrite-eval/SKILL.md` and follow it. This copy is the one to use and to change for this repo.

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature>/`, committed with the repo. See `.agents/issue-tracker.md`.

### Triage labels

The five default triage roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), recorded as a `Status:` line in each issue file. See `.agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` at the repo root and ADRs in `.agents/adr/`, both created as needed. Keep agent files out of `docs/` (it is the Sphinx source): write ADRs to `.agents/adr/` wherever a skill says `docs/adr/`. See `.agents/domain.md`.
