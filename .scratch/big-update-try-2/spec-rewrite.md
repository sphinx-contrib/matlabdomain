# Rewriting a module spec

Each PR of the series rewrites the specs of the modules it builds, after the code passes its tests and before the review. By then the code has shown which parts of the spec were wrong. Do it with the skill [doc-rewrite-eval](../../.agents/skills/doc-rewrite-eval/SKILL.md): read its `SKILL.md` and follow it, with the settings below.

## Settings for a spec

- **Reader:** a maintainer who knows Sphinx and Python but not this module. The result should read like the [architecture page](../../docs/developer-guide/architecture.md).
- **Sources:** the module's code and tests, the ticket, the decisions and the ADRs.
- **Numbers of questions:** 6 open and 3 sealed for each spec, in place of the skill's defaults of 10 and 4, so `--questions 6` and `--questions 3`.
- **Who approves the questions:** a fresh agent, as [below](#approving-the-questions). The maintainer is not asked.
- **No outline stop:** the six sections of a spec are fixed (decision 14).
- **No stop at the end:** the skill's last step asks the user to read the rendered page. In the series the maintainer reads the specs when he reviews the PR. Do not wait for that.
- **Which specs are measured:** all of them in a PR with up to three. In a larger PR, the three that the [20-minute path](review.md) sends a person to. The others get steps 4 and 5 of the skill, the rewrite and the lost-facts audit, without reader tests.
- **Models:** in a harness without the models the skill names, use its small model for the readers and its strongest for the audit, the same before and after.

## Approving the questions

The skill stops after step 1 until the user approves the open questions. In the series, a fresh subagent approves them, so that a PR does not wait for the maintainer. Give it the open questions of all the PR's specs together, with their key points and sources, and this list. It has not seen your plan for the rewrite, and it gets no word on what you expect.

For each question it checks:

1. **The reader would ask it.** A maintainer who knows Sphinx and Python but not this module needs the answer to call the module, to change it, or to review a change to it.
2. **Each key point is true, and its source settles it.** The approver opens the file named and reads it there. A key point taken from the old page and found nowhere else fails.
3. **A right page could be marked right.** The key points say what the module does, and do not depend on a wording or an order of the page.
4. **No other question asks the same.**

And for each spec: the six questions together reach the interface, at least one invariant, and at least one error or warning.

The approver answers **approved**, or names each question that fails and why. Change those, and ask a new subagent. After three rounds without approval, freeze the questions that passed, and say in the PR which did not.

Then freeze the questions as the skill says. Copy `questions.md` and `questions.sha256` of each measured spec, and later its evaluation report, to `.scratch/big-update-try-2/rewrites/pr-<NN>/<module>/`, and commit them with the rewrite. The contract pass of the agent review checks the key points again on another system, and the maintainer can read them there.

## What changes in a spec, and what stays

- **Open for a person in a hurry.** Purpose and the first paragraph of Public interface say what the module does, who calls it and what it promises. Someone who reads only those can judge the module.
- **Move the history out.** Remarks on what `big-update` did, and on what the signed-off outline said, go to the ticket's `## Comments`. They stay in the spec only in the Scenarios table, where they explain a changed snapshot, until PR 22 removes them.
- **Keep the contract exact:** the six sections and their order, the `- Imports:` line (the architecture test reads it), signatures, names, numbers, warning texts, scenario and issue IDs, and every must, should and may.

Commit each rewrite alone, as `docs(specs): rewrite the spec of <module>`, so its diff can be read apart from the code. The PR gives, in one line for each measured spec, the verdict of the skill and the key-point share on the open and on the sealed questions, old → new.
