# Rewriting a module spec

Each PR of the series rewrites the specs of the modules it builds, after the code passes its tests and before the review. By then the code has shown which parts of the spec were wrong. Do it with the skill [doc-rewrite-eval](../../.agents/skills/doc-rewrite-eval/SKILL.md): read its `SKILL.md` and follow it, with the settings below.

## Settings for a spec

- **Reader:** a maintainer who knows Sphinx and Python but not this module. The result should read like the [architecture page](../../docs/developer-guide/architecture.md).
- **Sources:** the module's code and tests, the ticket, the decisions and the ADRs.
- **Questions:** 6 open and 3 sealed for each spec, so `--questions 6` and `--questions 3`. Show the open questions of all the PR's specs together, for one approval.
- **No outline stop:** the six sections of a spec are fixed (decision 14).
- **Which specs are measured:** all of them in a PR with up to three. In a larger PR, the three that the [20-minute path](review.md) sends a person to. The others get steps 4 and 5 of the skill, the rewrite and the lost-facts audit, without reader tests.
- **Models:** in a harness without the models the skill names, use its small model for the readers and its strongest for the audit, the same before and after.

## What changes in a spec, and what stays

- **Open for a person in a hurry.** Purpose and the first paragraph of Public interface say what the module does, who calls it and what it promises. Someone who reads only those can judge the module.
- **Move the history out.** Remarks on what `big-update` did, and on what the signed-off outline said, go to the ticket's `## Comments`. They stay in the spec only in the Scenarios table, where they explain a changed snapshot, until PR 22 removes them.
- **Keep the contract exact:** the six sections and their order, the `- Imports:` line (the architecture test reads it), signatures, names, numbers, warning texts, scenario and issue IDs, and every must, should and may.

Commit each rewrite alone, as `docs(specs): rewrite the spec of <module>`, so its diff can be read apart from the code. The PR gives the verdict of the skill for each measured spec in one line.
