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

It starts when the PR is pushed and its CI is green, and it runs without the maintainer until no finding is open. It should fail in other ways than the author did, so it changes as much as it can:

- **another system:** a PR written on Linux is reviewed on Windows, and the other way round;
- **another harness, with a model of another vendor** where there is one. A new harness with the same model shares the author's blind spots. Where no other vendor is at hand, a model of the same vendor that is not the author's reviews, and the summary names it;
- **a fresh session** for each pass and each round, which has not seen the author's conversation or conclusions.

The prompt for every session is in [review-prompt.md](review-prompt.md).

### Round 1: two passes

1. **As a user.** The session gets the user docs and a real MATLAB project, and neither the specs nor the ticket. This pass finds what the specs got wrong, since code, tests and the second pass all start from the specs.
2. **Against the contract.** The session gets the ticket, the specs and the diff.

Each pass goes on the PR as one review. Its summary names the model, the harness and the system, so anyone can see later how the PR was reviewed. Each finding is a thread of that review, on the line it is about, with the commands that show it.

### The rounds after: thread by thread

1. **The author's session answers in each thread.** It reproduces the finding and replies with the commit that fixes it, or with the reason it stays. Then it pushes and waits for green CI.
2. **The reviewer checks each answer** in a fresh session on its own system, and replies in the thread with one status. **Closed:** it resolves the thread. **Open:** it says what is left. **Disputed:** it still holds a finding that the author leaves as it is.
3. A fault in a fix stays in its thread. Another fault that the reviewer meets on the way is a new finding with a thread of its own.

This repeats until every thread of the agent review is resolved. The author's session then posts one comment with a table of the findings (the verdict, the commits and the round that closed each), and takes the PR out of draft.

While a PR is under review, its branch only gets new commits: no force-push, no rebase and no squash. So a round can look at what changed since the round before, and every reply names commits that stay.

### Whose turn it is

One label on the PR says who acts next. The loop on each system looks for its label; a maintainer who runs a round by hand sets it the same way. [loop/](loop/README.md) holds the script that runs the loop, and how to set it up.

| Label                       | Who acts       | What they do, and the label they set after                                                   |
| --------------------------- | -------------- | -------------------------------------------------------------------------------------------- |
| none, and the PR is a draft | the author     | Builds the PR. Once it is pushed and CI is green: `review:requested`.                        |
| `review:requested`          | the reviewer   | Sets `review:running`, and runs round 1 or a follow-up on the PR's head.                     |
| `review:running`            | the reviewer   | Posts the output. Then `review:findings` when a thread is open, `review:clean` when none is. |
| `review:findings`           | the author     | Answers each open thread, pushes, waits for green CI: `review:requested`.                    |
| `review:clean`              | the author     | Posts the table of the findings, takes the PR out of draft, and removes the label.           |
| `review:needs-maintainer`   | the maintainer | Decides, in the thread or on the PR, and sets the label of whoever acts next.                |

The reviewer's output is posted by the loop and not by the reviewing agent, after a check for private text: user names, home folders, the project used.

### When the maintainer is asked

Either side sets `review:needs-maintainer`, with one comment that says what to decide, when:

- a thread is disputed;
- a finding can only be settled by changing a decision, an ADR, or a name that users will type;
- eight rounds have not ended it;
- a round did not start within six hours, or did not finish.

The loop stops on that PR until the maintainer has decided. The PRs above it in the series go on.

## Who decides

The maintainer who leads the series (Jason) reads the whole PR with the reports and their answers, takes the time it needs, and merges into `1.0-rc`. No approval of another maintainer is required there. The 20-minute path is for the other maintainers: their reviews are welcome at any time, also after the merge, and a late one is answered and becomes a ticket where it changes something.
