# Rewriting a module spec

Each PR of the series rewrites the specs of the modules it builds, after the code passes its tests and before the PR is ready for review. By then the code has shown which parts of the spec were wrong. The model for the result is the [architecture page](../../docs/developer-guide/architecture.md). The reader is a maintainer who knows Sphinx and Python but not this module.

For each `sphinxcontrib/matlab/<module>.md` the ticket names:

1. **Move the history out.** Remarks on what `big-update` did, and on what the signed-off outline said, go to the ticket's `## Comments`. They stay in the spec only in the Scenarios table, where they explain a changed snapshot.
2. **Rewrite for the reader.** Purpose says first what the module does and who calls it. Put the main point first in each paragraph, one idea in a sentence, conditions in a list, and one `GLOSSARY.md` term for each concept. Add a small example where a rule is hard to picture.
3. **Keep the contract exact:** the six sections and their order (decision 14), the `- Imports:` line (the architecture test reads it), signatures, names, numbers, warning texts, scenario and issue IDs, and every must, should and may. Where another file quotes a heading you change, change it there too.
4. **Check for lost facts.** Give a fresh subagent the old and the new spec, and the ticket. It lists every rule of the old spec as kept, moved (where) or lost. The rewrite is done when nothing is lost.
5. **Commit the rewrite alone,** as `docs(specs): rewrite the spec of <module>`, so its diff can be read apart from the code.

There is no word target: the page that was cut to one came out too dense.
