"""Tests of loop.py: what it decides, and what it refuses to post. Nothing here
reaches GitHub.

Usage: uv run --no-project --with pytest pytest test_loop.py
"""
# ruff: noqa: D102, D103, PLR2004

import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import loop
import pytest

SHA = "5b82d37" + "0" * 33
FINDING = "### 1. [important] The build stops on a folder with a space\n\n**Where:** x"
NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.UTC)
# The real probe, which the fixture below takes away from every test. The tests
# of the probe call it with the socket faked.
PROBE = loop.probe


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Keep every test off the network: no net.log, and no probe of a host. A
    test that reads the settings sets NET_LOG, and gets it back as None after.
    """
    monkeypatch.setattr(loop, "NET_LOG", None)

    def probe(host: str) -> dict:
        pytest.fail(f"a test probed {host}")

    monkeypatch.setattr(loop, "probe", probe)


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
    folder = Path("/tmp/pr381-r1")
    places = (
        f"Head checkout: {folder / 'src'}\n"
        f"Base checkout: {folder / 'base'}\n"
        f"Output folder: {folder / 'user'}\n"
    )
    user = loop.request_text(("user", 1), pull(), folder, "/data/project")
    assert user == (
        "Read .scratch/big-update-try-2/review-prompt.md. "
        "Do the USER pass on PR 381, round 1.\n"
        "MATLAB project to document: /data/project\n" + places
    )
    contract = loop.request_text(("contract", 1), pull(), folder, "/data/project")
    assert "CONTRACT pass on PR 381, round 1." in contract
    assert "MATLAB project" not in contract
    assert f"Output folder: {folder / 'contract'}\n" in contract
    follow = loop.request_text(("follow-up", 2), pull(reviews=ROUND_1), folder, "")
    assert "Do the FOLLOW-UP on PR 381, round 2.\n" in follow
    assert "Last round's commit: aaa1111\n" in follow


def test_the_prompt_file_shows_the_same_requests():
    text = (Path(loop.__file__).parent.parent / "review-prompt.md").read_text("utf-8")
    for kind in ("USER pass", "CONTRACT pass", "FOLLOW-UP"):
        assert f"Do the {kind} on PR <number>, round" in text
    for line in ("Head checkout: <", "Base checkout: <", "Output folder: <"):
        assert text.count(line) == 3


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
    fresh = {loop.REQUESTED: "2026-12-20T07:00:00Z"}
    assert step(labels=[loop.REQUESTED], labeled=fresh)["wait"] == "reviewer"
    old = {loop.REQUESTED: "2026-12-20T05:00:00Z"}
    late = step(labels=[loop.REQUESTED], labeled=old)
    assert late["do"] == "tell-maintainer"
    assert "7 hours" in late["why"]
    running = {loop.RUNNING: "2026-12-20T05:00:00Z"}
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
    # PRs 2 and 3 were closed without a merge: their tickets are set aside.
    later = loop.start_step([in_review], {2, 3}, TICKETS)
    assert (later["ticket"], later["from"]) == (22, "1.0-pr-01-foundation")


def test_start_step_waits():
    building = pull()
    assert loop.start_step([building], set(), TICKETS) is None
    full = [pull(labels=[loop.CLEAN], head=f"1.0-pr-0{n}-x") for n in (1, 2, 3)]
    assert loop.start_step(full, set(), [*TICKETS, (4, "domain")]) is None
    assert loop.start_step([], {1, 2, 3, 22}, TICKETS) is None


def test_tickets_are_read_from_the_file_names():
    found = loop.tickets()
    assert found[0] == (1, "foundation")
    assert (22, "polish-for-1.0.0") in found
    numbers = [number for number, _ in found]
    assert numbers[:22] == list(range(1, 23))
    assert numbers == sorted(set(numbers))


def test_a_ticket_is_in_the_issues_folder_of_any_folder_of_scratch(tmp_path):
    names = [
        "big-update-try-2/issues/01-pr-00-design.md",
        "big-update-try-2/issues/25-pr-22-polish-for-1.0.0.md",
        "1.0-open-issues/issues/01-myst-quoted-options.md",
        "1.0-open-issues/issues/16-pr-23-lookup.md",
        "1.0-open-issues/notes/17-pr-24-not-a-ticket.md",
    ]
    for name in names:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("")
    found = loop.ticket_files(tmp_path)
    assert {number: slug for number, (slug, _) in found.items()} == {
        22: "polish-for-1.0.0",
        23: "lookup",
    }
    assert found[23][1] == tmp_path / names[3]
    (tmp_path / "other" / "issues").mkdir(parents=True)
    (tmp_path / "other" / "issues" / "02-pr-23-again.md").write_text("")
    with pytest.raises(loop.LoopError, match="two tickets for PR 23"):
        loop.ticket_files(tmp_path)


def test_author_steps_skip_a_closed_pr_and_name_the_file_of_the_ticket(monkeypatch):
    listed = {
        "open": [],
        "closed": [(381, "1.0-pr-01-foundation"), (404, "1.0-pr-02-objects")],
    }
    monkeypatch.setattr(loop, "series_pulls", list)
    monkeypatch.setattr(loop, "list_numbers", lambda state: listed[state])
    assert loop.author_steps() == [
        {
            "do": "start",
            "ticket": 3,
            "branch": "1.0-pr-03-page-records",
            "from": "1.0-rc",
            "file": ".scratch/big-update-try-2/issues/04-pr-03-page-records.md",
        }
    ]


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
    assert tmp_path / "w" / "net.log" == loop.NET_LOG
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
    """Stands in for GitHub: one pull request, and what was posted to it. Git
    is faked too, unless `real_git`: then a round checks out and tidies for real.
    """

    def __init__(
        self,
        monkeypatch: pytest.MonkeyPatch,
        start: loop.Pull,
        *,
        real_git: bool = False,
    ) -> None:
        self.pull = start
        self.posted: list[str] = []
        self.real_git = real_git
        self.real_run = loop.run
        monkeypatch.setattr(loop, "load_pull", lambda _number: self.pull)
        monkeypatch.setattr(loop, "series_pulls", lambda: [self.pull])
        monkeypatch.setattr(loop, "list_numbers", lambda _state: [])
        monkeypatch.setattr(loop, "shown_lines", lambda _number: {"a.py": [3]})
        monkeypatch.setattr(loop, "set_label", self.set_label)
        monkeypatch.setattr(loop, "post_comment", self.comment)
        monkeypatch.setattr(loop, "post_reply", self.reply)
        monkeypatch.setattr(loop, "resolve_thread", self.resolve)
        if not real_git:
            monkeypatch.setattr(loop, "tidy_rounds", lambda _config: [])
            monkeypatch.setattr(loop, "checkout", self.checkout)
        monkeypatch.setattr(loop, "run", self.run)

    @staticmethod
    def checkout(_config: loop.Config, _pull: loop.Pull, src: Path, base: Path) -> None:
        src.mkdir(parents=True)
        base.mkdir()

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

    def run(
        self,
        *argv: str,
        cwd: Path | None = None,
        stdin: str | None = None,
        posts: bool = False,
    ) -> str:
        if argv[0] == "git" and self.real_git:
            return self.real_run(*argv, cwd=cwd, stdin=stdin)
        if "reviews" in argv[2]:
            assert posts
            review = json.loads(stdin or "")
            self.pull.reviews.append((review["body"], review["commit_id"]))
            for number, item in enumerate(review["comments"]):
                self.pull.threads.append(thread(item["body"], name=f"N{number}"))
            self.posted.append(f"review {review['body'].splitlines()[0]}")
        return ""


LOST = 'Post "https://api.github.com/graphql": read tcp: connection reset by peer'
UNREACHED = 'Post "https://api.github.com/graphql": dial tcp: connection refused'


@pytest.mark.parametrize(
    ("argv", "error", "posts", "tries"),
    [
        (("gh", "api", "x"), "gh: Bad Gateway (HTTP 502)", False, 4),
        (("gh", "api", "x"), "unexpected EOF", False, 4),
        (("gh", "api", "x"), "net/http: TLS handshake timeout", False, 4),
        (("gh", "api", "x"), "wsarecv: An existing connection was forcibly closed "
         "by the remote host.", False, 4),
        (("gh", "api", "x"), LOST, False, 4),
        (("gh", "api", "x"), LOST, True, 1),
        (("gh", "api", "x"), "gh: Bad Gateway (HTTP 502)", True, 1),
        (("gh", "api", "x"), UNREACHED, True, 4),
        (("gh", "api", "x"), "error connecting to api.github.com", True, 4),
        (("gh", "api", "x"), "gh: Not Found (HTTP 404)", False, 1),
        (("gh", "api", "x"), "gh: Bad credentials (HTTP 401)", False, 1),
        (("git", "fetch", "up"), "Could not resolve host: github.com", False, 4),
        (("git", "fetch", "up"), "The requested URL returned error: 503", False, 4),
        (("git", "fetch", "up"), "The requested URL returned error: 403", False, 1),
        (("git", "worktree", "add"), "connection timed out", False, 1),
    ],
)  # fmt: skip
def test_run_tries_github_again_when_the_failure_passes(
    monkeypatch, capsys, argv, error, posts, tries
):
    calls, slept = [], []

    def fails(*args: object, **_options: object) -> subprocess.CompletedProcess:
        calls.append(args)
        return subprocess.CompletedProcess(argv, 1, "", error)

    monkeypatch.setattr(loop.subprocess, "run", fails)
    monkeypatch.setattr(loop.time, "sleep", slept.append)
    with pytest.raises(loop.LoopError, match="failed: "):
        loop.run(*argv, posts=posts)
    assert len(calls) == tries
    assert slept == list(loop.GITHUB_WAITS[: tries - 1])
    assert capsys.readouterr().err.count("trying again") == tries - 1


@pytest.mark.parametrize(
    ("argv", "error", "posts", "lines"),
    [
        (("gh", "api", "x"), "net/http: TLS handshake timeout", False, 4),
        (("gh", "api", "x"), LOST, True, 1),
        (("gh", "api", "x"), UNREACHED, True, 4),
        (("gh", "api", "x"), "gh: Not Found (HTTP 404)", False, 0),
        (("git", "fetch", "up"), "Could not resolve host: github.com", False, 4),
        (("git", "worktree", "add"), "connection timed out", False, 0),
    ],
)  # fmt: skip
def test_run_logs_the_network_at_each_failure_of_it(
    tmp_path, monkeypatch, argv, error, posts, lines
):
    log = tmp_path / "net.log"
    monkeypatch.setattr(loop, "NET_LOG", log)
    monkeypatch.setattr(loop, "probe", lambda host: {"host": host})
    monkeypatch.setattr(
        loop.subprocess,
        "run",
        lambda *_a, **_k: subprocess.CompletedProcess(argv, 1, "", error),
    )
    monkeypatch.setattr(loop.time, "sleep", lambda _seconds: None)
    with pytest.raises(loop.LoopError):
        loop.run(*argv, posts=posts)
    text = log.read_text() if log.exists() else ""
    entries = [json.loads(line) for line in text.splitlines()]
    assert len(entries) == lines
    for entry in entries:
        assert dt.datetime.fromisoformat(entry["time"]).tzinfo is not None
        assert entry["call"] == " ".join(argv)
        assert entry["error"] == error
        assert entry["probes"] == [{"host": host} for host in loop.PROBE_HOSTS]


def test_a_log_that_cannot_be_written_does_not_stop_the_call(tmp_path, monkeypatch):
    monkeypatch.setattr(loop, "NET_LOG", tmp_path / "missing" / "net.log")
    monkeypatch.setattr(loop, "probe", lambda host: {"host": host})
    loop.log_network(("gh", "api", "x"), "dial tcp: i/o timeout")
    assert not (tmp_path / "missing").exists()


class FakeSocket:
    """A connected socket, bound to a local address."""

    def __init__(self, local: str) -> None:
        self.local = local

    def __enter__(self) -> "FakeSocket":  # noqa: D105
        return self

    def __exit__(self, *_exc: object) -> None:  # noqa: D105
        pass

    def getsockname(self) -> tuple[str, int]:
        return (self.local, 50000)


def test_probe_resolves_a_host_and_tries_its_first_addresses(monkeypatch):
    addresses = [
        "140.82.112.5",
        "140.82.112.6",
        "140.82.112.5",
        "48.202.248.39",
        "4.4.4.4",
    ]
    infos = [(2, 1, 6, "", (address, 443)) for address in addresses]

    def getaddrinfo(host: str, port: int, **options: object) -> list:
        assert (host, port) == ("api.github.com", 443)
        assert options == {
            "family": loop.socket.AF_INET,
            "type": loop.socket.SOCK_STREAM,
        }
        return infos

    monkeypatch.setattr(loop.socket, "getaddrinfo", getaddrinfo)
    monkeypatch.setattr(loop, "connect", lambda _host, address: {"address": address})
    found = PROBE("api.github.com")
    assert found["dns"] == ["140.82.112.5", "140.82.112.6", "48.202.248.39", "4.4.4.4"]
    tried = [one["address"] for one in found["tries"]]
    assert tried == found["dns"][: loop.PROBE_ADDRESSES]


def test_probe_says_when_the_name_does_not_resolve(monkeypatch):
    def fails(*_args: object, **_options: object) -> list:
        raise loop.socket.gaierror(11001, "getaddrinfo failed")

    monkeypatch.setattr(loop.socket, "getaddrinfo", fails)
    found = PROBE("api.github.com")
    assert found == {
        "host": "api.github.com",
        "dns": "gaierror: [Errno 11001] getaddrinfo failed",
    }


class FakeContext:
    """A TLS context whose handshake raises an error, or succeeds."""

    def __init__(self, error: OSError | None) -> None:
        self.error = error

    def wrap_socket(self, sock: FakeSocket, server_hostname: str) -> FakeSocket:
        assert server_hostname == "api.github.com"
        if self.error:
            raise self.error
        return sock


@pytest.mark.parametrize(
    ("tcp", "tls", "keys", "error"),
    [
        (None, None, {"address", "local", "tcp_ms", "tls_ms"}, None),
        (None, TimeoutError("_ssl.c:983: The handshake operation timed out"),
         {"address", "local", "tcp_ms", "error"},
         "TimeoutError: _ssl.c:983: The handshake operation timed out"),
        (TimeoutError("timed out"), None, {"address", "error"},
         "TimeoutError: timed out"),
        (ConnectionRefusedError(10061, "refused"), None, {"address", "error"},
         "ConnectionRefusedError: [Errno 10061] refused"),
    ],
)  # fmt: skip
def test_connect_times_tcp_and_tls_or_names_the_error(
    monkeypatch, tcp, tls, keys, error
):
    def create_connection(target: tuple[str, int], timeout: float) -> FakeSocket:
        assert target == ("48.202.248.39", 443)
        assert timeout == loop.PROBE_TIMEOUT
        if tcp:
            raise tcp
        return FakeSocket("192.168.1.20")

    monkeypatch.setattr(loop.socket, "create_connection", create_connection)
    monkeypatch.setattr(loop.ssl, "create_default_context", lambda: FakeContext(tls))
    tried = loop.connect("api.github.com", "48.202.248.39")
    assert set(tried) == keys
    assert tried.get("error") == error
    assert tried.get("local", "192.168.1.20") == "192.168.1.20"


def test_run_returns_what_a_later_try_printed(monkeypatch):
    results = [(1, "", "gh: Bad Gateway (HTTP 502)"), (0, "ok", "")]
    sent = []

    def run(argv: tuple[str, ...], **options: object) -> subprocess.CompletedProcess:
        sent.append(options["input"])
        return subprocess.CompletedProcess(argv, *results.pop(0))

    monkeypatch.setattr(loop.subprocess, "run", run)
    monkeypatch.setattr(loop.time, "sleep", lambda _seconds: None)
    assert loop.run("gh", "api", "x", stdin="body") == "ok"
    assert sent == ["body", "body"]


def test_only_what_adds_a_text_is_sent_as_a_post(monkeypatch):
    sent = []

    def run(*argv: str, posts: bool = False, **_options: object) -> str:
        sent.append((argv[1:3], posts))
        return '{"data": {}}'

    monkeypatch.setattr(loop, "run", run)
    loop.set_label(pull(), loop.CLEAN)
    loop.resolve_thread("T1")
    loop.post_comment(381, "text")
    loop.post_reply("T1", "text", resolve=True)
    assert sent == [
        (("api", "-X"), False),
        (("api", "graphql"), False),
        (("pr", "comment"), True),
        (("api", "graphql"), True),
        (("api", "graphql"), False),
    ]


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
    assert not list(tmp_path.glob("pr381-r1-*/src"))
    assert not list(tmp_path.glob("pr381-r1-*/base"))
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


@pytest.mark.parametrize("failed", [2, 3])
def test_a_new_request_after_two_failures_gets_two_tries(tmp_path, monkeypatch, failed):
    """The maintainer asks again: the failures before that do not count."""
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"claims": {}, "failures": {"381:r1": failed}}))
    github = FakeGitHub(monkeypatch, pull(labels=[loop.REQUESTED]))
    settings = config(
        tmp_path, agent=[*AGENT, "raise SystemExit(1)"], repo_dir=tmp_path
    )
    loop.cmd_reviewer(settings, None)
    assert github.pull.label == loop.REQUESTED
    loop.cmd_reviewer(settings, None)
    assert github.pull.label == loop.MAINTAINER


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


# ---- after a merge: what a PR leaves on this system ----


def test_parse_worktrees_reads_branches_detached_heads_and_locks():
    text = (
        "worktree /src/matlabdomain\nHEAD aaa\nbranch refs/heads/1.0-rc\n\n"
        "worktree /src/wt/loop\nHEAD bbb\ndetached\n\n"
        "worktree /src/wt/x\nHEAD ccc\nbranch refs/heads/fix/a-b\nlocked by hand\n\n"
        "worktree /src/wt/gone\nHEAD ddd\nbranch refs/heads/old\nprunable gone\n"
    )
    assert loop.parse_worktrees(text) == [
        loop.Worktree(Path("/src/matlabdomain"), "1.0-rc"),
        loop.Worktree(Path("/src/wt/loop")),
        loop.Worktree(Path("/src/wt/x"), "fix/a-b", locked=True),
        loop.Worktree(Path("/src/wt/gone"), "old"),
    ]


TREE = loop.Worktree(Path("/src/wt/x"), "1.0-pr-01-foundation")
LOCKED = loop.Worktree(TREE.path, TREE.branch, locked=True)
NOT_HEAD = "commits that the merged PR did not have"
NOT_BASE = "its commits are not in 1.0-rc yet"


@pytest.mark.parametrize(
    ("facts", "why"),
    [
        ({}, ""),
        ({"tree": TREE}, ""),
        ({"tree": TREE, "on_remote": True}, "still on GitHub"),
        ({"on_remote": True}, "still on GitHub"),
        ({"tree": TREE, "at_head": False}, NOT_HEAD),
        ({"at_head": False}, NOT_HEAD),
        ({"tree": TREE, "in_base": False}, NOT_BASE),
        ({"in_base": False}, NOT_BASE),
        ({"tree": TREE, "protected": True}, "the main checkout or the loop's"),
        ({"tree": TREE, "missing": True}, "the folder of its worktree is missing"),
        ({"tree": TREE, "nested": True}, "another worktree is inside its worktree"),
        ({"tree": LOCKED}, "its worktree is locked"),
        ({"tree": TREE, "unread": True}, "git cannot read the state"),
        (
            {"tree": TREE, "changed": ["a", "b c"]},
            "has 2 changed or untracked file(s): a, b c",
        ),
        (
            {"tree": TREE, "changed": list("abcd")},
            "has 4 changed or untracked file(s): a, b, c, ...",
        ),
        # The first reason that holds is the one given.
        ({"tree": TREE, "on_remote": True, "at_head": False}, "still on GitHub"),
        ({"tree": TREE, "at_head": False, "in_base": False}, NOT_HEAD),
        ({"tree": TREE, "in_base": False, "changed": ["a"]}, NOT_BASE),
        ({"tree": LOCKED, "changed": ["a"]}, "its worktree is locked"),
    ],
)
def test_a_branch_of_a_merged_pr_goes_only_when_nothing_is_lost(facts, why):
    left = loop.Left(TREE.branch, 381, **facts)
    assert left.name == "1.0-pr-01-foundation (#381)"
    assert why in left.keep()
    assert bool(left.keep()) == bool(why)


def test_merged_heads_are_the_branches_of_this_repository_merged_into_the_series(
    monkeypatch,
):
    def item(number: int, head: str, base: str = "1.0-rc", fork: bool = False) -> dict:
        return {
            "number": number,
            "headRefName": head,
            "headRefOid": f"{number:040d}",
            "baseRefName": base,
            "isCrossRepository": fork,
        }

    listed = [
        item(381, "1.0-pr-01-foundation"),
        item(384, "1.0-pr-02-objects", base="1.0-pr-01-foundation"),
        item(406, "1.0-loop-claim-pass"),
        item(300, "fix-a-typo", base="master"),
        item(410, "master", fork=True),
        item(411, "1.0-rc", base="1.0-pr-22-polish-for-1.0.0"),
    ]
    monkeypatch.setattr(loop, "run", lambda *_argv, **_options: json.dumps(listed))
    assert loop.merged_heads() == {
        "1.0-pr-01-foundation": (381, f"{381:040d}"),
        "1.0-pr-02-objects": (384, f"{384:040d}"),
        "1.0-loop-claim-pass": (406, f"{406:040d}"),
    }


def test_own_checkout_is_the_checkout_that_holds_the_script():
    script = loop.own_checkout() / ".scratch" / "big-update-try-2" / "loop" / "loop.py"
    assert script.samefile(loop.__file__)


def git(cwd: Path, *argv: str) -> str:
    done = subprocess.run(
        ["git", *argv], cwd=cwd, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def commit(cwd: Path, name: str) -> None:
    (cwd / name).write_text(name)
    git(cwd, "add", name)
    git(cwd, "commit", "-q", "-m", name)


# Each branch of the repository that the fixture makes, and how the line
# starts that tidy prints for it. A PR of each merged, but for the last two.
CHANGED = "its worktree has 1 changed or untracked file(s)"
LEFT = {
    "merged-clean": "removed: the branch merged-clean (#1), and its worktree",
    "merged-no-worktree": "removed: the branch merged-no-worktree (#2)",
    # The git settings of the repository hide untracked files.
    "merged-untracked": f"kept: merged-untracked (#3): {CHANGED}: notes.txt",
    "merged-edited": f"kept: merged-edited (#4): {CHANGED}: start",
    # A commit was made on it after the merge.
    "merged-then-more": f"kept: merged-then-more (#5): it has {NOT_HEAD}",
    "merged-on-github": "kept: merged-on-github (#6): the branch is still on GitHub",
    "merged-locked": "kept: merged-locked (#7): its worktree is locked",
    # Checked out in the main checkout, and in the loop's.
    "main": "kept: main (#8): it is checked out in the main checkout or the loop's",
    "merged-own": "kept: merged-own (#9): it is checked out in the main checkout or",
    # The name is in use again: a new branch, cut from the base, with no commit.
    "merged-reused": f"kept: merged-reused (#10): it has {NOT_HEAD}",
    # In the local 1.0-rc and in a local branch named as the remote's 1.0-rc,
    # and not in the remote's 1.0-rc.
    "merged-below": f"kept: merged-below (#11): {NOT_BASE}",
    # The folder of its worktree was moved away.
    "merged-missing": "kept: merged-missing (#12): the folder of its worktree is",
    # Another worktree is in an ignored folder of its worktree.
    "merged-nest": "kept: merged-nest (#13): another worktree is inside its worktree",
    # Its worktree has a .git file that git cannot read.
    "merged-broken": "kept: merged-broken (#14): git cannot read the state of its",
    # No PR of these merged: tidy says nothing of them.
    "new-work": "",
    "new-and-empty": "",
}


def isolate_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep out everything of the system that runs the tests: its git
    settings, the repository of a git hook that runs them, and the state of
    its own loop, which is under the home folder.
    """
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path / "home"))
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{name}_NAME", "A Test")
        monkeypatch.setenv(f"{name}_EMAIL", "test@example.test")
    monkeypatch.setattr(loop, "TOOL_ENV", None)


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Make a clone with a branch for each row of LEFT, its remote, and a
    checkout for the loop. Return the main checkout.
    """
    isolate_git(tmp_path, monkeypatch)
    remote = tmp_path / "sphinx-contrib" / "matlabdomain"
    remote.mkdir(parents=True)
    git(remote, "init", "-q", "--bare", "-b", "1.0-rc")
    main, trees = tmp_path / "main", tmp_path / "wt"
    main.mkdir()
    git(main, "init", "-q", "-b", "1.0-rc")
    (main / ".gitignore").write_text(".venv/\n")
    git(main, "add", ".gitignore")
    commit(main, "start")
    start = git(main, "rev-parse", "HEAD")
    # A remote that `loop.REPO` names, and a second one that tidy leaves alone.
    git(main, "remote", "add", "upstream", remote.as_posix())
    git(main, "remote", "add", "other", (tmp_path / "elsewhere").as_posix())
    merged = [name for name, line in LEFT.items() if line]
    for name in [*merged, "new-work"]:
        git(main, "checkout", "-q", "-b", name, "1.0-rc")
        commit(main, name)
        git(main, "push", "-q", "upstream", name)
    heads = {name: git(main, "rev-parse", name) for name in merged}
    git(main, "checkout", "-q", "1.0-rc")
    for name in merged:
        if name != "merged-below":
            git(main, "merge", "-q", "--no-ff", "-m", f"Merge {name}", name)
        if name != "merged-on-github":
            git(main, "push", "-q", "upstream", "--delete", name)
    git(main, "push", "-q", "upstream", "1.0-rc")
    git(main, "branch", "-f", "merged-reused", "1.0-rc")
    git(main, "branch", "new-and-empty", "1.0-rc")
    git(main, "merge", "-q", "--no-ff", "-m", "Merge merged-below", "merged-below")
    git(main, "branch", "upstream/1.0-rc", "1.0-rc")
    for name in LEFT:
        if name not in ("merged-no-worktree", "main", "merged-own"):
            git(main, "worktree", "add", "-q", str(trees / name), name)
    git(main, "worktree", "add", "-q", str(trees / "loop"), "merged-own")
    git(main, "worktree", "add", "-q", "--detach", str(trees / "detached"))
    inner = trees / "merged-nest" / ".venv" / "inner"
    git(main, "worktree", "add", "-q", "--detach", str(inner))
    (inner / "work.txt").write_text("mine")
    # An ignored file does not keep a worktree.
    (trees / "merged-clean" / ".venv").mkdir()
    (trees / "merged-clean" / ".venv" / "pyvenv.cfg").write_text("x")
    (trees / "merged-untracked" / "notes.txt").write_text("mine")
    (trees / "merged-edited" / "start").write_text("changed")
    commit(trees / "merged-then-more", "later")
    git(main, "worktree", "lock", str(trees / "merged-locked"))
    (trees / "merged-missing").rename(tmp_path / "moved-away")
    # Git for Windows hides a worktree's .git file, and Windows refuses to
    # open a hidden file for writing, so remove the file before writing it.
    broken = trees / "merged-broken" / ".git"
    broken.unlink()
    broken.write_text("not a git file\n")
    git(main, "config", "status.showUntrackedFiles", "no")
    # What this clone knows of the remote is old: 1.0-rc before the merges,
    # and a branch that is gone there.
    git(main, "update-ref", "refs/remotes/upstream/1.0-rc", start)
    git(main, "update-ref", "refs/remotes/upstream/stale", start)
    git(main, "checkout", "-q", "main")
    numbers = {
        name: (number, heads[name]) for number, name in enumerate(merged, start=1)
    }
    monkeypatch.setattr(loop, "merged_heads", lambda: numbers)
    monkeypatch.setattr(loop, "own_checkout", lambda: trees / "loop")
    return main


def left(main: Path) -> tuple[set[str], set[str]]:
    """Return the local branches, and the names of the worktree folders."""
    names = git(main, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    folders = {path.name for path in (main.parent / "wt").iterdir()}
    return set(names.split()), folders


def test_tidy_removes_what_a_merged_pr_left_and_keeps_the_rest(
    repository, tmp_path, monkeypatch, capsys
):
    before = left(repository)
    settings = ["--config", str(tmp_path / "none.json")]
    calls = []
    real = loop.run
    monkeypatch.setattr(loop, "run", lambda *a, **k: calls.append(a) or real(*a, **k))

    assert loop.main([*settings, "tidy", "--dry-run"]) == 0
    would = capsys.readouterr().out.splitlines()
    assert left(repository) == before
    assert sum(line.startswith("would remove: ") for line in would) == 2
    assert git(repository, "rev-parse", "-q", "--verify", "refs/remotes/upstream/stale")

    assert loop.main([*settings, "tidy"]) == 0
    said = capsys.readouterr().out.splitlines()
    assert len(said) == sum(bool(line) for line in LEFT.values())
    for name, line in LEFT.items():
        if line:
            assert any(found.startswith(line) for found in said), (name, said)
    gone = {name for name, line in LEFT.items() if line.startswith("removed")}
    branches, folders = left(repository)
    assert branches == before[0] - gone
    assert folders == before[1] - {"merged-clean"}
    # What was kept is whole: the files, the worktree whose folder was moved,
    # and the remote.
    trees = tmp_path / "wt"
    assert (trees / "merged-untracked" / "notes.txt").read_text() == "mine"
    assert (trees / "merged-edited" / "start").read_text() == "changed"
    assert (trees / "merged-nest" / ".venv" / "inner" / "work.txt").exists()
    listed = git(repository, "worktree", "list", "--porcelain")
    assert "branch refs/heads/merged-missing" in listed
    remote = tmp_path / "sphinx-contrib" / "matlabdomain"
    on_remote = git(remote, "for-each-ref", "--format=%(refname:short)").split()
    assert sorted(on_remote) == ["1.0-rc", "merged-on-github", "new-work"]
    # The fetch dropped what is gone on the remote, and nothing was forced.
    tracked = git(repository, "for-each-ref", "refs/remotes/upstream")
    assert "upstream/stale" not in tracked
    assert not [argv for argv in calls if {"--force", "-f", "prune"} & set(argv)]

    # A second run finds the same, and removes nothing more.
    assert loop.main([*settings, "tidy"]) == 0
    again = capsys.readouterr().out.splitlines()
    assert again == [line for line in said if line.startswith("kept")]
    assert left(repository) == (branches, folders)


@pytest.mark.parametrize(
    ("late", "why", "tree_stays"),
    [
        # A file written after the check: git refuses the worktree, though the
        # settings of the repository hide untracked files.
        ("file", "contains modified or untracked files", True),
        # A commit made after the check: the worktree is clean and goes, and
        # the branch keeps the commit.
        ("commit", "a commit was added to it during this run", False),
    ],
)
def test_tidy_keeps_what_changes_between_its_check_and_the_removal(
    repository, tmp_path, monkeypatch, capsys, late, why, tree_stays
):
    tree = tmp_path / "wt" / "merged-clean"
    real = loop.run

    def run(*argv: str, **options: object) -> str:
        if "remove" in argv and str(tree) in argv:
            if late == "file":
                (tree / "late.txt").write_text("mine")
            else:
                commit(tree, "late.txt")
        return real(*argv, **options)

    monkeypatch.setattr(loop, "run", run)
    assert loop.main(["--config", str(tmp_path / "none.json"), "tidy"]) == 0
    said = capsys.readouterr().out.splitlines()
    line = next(line for line in said if "merged-clean" in line)
    assert line.startswith("kept: merged-clean (#1): ")
    assert why in line
    assert ("was removed" in line) != tree_stays
    assert tree.exists() == tree_stays
    assert "merged-clean" in left(repository)[0]
    if tree_stays:
        assert (tree / "late.txt").read_text() == "mine"
    else:
        assert git(repository, "log", "-1", "--format=%s", "merged-clean") == "late.txt"


def test_tidy_says_so_when_nothing_is_left(repository, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(loop, "merged_heads", dict)
    before = left(repository)
    assert loop.main(["--config", str(tmp_path / "none.json"), "tidy"]) == 0
    assert capsys.readouterr().out == "nothing to tidy\n"
    assert left(repository) == before


@pytest.mark.usefixtures("repository")
def test_tidy_drops_the_claims_that_are_too_old_to_hold(tmp_path, monkeypatch):
    monkeypatch.setattr(loop, "merged_heads", dict)
    work = tmp_path / "work"
    settings = tmp_path / "settings.json"
    settings.write_text(json.dumps({"work_dir": str(work)}))
    work.mkdir()
    now = time.time()
    claims = {"start:3": now - 3600, "merge-base:383:aaa1111": now - 30 * 3600}
    state = json.dumps({"claims": claims, "failures": {}})
    (work / "state.json").write_text(state)
    assert loop.main(["--config", str(settings), "tidy", "--dry-run"]) == 0
    assert (work / "state.json").read_text() == state
    assert loop.main(["--config", str(settings), "tidy"]) == 0
    assert list(json.loads((work / "state.json").read_text())["claims"]) == ["start:3"]


# ---- what a round leaves on the reviewer's system ----


def link_folder(link: Path, target: Path) -> None:
    """Make a link to a folder: a junction on Windows, else a symlink."""
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


@pytest.mark.parametrize(("fails", "why"), [(2, ""), (3, "held")])
def test_remove_tries_again_while_a_file_is_held(tmp_path, monkeypatch, fails, why):
    monkeypatch.setattr(loop, "REMOVE_WAITS", (0, 0))
    real, left = loop.shutil.rmtree, [fails]

    def rmtree(path: Path) -> None:
        if left[0]:
            left[0] -= 1
            raise PermissionError("held")
        real(path)

    monkeypatch.setattr(loop.shutil, "rmtree", rmtree)
    folder = tmp_path / "src"
    (folder / "sub").mkdir(parents=True)
    assert loop.remove(folder) == why
    assert folder.exists() == bool(why)


def test_remove_does_not_follow_a_link(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    (target / "keep.txt").write_text("mine")
    folder = tmp_path / "src"
    (folder / "deep").mkdir(parents=True)
    link_folder(folder / "deep" / "link", target)
    (folder / "read-only.txt").write_text("x")
    (folder / "read-only.txt").chmod(0o444)
    assert loop.remove(folder) == ""
    assert not folder.exists()
    assert (target / "keep.txt").read_text() == "mine"


def test_a_checkout_that_stays_is_logged_and_the_round_goes_on(tmp_path, monkeypatch):
    github = FakeGitHub(monkeypatch, pull(labels=[loop.REQUESTED]))
    removed = []

    def remove(path: Path, _repo: Path | None = None) -> str:
        removed.append(path.name)
        return "held" if path.name == "base" else ""

    monkeypatch.setattr(loop, "remove", remove)
    agent = agent_that_writes({"CONTRACT": {"review.json": review_json()}})
    loop.cmd_reviewer(config(tmp_path, agent=agent, repo_dir=tmp_path), None)
    assert removed == ["src", "base"]
    assert github.posted[-1] == f"label {loop.FINDINGS}"
    assert "base stays: held" in (tmp_path / "reviewer.log").read_text()


def test_reviewer_tidies_what_ended_rounds_left_though_nothing_waits(
    tmp_path, monkeypatch, capsys
):
    isolate_git(tmp_path, monkeypatch)
    remote = tmp_path / "sphinx-contrib" / "matlabdomain"
    remote.mkdir(parents=True)
    git(remote, "init", "-q", "--bare", "-b", "1.0-rc")
    main, work = tmp_path / "main", tmp_path / "work"
    main.mkdir()
    git(main, "init", "-q", "-b", "1.0-rc")
    commit(main, "start")
    git(main, "remote", "add", "upstream", remote.as_posix())
    git(main, "push", "-q", "upstream", "1.0-rc")
    for name in ("in-rc", "set-aside", "extra", "outside"):
        git(main, "branch", name)
    merged, closed, opened, held = (
        work / f"pr{number}-r1-20261220-120000" for number in (1, 2, 3, 4)
    )
    trees = {
        merged / "src": "",
        closed / "src": "",
        # Made by an agent in its output folder, as agents did.
        opened / "user" / "made": "in-rc",
        opened / "user" / "aside": "set-aside",
        opened / "user" / "extra": "extra",
        held / "src": "",
        tmp_path / "outside": "outside",
    }
    for path, branch in trees.items():
        if branch:
            git(main, "worktree", "add", "-q", str(path), branch)
        else:
            git(main, "worktree", "add", "-q", "--detach", str(path))
    commit(opened / "user" / "extra", "more")
    git(main, "worktree", "lock", str(held / "src"))
    target = tmp_path / "target"
    target.mkdir()
    (target / "keep.txt").write_text("mine")
    (merged / "user").mkdir()
    link_folder(merged / "user" / "link", target)
    (work / "check-agent-20261220-120000").mkdir()
    (work / "state.json").write_text("{}")
    heads = {1: "1.0-pr-01-a", 2: "set-aside", 3: "1.0-pr-03-c", 4: "1.0-pr-04-d"}
    states = {"merged": [1, 4], "closed": [1, 2, 4], "open": [3]}
    monkeypatch.setattr(
        loop, "list_numbers", lambda state: [(n, heads[n]) for n in states[state]]
    )
    monkeypatch.setattr(loop, "series_pulls", list)

    loop.cmd_reviewer(config(work, repo_dir=main), None)
    said = capsys.readouterr().out.splitlines()
    assert said[-1] == "nothing waits for the reviewer"
    for line in (
        "tidy: removed: the branch in-rc",
        "tidy: kept: the branch extra: it has commits that are not in 1.0-rc",
        "tidy: kept: the branch set-aside: its PR was closed without a merge",
        f"tidy: kept: the worktree {held / 'src'}: it is locked",
        f"tidy: kept: {held.name}: a worktree in it stays",
        f"tidy: removed: {merged.name}",
    ):
        assert line in said, (line, said)
    listed = git(main, "worktree", "list", "--porcelain")
    assert listed.count("worktree ") == 3
    assert "branch refs/heads/outside" in listed
    branches = git(main, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    assert sorted(branches.split()) == ["1.0-rc", "extra", "outside", "set-aside"]
    assert sorted(path.name for path in work.iterdir()) == [
        "check-agent-20261220-120000",
        closed.name,
        opened.name,
        held.name,
        "reviewer.log",
        "state.json",
    ]
    assert not (closed / "src").exists()
    assert list((opened / "user").iterdir()) == []
    assert (target / "keep.txt").read_text() == "mine"
    assert "it is locked" in (work / "reviewer.log").read_text()
