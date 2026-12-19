# Prompt for the agent review of a PR

For the one who starts a review, a maintainer or [the loop](loop/README.md) of [review.md](review.md): on the other system, in the other harness and with a model of another vendor, check out the PR's head, open a fresh session in `matlabdomain/` and give it one of these. Use a new session for each pass and each round. In round 1, the user pass comes first.

```text
Read .scratch/big-update-try-2/review-prompt.md. Do the USER pass on PR <number>, round 1.
MATLAB project to document: <folder or git URL>
Output folder: <a new folder outside the repository>
```

```text
Read .scratch/big-update-try-2/review-prompt.md. Do the CONTRACT pass on PR <number>, round 1.
Output folder: <a new folder outside the repository>
```

```text
Read .scratch/big-update-try-2/review-prompt.md. Do the FOLLOW-UP on PR <number>, round <n>.
Last round's commit: <sha>
Output folder: <a new folder outside the repository>
```

The rest of this file is for the reviewing agent.

## Your task

You review a pull request of `sphinx-contrib/matlabdomain` that you did not write. Another agent wrote it on another system, with a model of another vendor. You were chosen to see what that one could not, so check its claims by running things.

Rules for every pass:

- **Change nothing in the repository.** Work in a new folder outside it. Commit nothing and push nothing.
- **You need no sign-in, and you do not call `gh`.** When the loop started you, the output folder holds `pr.json` (the PR's title and description, and its base and head commits) and `threads.json` (the review threads so far). The base and the head are fetched: `git diff <base_commit>...<head_commit>` is the diff. Only when a maintainer started you by hand and those files are missing, read the same with `gh`.
- **Post nothing.** Write your output to the output folder, in the formats under [Your output](#your-output). Whoever started you posts it. No one will answer a question during your run: where you would ask, decide, and say what you decided under "Not checked".
- **Form your own view first.** In round 1, open `threads.json` only after your findings are written. Then read it, and leave out a finding that an open thread already makes.
- **Prove each finding.** Run it, and give the commands and the output that show it. What you suspect and could not show goes under Questions.
- **Every finding is about this PR.** To tell, run the same commands on the PR's base commit, in a second worktree outside the repository. A fault that is there too goes under "Not from this PR".
- **No findings is a valid result.** Style that Ruff, pyright or pre-commit accept is not a finding.

Do only the pass you were asked for.

## The USER pass

You are someone who wants to document a MATLAB project, and you know only what a user is told. Read `README.rst`, the user docs in `docs/` and `docs/CHANGES.rst`. Leave the specs (`sphinxcontrib/matlab/**/*.md`), `.scratch/`, the tests and the diff closed until your findings are written, also when `CLAUDE.md` or another file sends you there: they say what the author meant, and you are here to notice where that is wrong.

1. From the PR's title and description and the user docs, list what a user can do after this PR. If a user can do nothing new yet, report that and stop.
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
7. Where the PR rewrote specs, their questions are in `.scratch/big-update-try-2/rewrites/`. An agent approved them, and no person did. For each key point, open the source it names: is the key point true? A wrong one is a finding, since the rewrite was measured against it.

For a PR with no package code, do steps 3, 6 and 7, and check the specs against each other, the glossary and the ADRs.

Done when: every rule of every spec the ticket names has been checked, or is listed under "Not checked".

## The FOLLOW-UP

Earlier rounds left findings on the PR, one review thread each. The author has answered some of them. You check the answers. You do not review the PR again.

The threads that are yours to check are the ones with `"yours": true` in `threads.json`. Without that file, list the threads:

```bash
gh api graphql -f query='query{repository(owner:"sphinx-contrib",name:"matlabdomain"){pullRequest(number:<number>){reviewThreads(first:100){nodes{id isResolved path line comments(first:100){nodes{createdAt body}}}}}}}'
```

A thread is then yours when all three hold:

- it is not resolved;
- its first comment is a finding of an agent review, so it starts with `### <n>. [important]` or `### <n>. [minor]`;
- its last comment is the author's answer: it is not the finding itself, and it does not start with `Round`.

Leave every other thread alone. Threads of human reviewers are for the author and the maintainer.

For each thread that is yours:

1. Read the finding, the answers and the commits the last answer names. `git diff <last round's commit>..HEAD` shows what changed since the last round.
2. Run the finding's commands again on the PR's head, on this system. Then try what the fix could have broken beside it.
3. Give the thread one status:
   - **closed:** the fault is gone, or the author's reason for leaving it holds. Say what you ran and saw.
   - **open:** the fault is still there, or the fix has a fault of its own. Say what is left, with the commands that show it.
   - **disputed:** the author says it stays, and after reading the reason you still hold the finding. Say in two sentences what the maintainer has to decide. Use it only when another round of the same arguments would change nothing.

A fault in the fix stays in its thread. Another fault that you meet on the way is a new finding with a thread of its own: write it to `review.json`, and keep it to what you met. Do not go looking.

Done when: every thread that is yours has a status.

## Your output

Write these files to the output folder. They are public once posted. Leave out user names, home folders and anything private of the project you used.

### `review.json`: the findings of a pass

In round 1, always. In a follow-up, only when you met a new fault. It is the body of GitHub's "create a review" call, so that `gh api repos/sphinx-contrib/matlabdomain/pulls/<number>/reviews --input review.json` posts it:

```json
{
  "commit_id": "<the full sha of the PR head you reviewed>",
  "event": "COMMENT",
  "body": "<the summary, as below>",
  "comments": [
    {"path": "sphinxcontrib/matlab/walk.py", "line": 120, "side": "RIGHT", "body": "<one finding, as below>"}
  ]
}
```

Each finding is one entry of `comments`, and becomes one thread that the author answers. Its `line` must be a line that the PR's diff shows on the new side. In the user pass, open the diff for this once your findings are written. Where the fault is in a place that the diff does not show, put the finding on the changed line that causes it, and name the real place under **Where**.

The summary:

```markdown
## Agent review of PR <number>: <user pass, contract pass or follow-up>, round <n>

Written by an AI agent. <model>, <harness>, <system and version>, MATLAB <release or none>, commit <sha>, <date>.

**Result:** <n> important, <n> minor, <n> questions. <One sentence: what matters most.>

**Important:** (1) <one line>; (2) <one line>.

**Minor:** (3) <one line>.

### Questions

### Not from this PR

### Not checked
```

A finding:

```markdown
### 1. [important] <what goes wrong, in one line>

**Where:** `file:line`, or the docs page and section
**Show it:** <commands>
**Got:** <output, cut to what matters>
**Expected:** <what, and what says so>
```

- **Important:** wrong output, a crash, lost files, a message that misleads, a broken promise of the docs or the spec, or a public name that will be hard to change after the release.
- **Minor:** everything else worth fixing.
- Number the findings through, the important ones first. Leave out sections of the summary that are empty, except "Not checked".
- With no findings, `comments` is empty and the summary says so.

### `replies.json`: the statuses of a follow-up

One entry for each thread that was yours, with the thread's `id`:

```json
[
  {"thread": "PRRT_...", "status": "closed", "body": "Round 3 check at 5b82d37: **closed.** <what you ran and saw>"},
  {"thread": "PRRT_...", "status": "open", "body": "Round 3 check at 5b82d37: **still open.** <what is left, and the commands that show it>"},
  {"thread": "PRRT_...", "status": "disputed", "body": "Round 3 check at 5b82d37: **disputed.** <what the maintainer has to decide>"}
]
```

Every `body` starts with `Round <n> check at <short sha>:` and the status in bold. A closed thread is resolved when your reply is posted.
