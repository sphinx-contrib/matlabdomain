# Reviewing a PR of the series

Agents review the whole PR first. A person then gets 20 minutes of work, on what matters most.

## The 20-minute path

A maintainer has about 20 minutes for a PR and will not look at everything. So the PR description opens with the path, before its summary:

```markdown
## Review in 20 minutes

1. (8 min) [`walk`, Purpose and Public interface](link): is this the interface you want to maintain?
2. (7 min) [`walk.py`, lines 120 to 190](link): the pruning rule. Can you think of a folder it gets wrong?
3. (5 min) [The breaking change in `CHANGES.rst`](link): is the advice enough for a 0.x user?

Skip the rest: tests and snapshots are checked by CI, and the whole diff by the agent review (link).
```

- **At most four stops, 20 minutes in all.** Count on about 150 words or 10 lines of code a minute.
- **Order them by what a mistake costs.** First what cannot change after the release: names of directives, roles and `matlab_*` values, anchors and stable addresses. Then breaking changes against 0.x, the contract between modules, and the code the author is least sure of.
- **Each stop links the exact section or lines and asks one question** that a person can answer without reading more.
- **A person who stops after the first stop has seen the most important thing.**

## The agent review

It runs when the PR is pushed and its CI is green, before a person is asked. It should fail in other ways than the author did, so it changes as much as it can:

- **another system:** a PR written on Linux is reviewed on Windows, and the other way round;
- **another harness, with a model of another vendor** where there is one. A new harness with the same model shares the author's blind spots;
- **a fresh session** that has not seen the author's conversation or conclusions.

Two passes, each in its own session:

1. **As a user.** The session gets the user docs and a real MATLAB project, and neither the spec nor the ticket. It does what the docs promise, then gives wrong input. This pass finds what the specs got wrong, since code, tests and the second pass all start from the specs. A PR that shows a user nothing yet skips it and says so.
2. **Against the contract.** The session gets the ticket, the specs and the diff.

The prompt for the second pass:

```text
Review the branch <branch> against <base> in matlabdomain. Read
.scratch/big-update-try-2/README.md, the ticket <ticket> and the specs it names.
You did not write this code. Change nothing.

Run the test suite on this system first. Then look for:
- code that does not do what its spec says, and specs that are wrong about MATLAB or
  Sphinx (check with MATLAB where it is installed);
- paths, letter case, line endings and encodings on this system;
- a -j 2 build and a second build that differ from a clean one;
- tests that would still pass with the code broken;
- anything a user of 0.x would meet that CHANGES.rst does not name.

For each finding give: important or minor, the file and line, what goes wrong, and the
commands that show it. Leave out what you could not reproduce, or mark it as a question.
End with what you did not check.
```

The report goes on the PR as a comment that says it comes from an agent, and names the system, the harness and the model. The author's session reproduces each finding, then fixes it or answers it there. A second round runs only when an important finding was fixed, and looks at the fix alone.

## Who approves

The agent review does not replace an approval. The rules of `1.0-rc` and `master` ask for one from a code owner who did not push the last commit, and nobody can bypass them. How the PRs of the series get theirs is in [open-points.md](open-points.md).
