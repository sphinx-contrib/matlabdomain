# The review loop: how it runs

[review.md](../review.md) says what the loop is. This folder runs it:

- [loop.py](loop.py) reads GitHub, says who acts next, and does every step that needs no agent. It is the only thing that posts for the reviewer.
- [author.md](author.md) is what a session on the author's system does in one run.
- [review-prompt.md](../review-prompt.md) is what a session on the reviewer's system does.
- [config.example.json](config.example.json) is the settings file of one system, with GitHub Copilot CLI as the reviewer. [config.example.claude.json](config.example.claude.json) is the same with Claude Code.
- [setup-windows-claude.md](setup-windows-claude.md) sets up a new Windows computer as the reviewer, step by step, and [poll.cmd](poll.cmd) is what its schedule starts.
- [test_loop.py](test_loop.py) tests what `loop.py` decides and refuses. Nothing in it reaches GitHub.

## The commands

Run them as `uv run --no-project python -I loop.py COMMAND`, from this folder. Below, `loop` stands for that.

| Command                               | Who runs it  | What it does                                                                               |
| ------------------------------------- | ------------ | ------------------------------------------------------------------------------------------ |
| `loop status`                         | anyone       | One line for each open PR of the series: label, round, checks, open threads, who is next.  |
| `loop author`                         | the author   | The same as JSON. With `--claim`: one step to do, kept from other sessions.                |
| `loop request <pr>`                   | the author   | Asks for the next round. Refuses while the checks are not green or a thread has no answer. |
| `loop post <pr> <folder>`             | both         | Posts `answers.json`, or `review.json` and `replies.json`. `--dry-run` posts nothing.      |
| `loop close <pr> <summary.md>`        | the author   | Ends the review of a clean PR: posts the table, takes the PR out of draft.                 |
| `loop needs-maintainer <pr> <msg.md>` | the author   | Asks the maintainer, with one comment.                                                     |
| `loop tidy`                           | the author   | Removes the worktree and the local branch of each merged PR. `--dry-run` only fetches.     |
| `loop reviewer`                       | the reviewer | Tidies what ended rounds left, then runs one round on the lowest PR that waits.            |
| `loop settle <pr>`                    | the reviewer | Sets the label after a round that was posted by hand.                                      |
| `loop check-agent`                    | the reviewer | Tries the agent's command of the settings on a request that writes one file.               |
| `loop labels`                         | once         | Creates the five labels on GitHub.                                                         |

`<pr>` is the number on GitHub (381), not the number in the series (1).

## What the script will not do

- Post text that holds a string of `private` in the settings, or the home folder of the system.
- Post while the signed-in user has a pending review on that PR. GitHub allows one, so a review that the maintainer has started in the browser stops the loop on that PR until it is submitted or discarded.
- Post a review whose summary, findings or round checks are not in the form of the prompt. The round counts as failed. A round that fails twice goes to the maintainer.
- Merge anything, or push anything.
- Remove anything on GitHub, or anything that would be lost: see "What a round leaves" and "After a merge".

A finding on a line that the diff does not show moves to the nearest line that it shows, and says so. GitHub refuses a whole review for one such line.

## Which PR is started next

`loop author` starts the lowest PR of the series that has a ticket and no pull request yet, while fewer than three are open and none is an unlabeled draft. The step names the branch, the branch to cut it from and the file of the ticket.

- **A ticket** is a file `NN-pr-NN-slug.md` in the `issues` folder of any folder of `.scratch`, on `1.0-rc`. The second number is the PR's number in the series, and its branch is `1.0-pr-NN-slug`. A later stack keeps its tickets in a folder of its own and goes on from the highest number in use. Two tickets with one PR number stop the command, which names both.
- **To set a PR aside**, close its pull request and leave its branch on GitHub. The loop does not start that ticket again, and goes on with the next one. Reopen the pull request to bring it back: it is then reviewed like any other. `loop tidy` removes nothing of a PR that was closed without a merge.
- **A draft without a label** holds the whole series: nothing new is started while one is open. Close the pull request of a PR that waits for later work, so that the series goes on.

## Both systems

Each system runs `loop.py` from a checkout of `1.0-rc` of its own, and never from the PR under review. So a PR cannot change the loop that reviews it. In a clone of the repository:

```bash
git worktree add --detach ../matlabdomain-loop <remote>/1.0-rc
```

Before each run, move it to the newest `1.0-rc`:

```bash
git -C ../matlabdomain-loop fetch <remote> 1.0-rc
git -C ../matlabdomain-loop checkout --detach FETCH_HEAD
```

The settings are a JSON file outside the repository: `~/.config/matlabdomain-loop.json`, or the file that `--config` or `MATLABDOMAIN_LOOP_CONFIG` names. Copy [config.example.json](config.example.json). The author's system needs no settings; `private` is worth having on both.

| Setting                 | What it is                                                                                                                                                                  |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `work_dir`              | Where the runs, their logs and `state.json` go. Keep it short on Windows.                                                                                                   |
| `repo_dir`              | The reviewer's clone, from which the two worktrees of a round are cut.                                                                                                      |
| `agent`                 | The command of the reviewing agent. `{prompt}` is one line that names the request file; `{output}` the folder, `{src}` and `{base}` the checkouts of the head and the base. |
| `agent_timeout_minutes` | After this, the agent and what it started are stopped, and the round has failed.                                                                                            |
| `matlab_projects`       | Folders or git URLs for the user pass. A PR gets one of them by its number.                                                                                                 |
| `private`               | Strings that must never be posted: names, folders, the name of a private project.                                                                                           |
| `env_file`              | A file of `NAME=VALUE` lines that sign `gh` and `git` in. The agent is started without them.                                                                                |

## The reviewer's system

Two accounts are at work there, and the loop keeps them apart:

- **`loop.py` posts.** Its `gh` and `git` need the account that may write to the PR. Where that account is signed in through environment variables, name the file that holds them as `env_file`: lines of `NAME=VALUE`. Only `gh` and `git` get them.
- **The agent reviews.** It is started without those variables, so the agent's CLI stays signed in to its own account, and the agent holds no token that can post. It needs none: `loop.py` hands it the PR and its threads as files.

Set it up once. For Claude Code on Windows, follow [setup-windows-claude.md](setup-windows-claude.md) instead of this list:

1. Write the settings from [config.example.json](config.example.json), or from [config.example.claude.json](config.example.claude.json) for [Claude Code](#claude-code-as-the-reviewer): `~/.config/matlabdomain-loop.json`.
   - `agent` is GitHub Copilot CLI without questions. Put the model's ID after `--model`. The model and effort that do the review are asked for in the first sentence of `-p`: `Use a Sol xHigh subagent for all of the work.`
   - The `--deny-tool` rules keep the agent from `gh`, from pushing and from committing.
   - The agent starts in the checkout of the head. Where its command limits the folders the agent may use, add the output folder and the checkout of the base: `--add-dir {output} --add-dir {base}`.
2. `loop check-agent` shows that the command runs unattended and can write to the output folder.
3. `loop status` shows that `gh` reaches GitHub with the variables of `env_file`.
4. Let the system run this every ten minutes. On Windows, Task Scheduler starts a copy of [poll.cmd](poll.cmd) in `C:\rl`:

   ```bat
   schtasks /Create /TN "matlabdomain review loop" /SC MINUTE /MO 10 /TR C:\rl\poll.cmd
   ```

A run that finds a round in progress ends at once. Failures are in `reviewer.log`.

A call to GitHub that fails for a reason that passes, such as a lost connection or a fault on GitHub's side, is tried again after 5, 20 and 60 seconds, on both systems. A review, a reply or a comment is tried again only when the call never reached GitHub, so that none is posted twice.

Each such failure of the network, tried again or not, adds a line to `net.log` in `work_dir`, so that the cause can be found later. The line is a JSON object: the time with its offset from UTC, the call, its error, and a probe of `api.github.com` and of `www.google.com`, which is not GitHub's. A probe gives the IPv4 addresses that the name resolved to, and for each of the first three the local address the connection went out from, which names the network adapter, and the milliseconds until TCP and until TLS were up, or the error. So the log tells:

| What the probes show                                | Where the fault likely is                                                    |
| --------------------------------------------------- | ---------------------------------------------------------------------------- |
| Both hosts fail                                     | This system or its network: the adapter, the router, the provider.           |
| GitHub fails, Google answers                        | The way to GitHub, or GitHub itself: compare the time with githubstatus.com. |
| Some of GitHub's addresses fail, others answer      | Some of GitHub's servers, or the way to them.                                |
| Both answer, but the call failed                    | The fault passed within seconds, or is in `gh`: see the error.               |
| The local address changes from one line to the next | Another adapter took over, such as Wi-Fi in place of the cable.              |

To stop the loop: `schtasks /Change /TN "matlabdomain review loop" /DISABLE`. A PR that holds `review:running` is taken up again when the loop is back.

### Claude Code as the reviewer

[config.example.claude.json](config.example.claude.json) holds the command. What it settles:

- **The model is not the author's.** The author's side runs on an Opus model, so the reviewer runs on a Fable model. Both are of one vendor, so they share more blind spots than two vendors do: [review.md](../review.md) says when that is accepted.
- **The deny rules hold in `bypassPermissions` too.** On Windows with Git Bash, a `Bash(...)` deny rule also turns the PowerShell tool off, so no second shell goes around the rules. Do not set `CLAUDE_CODE_USE_POWERSHELL_TOOL`.
- **Each session is fresh.** `autoMemoryEnabled` is off, so no round leaves notes for the next, and no settings, plugins or MCP servers of the user are loaded.
- **Slow commands may finish.** A command may run for 10 minutes, and for an hour when the agent asks for it. The defaults are 2 and 10 minutes, too short for the test suite on an old computer.
- `agent.log` holds the whole session, one JSON object a line.

A usage limit of the plan makes the agent fail like any other fault. Two failures in a row give the PR `review:needs-maintainer`. Once the limit has reset, set `review:requested` again: the count of failures then starts over.

### Moving the reviewer to another system

Only one system may run `loop reviewer`. The lock is a file on one system, and a run also takes up a PR that holds `review:running`, so a second system would run the same round again.

1. On the old system, stop the schedule: `schtasks /Change /TN "matlabdomain review loop" /DISABLE`.
2. Wait until `loop status` shows no `review:running`.
3. Set up the new system as above, and start its schedule last.

Nothing else moves: the state of a review is on GitHub. The gauntlet is not part of the loop, and can stay on the old system.

## What a round leaves

A round works in a folder of its own in `work_dir`, `pr<number>-r<round>-<time>`:

- `src` and `base`: the PR's head and its base commit, each a detached worktree of `repo_dir`. The agent starts in `src`, and the request names both.
- `user`, `contract` or `follow-up`: the output folder of each pass. It holds the request, `pr.json` and `threads.json`, the agent's log and session, what it wrote, and every file it made. [review-prompt.md](../review-prompt.md) tells the agent to write nowhere else, and to make no branch, worktree or clone.

When the round ends, failed or not, the loop deletes `src` and `base` and takes them out of the repository with `git worktree remove --force`. It first removes each link and junction in them without following it, so nothing outside them goes. A file that a process still holds keeps a folder: the loop tries again after 1, 2, 4, 8 and 16 seconds, then writes the reason to `reviewer.log` and goes on. The round does not fail for it.

`loop reviewer` tidies at the start of each run, inside its lock, also when no PR waits. No round runs then, so each worktree in `work_dir` is left over, from a killed round or a removal that failed. It removes:

- Each worktree of `repo_dir` whose folder is in `work_dir`, unless it is locked. A branch checked out in one goes too, unless it has a commit that is not in `1.0-rc`, or it is the branch of a PR that was closed without a merge.
- The folder of each round of a PR that has merged.

The folders of a PR that is open, or that was closed without a merge, stay: such a PR is set aside, and can be reopened. So do the folders of `loop check-agent`, and every other file in `work_dir`. What it cannot remove, it names in `reviewer.log`, and tries again at the next run.

## The author's system

A schedule starts a fresh session every 15 minutes, with this prompt:

```text
Go to <the checkout of 1.0-rc for the loop>, move it to the newest 1.0-rc,
then read .scratch/big-update-try-2/loop/author.md there and do one step.
```

A session that finds nothing to do ends in one line. Sessions must be allowed to run git, gh and uv without asking, and to push to the branches of the series.

## After a merge

A merged PR leaves a worktree and a local branch on the author's system. GitHub removes the branch there; `loop tidy` removes the two here, at the start of each run of the author's side. It looks at the 200 PRs that merged last, and handles the branch of each PR of this repository that merged into `1.0-rc` or into a branch of the series, whatever its name.

It removes a branch only when none of these holds. Otherwise it prints a `kept:` line with the first that does:

| Reason to keep                               | What ends it                                                            |
| -------------------------------------------- | ----------------------------------------------------------------------- |
| The branch is still on GitHub.               | Delete it there.                                                        |
| It has commits that the merged PR lacked.    | Nothing by itself: look at the commits, then remove the branch by hand. |
| Its commits are not in `1.0-rc` yet.         | The branch it merged into merges.                                       |
| It is in the main checkout or the loop's.    | Check out another branch there.                                         |
| The folder of its worktree is missing.       | `git worktree repair`, or `git worktree prune`.                         |
| Another worktree is inside its worktree.     | Remove the inner worktree.                                              |
| Its worktree is locked.                      | `git worktree unlock`.                                                  |
| Git cannot read the state of its worktree.   | Repair the worktree.                                                    |
| Its worktree has changed or untracked files. | Delete or move the files that the line names.                           |

Ignored files, such as `.venv`, do not count, and go with the worktree.

What it runs: `git worktree remove` without `--force`, which refuses a worktree that is not clean, then `git branch -D`, after it has checked once more that every commit of the branch is in `1.0-rc`. A file or a commit that arrives during the run keeps what it is in. `tidy` never runs `git worktree prune`, and touches nothing on GitHub. It also fetches with `--prune`, and drops the claims that are too old to hold.

`loop tidy --dry-run` fetches without `--prune` and prints what a run would do.

What `tidy` leaves, to remove by hand when the last PR of the series has merged:

- On the author's system: the schedule, the loop's checkout, and `state.json` in `work_dir`.
- On the reviewer's system: the scheduled task, the loop's checkout, the settings file, and `work_dir` with the round folders of the PRs that were set aside.
- On GitHub: the five `review:` labels.

## Running a round by hand

Give a fresh session one of the requests at the top of [review-prompt.md](../review-prompt.md), with an output folder. Then:

```bash
loop post <pr> <folder> --dry-run
loop post <pr> <folder>
loop settle <pr>
```

## Tests

```bash
uv run --no-project --with pytest pytest test_loop.py -o addopts=""
```
