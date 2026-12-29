"""Run the review loop of the 1.0 series: say who acts next on each pull
request, and do every step that needs no agent. What the loop is, and why, is
in review.md, one folder up.

Usage: uv run --no-project python -I loop.py COMMAND ...

Both systems run this file from a checkout of 1.0-rc, never from the pull
request under review. It needs git and a gh that is signed in. The settings of
one system are in a JSON file outside the repository: config.example.json.
"""

import argparse
import contextlib
import dataclasses
import datetime as dt
import json
import os
import re
import shutil
import signal
import socket
import ssl
import stat
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

REPO = "sphinx-contrib/matlabdomain"
SERIES_BASE = "1.0-rc"
HEAD_RE = re.compile(r"^1\.0-pr-(\d+)-")
TICKET_RE = re.compile(r"^\d+-pr-(\d+)-(.+)\.md$")
MAX_OPEN = 3
MAX_ROUNDS = 8
MAX_FAILURES = 2
ROUND_DIR_RE = re.compile(r"^pr(\d+)-r\d+-\d{8}-\d{6}$")
# Seconds to wait before each new try at removing a folder: a process that the
# agent started can hold a file in it for a while after the agent ends.
REMOVE_WAITS = (1, 2, 4, 8, 16)
# Seconds to wait before each new try of a call to GitHub that failed for a
# reason that passes.
GITHUB_WAITS = (5, 20, 60)
# What gh and git print when a call never reached GitHub: nothing can have come
# of it. "dial" is Go's word for opening the connection.
NOT_SENT_RE = re.compile(
    r"\bdial tcp\b|error connecting to|could not resolve host|failed to connect to",
    re.IGNORECASE,
)
# What they print when the connection broke or GitHub had a fault. GitHub may
# have done what the call asked for all the same.
BROKEN_RE = re.compile(
    r"\bHTTP 5\d\d\b|returned error: 5\d\d|\bEOF\b|time(d )?[ -]?out"
    r"|connection (was )?(reset|aborted)|forcibly closed|deadline exceeded"
    r"|stream error|something went wrong while executing your query",
    re.IGNORECASE,
)
# The hosts that a probe of the network connects to, when a call to GitHub
# failed in one of those ways: GitHub's API, and a host that is not GitHub's,
# so that the log shows whether only GitHub was out of reach.
PROBE_HOSTS = ("api.github.com", "www.google.com")
# How many addresses of each host a probe tries, and how long each step of a
# try may take, in seconds.
PROBE_ADDRESSES = 3
PROBE_TIMEOUT = 5

REQUESTED = "review:requested"
RUNNING = "review:running"
FINDINGS = "review:findings"
CLEAN = "review:clean"
MAINTAINER = "review:needs-maintainer"
LABELS = {
    REQUESTED: ("fbca04", "Agent review: the reviewer acts next"),
    RUNNING: ("fbca04", "Agent review: a round is running"),
    FINDINGS: ("d93f0b", "Agent review: the author answers the open threads"),
    CLEAN: ("0e8a16", "Agent review: no finding is open"),
    MAINTAINER: ("5319e7", "Agent review: waits for a decision of the maintainer"),
}

FINDING_RE = re.compile(r"^### \d+\. \[(important|minor)\] \S")
CHECK_RE = re.compile(
    r"^Round (\d+) check at ([0-9a-f]{7,40}): \*\*(closed|still open|disputed)\.\*\*"
)
SUMMARY_RE = re.compile(
    r"^## Agent review of PR (\d+): (user pass|contract pass|follow-up), round (\d+)$"
)
STATUS_WORDS = {"closed": "closed", "open": "still open", "disputed": "disputed"}

# Hours after which a label that waits for the reviewer is reported, and after
# which a claim of the author's side is offered again. A step that brings a
# head up to date is short; a claim on it holds only as long as its head.
STALE_HOURS = {REQUESTED: 6, RUNNING: 8}
CLAIM_HOURS = {"start": 24, "merge-base": 2, "retarget": 2}
DEFAULT_CLAIM_HOURS = 6

PULL_QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      number title body isDraft headRefName headRefOid baseRefName baseRefOid
      labels(first: 30) { nodes { name } }
      reviews(first: 100) { nodes { body commit { oid } } }
      pending: reviews(states: [PENDING]) { totalCount }
      reviewThreads(first: 100) {
        nodes { id isResolved comments(first: 100) { nodes { body url } } }
      }
      commits(last: 1) { nodes { commit { statusCheckRollup { state } } } }
      timelineItems(last: 30, itemTypes: [LABELED_EVENT]) {
        nodes { ... on LabeledEvent { createdAt label { name } } }
      }
    }
  }
}
"""


class LoopError(Exception):
    """A step cannot go on. The message says why, and stays on this system."""


# --------------------------------------------------------------------------
# What a pull request looks like to the loop
# --------------------------------------------------------------------------


@dataclasses.dataclass
class Thread:
    """One review thread: its comments, oldest first."""

    id: str
    resolved: bool
    url: str
    comments: list[str]

    @property
    def is_agent(self) -> bool:
        """Whether a finding of an agent review opened the thread."""
        return bool(self.comments) and bool(FINDING_RE.match(self.comments[0]))

    @property
    def turn(self) -> str:
        """Who acts next on the thread: "author", "reviewer", "maintainer",
        "resolve" (closed by the reviewer, not yet resolved), or "" for a
        thread that the loop leaves alone.
        """
        if self.resolved or not self.is_agent:
            return ""
        if len(self.comments) == 1:
            return "author"
        check = CHECK_RE.match(self.comments[-1])
        if check is None:
            return "reviewer"
        return {"closed": "resolve", "disputed": "maintainer"}.get(check[3], "author")


@dataclasses.dataclass
class Pull:
    """The state of one pull request that the loop reads."""

    number: int
    title: str
    draft: bool
    head: str
    sha: str
    base: str
    labels: list[str]
    reviews: list[tuple[str, str]]  # the body and the commit of each review
    pending: int
    threads: list[Thread]
    ci: str
    labeled: dict[str, str]  # label -> when it was last set
    body: str = ""
    base_sha: str = ""

    @property
    def label(self) -> str:
        """The label of the loop on the pull request, or ""."""
        return next((name for name in LABELS if name in self.labels), "")

    @property
    def series_number(self) -> int:
        """The number of the PR in the series, from the branch name; -1 if none."""
        match = HEAD_RE.match(self.head)
        return int(match[1]) if match else -1

    def open(self, turn: str) -> list[Thread]:
        """Return the threads on which `turn` acts next."""
        return [thread for thread in self.threads if thread.turn == turn]

    def passes(self) -> dict[tuple[str, int], str]:
        """Map each posted agent review, as (pass, round), to its commit."""
        found = {}
        for body, commit in self.reviews:
            summary = SUMMARY_RE.match(body.split("\n", 1)[0].strip())
            if summary and int(summary[1]) == self.number:
                found[summary[2], int(summary[3])] = commit
        return found

    def checks(self) -> list[tuple[int, str]]:
        """Return the (round, commit) of every round check in the threads."""
        found = []
        for thread in self.threads:
            for body in thread.comments:
                check = CHECK_RE.match(body)
                if check:
                    found.append((int(check[1]), check[2]))
        return found

    def last_round(self) -> tuple[int, str]:
        """Return the number and the commit of the last round that ran."""
        rounds = [(rnd, commit) for (_, rnd), commit in self.passes().items()]
        return max(rounds + self.checks(), default=(0, ""))

    def last_pass(self) -> str:
        """Return the pass of the last round: "user" or "contract" in round 1,
        whichever ran last, and "follow-up" after it; "" before any round.
        """
        rnd = self.last_round()[0]
        if rnd > 1:
            return "follow-up"
        done = self.passes()
        kinds = [kind for kind in ("contract", "user") if (f"{kind} pass", 1) in done]
        return kinds[0] if kinds else ""


def parse_pull(data: dict[str, Any]) -> Pull:
    """Build a Pull from the pullRequest object of PULL_QUERY."""
    threads = [
        Thread(
            id=node["id"],
            resolved=node["isResolved"],
            url=node["comments"]["nodes"][0]["url"],
            comments=[comment["body"] for comment in node["comments"]["nodes"]],
        )
        for node in data["reviewThreads"]["nodes"]
        if node["comments"]["nodes"]
    ]
    rollup = data["commits"]["nodes"][0]["commit"]["statusCheckRollup"]
    labeled = {
        node["label"]["name"]: node["createdAt"]
        for node in data["timelineItems"]["nodes"]
        if node
    }
    return Pull(
        number=data["number"],
        title=data["title"],
        draft=data["isDraft"],
        head=data["headRefName"],
        sha=data["headRefOid"],
        base=data["baseRefName"],
        labels=[node["name"] for node in data["labels"]["nodes"]],
        reviews=[
            (node["body"], (node["commit"] or {}).get("oid", ""))
            for node in data["reviews"]["nodes"]
        ],
        pending=data["pending"]["totalCount"],
        threads=threads,
        ci=rollup["state"] if rollup else "NONE",
        labeled=labeled,
        body=data.get("body", ""),
        base_sha=data.get("baseRefOid", ""),
    )


def jobs(pull: Pull) -> list[tuple[str, int]]:
    """Return the passes the reviewer runs next, as (pass, round): what is
    missing of round 1, else one follow-up.
    """
    done = pull.passes()
    first = [
        (kind, 1) for kind in ("user", "contract") if (f"{kind} pass", 1) not in done
    ]
    return first or [("follow-up", pull.last_round()[0] + 1)]


def request_text(job: tuple[str, int], pull: Pull, folder: Path, project: str) -> str:
    """Return the request for one session, as review-prompt.md gives it. The
    session gets the checkouts and the output folder of the round's folder.
    """
    kind, rnd = job
    prompt = "Read .scratch/big-update-try-2/review-prompt.md."
    if kind == "follow-up":
        lines = [
            f"{prompt} Do the FOLLOW-UP on PR {pull.number}, round {rnd}.",
            f"Last round's commit: {pull.last_round()[1]}",
        ]
    else:
        lines = [f"{prompt} Do the {kind.upper()} pass on PR {pull.number}, round 1."]
        if kind == "user":
            lines.append(f"MATLAB project to document: {project}")
    places = [
        f"Head checkout: {folder / 'src'}",
        f"Base checkout: {folder / 'base'}",
        f"Output folder: {folder / kind}",
    ]
    return "\n".join([*lines, *places]) + "\n"


# --------------------------------------------------------------------------
# Checking what an agent wrote, before it is posted
# --------------------------------------------------------------------------


def new_side_lines(patch: str) -> list[int]:
    """Return the line numbers that a file's patch shows on the new side."""
    lines, number = [], 0
    for line in patch.splitlines():
        hunk = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)", line)
        if hunk:
            number = int(hunk[1])
        elif line.startswith(("+", " ")):
            lines.append(number)
            number += 1
    return lines


def place(comment: dict[str, Any], shown: dict[str, list[int]]) -> dict[str, Any]:
    """Return the comment on a line that the diff shows. GitHub refuses a
    whole review for one comment elsewhere, so a finding moves to the nearest
    shown line of its file, or to the first line of the diff, and says so.
    """
    path, line, body = comment["path"], comment["line"], comment["body"]
    if line in shown.get(path, []):
        return {"path": path, "line": line, "side": "RIGHT", "body": body}
    if shown.get(path):
        near = min(shown[path], key=lambda number: abs(number - line))
        note = f"(Placed on line {near}: line {line} is not in the diff.)"
        return {
            "path": path,
            "line": near,
            "side": "RIGHT",
            "body": f"{body}\n\n{note}",
        }
    first = next(iter(shown))
    note = f"(Placed here: `{path}` is not in the diff of this PR.)"
    return {
        "path": first,
        "line": shown[first][0],
        "side": "RIGHT",
        "body": f"{body}\n\n{note}",
    }


def check_review(data: Any, pull: Pull, shown: dict[str, list[int]]) -> dict[str, Any]:
    """Return the review to post, from an agent's review.json."""
    if not isinstance(data, dict) or not isinstance(data.get("body"), str):
        raise LoopError("review.json: no summary in `body`")
    summary = SUMMARY_RE.match(data["body"].split("\n", 1)[0].strip())
    if summary is None or int(summary[1]) != pull.number:
        raise LoopError("review.json: the summary's heading is not as the prompt says")
    comments = data.get("comments", [])
    if not isinstance(comments, list):
        raise LoopError("review.json: `comments` is not a list")
    for comment in comments:
        ok = (
            isinstance(comment, dict)
            and isinstance(comment.get("path"), str)
            and isinstance(comment.get("line"), int)
            and isinstance(comment.get("body"), str)
            and FINDING_RE.match(comment["body"])
        )
        if not ok:
            raise LoopError("review.json: a comment is not a finding with a place")
    if comments and not shown:
        raise LoopError("review.json: findings, and the PR has no diff to put them on")
    return {
        "commit_id": pull.sha,
        "event": "COMMENT",
        "body": data["body"],
        "comments": [place(comment, shown) for comment in comments],
    }


def check_replies(data: Any, pull: Pull, rnd: int) -> list[dict[str, str]]:
    """Return the replies to post, from an agent's replies.json: one for each
    thread that waits for the reviewer.
    """
    if not isinstance(data, list):
        raise LoopError("replies.json: not a list")
    waiting = {thread.id for thread in pull.open("reviewer")}
    seen = set()
    for reply in data:
        if not isinstance(reply, dict) or reply.get("thread") not in waiting:
            raise LoopError(
                "replies.json: a thread that does not wait for the reviewer"
            )
        check = CHECK_RE.match(str(reply.get("body", "")))
        words = STATUS_WORDS.get(str(reply.get("status")))
        if check is None or int(check[1]) != rnd or check[3] != words:
            raise LoopError("replies.json: a body does not start as the prompt says")
        if not pull.sha.startswith(check[2]):
            raise LoopError("replies.json: a check names a commit that is not the head")
        seen.add(reply["thread"])
    if seen != waiting:
        raise LoopError(f"replies.json: {len(waiting - seen)} thread(s) have no status")
    return data


def check_answers(data: Any, pull: Pull) -> list[dict[str, str]]:
    """Return the answers to post, from the author's answers.json."""
    if not isinstance(data, list):
        raise LoopError("answers.json: not a list")
    waiting = {thread.id for thread in pull.open("author")}
    for answer in data:
        if not isinstance(answer, dict) or answer.get("thread") not in waiting:
            raise LoopError("answers.json: a thread that does not wait for the author")
        body = str(answer.get("body", "")).strip()
        if not body or CHECK_RE.match(body) or FINDING_RE.match(body):
            raise LoopError("answers.json: a body is empty, or reads as the reviewer's")
    return data


def private_hits(texts: list[str], private: list[str]) -> list[str]:
    """Return the private strings found in texts that are about to be public:
    the ones of the settings, and this system's home folder.
    """
    home = str(Path.home())
    needles = [*private, home, home.replace("\\", "/"), home.replace("/", "\\")]
    joined = "\n".join(texts).casefold()
    return sorted({needle for needle in needles if needle.casefold() in joined})


# --------------------------------------------------------------------------
# What the author's side does next
# --------------------------------------------------------------------------


def hours_since(stamp: str, now: dt.datetime) -> float:
    """Return the hours from an ISO time of GitHub to `now`."""
    then = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return (now - then).total_seconds() / 3600


def pull_step(pull: Pull, behind: int, base_merged: bool, now: dt.datetime) -> dict:
    """Return what happens next on one pull request: an entry with "do" for
    the author's side, or with "wait" and who is waited for. Every entry says
    how many commits of the base the head lacks, and whether the base merged.
    """
    entry: dict[str, Any] = {
        "pr": pull.number,
        "branch": pull.head,
        "base": pull.base,
        "behind": behind,
        "base_merged": base_merged,
    }
    label = pull.label
    if label == FINDINGS:
        threads = [thread.url for thread in pull.open("author")]
        rnd = {"round": pull.last_round()[0], "pass": pull.last_pass()}
        if threads:
            return entry | {"do": "answer"} | rnd | {"threads": threads}
        return entry | {"do": "request"} | rnd
    if label == CLEAN:
        return entry | {"do": "close", "round": pull.last_round()[0]}
    if label in STALE_HOURS:
        age = hours_since(pull.labeled.get(label, now.isoformat()), now)
        if age > STALE_HOURS[label]:
            why = f"`{label}` for {age:.0f} hours: the round did not start or finish"
            return entry | {"do": "tell-maintainer", "why": why}
        return entry | {"wait": "reviewer"}
    return entry | _unlabeled_step(pull, behind, base_merged)


def _unlabeled_step(pull: Pull, behind: int, base_merged: bool) -> dict[str, str]:
    """Return the step of a PR without a label of the loop. The steps that
    bring a head up to date name the head: once it is pushed, a base that has
    moved again is a new step, while a base that moves during the work is not.
    """
    if pull.label == MAINTAINER:
        return {"wait": "maintainer, to decide"}
    if pull.draft:
        return {"wait": "author, building"}
    if base_merged:
        return {"do": "retarget", "to": SERIES_BASE, "head": pull.sha}
    if behind:
        return {"do": "merge-base", "head": pull.sha}
    return {"wait": "maintainer, to merge"}


def start_step(
    pulls: list[Pull], closed: set[int], tickets: list[tuple[int, str]]
) -> dict[str, Any] | None:
    """Return the step that starts the next PR of the series, or None while
    the stack is full or a PR is still being built. `closed` holds the PRs
    of the series that are closed: a merged one is done, and one closed
    without a merge is set aside until it is opened again.
    """
    if len(pulls) >= MAX_OPEN:
        return None
    if any(pull.draft and not pull.label for pull in pulls):
        return None
    taken = closed | {pull.series_number for pull in pulls}
    free = [(number, slug) for number, slug in sorted(tickets) if number not in taken]
    if not free:
        return None
    number, slug = free[0]
    top = max(pulls, key=lambda pull: pull.series_number, default=None)
    return {
        "do": "start",
        "ticket": number,
        "branch": f"1.0-pr-{number:02d}-{slug}",
        "from": top.head if top else SERIES_BASE,
    }


def claim_key(step: dict[str, Any]) -> str:
    """Name a step, so that a second session does not take it too. Round 1
    has two passes, so a claim on answering one names its pass.
    """
    return ":".join(
        str(step[part])
        for part in ("do", "pr", "ticket", "round", "pass", "head")
        if part in step
    )


def unclaimed(steps: list[dict], claims: dict[str, float], now: float) -> list[dict]:
    """Return the steps for the author that no session holds a fresh claim on."""
    free = []
    for step in steps:
        hours = CLAIM_HOURS.get(step.get("do", ""), DEFAULT_CLAIM_HOURS)
        held = now - claims.get(claim_key(step), 0) < hours * 3600
        if "do" in step and not held:
            free.append(step)
    return free


def fresh_claims(claims: dict[str, float], now: float) -> dict[str, float]:
    """Drop the claims older than the longest claim: a key that names a head
    never comes back, so they would only pile up.
    """
    longest = max([*CLAIM_HOURS.values(), DEFAULT_CLAIM_HOURS]) * 3600
    return {key: then for key, then in claims.items() if now - then < longest}


def settled_label(pull: Pull, rnd: int) -> tuple[str, str]:
    """Return the label after a round of the reviewer, and the comment that
    asks the maintainer, or "".
    """
    disputed = pull.open("maintainer")
    if disputed:
        links = "\n".join(f"- {thread.url}" for thread in disputed)
        text = "The agent review waits for the maintainer: disputed.\n\n"
        return MAINTAINER, text + links
    if pull.open("author") or pull.open("reviewer"):
        if rnd >= MAX_ROUNDS:
            text = f"The agent review waits for the maintainer: round {rnd} did not"
            return MAINTAINER, text + " end it."
        return FINDINGS, ""
    return CLEAN, ""


# --------------------------------------------------------------------------
# GitHub and git
# --------------------------------------------------------------------------


# The environment of gh and git: this system's, with the variables of the
# setting `env_file` added. The agent is started without them.
TOOL_ENV: dict[str, str] | None = None
# Where `run` writes what the network looked like when a call to GitHub failed
# for a reason of the network: net.log in the setting `work_dir`. None: nowhere.
NET_LOG: Path | None = None


def parse_env(text: str) -> dict[str, str]:
    """Read NAME=VALUE lines. A line may start with `export`, `set` or
    `$env:`, as a shell would write it, and the value may be quoted.
    """
    found = {}
    for raw in text.splitlines():
        line = re.sub(
            r"^\s*(export\s+|set\s+|\$env:)", "", raw, flags=re.IGNORECASE
        ).strip()
        name, equals, value = line.partition("=")
        if equals and re.fullmatch(r"\w+", name.strip()):
            found[name.strip()] = value.strip().strip("\"'")
    return found


def calls_github(argv: tuple[str, ...]) -> bool:
    """Whether a command talks to GitHub: gh does, and git's two that read
    from a remote.
    """
    return argv[0] == "gh" or argv[:2] in {("git", "fetch"), ("git", "ls-remote")}


def passes(error: str, *, posts: bool) -> bool:
    """Whether to try a failed call to GitHub again, by what it printed. A
    call that posts is tried again only when it never reached GitHub: after a
    lost answer, a second try could post the same text twice.
    """
    if NOT_SENT_RE.search(error):
        return True
    return not posts and bool(BROKEN_RE.search(error))


def connect(host: str, address: str) -> dict[str, Any]:
    """Open a TLS connection to one address of a host, and return what came of
    it: the local address that the connection went out from, the milliseconds
    until TCP and until TLS were up, or the error.
    """
    tried: dict[str, Any] = {"address": address}
    start = time.monotonic()
    try:
        with socket.create_connection((address, 443), timeout=PROBE_TIMEOUT) as sock:
            tried["local"] = sock.getsockname()[0]
            tried["tcp_ms"] = round((time.monotonic() - start) * 1000)
            with ssl.create_default_context().wrap_socket(sock, server_hostname=host):
                tried["tls_ms"] = round((time.monotonic() - start) * 1000)
    except OSError as err:
        tried["error"] = f"{type(err).__name__}: {err}"
    return tried


def probe(host: str) -> dict[str, Any]:
    """Resolve a host, and connect to each of its first PROBE_ADDRESSES. Only
    IPv4, as GitHub has no IPv6 address: so each host is reached the same way.
    """
    found: dict[str, Any] = {"host": host}
    try:
        infos = socket.getaddrinfo(
            host, 443, family=socket.AF_INET, type=socket.SOCK_STREAM
        )
    except OSError as err:
        found["dns"] = f"{type(err).__name__}: {err}"
        return found
    found["dns"] = list(dict.fromkeys(str(info[4][0]) for info in infos))
    found["tries"] = [connect(host, a) for a in found["dns"][:PROBE_ADDRESSES]]
    return found


def log_network(argv: tuple[str, ...], error: str) -> None:
    """Add a line to NET_LOG for a call to GitHub that failed for a reason of
    the network: when, which call, its error, and a probe of each of
    PROBE_HOSTS. A log that cannot be written is not a failure of the call.
    """
    if NET_LOG is None:
        return
    entry = {
        "time": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "call": " ".join(argv[:4]),
        "error": error.strip(),
        "probes": [probe(host) for host in PROBE_HOSTS],
    }
    with contextlib.suppress(OSError), NET_LOG.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry) + "\n")


def run(
    *argv: str,
    cwd: Path | None = None,
    stdin: str | None = None,
    posts: bool = False,
) -> str:
    """Run a command and return what it printed, or raise LoopError. A call to
    GitHub that fails for a reason that passes is tried again after each of
    GITHUB_WAITS. `posts` says that the call adds a text to a pull request.
    """
    waits = list(GITHUB_WAITS) if calls_github(argv) else []
    while True:
        done = subprocess.run(
            argv,
            cwd=cwd,
            input=stdin,
            capture_output=True,
            env=TOOL_ENV,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if done.returncode == 0:
            return done.stdout
        why = f"`{' '.join(argv[:4])} ...` failed: {done.stderr.strip()}"
        if calls_github(argv) and passes(done.stderr, posts=False):
            log_network(argv, done.stderr)
        if not waits or not passes(done.stderr, posts=posts):
            raise LoopError(why)
        wait = waits.pop(0)
        print(f"{why}\ntrying again in {wait} seconds", file=sys.stderr)
        time.sleep(wait)


def graphql(
    query: str, *, posts: bool = False, **variables: str | int
) -> dict[str, Any]:
    """Run a GraphQL query or mutation with gh and return its data. `posts` is
    as for `run`.
    """
    argv = ["gh", "api", "graphql", "-f", f"query={query}"]
    for name, value in variables.items():
        argv += ["-F" if isinstance(value, int) else "-f", f"{name}={value}"]
    return json.loads(run(*argv, posts=posts))["data"]


def load_pull(number: int) -> Pull:
    """Read one pull request from GitHub."""
    owner, name = REPO.split("/")
    data = graphql(PULL_QUERY, owner=owner, name=name, number=number)
    return parse_pull(data["repository"]["pullRequest"])


def list_numbers(state: str) -> list[tuple[int, str]]:
    """Return the (number, head) of the PRs of the series in a state."""
    out = run(
        "gh", "pr", "list", "-R", REPO, "--state", state, "--limit", "200",
        "--json", "number,headRefName",
    )  # fmt: skip
    found = [(item["number"], item["headRefName"]) for item in json.loads(out)]
    return sorted(pair for pair in found if HEAD_RE.match(pair[1]))


def series_pulls() -> list[Pull]:
    """Read every open pull request of the series, lowest first."""
    return [load_pull(number) for number, _ in list_numbers("open")]


def behind_base(pull: Pull) -> tuple[int, bool]:
    """Return how many commits of the base the head lacks, and whether the
    base is the branch of a PR of the series that has merged.
    """
    out = run("gh", "api", f"repos/{REPO}/compare/{pull.head}...{pull.base}")
    merged = any(pull.base == head for _, head in list_numbers("merged"))
    return json.loads(out)["ahead_by"], merged


def remote_name(repo: Path) -> str:
    """Return the name that a clone gives the remote of REPO."""
    remotes = run("git", "remote", "-v", cwd=repo).splitlines()
    remote = next((line.split()[0] for line in remotes if REPO in line), None)
    if remote is None:
        raise LoopError(f"{repo} has no remote for {REPO}")
    return remote


def merged_heads() -> dict[str, tuple[int, str]]:
    """Map the branch of each PR that merged into the series to its number
    and its last commit: the 200 that merged last. A PR from a fork is left
    out: its branch was never one of this repository's.
    """
    out = run(
        "gh", "pr", "list", "-R", REPO, "--state", "merged", "--limit", "200",
        "--json", "number,headRefName,headRefOid,baseRefName,isCrossRepository",
    )  # fmt: skip
    return {
        item["headRefName"]: (item["number"], item["headRefOid"])
        for item in json.loads(out)
        if not item["isCrossRepository"]
        and item["headRefName"] != SERIES_BASE
        and (item["baseRefName"] == SERIES_BASE or HEAD_RE.match(item["baseRefName"]))
    }


def shown_lines(number: int) -> dict[str, list[int]]:
    """Return, for each file of the PR's diff, the lines shown on the new side."""
    out = run(
        "gh", "api", "--paginate", "--slurp", f"repos/{REPO}/pulls/{number}/files"
    )
    files = [item for page in json.loads(out) for item in page]
    shown = {item["filename"]: new_side_lines(item.get("patch", "")) for item in files}
    return {path: lines for path, lines in shown.items() if lines}


def set_label(pull: Pull, label: str) -> None:
    """Give the pull request one label of the loop, or none for ""."""
    keep = [name for name in pull.labels if name not in LABELS]
    body = json.dumps({"labels": keep + ([label] if label else [])})
    run(
        "gh", "api", "-X", "PUT", f"repos/{REPO}/issues/{pull.number}/labels",
        "--input", "-", stdin=body,
    )  # fmt: skip


def post_comment(number: int, text: str) -> None:
    """Post a comment on the pull request."""
    run(
        "gh", "pr", "comment", str(number), "-R", REPO, "--body-file", "-",
        stdin=text, posts=True,
    )  # fmt: skip


def post_reply(thread: str, body: str, *, resolve: bool = False) -> None:
    """Reply in a review thread, and resolve it when asked."""
    graphql(
        "mutation($thread: ID!, $body: String!) { addPullRequestReviewThreadReply("
        "input: {pullRequestReviewThreadId: $thread, body: $body}) "
        "{ comment { id } } }",
        posts=True,
        thread=thread,
        body=body,
    )
    if resolve:
        resolve_thread(thread)


def resolve_thread(thread: str) -> None:
    """Resolve a review thread."""
    graphql(
        "mutation($thread: ID!) { resolveReviewThread(input: {threadId: $thread}) "
        "{ thread { id } } }",
        thread=thread,
    )


# --------------------------------------------------------------------------
# The settings and the state of one system
# --------------------------------------------------------------------------


@dataclasses.dataclass
class Config:
    """The settings of one system: see config.example.json."""

    work_dir: Path
    repo_dir: Path | None = None
    agent: list[str] = dataclasses.field(default_factory=list)
    agent_timeout_minutes: int = 180
    matlab_projects: list[str] = dataclasses.field(default_factory=list)
    private: list[str] = dataclasses.field(default_factory=list)
    env_file: Path | None = None


def load_config(path: Path | None) -> Config:
    """Read the settings; without a file, the author's side needs none."""
    default = Path.home() / ".config" / "matlabdomain-loop.json"
    path = path or Path(os.environ.get("MATLABDOMAIN_LOOP_CONFIG", default))
    data = read_json(path) if path.exists() else {}
    known = {field.name for field in dataclasses.fields(Config)}
    if set(data) - known:
        raise LoopError(f"{path}: unknown settings {sorted(set(data) - known)}")
    data.setdefault("work_dir", Path.home() / ".cache" / "matlabdomain-loop")
    for name in ("work_dir", "repo_dir", "env_file"):
        if data.get(name):
            data[name] = Path(data[name]).expanduser()
    config = Config(**data)
    config.work_dir.mkdir(parents=True, exist_ok=True)
    global NET_LOG
    NET_LOG = config.work_dir / "net.log"
    if config.env_file:
        global TOOL_ENV
        added = parse_env(config.env_file.read_text(encoding="utf-8-sig"))
        TOOL_ENV = os.environ | added
    return config


def read_state(config: Config) -> dict[str, dict[str, float]]:
    """Read what this system remembers: claims and failed rounds."""
    path = config.work_dir / "state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {"claims": {}, "failures": {}} | state


def write_state(config: Config, state: dict[str, dict[str, float]]) -> None:
    """Write what this system remembers."""
    state["claims"] = fresh_claims(state["claims"], time.time())
    path = config.work_dir / "state.json"
    path.write_text(json.dumps(state, indent=2), encoding="utf-8")


@contextlib.contextmanager
def lock(path: Path, stale_hours: float) -> Iterator[bool]:
    """Hold a lock file. Yield False when another run holds a fresh one."""
    if path.exists() and time.time() - path.stat().st_mtime < stale_hours * 3600:
        yield False
        return
    path.write_text(str(os.getpid()), encoding="utf-8")
    try:
        yield True
    finally:
        path.unlink(missing_ok=True)


# --------------------------------------------------------------------------
# Posting
# --------------------------------------------------------------------------


def read_json(path: Path) -> Any:
    """Read a JSON file that an agent wrote."""
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as err:
        raise LoopError(f"{path.name}: {err}") from err


def guard(pull: Pull, texts: list[str], config: Config) -> None:
    """Refuse to post private text, or over a pending review of this user."""
    if pull.pending:
        raise LoopError(
            f"PR {pull.number} has a pending review of yours on GitHub: "
            "submit or discard it, so that the loop can post"
        )
    hits = private_hits(texts, config.private)
    if hits:
        raise LoopError(f"not posted, private text in it: {hits}")


def post_folder(config: Config, number: int, folder: Path, *, dry: bool) -> list[str]:
    """Post the files of an output folder: review.json and replies.json of
    the reviewer, answers.json of the author. Return what was posted.
    """
    pull = load_pull(number)
    done = []
    replies: list[dict[str, str]] = []
    if (folder / "replies.json").exists():
        rnd = jobs(pull)[0][1]
        replies = check_replies(read_json(folder / "replies.json"), pull, rnd)
    if (folder / "answers.json").exists():
        replies += check_answers(read_json(folder / "answers.json"), pull)
    review = None
    if (folder / "review.json").exists():
        review = check_review(
            read_json(folder / "review.json"), pull, shown_lines(number)
        )
    texts = [reply["body"] for reply in replies]
    if review:
        texts += [review["body"], *(item["body"] for item in review["comments"])]
    guard(pull, texts, config)
    # The review goes first: when GitHub refuses it, nothing of the round is
    # posted yet, and the round can run again as a whole.
    if review:
        if not dry:
            run(
                "gh", "api", f"repos/{REPO}/pulls/{number}/reviews", "--input", "-",
                stdin=json.dumps(review), posts=True,
            )  # fmt: skip
        done.append(f"review with {len(review['comments'])} finding(s)")
    for reply in replies:
        closed = reply.get("status") == "closed"
        if not dry:
            post_reply(reply["thread"], reply["body"], resolve=closed)
        done.append(f"reply in {reply['thread']}" + (", resolved" if closed else ""))
    return done


# --------------------------------------------------------------------------
# The reviewer's side
# --------------------------------------------------------------------------


def write_inputs(pull: Pull, out: Path) -> None:
    """Write what the agent may know of the PR on GitHub, so that it needs
    no sign-in there: pr.json and threads.json.
    """
    out.mkdir(parents=True, exist_ok=True)
    about = {
        "number": pull.number,
        "title": pull.title,
        "description": pull.body,
        "base": pull.base,
        "base_commit": pull.base_sha,
        "head": pull.head,
        "head_commit": pull.sha,
    }
    threads = [
        {
            "id": thread.id,
            "yours": thread.turn == "reviewer",
            "resolved": thread.resolved,
            "url": thread.url,
            "comments": thread.comments,
        }
        for thread in pull.threads
    ]
    for name, data in (("pr.json", about), ("threads.json", threads)):
        (out / name).write_text(json.dumps(data, indent=2), encoding="utf-8")


def fill(argument: str, values: dict[str, str]) -> str:
    """Fill the {placeholders} of one argument of the agent's command."""
    for name, value in values.items():
        argument = argument.replace("{" + name + "}", value)
    return argument


def run_agent(
    config: Config, cwd: Path, out: Path, request: str, base: Path | None = None
) -> None:
    """Run the reviewing agent on one request, and wait for it to end."""
    if not config.agent:
        raise LoopError("no `agent` command in the settings")
    out.mkdir(parents=True, exist_ok=True)
    request_file = out / "request.txt"
    request_file.write_text(request, encoding="utf-8")
    values = {
        "prompt": f"Read the file {request_file} and do what it says.",
        "request_file": str(request_file),
        "output": str(out),
        "src": str(cwd),
        "base": str(base or cwd),
    }
    argv = [fill(argument, values) for argument in config.agent]
    argv[0] = shutil.which(argv[0]) or argv[0]
    posix = os.name != "nt"
    with (out / "agent.log").open("w", encoding="utf-8") as log:
        agent = subprocess.Popen(
            argv,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=posix,
        )
        try:
            code = agent.wait(timeout=config.agent_timeout_minutes * 60)
        except subprocess.TimeoutExpired:
            stop_tree(agent)
            raise LoopError("the agent ran out of time") from None
    if code != 0:
        raise LoopError(f"the agent ended with exit code {code}")


def stop_tree(process: subprocess.Popen) -> None:
    """Stop a process and what it started."""
    if os.name == "nt":
        kill = ["taskkill", "/T", "/F", "/PID", str(process.pid)]
        subprocess.run(kill, capture_output=True, check=False)
    else:
        os.killpg(process.pid, signal.SIGKILL)
    process.wait()


def checkout(config: Config, pull: Pull, src: Path, base: Path) -> None:
    """Check out the head and the base commit of the PR, detached, in two new
    worktrees.
    """
    repo = config.repo_dir
    if repo is None:
        raise LoopError("no `repo_dir` in the settings")
    remote = remote_name(repo)
    run("git", "fetch", remote, pull.head, pull.base, cwd=repo)
    run("git", "worktree", "add", "--detach", str(src), pull.sha, cwd=repo)
    base_commit = pull.base_sha or f"{remote}/{pull.base}"
    run("git", "worktree", "add", "--detach", str(base), base_commit, cwd=repo)


def note(config: Config, line: str) -> None:
    """Add a line to reviewer.log, the log of this system's failures."""
    with (config.work_dir / "reviewer.log").open("a", encoding="utf-8") as file:
        file.write(f"{time.strftime('%F %T')} {line}\n")


def is_link(entry: os.DirEntry) -> bool:
    """Whether a folder entry is a link, a junction of Windows too."""
    attributes = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
    return entry.is_symlink() or bool(attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def loosen(folder: Path) -> None:
    """Make a folder ready for rmtree: remove each link in it without what it
    points to, and make each read-only file writable, as git leaves its own.
    """
    for entry in os.scandir(folder):
        if is_link(entry):
            try:
                os.unlink(entry.path)
            except OSError:
                os.rmdir(entry.path)
        elif entry.is_dir(follow_symlinks=False):
            loosen(Path(entry.path))
        elif not entry.stat(follow_symlinks=False).st_mode & stat.S_IWRITE:
            os.chmod(entry.path, stat.S_IWRITE)


def worktree_paths(repo: Path) -> list[str]:
    """Return the folder of each worktree of the repository, normalized."""
    trees = parse_worktrees(run("git", "worktree", "list", "--porcelain", cwd=repo))
    return [same_path(tree.path) for tree in trees]


def same_path(path: Path) -> str:
    """Return a path as a string that is equal for the same folder."""
    return os.path.normcase(os.path.abspath(path))


def remove(path: Path, repo: Path | None = None) -> str:
    """Delete a folder, and take the worktree at it out of `repo`, if it is
    one there. A process that holds a file in it keeps it: the removal is
    tried again after each of REMOVE_WAITS. Return "" once it is gone, else
    why it is not.
    """
    waits = list(REMOVE_WAITS)
    while True:
        try:
            if path.is_symlink():
                path.unlink()
            elif path.exists():
                loosen(path)
                shutil.rmtree(path)
            if repo and same_path(path) in worktree_paths(repo):
                run("git", "worktree", "remove", "--force", str(path), cwd=repo)
        except (OSError, LoopError) as err:
            if not waits:
                return str(err)
            time.sleep(waits.pop(0))
        else:
            return ""


def review_round(config: Config, pull: Pull, todo: list[tuple[str, int]]) -> None:
    """Run one round on a pull request: each pass in a fresh session, posted
    when it ends. The checkouts of the head and of the base go once it ends;
    the round's folder stays, with the output of each pass.
    """
    rnd = todo[0][1]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    folder = config.work_dir / f"pr{pull.number}-r{rnd}-{stamp}"
    src, base = folder / "src", folder / "base"
    project = ""
    if config.matlab_projects:
        project = config.matlab_projects[pull.number % len(config.matlab_projects)]
    try:
        checkout(config, pull, src, base)
        for job in todo:
            current = load_pull(pull.number)
            if job[0] == "follow-up" and not current.open("reviewer"):
                continue
            out = folder / job[0]
            write_inputs(current, out)
            request = request_text(job, current, folder, project)
            run_agent(config, src, out, request, base)
            post_folder(config, pull.number, out, dry=False)
    finally:
        for path in (src, base):
            why = remove(path, config.repo_dir)
            if why:
                note(config, f"PR {pull.number}: {path} stays: {why}")


def settle(number: int, rnd: int) -> str:
    """Set the label that a finished round of the reviewer leaves."""
    pull = load_pull(number)
    for thread in pull.open("resolve"):
        resolve_thread(thread.id)
    label, text = settled_label(pull, rnd)
    set_label(pull, label)
    if text:
        post_comment(number, text)
    return label


def inside(path: Path, folder: Path) -> bool:
    """Whether a path is in a folder, at any depth."""
    return same_path(path).startswith(same_path(folder) + os.sep)


def drop_branch(repo: Path, base: str, branch: str, set_aside: set[str]) -> str:
    """Delete the branch of a worktree that a round made, unless it holds a
    commit that is not in `base`, or is the branch of a PR that was set aside.
    Return the line that says which.
    """
    if branch in set_aside:
        return f"kept: the branch {branch}: its PR was closed without a merge"
    if not contains(repo, base, branch):
        return (
            f"kept: the branch {branch}: it has commits that are not in {SERIES_BASE}"
        )
    try:
        run("git", "branch", "-D", branch, cwd=repo)
    except LoopError as err:
        return f"kept: the branch {branch}: {err}"
    return f"removed: the branch {branch}"


def tidy_rounds(config: Config) -> list[str]:
    """Remove what ended rounds left in work_dir, and return a line for each
    thing removed or kept. No round runs while the lock is held, so each
    worktree in work_dir is left over: it goes, and its branch goes as
    drop_branch says. The folder of a round goes once its PR has merged;
    one of a PR closed without a merge stays. Nothing else is touched.
    """
    merged = {number for number, _ in list_numbers("merged")}
    closed = list_numbers("closed")
    set_aside = {head for number, head in closed if number not in merged}
    said, stays = [], []
    repo = config.repo_dir
    if repo:
        base = f"refs/remotes/{remote_name(repo)}/{SERIES_BASE}"
        trees = parse_worktrees(run("git", "worktree", "list", "--porcelain", cwd=repo))
        for tree in trees[1:]:
            if not inside(tree.path, config.work_dir):
                continue
            why = "it is locked" if tree.locked else remove(tree.path, repo)
            if why:
                said.append(f"kept: the worktree {tree.path}: {why}")
                stays.append(tree.path)
                continue
            said.append(f"removed: the worktree {tree.path}")
            if tree.branch:
                said.append(drop_branch(repo, base, tree.branch, set_aside))
    for folder in sorted(config.work_dir.iterdir()):
        match = ROUND_DIR_RE.match(folder.name)
        if not (match and folder.is_dir() and int(match[1]) in merged):
            continue
        if any(inside(path, folder) for path in stays):
            said.append(f"kept: {folder.name}: a worktree in it stays")
            continue
        why = remove(folder)
        said.append(f"kept: {folder.name}: {why}" if why else f"removed: {folder.name}")
    return said


def cmd_reviewer(config: Config, _args: argparse.Namespace) -> None:
    """Tidy what ended rounds left, then run one round on the lowest PR that
    waits for the reviewer.
    """
    hours = config.agent_timeout_minutes / 60 * 2 + 1
    with lock(config.work_dir / "reviewer.lock", hours) as mine:
        if not mine:
            print("a round is running")
            return
        try:
            for line in tidy_rounds(config):
                print(f"tidy: {line}")
                if line.startswith("kept"):
                    note(config, f"tidy: {line}")
        except (LoopError, OSError) as err:
            note(config, f"tidy: {err}")
            print(f"tidy failed: {err}", file=sys.stderr)
        waiting = [pull for pull in series_pulls() if pull.label in STALE_HOURS]
        if not waiting:
            print("nothing waits for the reviewer")
            return
        pull = waiting[0]
        todo = jobs(pull)
        key = f"{pull.number}:r{todo[0][1]}"
        state = read_state(config)
        # That many failures gave the PR to the maintainer. It waits for the
        # reviewer again, so it was asked for anew, and the count starts over.
        if state["failures"].get(key, 0) >= MAX_FAILURES:
            del state["failures"][key]
        try:
            if pull.pending:
                guard(pull, [], config)
            set_label(pull, RUNNING)
            review_round(config, pull, todo)
            label = settle(pull.number, todo[0][1])
            print(f"PR {pull.number}, round {todo[0][1]}: {label}")
            state["failures"].pop(key, None)
        except (LoopError, OSError, subprocess.SubprocessError) as err:
            state["failures"][key] = state["failures"].get(key, 0) + 1
            give_up = state["failures"][key] >= MAX_FAILURES
            set_label(load_pull(pull.number), MAINTAINER if give_up else REQUESTED)
            if give_up:
                post_comment(
                    pull.number,
                    f"The agent review waits for the maintainer: round {todo[0][1]} "
                    "did not finish on the reviewing system, twice. The reason is "
                    "in that system's log.",
                )
            note(config, f"PR {key}: {err}")
            print(f"PR {key} failed: {err}", file=sys.stderr)
        finally:
            write_state(config, state)


def cmd_check_agent(config: Config, _args: argparse.Namespace) -> None:
    """Run the agent's command on a trivial request, to try the settings."""
    out = config.work_dir / f"check-agent-{time.strftime('%Y%m%d-%H%M%S')}"
    request = f"Write the one word ok to the file {out / 'ok.txt'}. Do nothing else.\n"
    run_agent(config, config.repo_dir or Path.cwd(), out, request)
    if not (out / "ok.txt").exists():
        raise LoopError(f"the agent ran, and wrote no file: see {out / 'agent.log'}")
    print(f"the agent wrote {out / 'ok.txt'}")


# --------------------------------------------------------------------------
# The author's side
# --------------------------------------------------------------------------


def ticket_files(scratch: Path | None = None) -> dict[int, tuple[str, Path]]:
    """Map the number of each PR of the series to the slug and the file of its
    ticket. A ticket is a file `NN-pr-NN-slug.md` in the `issues` folder of
    any folder of `.scratch`, so a later stack keeps its tickets in a folder
    of its own. PR 0 is the design, and has no ticket.
    """
    scratch = scratch or Path(__file__).parent.parent.parent
    found: dict[int, tuple[str, Path]] = {}
    for path in sorted(scratch.glob("*/issues/*.md")):
        match = TICKET_RE.match(path.name)
        if match and int(match[1]) > 0:
            number = int(match[1])
            if number in found:
                raise LoopError(
                    f"two tickets for PR {number}: {found[number][1]}, {path}"
                )
            found[number] = (match[2], path)
    return found


def tickets() -> list[tuple[int, str]]:
    """Return the (PR number, slug) of each ticket of the series."""
    return sorted((number, slug) for number, (slug, _) in ticket_files().items())


def author_steps() -> list[dict[str, Any]]:
    """Return what happens next on every open PR, then the start of the next."""
    pulls = series_pulls()
    now = dt.datetime.now(dt.UTC)
    steps = [pull_step(pull, *behind_base(pull), now) for pull in pulls]
    # For gh, "closed" takes in the merged ones.
    closed = {
        int(m[1]) for _, head in list_numbers("closed") if (m := HEAD_RE.match(head))
    }
    start = start_step(pulls, closed, tickets())
    if start:
        file = ticket_files()[start["ticket"]][1]
        start["file"] = file.relative_to(file.parents[3]).as_posix()
    return steps + ([start] if start else [])


def cmd_author(config: Config, args: argparse.Namespace) -> None:
    """Print, as JSON, what waits and what the author's side does next. With
    --claim, print one step to do and keep it from other sessions.
    """
    steps = author_steps()
    if not args.claim:
        print(json.dumps(steps, indent=2))
        return
    state = read_state(config)
    free = unclaimed(steps, state["claims"], time.time())
    if free:
        state["claims"][claim_key(free[0])] = time.time()
        write_state(config, state)
    print(json.dumps(free[0] if free else {"do": "nothing"}, indent=2))


def cmd_request(_config: Config, args: argparse.Namespace) -> None:
    """Ask for the next round, once the head is pushed and its CI is green."""
    pull = load_pull(args.pr)
    if pull.label not in ("", FINDINGS):
        raise LoopError(f"PR {pull.number} has `{pull.label}`: not the author's turn")
    if pull.ci != "SUCCESS":
        raise LoopError(f"the checks of {pull.sha[:7]} are {pull.ci}, not SUCCESS")
    unanswered = pull.open("author")
    if unanswered:
        links = ", ".join(thread.url for thread in unanswered)
        raise LoopError(f"{len(unanswered)} thread(s) have no answer: {links}")
    set_label(pull, REQUESTED)
    print(f"PR {pull.number}: {REQUESTED} at {pull.sha[:7]}")


def cmd_post(config: Config, args: argparse.Namespace) -> None:
    """Post the files of an output folder."""
    for line in post_folder(config, args.pr, args.folder, dry=args.dry_run):
        print(("would post: " if args.dry_run else "posted: ") + line)


def cmd_settle(_config: Config, args: argparse.Namespace) -> None:
    """Set the label after a round of the reviewer that was posted by hand."""
    pull = load_pull(args.pr)
    print(f"PR {args.pr}: {settle(args.pr, pull.last_round()[0])}")


def cmd_close(config: Config, args: argparse.Namespace) -> None:
    """End the agent review of a clean PR: post the table of the findings,
    and take the PR out of draft.
    """
    pull = load_pull(args.pr)
    left = [thread for thread in pull.threads if thread.turn]
    if pull.label != CLEAN or left:
        raise LoopError(f"PR {pull.number}: `{pull.label}`, {len(left)} thread(s) open")
    text = args.summary.read_text(encoding="utf-8")
    guard(pull, [text], config)
    post_comment(pull.number, text)
    if pull.draft:
        run("gh", "pr", "ready", str(pull.number), "-R", REPO)
    set_label(pull, "")
    print(f"PR {pull.number}: the agent review is closed, ready for the maintainer")


def cmd_needs_maintainer(config: Config, args: argparse.Namespace) -> None:
    """Ask the maintainer, with one comment that says what to decide."""
    pull = load_pull(args.pr)
    text = args.message.read_text(encoding="utf-8")
    guard(pull, [text], config)
    post_comment(pull.number, text)
    set_label(pull, MAINTAINER)
    print(f"PR {pull.number}: {MAINTAINER}")


def cmd_status(_config: Config, _args: argparse.Namespace) -> None:
    """Print one line for each open PR of the series."""
    now = dt.datetime.now(dt.UTC)
    for pull in series_pulls():
        step = pull_step(pull, *behind_base(pull), now)
        turns = {
            turn: len(pull.open(turn)) for turn in ("author", "reviewer", "maintainer")
        }
        threads = ", ".join(
            f"{count} for the {turn}" for turn, count in turns.items() if count
        )
        print(
            f"PR {pull.number} ({pull.head}) at {pull.sha[:7]}: "
            f"{pull.label or ('draft' if pull.draft else 'ready')}, "
            f"round {pull.last_round()[0]}, checks {pull.ci}, "
            f"threads: {threads or 'none open'}. "
            f"Next: {step.get('do') or 'wait for the ' + step['wait']}."
        )


def cmd_labels(_config: Config, _args: argparse.Namespace) -> None:
    """Create the labels of the loop on GitHub, or update them."""
    for name, (color, description) in LABELS.items():
        run(
            "gh", "label", "create", name, "-R", REPO, "--force",
            "--color", color, "--description", description,
        )  # fmt: skip
        print(f"label {name}")


# --------------------------------------------------------------------------
# After a merge: what a PR leaves on this system
# --------------------------------------------------------------------------


@dataclasses.dataclass
class Worktree:
    """One worktree of the repository, as `git worktree list` gives it."""

    path: Path
    branch: str = ""  # "" for a detached head
    locked: bool = False


def parse_worktrees(text: str) -> list[Worktree]:
    """Read `git worktree list --porcelain`. The main worktree comes first."""
    found: list[Worktree] = []
    for line in text.splitlines():
        word, _, rest = line.partition(" ")
        if word == "worktree":
            found.append(Worktree(Path(rest)))
        elif word == "branch":
            found[-1].branch = rest.removeprefix("refs/heads/")
        elif word == "locked":
            found[-1].locked = True
    return found


@dataclasses.dataclass
class Left:
    """What `loop tidy` knows of the local branch of a merged PR."""

    branch: str
    number: int
    tree: Worktree | None = None
    on_remote: bool = False  # the branch is still on GitHub
    at_head: bool = True  # every commit of it was in the PR that merged
    in_base: bool = True  # every commit of it is in the base of the series
    protected: bool = False  # its worktree is the main checkout or the loop's
    missing: bool = False  # the folder of its worktree is not there
    nested: bool = False  # another worktree is inside its worktree
    unread: bool = False  # git could not say what changed in its worktree
    changed: list[str] = dataclasses.field(default_factory=list)

    @property
    def name(self) -> str:
        """The branch and its PR, as the lines of `loop tidy` name them."""
        return f"{self.branch} (#{self.number})"

    def keep(self) -> str:
        """Return why the branch stays, or "" when removing it and its
        worktree loses nothing. The first reason that holds is the one given.
        """
        reasons = [
            (self.on_remote, "the branch is still on GitHub"),
            (not self.at_head, "it has commits that the merged PR did not have"),
            (not self.in_base, f"its commits are not in {SERIES_BASE} yet"),
        ]
        if self.tree:
            files = ", ".join(self.changed[:3]) + (", ..." if self.changed[3:] else "")
            count = f"its worktree has {len(self.changed)} changed or untracked file(s)"
            reasons += [
                (
                    self.protected,
                    "it is checked out in the main checkout or the loop's",
                ),
                (self.missing, "the folder of its worktree is missing"),
                (self.nested, "another worktree is inside its worktree"),
                (self.tree.locked, "its worktree is locked"),
                (self.unread, "git cannot read the state of its worktree"),
                (bool(self.changed), f"{count}: {files}"),
            ]
        return next((why for holds, why in reasons if holds), "")


def own_checkout() -> Path:
    """Return the top folder of the checkout that holds this script."""
    top = run("git", "rev-parse", "--show-toplevel", cwd=Path(__file__).parent)
    return Path(top.strip())


def contains(repo: Path, commit: str, branch: str) -> bool:
    """Whether every commit of a local branch is in `commit`. A commit that
    this clone does not have contains nothing.
    """
    ref = f"refs/heads/{branch}"
    try:
        run("git", "merge-base", "--is-ancestor", ref, commit, cwd=repo)
    except LoopError:
        return False
    return True


def changed_files(path: Path) -> list[str]:
    """Return the changed and the untracked files of a worktree, whatever
    the git settings hide. Reading them takes no lock in the worktree.
    """
    status = run(
        "git", "--no-optional-locks", "status", "--porcelain",
        "--untracked-files=normal", cwd=path,
    )  # fmt: skip
    return [line[3:] for line in status.splitlines()]


def leftovers(
    repo: Path, remote: str, merged: dict[str, tuple[int, str]]
) -> list[Left]:
    """Read the repository and GitHub, and return what is known of each local
    branch of a merged PR.
    """
    trees = parse_worktrees(run("git", "worktree", "list", "--porcelain", cwd=repo))
    kept = {trees[0].path.resolve(), repo.resolve()}
    by_branch = {tree.branch: tree for tree in trees if tree.branch}
    heads = run("git", "ls-remote", "--heads", remote, cwd=repo).splitlines()
    on_remote = {line.partition("refs/heads/")[2] for line in heads}
    local = run(
        "git", "for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads", cwd=repo
    )
    base = f"refs/remotes/{remote}/{SERIES_BASE}"
    found = []
    for branch in sorted(set(local.split()) & set(merged)):
        number, head = merged[branch]
        left = Left(
            branch,
            number,
            by_branch.get(branch),
            on_remote=branch in on_remote,
            at_head=contains(repo, head, branch),
            in_base=contains(repo, base, branch),
        )
        if left.tree:
            path = left.tree.path.resolve()
            left.protected = path in kept
            left.missing = not path.is_dir()
            left.nested = any(path in tree.path.resolve().parents for tree in trees)
            try:
                left.changed = [] if left.missing else changed_files(path)
            except LoopError:
                left.unread = True
        found.append(left)
    return found


def remove_left(repo: Path, remote: str, left: Left) -> str:
    """Remove the worktree and the branch, and return the line that says what
    happened. Git refuses a worktree that is not clean, and nothing forces
    it. Once the worktree is gone, the branch goes only if every commit of
    it is still in the base: a commit made in the meantime keeps it.
    """
    gone = ""
    try:
        if left.tree:
            shown = ("git", "-c", "status.showUntrackedFiles=normal")
            run(*shown, "worktree", "remove", str(left.tree.path), cwd=repo)
            gone = f"its worktree {left.tree.path}"
        if not contains(repo, f"refs/remotes/{remote}/{SERIES_BASE}", left.branch):
            raise LoopError("a commit was added to it during this run")
        run("git", "branch", "-D", left.branch, cwd=repo)
    except LoopError as err:
        return f"kept: {left.name}: {err}" + (f" ({gone} was removed)" if gone else "")
    return f"removed: the branch {left.name}" + (f", and {gone}" if gone else "")


def cmd_tidy(config: Config, args: argparse.Namespace) -> None:
    """Remove the worktree and the local branch that each merged PR left on
    this system, and say what stays and why. Nothing on GitHub is touched.
    With --dry-run it fetches and removes nothing.
    """
    repo = own_checkout()
    remote = remote_name(repo)
    run("git", "fetch", *([] if args.dry_run else ["--prune"]), remote, cwd=repo)
    if not args.dry_run:
        write_state(config, read_state(config))
    found = leftovers(repo, remote, merged_heads())
    for left in found:
        why = left.keep()
        if why:
            print(f"kept: {left.name}: {why}")
        elif args.dry_run:
            where = f", and its worktree {left.tree.path}" if left.tree else ""
            print(f"would remove: the branch {left.name}{where}")
        else:
            print(remove_left(repo, remote, left))
    if not found:
        print("nothing to tidy")


def main(argv: list[str] | None = None) -> int:
    """Run one command of the loop."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--config", type=Path, help="the settings of this system")
    sub = ap.add_subparsers(dest="command", required=True)

    def add(name: str, function: Any, **arguments: Any) -> None:
        parser = sub.add_parser(name, help=(function.__doc__ or "").split(".")[0])
        for argument, options in arguments.items():
            parser.add_argument(argument.replace("_", "-"), **options)
        parser.set_defaults(function=function)

    pr = {"type": int, "help": "the number of the pull request on GitHub"}
    add("status", cmd_status)
    add("labels", cmd_labels)
    add("reviewer", cmd_reviewer)
    add("check-agent", cmd_check_agent)
    add("author", cmd_author, **{"--claim": {"action": "store_true"}})
    add("tidy", cmd_tidy, **{"--dry-run": {"action": "store_true"}})
    add("request", cmd_request, pr=pr)
    add(
        "post",
        cmd_post,
        pr=pr,
        folder={"type": Path},
        **{"--dry-run": {"action": "store_true"}},
    )
    add("settle", cmd_settle, pr=pr)
    add("close", cmd_close, pr=pr, summary={"type": Path})
    add("needs-maintainer", cmd_needs_maintainer, pr=pr, message={"type": Path})
    args = ap.parse_args(argv)
    try:
        args.function(load_config(args.config), args)
    except LoopError as err:
        print(f"loop: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
