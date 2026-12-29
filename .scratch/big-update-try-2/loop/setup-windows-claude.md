# Set up a Windows computer as the reviewer, with Claude Code

For Windows 10 22H2 or Windows 11, on a computer that did not run the loop before. What the loop is, and why it is set up this way: [README.md](README.md).

Run every command in **PowerShell** as your normal user, not as administrator. A command that prints something else than this guide says is the place to stop.

| Folder                     | What it holds                                                  |
| -------------------------- | -------------------------------------------------------------- |
| `C:\src\matlabdomain`      | The clone. The checkouts of a round are cut from it.           |
| `C:\src\matlabdomain-loop` | The loop's own checkout of `1.0-rc`. `loop.py` runs from here. |
| `C:\data`                  | The MATLAB projects that the user pass documents.              |
| `C:\rl`                    | The rounds, their logs, the token file and `poll.cmd`.         |
| `%USERPROFILE%\.config`    | The settings, `matlabdomain-loop.json`.                        |

## 1. Prepare Windows

1. Run `winver`. On Windows 10 it must say version 22H2.
2. On Windows 10, open Settings > Update & Security > Windows Update, and enroll in Extended Security Updates if it offers that. Install all updates.
3. Keep the computer awake while it is plugged in. The screen may turn off:

   ```powershell
   powercfg /change standby-timeout-ac 0
   powercfg /change hibernate-timeout-ac 0
   ```

4. The schedule runs only while you are signed in. A locked screen is fine. In Settings > Accounts > Sign-in options, turn on the setting that uses your sign-in info to finish setting up after an update, so that Windows signs you in again after its own restarts. After a power cut, sign in by hand.

## 2. Install the tools

```powershell
winget install --exact --id Git.Git
winget install --exact --id GitHub.cli
winget install --exact --id astral-sh.uv
irm https://claude.ai/install.ps1 | iex
```

When `winget` is not found, install "App Installer" from the Microsoft Store first. Use the installer above for Claude Code, not npm: the settings pass JSON on the command line, and the `.cmd` file that npm makes can break it.

When the installer of Claude Code says that `.local\bin` is not in your PATH, add it:

```powershell
$old = [Environment]::GetEnvironmentVariable('PATH', 'User')
[Environment]::SetEnvironmentVariable('PATH', "$old;$env:USERPROFILE\.local\bin", 'User')
```

Close PowerShell, open it again, and check:

```powershell
git --version
gh --version
uv --version
claude --version
Test-Path "C:\Program Files\Git\bin\bash.exe"
git config --global core.longpaths true
```

Four versions and `True`. When `claude --version` ends with `Illegal instruction`, the processor is too old for Claude Code, and this computer cannot be the reviewer.

## 3. Sign in to Claude

```powershell
claude
```

Sign in with the account whose plan pays for the reviews, then leave with `/exit`.

Do **not** run `gh auth login`, and cancel each window in which Git asks you to sign in to GitHub. The reviewing agent runs as you, so it could use such a sign-in. Everything it reads is public.

## 4. Get the code and the MATLAB projects

```powershell
git clone https://github.com/sphinx-contrib/matlabdomain.git C:\src\matlabdomain
git -C C:\src\matlabdomain worktree add --detach C:\src\matlabdomain-loop origin/1.0-rc
git clone --depth 1 https://github.com/jasonnicholson/regularizeNd.git C:\data\regularizeNd
git clone --depth 1 https://github.com/matlab2tikz/matlab2tikz.git C:\data\matlab2tikz
git clone --depth 1 https://github.com/petercorke/spatialmath-matlab.git C:\data\spatialmath-matlab
mkdir C:\rl
```

Use public projects only: what a review quotes from them is posted.

## 5. Give the loop its token

`loop.py` posts the reviews, so it needs a token. The agent is started without it.

1. In the browser, signed in to GitHub as the account that posts the reviews, open <https://github.com/settings/tokens> and generate a new **classic** token. Tick `public_repo` and nothing else, and let it expire after the series should be done.
2. Run `notepad C:\rl\loop.env`, and write one line, with the token after the `=`:

   ```text
   GH_TOKEN=
   ```

3. Check it, in a PowerShell window that you **close right after**, since it holds the token:

   ```powershell
   $env:GH_TOKEN = (Get-Content C:\rl\loop.env) -replace '^GH_TOKEN=', ''
   gh auth status
   gh api repos/sphinx-contrib/matlabdomain --jq .permissions.push
   ```

   The first names the account and the scope `public_repo`; it may also say that `read:org` is missing, which the loop does not need. The second prints `true`.

## 6. Write the settings

```powershell
mkdir -Force $env:USERPROFILE\.config
copy C:\src\matlabdomain-loop\.scratch\big-update-try-2\loop\config.example.claude.json $env:USERPROFILE\.config\matlabdomain-loop.json
notepad $env:USERPROFILE\.config\matlabdomain-loop.json
```

The folders are those of this guide already. Change one line, `private`: your Windows user name, the computer's name (`hostname` prints it), and every other string that must never be posted. A review with one of them in it is not posted.

## 7. Try it

```powershell
cd C:\src\matlabdomain-loop\.scratch\big-update-try-2\loop
uv run --no-project python -I loop.py status
uv run --no-project python -I loop.py check-agent
```

- `status` prints one line for each open PR of the series. So the token can read.
- `check-agent` prints `the agent wrote C:\rl\check-agent-...\ok.txt`, usually within a minute. So Claude runs without questions, with the model and the settings of a real round. When it fails, the reason is in `agent.log` in that folder.

Both change nothing on GitHub.

## 8. Take over from the old reviewer

**Two computers must never run the reviewer at once.** The lock is a file on one computer, and the second would run the same round again.

1. **On the old computer**, stop the schedule:

   ```powershell
   schtasks /Change /TN "matlabdomain review loop" /DISABLE
   ```

2. Run `loop.py status` as in step 7, until no PR shows `review:running`.
3. **On the new computer**, run one round by hand, when a PR shows `review:requested`:

   ```powershell
   uv run --no-project python -I loop.py reviewer
   ```

   It prints nothing until the round ends, which can take hours on an old computer. The last line names the PR, the round and the new label. The review is on the PR. With no PR waiting it prints `nothing waits for the reviewer`: go on, and look at the first round that the schedule runs.

4. **On the new computer**, start the schedule:

   ```powershell
   copy C:\src\matlabdomain-loop\.scratch\big-update-try-2\loop\poll.cmd C:\rl\poll.cmd
   schtasks /Create /TN "matlabdomain review loop" /SC MINUTE /MO 10 /TR C:\rl\poll.cmd
   schtasks /Run /TN "matlabdomain review loop"
   ```

   A console window opens for each run and stays while a round runs. Do not close it. After a minute, `Get-Content C:\rl\poll.log -Tail 5` shows what the run said.

## When something goes wrong

| What you see                                                    | What to do                                                                                                                                                                                                  |
| --------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A round failed                                                  | `Get-Content C:\rl\reviewer.log -Tail 20`, then `agent.log` in the newest folder `C:\rl\pr...`.                                                                                                             |
| `the agent ended with exit code 1`                              | The end of `agent.log` says why. Most likely the sign-in has ended (run `claude`) or the plan's usage limit is reached (wait for the reset).                                                                |
| `TLS handshake timeout` or `error connecting to api.github.com` | The loop tried GitHub again and could not reach it. `Get-Content C:\rl\net.log -Tail 5` says whether only GitHub was out of reach, and through which adapter: see "Both systems" in [README.md](README.md). |
| `the agent ran out of time`                                     | Raise `agent_timeout_minutes` in the settings, to 230 at most: the first round has two passes, and the author's side reports a round of more than 8 hours as stuck.                                         |
| The PR has `review:needs-maintainer` after two faults           | Remove the cause, then set the label back to `review:requested` on GitHub.                                                                                                                                  |
| `has a pending review of yours`                                 | Submit or discard the review that you started in the browser.                                                                                                                                               |
| `a round is running`, but none is                               | The computer stopped during a round. The lock ends by itself, 7 hours after the round began. Sooner: see in Task Manager that no `claude` and no `python` runs, then delete `C:\rl\reviewer.lock`.          |
| `poll.log` gets no new lines                                    | You are signed out, or the computer slept.                                                                                                                                                                  |

To pause: `schtasks /Change /TN "matlabdomain review loop" /DISABLE`. To go on: the same with `/ENABLE`.

## MATLAB is optional

A round uses MATLAB where it is installed, to settle what `help`, `which` and `meta.class` say. Without it, the review lists such claims under "Not checked". The gauntlet needs no MATLAB and is not part of the loop: run it on any computer.
