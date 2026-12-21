"""Tests of loop.py: what it decides, and what it refuses to post. Nothing here
reaches GitHub.

Usage: uv run --no-project --with pytest pytest test_loop.py
"""
# ruff: noqa: ARG002, D102, D103, PLR2004

import datetime as dt
import json
import sys
import time
from pathlib import Path

import loop
import pytest

SHA = "5b82d37" + "0" * 33
FINDING = "### 1. [important] The build stops on a folder with a space\n\n**Where:** x"
NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.UTC)


def thread(*comments: str, name: str = "T1", resolved: bool = False) -> loop.Thread:
    return loop.Thread(name, resolved, f"https://example.test/{name}", list(comments))


def check(rnd: int, status: str) -> str:
    return f"Round {rnd} check at 5b82d37: **{status}.** Ran it again."


def summary(kind: str, rnd: int, number: int = 381) -> str:
    return f"## Agent review of PR {number}: {kind}, round {rnd}\n\nWritten by an AI."


def pull(**changes: object) -> loop.Pull:
    values: dict = {
        "number": 381,
        "title": "PR 1",
        "draft": True,
        "head": "1.0-pr-01-foundation",
        "sha": SHA,
        "base": "1.0-rc",
        "labels": [],
        "reviews": [],
        "pending": 0,
        "threads": [],
        "ci": "SUCCESS",
        "labeled": {},
    }
    return loop.Pull(**(values | changes))


ROUND_1 = [
    (summary("user pass", 1), "aaa1111"),
    (summary("contract pass", 1), "aaa1111"),
]


# ---- threads ----


@pytest.mark.parametrize(
    ("comments", "resolved", "turn"),
    [
        ([FINDING], False, "author"),
        ([FINDING, "Fixed in abc1234."], False, "reviewer"),
        ([FINDING, "Fixed.", check(2, "still open")], False, "author"),
        ([FINDING, "Fixed.", check(2, "still open"), "Now fixed."], False, "reviewer"),
        ([FINDING, "It stays.", check(2, "disputed")], False, "maintainer"),
        ([FINDING, "Fixed.", check(2, "closed")], False, "resolve"),
        ([FINDING, "Fixed.", check(2, "closed")], True, ""),
        (["A human's remark on a line."], False, ""),
        (["A human's remark.", "An answer."], False, ""),
    ],
)
def test_thread_turn(comments, resolved, turn):
    assert thread(*comments, resolved=resolved).turn == turn


# ---- which pass runs next ----


def test_jobs_round_1_runs_both_passes_user_first():
    assert loop.jobs(pull()) == [("user", 1), ("contract", 1)]


def test_jobs_round_1_runs_only_the_pass_that_is_missing():
    assert loop.jobs(pull(reviews=ROUND_1[:1])) == [("contract", 1)]


def test_jobs_follow_up_counts_on_from_the_last_round():
    answered = thread(FINDING, "Fixed.", check(2, "still open"), "Fixed again.")
    assert loop.jobs(pull(reviews=ROUND_1)) == [("follow-up", 2)]
    assert loop.jobs(pull(reviews=ROUND_1, threads=[answered])) == [("follow-up", 3)]


def test_a_review_of_another_pr_or_a_human_does_not_count():
    reviews = [(summary("user pass", 1, number=380), "x"), ("Looks good to me.", "y")]
    assert loop.jobs(pull(reviews=reviews)) == [("user", 1), ("contract", 1)]


def test_a_follow_up_with_new_findings_counts_as_a_round():
    reviews = [*ROUND_1, (summary("follow-up", 4), "bbb2222")]
    assert pull(reviews=reviews).last_round() == (4, "bbb2222")


def test_request_text_is_what_the_prompt_file_shows():
    out = Path("/tmp/out")
    user = loop.request_text(("user", 1), pull(), out, "/data/project")
    assert user == (
        "Read .scratch/big-update-try-2/review-prompt.md. "
        "Do the USER pass on PR 381, round 1.\n"
        "MATLAB project to document: /data/project\n"
        f"Output folder: {out}\n"
    )
    contract = loop.request_text(("contract", 1), pull(), out, "/data/project")
    assert "CONTRACT pass on PR 381, round 1." in contract
    assert "MATLAB project" not in contract
    follow = loop.request_text(("follow-up", 2), pull(reviews=ROUND_1), out, "")
    assert "Do the FOLLOW-UP on PR 381, round 2.\n" in follow
    assert "Last round's commit: aaa1111\n" in follow


def test_the_prompt_file_shows_the_same_requests():
    text = (Path(loop.__file__).parent.parent / "review-prompt.md").read_text("utf-8")
    for kind in ("USER pass", "CONTRACT pass", "FOLLOW-UP"):
        assert f"Do the {kind} on PR <number>, round" in text


# ---- placing findings on the diff ----

PATCH = "@@ -1,3 +1,4 @@\n a\n-b\n+B\n+C\n d\n@@ -10,2 +11,2 @@\n x\n-y\n+Y"


def test_new_side_lines_counts_added_and_context_lines():
    assert loop.new_side_lines(PATCH) == [1, 2, 3, 4, 11, 12]
    assert loop.new_side_lines("") == []


def test_place_keeps_a_line_of_the_diff_and_moves_any_other():
    shown = {"a.py": [1, 2, 3, 4, 11, 12], "b.md": [7]}
    kept = loop.place({"path": "a.py", "line": 3, "body": FINDING}, shown)
    assert kept == {"path": "a.py", "line": 3, "side": "RIGHT", "body": FINDING}
    moved = loop.place({"path": "a.py", "line": 9, "body": FINDING}, shown)
    assert (moved["path"], moved["line"]) == ("a.py", 11)
    assert "line 9 is not in the diff" in moved["body"]
    other = loop.place({"path": "gone.py", "line": 5, "body": FINDING}, shown)
    assert (other["path"], other["line"]) == ("a.py", 1)
    assert "`gone.py` is not in the diff" in other["body"]


# ---- checking what an agent wrote ----


def review_json(**changes: object) -> dict:
    data = {
        "commit_id": "whatever the agent wrote",
        "event": "APPROVE",
        "body": summary("contract pass", 1),
        "comments": [{"path": "a.py", "line": 3, "body": FINDING}],
    }
    return data | changes


def test_check_review_sets_the_commit_and_the_event_itself():
    payload = loop.check_review(review_json(), pull(), {"a.py": [3]})
    assert payload["commit_id"] == SHA
    assert payload["event"] == "COMMENT"
    assert payload["comments"][0]["line"] == 3


def test_check_review_takes_a_review_with_no_findings():
    payload = loop.check_review(review_json(comments=[]), pull(), {})
    assert payload["comments"] == []


@pytest.mark.parametrize(
    "data",
    [
        [],
        review_json(body="Looks fine."),
        review_json(body=summary("contract pass", 1, number=380)),
        review_json(comments="none"),
        review_json(comments=[{"path": "a.py", "line": 3, "body": "A remark."}]),
        review_json(comments=[{"path": "a.py", "line": "3", "body": FINDING}]),
    ],
)
def test_check_review_refuses(data):
    with pytest.raises(loop.LoopError):
        loop.check_review(data, pull(), {"a.py": [3]})


def answered(name: str) -> loop.Thread:
    return thread(FINDING, "Fixed in abc1234.", name=name)


def test_check_replies_wants_one_status_for_each_waiting_thread():
    waiting = pull(reviews=ROUND_1, threads=[answered("T1"), answered("T2")])
    replies = [
        {"thread": "T1", "status": "closed", "body": check(2, "closed")},
        {"thread": "T2", "status": "open", "body": check(2, "still open")},
    ]
    assert loop.check_replies(replies, waiting, 2) == replies
    with pytest.raises(loop.LoopError, match="1 thread"):
        loop.check_replies(replies[:1], waiting, 2)


@pytest.mark.parametrize(
    "reply",
    [
        {"thread": "T9", "status": "closed", "body": check(2, "closed")},
        {"thread": "T1", "status": "closed", "body": check(3, "closed")},
        {"thread": "T1", "status": "open", "body": check(2, "closed")},
        {"thread": "T1", "status": "closed", "body": "Closed, it works now."},
        {
            "thread": "T1",
            "status": "closed",
            "body": check(2, "closed").replace("5b8", "111"),
        },
    ],
)
def test_check_replies_refuses(reply):
    waiting = pull(reviews=ROUND_1, threads=[answered("T1")])
    with pytest.raises(loop.LoopError):
        loop.check_replies([reply], waiting, 2)


def test_check_answers_takes_only_threads_that_wait_for_the_author():
    waiting = pull(threads=[thread(FINDING, name="T1"), answered("T2")])
    assert loop.check_answers([{"thread": "T1", "body": "Fixed in abc1234."}], waiting)
    for bad in (
        {"thread": "T2", "body": "Fixed."},
        {"thread": "T1", "body": ""},
        {"thread": "T1", "body": check(2, "closed")},
    ):
        with pytest.raises(loop.LoopError):
            loop.check_answers([bad], waiting)


def test_private_hits_finds_the_home_folder_and_the_settings(monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: Path("/home/someone"))
    texts = ["Ran it in /HOME/someone/work.", "The project Secret-Lab has a +pkg."]
    assert loop.private_hits(texts, ["secret-lab"]) == ["/home/someone", "secret-lab"]
    assert loop.private_hits(["Ran it in a new folder."], ["secret-lab"]) == []


# ---- the label after a round ----


def test_settled_label():
    assert loop.settled_label(pull(), 1) == (loop.CLEAN, "")
    open_one = pull(threads=[thread(FINDING)])
    assert loop.settled_label(open_one, 2) == (loop.FINDINGS, "")
    label, text = loop.settled_label(open_one, loop.MAX_ROUNDS)
    assert label == loop.MAINTAINER
    assert "round 8" in text
    disputed = pull(threads=[thread(FINDING, "It stays.", check(2, "disputed"))])
    label, text = loop.settled_label(disputed, 2)
    assert label == loop.MAINTAINER
    assert "https://example.test/T1" in text


# ---- the author's side ----


def step(**changes: object) -> dict:
    return loop.pull_step(pull(**changes), 0, False, NOW)


def test_pull_step_by_label():
    findings = step(labels=[loop.FINDINGS], reviews=ROUND_1, threads=[thread(FINDING)])
    assert findings["do"] == "answer"
    assert (findings["round"], findings["pass"]) == (1, "contract")
    assert findings["threads"] == ["https://example.test/T1"]
    all_answered = step(labels=[loop.FINDINGS], threads=[answered("T1")])
    assert all_answered["do"] == "request"
    assert (all_answered["round"], all_answered["pass"]) == (0, "")
    clean = step(labels=[loop.CLEAN], reviews=ROUND_1)
    assert (clean["do"], clean["round"]) == ("close", 1)
    assert step(labels=[loop.MAINTAINER])["wait"] == "maintainer, to decide"
    assert step()["wait"] == "author, building"
    assert step(draft=False)["wait"] == "maintainer, to merge"


@pytest.mark.parametrize(
    ("reviews", "threads", "found"),
    [
        ([], [], ""),
        (ROUND_1[:1], [], "user"),
        (ROUND_1, [], "contract"),
        (ROUND_1[1:], [], "contract"),
        (ROUND_1, [thread(FINDING, "Fixed.", check(2, "still open"))], "follow-up"),
        ([*ROUND_1, (summary("follow-up", 2), "bbb2222")], [], "follow-up"),
    ],
)
def test_last_pass_names_the_pass_of_the_last_round(reviews, threads, found):
    assert pull(reviews=reviews, threads=threads).last_pass() == found


def test_pull_step_reports_a_round_that_did_not_start():
    fresh = {loop.REQUESTED: "2026-12-20T11:00:00Z"}
    assert step(labels=[loop.REQUESTED], labeled=fresh)["wait"] == "reviewer"
    old = {loop.REQUESTED: "2026-12-20T09:00:00Z"}
    late = step(labels=[loop.REQUESTED], labeled=old)
    assert late["do"] == "tell-maintainer"
    assert "3 hours" in late["why"]
    running = {loop.RUNNING: "2026-12-20T09:00:00Z"}
    assert step(labels=[loop.RUNNING], labeled=running)["wait"] == "reviewer"


def test_pull_step_keeps_a_ready_pr_on_its_base():
    ready = pull(draft=False, base="1.0-pr-00-x")
    behind = loop.pull_step(ready, 2, False, NOW)
    assert (behind["do"], behind["head"]) == ("merge-base", SHA)
    merged = loop.pull_step(ready, 2, True, NOW)
    assert (merged["do"], merged["head"]) == ("retarget", SHA)
    assert loop.pull_step(pull(), 2, True, NOW)["wait"] == "author, building"


TICKETS = [(1, "foundation"), (2, "objects"), (3, "page-records"), (22, "polish")]


def test_start_step_starts_the_next_ticket_on_the_top_of_the_stack():
    in_review = pull(labels=[loop.REQUESTED])
    start = loop.start_step([in_review], set(), TICKETS)
    assert start == {
        "do": "start",
        "ticket": 2,
        "branch": "1.0-pr-02-objects",
        "from": "1.0-pr-01-foundation",
    }
    first = loop.start_step([], {1, 2}, TICKETS)
    assert (first["ticket"], first["from"]) == (3, "1.0-rc")


def test_start_step_waits():
    building = pull()
    assert loop.start_step([building], set(), TICKETS) is None
    full = [pull(labels=[loop.CLEAN], head=f"1.0-pr-0{n}-x") for n in (1, 2, 3)]
    assert loop.start_step(full, set(), [*TICKETS, (4, "domain")]) is None
    assert loop.start_step([], {1, 2, 3, 22}, TICKETS) is None


def test_tickets_are_read_from_the_file_names():
    found = loop.tickets()
    assert found[0] == (1, "foundation")
    assert found[-1] == (22, "polish-for-1.0.0")
    assert [number for number, _ in found] == list(range(1, 23))


def test_a_claimed_step_is_not_offered_again_until_the_claim_is_old():
    steps = [
        {"pr": 381, "wait": "reviewer"},
        {"pr": 382, "do": "answer", "round": 2, "pass": "follow-up"},
        {"do": "start", "ticket": 3},
        {"pr": 383, "do": "merge-base", "head": "bbb2222"},
    ]
    now = time.time()
    assert loop.claim_key(steps[1]) == "answer:382:2:follow-up"
    assert loop.claim_key(steps[2]) == "start:3"
    assert loop.claim_key(steps[3]) == "merge-base:383:bbb2222"
    assert loop.unclaimed(steps, {}, now) == steps[1:]
    claims = {
        "answer:382:2:follow-up": now - 3600,
        "start:3": now - 7 * 3600,
        "merge-base:383:bbb2222": now - 3600,
    }
    assert loop.unclaimed(steps, claims, now) == []
    # A head that was brought up to date and fell behind again is a new step.
    claims = {
        "answer:382:2:follow-up": now - 7 * 3600,
        "answer:382:1:user": now,
        "merge-base:383:aaa1111": now,
    }
    assert loop.unclaimed(steps, claims, now) == steps[1:]
    assert loop.unclaimed(steps[3:], {"merge-base:383:bbb2222": now - 3 * 3600}, now)
    # The contract pass of round 1 comes after the user pass was answered.
    contract = [{"pr": 384, "do": "answer", "round": 1, "pass": "contract"}]
    assert loop.unclaimed(contract, {"answer:384:1:user": now}, now) == contract


def test_claims_older_than_the_longest_claim_are_dropped():
    now = time.time()
    claims = {"start:3": now - 23 * 3600, "merge-base:383:aaa1111": now - 25 * 3600}
    assert loop.fresh_claims(claims, now) == {"start:3": now - 23 * 3600}


# ---- one system: settings, lock, agent ----


def config(tmp_path: Path, **changes: object) -> loop.Config:
    return loop.Config(work_dir=tmp_path, **changes)


def test_load_config_reads_json_and_refuses_what_it_does_not_know(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"work_dir": str(tmp_path / "w"), "private": ["x"]}))
    settings = loop.load_config(path)
    assert settings.work_dir == tmp_path / "w"
    assert settings.work_dir.is_dir()
    assert settings.private == ["x"]
    path.write_text(json.dumps({"agnet": []}))
    with pytest.raises(loop.LoopError, match="agnet"):
        loop.load_config(path)


def test_lock_holds_off_a_second_run_until_it_is_stale(tmp_path):
    path = tmp_path / "x.lock"
    with loop.lock(path, 1) as mine:
        assert mine
        with loop.lock(path, 1) as second:
            assert not second
        assert path.exists()
        with loop.lock(path, 0) as stale:
            assert stale
    assert not path.exists()


def test_parse_env_reads_what_a_shell_would_set():
    text = """GH_TOKEN=abc
# a comment
export A="b c"
$env:B = 'd'
set C=e
not a line
"""
    assert loop.parse_env(text) == {"GH_TOKEN": "abc", "A": "b c", "B": "d", "C": "e"}


def test_env_file_reaches_gh_and_git_and_not_the_agent(tmp_path, monkeypatch):
    monkeypatch.setattr(loop, "TOOL_ENV", None)
    monkeypatch.delenv("LOOP_TEST_TOKEN", raising=False)
    (tmp_path / "env").write_text("LOOP_TEST_TOKEN=personal\n")
    path = tmp_path / "settings.json"
    code = "import os; print(os.environ.get('LOOP_TEST_TOKEN', 'not set'))"
    path.write_text(
        json.dumps(
            {
                "work_dir": str(tmp_path),
                "env_file": str(tmp_path / "env"),
                "agent": [sys.executable, "-c", code],
            }
        )
    )
    settings = loop.load_config(path)
    assert loop.run(sys.executable, "-c", code).strip() == "personal"
    loop.run_agent(settings, tmp_path, tmp_path / "out", "x")
    assert (tmp_path / "out" / "agent.log").read_text().strip() == "not set"


def test_write_inputs_gives_the_agent_the_pr_and_its_threads(tmp_path):
    waiting = pull(body="What it does.", base_sha="b" * 40, threads=[answered("T1")])
    loop.write_inputs(waiting, tmp_path)
    about = json.loads((tmp_path / "pr.json").read_text())
    assert about["title"] == "PR 1"
    assert about["description"] == "What it does."
    assert (about["base_commit"], about["head_commit"]) == ("b" * 40, SHA)
    threads = json.loads((tmp_path / "threads.json").read_text())
    assert threads[0]["yours"] is True
    assert threads[0]["comments"][0] == FINDING


AGENT = [sys.executable, "-c"]


def test_run_agent_passes_the_request_and_the_output_folder(tmp_path):
    code = (
        "import sys, pathlib; out = pathlib.Path(sys.argv[2]);"
        "(out / 'got.txt').write_text(sys.argv[1] + '|' + "
        "(out / 'request.txt').read_text())"
    )
    settings = config(tmp_path, agent=[*AGENT, code, "{prompt}", "{output}"])
    out = tmp_path / "out"
    loop.run_agent(settings, tmp_path, out, "Do the USER pass.\n")
    prompt, request = (out / "got.txt").read_text().split("|")
    assert prompt == f"Read the file {out / 'request.txt'} and do what it says."
    assert request == "Do the USER pass.\n"


def test_run_agent_raises_on_a_failed_or_a_slow_agent(tmp_path):
    failing = config(tmp_path, agent=[*AGENT, "raise SystemExit(3)"])
    with pytest.raises(loop.LoopError, match="exit code 3"):
        loop.run_agent(failing, tmp_path, tmp_path / "a", "x")
    slow = config(
        tmp_path,
        agent=[*AGENT, "import time; time.sleep(60)"],
        agent_timeout_minutes=0.01,
    )
    started = time.time()
    with pytest.raises(loop.LoopError, match="out of time"):
        loop.run_agent(slow, tmp_path, tmp_path / "b", "x")
    assert time.time() - started < 30
    with pytest.raises(loop.LoopError, match="no `agent`"):
        loop.run_agent(config(tmp_path), tmp_path, tmp_path / "c", "x")


# ---- a whole round, with GitHub replaced ----


class FakeGitHub:
    """Stands in for GitHub: one pull request, and what was posted to it."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, start: loop.Pull) -> None:
        self.pull = start
        self.posted: list[str] = []
        monkeypatch.setattr(loop, "load_pull", lambda _number: self.pull)
        monkeypatch.setattr(loop, "series_pulls", lambda: [self.pull])
        monkeypatch.setattr(loop, "shown_lines", lambda _number: {"a.py": [3]})
        monkeypatch.setattr(loop, "set_label", self.set_label)
        monkeypatch.setattr(loop, "post_comment", self.comment)
        monkeypatch.setattr(loop, "post_reply", self.reply)
        monkeypatch.setattr(loop, "resolve_thread", self.resolve)
        monkeypatch.setattr(
            loop, "checkout", lambda _c, _p, src: src.mkdir(parents=True)
        )
        monkeypatch.setattr(loop, "run", self.run)

    def set_label(self, _pull: loop.Pull, label: str) -> None:
        self.pull.labels = [label] if label else []
        self.posted.append(f"label {label}")

    def comment(self, _number: int, text: str) -> None:
        self.posted.append(f"comment {text}")

    def reply(self, thread_id: str, body: str, *, resolve: bool = False) -> None:
        found = next(t for t in self.pull.threads if t.id == thread_id)
        found.comments.append(body)
        found.resolved = resolve
        self.posted.append(f"reply {thread_id}")

    def resolve(self, thread_id: str) -> None:
        next(t for t in self.pull.threads if t.id == thread_id).resolved = True

    def run(self, *argv: str, cwd: Path | None = None, stdin: str | None = None) -> str:
        if "reviews" in argv[2]:
            review = json.loads(stdin or "")
            self.pull.reviews.append((review["body"], review["commit_id"]))
            for number, item in enumerate(review["comments"]):
                self.pull.threads.append(thread(item["body"], name=f"N{number}"))
            self.posted.append(f"review {review['body'].splitlines()[0]}")
        return ""


def agent_that_writes(files: dict[str, object]) -> list[str]:
    """Return the command of an agent that writes JSON files by the request:
    `files` maps a word of the request to the files that request gets.
    """
    code = (
        "import json, pathlib, sys\n"
        "out = pathlib.Path(sys.argv[1])\n"
        "request = (out / 'request.txt').read_text()\n"
        f"for word, files in json.loads({json.dumps(json.dumps(files))}).items():\n"
        "    if word in request:\n"
        "        for name, data in files.items():\n"
        "            (out / name).write_text(json.dumps(data))\n"
    )
    return [*AGENT, code, "{output}"]


def test_round_1_posts_both_passes_and_leaves_findings(tmp_path, monkeypatch, capsys):
    github = FakeGitHub(monkeypatch, pull(labels=[loop.REQUESTED]))
    agent = agent_that_writes(
        {
            "USER": {
                "review.json": review_json(body=summary("user pass", 1), comments=[])
            },
            "CONTRACT": {"review.json": review_json()},
        }
    )
    settings = config(tmp_path, agent=agent, repo_dir=tmp_path, matlab_projects=["/p"])
    loop.cmd_reviewer(settings, None)
    assert github.posted == [
        f"label {loop.RUNNING}",
        "review ## Agent review of PR 381: user pass, round 1",
        "review ## Agent review of PR 381: contract pass, round 1",
        f"label {loop.FINDINGS}",
    ]
    assert "round 1: review:findings" in capsys.readouterr().out
    assert sorted(path.name for path in tmp_path.glob("pr381-r1-*/user/*")) == [
        "agent.log",
        "pr.json",
        "request.txt",
        "review.json",
        "threads.json",
    ]
    assert not (tmp_path / "reviewer.lock").exists()


def test_a_follow_up_closes_a_thread_and_leaves_the_pr_clean(tmp_path, monkeypatch):
    start = pull(
        labels=[loop.REQUESTED], reviews=list(ROUND_1), threads=[answered("T1")]
    )
    github = FakeGitHub(monkeypatch, start)
    replies = [{"thread": "T1", "status": "closed", "body": check(2, "closed")}]
    agent = agent_that_writes({"FOLLOW-UP": {"replies.json": replies}})
    loop.cmd_reviewer(config(tmp_path, agent=agent, repo_dir=tmp_path), None)
    assert github.posted == [f"label {loop.RUNNING}", "reply T1", f"label {loop.CLEAN}"]
    assert github.pull.threads[0].resolved


def test_a_round_that_fails_twice_goes_to_the_maintainer(tmp_path, monkeypatch):
    github = FakeGitHub(monkeypatch, pull(labels=[loop.REQUESTED]))
    settings = config(
        tmp_path, agent=[*AGENT, "raise SystemExit(1)"], repo_dir=tmp_path
    )
    loop.cmd_reviewer(settings, None)
    assert github.posted == [f"label {loop.RUNNING}", f"label {loop.REQUESTED}"]
    loop.cmd_reviewer(settings, None)
    assert github.posted[-2] == f"label {loop.MAINTAINER}"
    assert "did not finish" in github.posted[-1]
    assert "exit code 1" in (tmp_path / "reviewer.log").read_text()
    assert "exit code" not in github.posted[-1]


def test_private_text_is_not_posted(tmp_path, monkeypatch):
    github = FakeGitHub(monkeypatch, pull(labels=[loop.REQUESTED]))
    leaking = review_json(body=summary("user pass", 1) + "\n\nSeen in Secret-Lab.")
    agent = agent_that_writes({"USER": {"review.json": leaking}})
    settings = config(tmp_path, agent=agent, repo_dir=tmp_path, private=["secret-lab"])
    loop.cmd_reviewer(settings, None)
    assert github.posted == [f"label {loop.RUNNING}", f"label {loop.REQUESTED}"]


def test_a_pending_review_of_the_user_stops_the_round_before_it_starts(
    tmp_path, monkeypatch
):
    github = FakeGitHub(monkeypatch, pull(labels=[loop.REQUESTED], pending=1))
    loop.cmd_reviewer(config(tmp_path, agent=[*AGENT, "pass"], repo_dir=tmp_path), None)
    assert f"label {loop.RUNNING}" not in github.posted
    assert "pending review" in (tmp_path / "reviewer.log").read_text()


def test_request_refuses_until_the_author_is_done(monkeypatch, tmp_path):
    github = FakeGitHub(monkeypatch, pull(ci="FAILURE"))
    assert loop.main(["--config", str(tmp_path / "none.json"), "request", "381"]) == 1
    github.pull = pull(labels=[loop.FINDINGS], threads=[thread(FINDING)])
    assert loop.main(["--config", str(tmp_path / "none.json"), "request", "381"]) == 1
    github.pull = pull(labels=[loop.RUNNING])
    assert loop.main(["--config", str(tmp_path / "none.json"), "request", "381"]) == 1
    github.pull = pull(labels=[loop.FINDINGS], threads=[answered("T1")])
    assert loop.main(["--config", str(tmp_path / "none.json"), "request", "381"]) == 0
    assert github.posted == [f"label {loop.REQUESTED}"]
