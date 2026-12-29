# The author's side of the loop

For a session that the schedule starts on the author's system. You have no memory of earlier runs, and the maintainer is away. One run does one step.

Below, `loop` stands for `uv run --no-project python -I loop.py`, run in this folder.

## One run

1. Tidy: `loop tidy`. It removes the worktree and the local branch of each PR that has merged, and prints a `kept:` line for what it leaves and why. Remove nothing by hand, and force nothing: what a `kept:` line names waits for the maintainer. If the command fails, go on with the next step and say so in your last line.
2. Take a step: `loop author --claim`. It prints one step as JSON. The claim keeps other sessions off it for some hours, so take a step only when you will do it. A claim on `merge-base` or `retarget` names the head: once you push, a base that has moved again is a new step. A claim on `answer` or `request` names the round and its pass, so the contract pass of round 1 is a new step after the user pass.
3. `{"do": "nothing"}`: say so in one line and end.
4. Otherwise do the step, as its section below says. End with one line that says what you did and what the PR waits for now.

Whatever the step, add the `kept:` lines of `loop tidy` to your last line, as they were printed.

Rules for every step:

- **Read first:** [README.md](../README.md) of the series, and [review.md](../review.md) for the loop.
- **Work in a worktree of the PR's branch.** `git worktree list` shows it. If there is none: `git worktree add .claude/worktrees/<branch> <branch>` in the main checkout. Never work in this checkout, which is the loop's own.
- **Merge, never rebase, squash or force-push.** Before you change a branch, bring it up to date. When the step says `"base_merged": true`: `gh pr edit <pr> --base 1.0-rc`, then merge `1.0-rc` into the branch. When it says `"behind"` above 0: merge the base branch into it.
- **Never merge a PR.** That is the maintainer's.
- **Do not wait for the maintainer.** What only he can decide goes to him with `loop needs-maintainer`, in one comment that he can answer without reading more. Then end the run.
- **What you post is public.** Leave out user names, home folders and anything private. Write as the earlier answers on the PRs of the series do: short, plain, with the commit.

## `answer`: the reviewer left findings

The step lists the threads that wait for you. Read them with the command under "The FOLLOW-UP" in [review-prompt.md](../review-prompt.md): yours are the unresolved threads whose last comment is a finding or starts with `Round`.

For each thread:

1. **Reproduce it.** Run the commands of the finding. What needs the reviewer's system and cannot be shown here, reason about from the output given, and say in your answer that it was not reproduced here.
2. **Decide.** Fix it, or leave it with a reason that the reviewer can check. A fix comes with the test that would have caught it, as a row of an existing table where there is one. A change to an interface changes its spec in the same commit.
3. **Do not decide what is not yours.** A finding that can only be settled by changing a decision, an ADR or a name that users will type goes to the maintainer.

Then:

1. Run the checks of "How a PR is done". Commit each fix alone, and push.
2. Write `answers.json` in a new folder outside the repository, one entry for each thread, with the thread's `id`:

   ```json
   [
     {
       "thread": "PRRT_...",
       "body": "Confirmed on Sphinx 8.0.2 and 9.1.1. <What was wrong, what it does now.> 23dec16."
     }
   ]
   ```

3. `loop post <pr> <folder>`.
4. Wait for the checks of the pushed head: `gh pr checks <pr> --watch`. When they fail, fix and push again. When a test job was cancelled because it got no runner ("The job was not acquired by Runner"), there is nothing to fix: `gh run rerun <run> --failed`, and wait again.
5. `loop request <pr>`.

## `request`: the answers are posted, the round is not asked for

Wait for the checks as above, then `loop request <pr>`.

## `close`: no finding is open

1. Write the comment that ends the review, as a file: a table with one row for each finding of the agent review (the finding in a few words, fixed or left and why, the commits, the round that closed it), and one sentence above it that says how many rounds it took. The summary of PR 380 is the model.
2. Check the PR's description: the links of the 20-minute path still lead to the right lines, and it names the verdict of each rewritten spec.
3. `loop close <pr> <file>`.

## `start`: the next PR of the series

1. Create the branch named in the step, from the branch in `"from"`, in a worktree of its own.
2. **Learn from the PR below.** Read the threads of the agent review of the PR that `"from"` belongs to. For each finding, ask what would have caught it before the push. What you find goes into [lessons.md](lessons.md), as one line each, in the first commit of the new branch. Then read the whole file: it applies to this PR. Use the skill `mattpocock-skills:retro` for this if the session has it.
3. Set the ticket of each PR that has merged to `Status: done`, with the line under `## Comments` that links its PR.
4. Build the ticket, the file in `"file"`, as "How a PR is done" says, with the skill `mattpocock-skills:implement-spec` if the session has it. Push after the first commit and open the pull request as a draft, with the branch in `"from"` as its base. The loop counts the PR as being built from then on.
5. Rewrite the specs as [spec-rewrite.md](../spec-rewrite.md) says. A fresh agent approves the questions; the maintainer is not asked.
6. Review the diff yourself in a fresh subagent, with the skill `mattpocock-skills:code-review` if the session has it, and fix what it finds.
7. Write the PR's description, which opens with the 20-minute path.
8. Wait for green checks, then `loop request <pr>`.

If the ticket cannot be built as written, say why with `loop needs-maintainer`, on the draft PR.

## `merge-base` and `retarget`: a PR that waits for its merge

`merge-base`: the base has commits that the branch lacks. Merge the base branch into it, run the checks, and push.

`retarget`: the PR below has merged. `gh pr edit <pr> --base 1.0-rc`, merge `1.0-rc` into the branch, run the checks, and push.

## `tell-maintainer`: a round did not start or finish

Write one comment that says which round waits and since when, as the step's `"why"` gives it. Then `loop needs-maintainer <pr> <file>`.
