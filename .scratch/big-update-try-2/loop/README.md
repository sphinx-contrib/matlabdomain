# The review loop: how it runs

[review.md](../review.md) says what the loop is. This folder runs it:

- [loop.py](loop.py) reads GitHub, says who acts next, and does every step that needs no agent. It is the only thing that posts for the reviewer.
- [author.md](author.md) is what a session on the author's system does in one run.
- [review-prompt.md](../review-prompt.md) is what a session on the reviewer's system does.
- [config.example.json](config.example.json) is the settings file of one system.
- [test_loop.py](test_loop.py) tests what `loop.py` decides and refuses. Nothing in it reaches GitHub.

## The commands

Run them as `uv run --no-project python -I loop.py COMMAND`, from this folder. Below, `loop` stands for that.

| Command                               | Who runs it  | What it does                                                                                |
| ------------------------------------- | ------------ | ------------------------------------------------------------------------------------------- |
| `loop status`                         | anyone       | One line for each open PR of the series: label, round, checks, open threads, who is next.   |
| `loop author`                         | the author   | The same as JSON. With `--claim`: one step to do, kept from other sessions.                 |
| `loop request <pr>`                   | the author   | Asks for the next round. Refuses while the checks are not green or a thread has no answer.  |
| `loop post <pr> <folder>`             | both         | Posts `answers.json`, or `review.json` and `replies.json`. `--dry-run` posts nothing.       |
| `loop close <pr> <summary.md>`        | the author   | Ends the review of a clean PR: posts the table, takes the PR out of draft.                  |
| `loop needs-maintainer <pr> <msg.md>` | the author   | Asks the maintainer, with one comment.                                                      |
| `loop reviewer`                       | the reviewer | Runs one round on the lowest PR that waits: the agent, the checks of its output, the posts. |
| `loop settle <pr>`                    | the reviewer | Sets the label after a round that was posted by hand.                                       |
| `loop check-agent`                    | the reviewer | Tries the agent's command of the settings on a request that writes one file.                |
| `loop labels`                         | once         | Creates the five labels on GitHub.                                                          |

`<pr>` is the number on GitHub (381), not the number in the series (1).

## What the script will not do

- Post text that holds a string of `private` in the settings, or the home folder of the system.
- Post while the signed-in user has a pending review on that PR. GitHub allows one, so a review that the maintainer has started in the browser stops the loop on that PR until it is submitted or discarded.
- Post a review whose summary, findings or round checks are not in the form of the prompt. The round counts as failed. A round that fails twice goes to the maintainer.
- Merge anything, or push anything.

A finding on a line that the diff does not show moves to the nearest line that it shows, and says so. GitHub refuses a whole review for one such line.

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

| Setting                 | What it is                                                                                                     |
| ----------------------- | -------------------------------------------------------------------------------------------------------------- |
| `work_dir`              | Where the runs, their logs and `state.json` go. Keep it short on Windows.                                      |
| `repo_dir`              | The reviewer's clone, from which the worktree of a round is cut.                                               |
| `agent`                 | The command of the reviewing agent. `{prompt}` is one line that names the request file; `{output}` the folder. |
| `agent_timeout_minutes` | After this, the agent and what it started are stopped, and the round has failed.                               |
| `matlab_projects`       | Folders or git URLs for the user pass. A PR gets one of them by its number.                                    |
| `private`               | Strings that must never be posted: names, folders, the name of a private project.                              |
| `env_file`              | A file of `NAME=VALUE` lines that sign `gh` and `git` in. The agent is started without them.                   |

## The reviewer's system

Two accounts are at work there, and the loop keeps them apart:

- **`loop.py` posts.** Its `gh` and `git` need the account that may write to the PR. Where that account is signed in through environment variables, name the file that holds them as `env_file`: lines of `NAME=VALUE`. Only `gh` and `git` get them.
- **The agent reviews.** It is started without those variables, so the agent's CLI stays signed in to its own account, and the agent holds no token that can post. It needs none: `loop.py` hands it the PR and its threads as files.

Set it up once:

1. Write the settings from [config.example.json](config.example.json): `~/.config/matlabdomain-loop.json`.
   - `agent` is GitHub Copilot CLI without questions. Put the model's ID after `--model`. The model and effort that do the review are asked for in the first sentence of `-p`: `Use a Sol xHigh subagent for all of the work.`
   - The `--deny-tool` rules keep the agent from `gh`, from pushing and from committing.
2. `loop check-agent` shows that the command runs unattended and can write to the output folder.
3. `loop status` shows that `gh` reaches GitHub with the variables of `env_file`.
4. Let the system run this every ten minutes. On Windows, as a file `poll.cmd` that Task Scheduler starts:

   ```bat
   cd /d C:\src\matlabdomain-loop
   git fetch origin 1.0-rc && git checkout --detach FETCH_HEAD
   cd .scratch\big-update-try-2\loop
   uv run --no-project python -I loop.py reviewer >> C:\rl\poll.log 2>&1
   ```

   ```bat
   schtasks /Create /TN "matlabdomain review loop" /SC MINUTE /MO 10 /TR C:\rl\poll.cmd
   ```

A run that finds a round in progress ends at once. Each round keeps its folder in `work_dir`: the request, `pr.json` and `threads.json`, the agent's log and session, and what it wrote. Failures are in `reviewer.log`.

To stop the loop: `schtasks /Change /TN "matlabdomain review loop" /DISABLE`. A PR that holds `review:running` is taken up again when the loop is back.

## The author's system

A schedule starts a fresh session every 15 minutes, with this prompt:

```text
Go to <the checkout of 1.0-rc for the loop>, move it to the newest 1.0-rc,
then read .scratch/big-update-try-2/loop/author.md there and do one step.
```

A session that finds nothing to do ends in one line. Sessions must be allowed to run git, gh and uv without asking, and to push to the branches of the series.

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
