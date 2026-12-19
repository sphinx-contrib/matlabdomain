# Reviewing a PR of the series

Agents and the maintainer who leads the series review the whole PR. The other maintainers are offered 20 minutes of work, on what matters most.

## The 20-minute path

The other maintainers have about 20 minutes for a PR and will not look at everything. So the PR description opens with the path, before its summary:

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

It runs when the PR is pushed and its CI is green, before the maintainer reviews it. It should fail in other ways than the author did, so it changes as much as it can:

- **another system:** a PR written on Linux is reviewed on Windows, and the other way round;
- **another harness, with a model of another vendor** where there is one. A new harness with the same model shares the author's blind spots;
- **a fresh session** that has not seen the author's conversation or conclusions.

Two passes, each in its own session, with the prompt in [review-prompt.md](review-prompt.md):

1. **As a user.** The session gets the user docs and a real MATLAB project, and neither the specs nor the ticket. This pass finds what the specs got wrong, since code, tests and the second pass all start from the specs.
2. **Against the contract.** The session gets the ticket, the specs and the diff.

Every finding comes with the commands that show it. Each report goes on the PR as a comment that names the model, the harness and the system, so anyone can see later how the PR was reviewed.

The author's session then answers on the PR. It reproduces each finding and replies with the commit that fixes it, or with the reason it stays. A second round runs only when an important finding was fixed, and looks at the fix alone.

## Who decides

The maintainer who leads the series (Jason) reads the whole PR with the reports and their answers, takes the time it needs, and merges into `1.0-rc`. No approval of another maintainer is required there. The 20-minute path is for the other maintainers: their reviews are welcome at any time, also after the merge, and a late one is answered and becomes a ticket where it changes something.
