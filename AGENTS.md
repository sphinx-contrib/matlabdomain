# matlabdomain: instructions for AI agents

## Glossary

`GLOSSARY.md` at the repository root holds the words for how MATLAB code is laid out and how its documented objects are named, found and addressed. Hold the person you work with to those words:

- When they use a word the glossary lists under _Avoid_, a defined term with another meaning, or a loose word for a defined term, say so right away, name the glossary term, and use that term from then on.
- When no term fits what they mean, propose one. Once it settles, add it to `GLOSSARY.md`.
- Use the glossary's words yourself, in conversation, code, docs, specs and tickets.
- The glossary page of the docs, `docs/reference/glossary.rst`, is for users. For a word that both define, `GLOSSARY.md` is the authority, and the page never says otherwise. A change of such a word changes both, in one commit.

## Command lines in text for others

Text that others read writes each option of `scmd` and `sphinx-build` in its long form: `sphinx-build --builder html --conf-dir ci/strict docs out`, not `-b` and `-c`. This holds for the docs pages, the README, the files `scmd quickstart` writes, the skills, and the command lines in help and error texts. A short form is for typing at a terminal; in writing it appears only in an option reference table, beside its long form. `sphinx-build -M` has no long form and stays as it is.
