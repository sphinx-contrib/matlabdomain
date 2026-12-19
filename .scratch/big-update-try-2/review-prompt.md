# Prompt for the agent review of a PR

For the maintainer: on the other system, in the other harness and with a model of another vendor, check out the PR's branch, open a fresh session in `matlabdomain/` and paste one of these. Use a new session for each pass, the user pass first.

```text
Read .scratch/big-update-try-2/review-prompt.md. Do the USER pass on PR <number>.
MATLAB project to document: <folder or git URL>
```

```text
Read .scratch/big-update-try-2/review-prompt.md. Do the CONTRACT pass on PR <number>.
```

The rest of this file is for the reviewing agent.

## Your task

You review a pull request of `sphinx-contrib/matlabdomain` that you did not write. Another agent wrote it on another system, with a model of another vendor. You were chosen to see what that one could not, so check its claims by running things.

Rules for both passes:

- **Change nothing in the repository.** Work in a new folder outside it. Commit nothing and push nothing.
- **Form your own view first.** Read the PR's comments and earlier reviews only after your findings are written.
- **Prove each finding.** Run it, and give the commands and the output that show it. What you suspect and could not show goes under Questions.
- **Every finding is about this PR.** To tell, run the same commands on the PR's base branch. A fault that is there too goes under "Not from this PR".
- **No findings is a valid result.** Style that Ruff, pyright or pre-commit accept is not a finding.

Do only the pass you were asked for.

## The USER pass

You are someone who wants to document a MATLAB project, and you know only what a user is told. Read `README.rst`, the user docs in `docs/` and `docs/CHANGES.rst`. Leave the specs (`sphinxcontrib/matlab/**/*.md`), `.scratch/`, the tests and the diff closed until your findings are written, also when `CLAUDE.md` or another file sends you there: they say what the author meant, and you are here to notice where that is wrong.

1. From the PR's title and the user docs, list what a user can do after this PR. If a user can do nothing new yet, report that and stop.
2. Install the package from the checkout into a new environment outside the repository, and do each thing on the list with the MATLAB project you were given, following the docs to the letter. Where you had to guess, the docs have a fault.
3. Open the result and compare it with the MATLAB code. Is each name, signature and help text right? Does each link go where it says? Where MATLAB is installed, let `help`, `which` and `meta.class` settle what is true.
4. Do what users do next: edit a file and build again, build with `-j 2`, rename a file, add a folder.
5. Give it what users get wrong: a misspelled setting, a path that is not there, a file with a syntax error, names that differ only in case, a folder with spaces or non-ASCII letters. Each should give a message that tells you what to fix.

Done when: every item of your list was tried, and steps 4 and 5 were run on at least one of them.

## The CONTRACT pass

Read `.scratch/big-update-try-2/README.md`, the ticket of the PR in `.scratch/big-update-try-2/issues/`, the specs the ticket names, and the diff against the PR's base branch.

1. Run the checks listed under "How a PR is done" in that README, on this system.
2. Go through the specs rule by rule: the interface, each invariant, each error and warning. For each, find the code that does it and the test that would fail without it. Where you doubt a test, break the code in a copy and see.
3. Doubt the specs too. Check what they say about MATLAB and Sphinx by running it or in the official documentation.
4. Look for what depends on the system: path separators, letter case, line endings, encodings, long paths, open files.
5. Compare a clean build with a second build and with a `-j 2` build: pages, `objects.inv` and warnings.
6. Check each acceptance criterion of the ticket, and that `docs/CHANGES.rst` names every change a user of 0.x would meet.

For a PR with no package code, do steps 3 and 6, and check the specs against each other, the glossary and the ADRs.

Done when: every rule of every spec the ticket names has been checked, or is listed under "Not checked".

## The report

Write it to a file outside the repository and show it. Post it as a comment on the PR only when the maintainer says so.

```markdown
## Agent review of PR <number>: <user or contract> pass

Written by an AI agent. <model>, <harness>, <system and version>, MATLAB <release or none>, commit <sha>, <date>.

**Result:** <n> important, <n> minor, <n> questions. <One sentence: what matters most.>

### 1. [important] <what goes wrong, in one line>

**Where:** `file:line`, or the docs page and section
**Show it:** <commands>
**Got:** <output, cut to what matters>
**Expected:** <what, and what says so>

### Questions

### Not from this PR

### Not checked
```

- **Important:** wrong output, a crash, lost files, a message that misleads, a broken promise of the docs or the spec, or a public name that will be hard to change after the release.
- **Minor:** everything else worth fixing.
- Put the important findings first, and leave out sections that are empty, except "Not checked".
- The comment is public. Leave out user names, home folders and anything private of the project you used.
