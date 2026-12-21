"""Checks for the logic that guards the bot. Run: python test_friday.py"""
import os
import tempfile
from pathlib import Path

os.environ["TELEGRAM_BOT_TOKEN"] = "test-token"
import config

config.DB_PATH = ":memory:"  # must be set before db is imported, so tests never touch friday.db

import bot
import db
from agent import escaping_path


def test_token_is_hidden_from_child_processes():
    assert config.TELEGRAM_BOT_TOKEN  # the bot still has it
    assert "TELEGRAM_BOT_TOKEN" not in os.environ  # the agent's shell does not


def test_file_tools_stay_in_the_project_folder():
    with tempfile.TemporaryDirectory() as tmp:
        cwd = str(Path(tmp) / "workspace" / "1-demo")
        Path(cwd).mkdir(parents=True)
        inside = [
            ("Read", {"file_path": "PLAN.md"}),
            ("Write", {"file_path": str(Path(cwd) / "src" / "app.py")}),
            ("Grep", {"pattern": "a..b", "path": "src"}),  # dots in a regex are not a path
            ("Glob", {"pattern": "**/*.py"}),
            ("Read", {}),
            ("Read", {"file_path": str(Path.home() / ".claude" / "skills" / "x" / "SKILL.md")}),
            ("Glob", {"pattern": "~/.claude/plugins/**/*.md"}),
        ]
        outside = [
            ("Read", {"file_path": "../../.env"}),
            ("Read", {"file_path": str(Path(tmp) / ".env")}),
            ("Read", {"file_path": "~/.ssh/id_rsa"}),
            ("Write", {"file_path": str(Path(cwd).parent / "2-other" / "x.py")}),
            ("Grep", {"pattern": "token", "path": ".."}),
            ("Glob", {"pattern": "../**/*.env"}),
            ("Glob", {"pattern": str(Path(tmp)) + "/**"}),
            ("NotebookEdit", {"notebook_path": "../nb.ipynb"}),
            ("Write", {"file_path": str(Path.home() / ".claude" / "skills" / "x" / "SKILL.md")}),  # read-only
            ("Read", {"file_path": str(Path.home() / ".claude" / "settings.json")}),
        ]
        for tool, tool_input in inside:
            assert escaping_path(cwd, tool, tool_input) is None, (tool, tool_input)
        for tool, tool_input in outside:
            assert escaping_path(cwd, tool, tool_input), (tool, tool_input)


def test_status_and_build_button():
    pid = db.create(1, "demo", "plan")
    assert bot.can_build(db.get(pid))  # rows saved before status existed count as finished
    for status, label, buildable in [
        ("running", "plan running", False),
        ("failed", "plan failed", False),
        ("stopped", "plan stopped", False),
        ("done", "planned", True),
    ]:
        db.update(pid, status=status)
        assert bot.status_of(db.get(pid)) == label
        assert bot.can_build(db.get(pid)) is buildable
    db.update(pid, stage="build", status="done")  # approved once: an old button must not rebuild
    assert not bot.can_build(db.get(pid))
    bot.RUNNING[pid] = None
    assert bot.status_of(db.get(pid)) == "working now"
    del bot.RUNNING[pid]


def test_fix_button_needs_a_built_project_with_pull_requests():
    pid = db.create(1, "fixable", "build")
    assert not bot.can_fix(db.get(pid))  # nothing to fix before a pull request exists
    db.update(pid, prs="https://github.com/me/app/pull/1", status="done")
    assert bot.can_fix(db.get(pid))
    bot.RUNNING[pid] = None
    assert not bot.can_fix(db.get(pid))
    del bot.RUNNING[pid]
    db.update(pid, stage="plan")
    assert not bot.can_fix(db.get(pid))


def test_job_limit_refuses_extra_jobs_but_not_reports():
    import asyncio
    from types import SimpleNamespace

    sent, started = [], []

    async def send_message(chat_id, text):
        sent.append(text)

    def create_task(coro):
        coro.close()
        started.append(1)

    context = SimpleNamespace(bot=SimpleNamespace(send_message=send_message),
                              application=SimpleNamespace(create_task=create_task))
    pid = db.create(1, "one too many", "research")
    for other in range(config.MAX_CONCURRENT_JOBS):
        bot.RUNNING[-1 - other] = None
    try:
        asyncio.run(bot.start_stage(context, 1, pid, "research", "x"))
        assert not started and "limit" in sent[-1]
        assert db.get(pid)["status"] is None  # a refused job must not be marked running
        asyncio.run(bot.start_stage(context, 1, pid, "report", "x"))
        assert started
    finally:
        bot.RUNNING.clear()


def test_fix_refuses_repositories_that_are_not_private():
    seen = {"me/private-app": "PRIVATE", "me/open-app": "PUBLIC"}
    real, bot.repo_visibility = bot.repo_visibility, lambda repo: seen.get(repo, "")  # "" = could not check
    try:
        assert bot.not_private("https://github.com/me/private-app/pull/1") == []
        prs = "https://github.com/me/private-app/pull/1\nhttps://github.com/me/open-app/pull/7\nhttps://github.com/me/gone/pull/2"
        assert bot.not_private(prs) == ["me/gone", "me/open-app"]
    finally:
        bot.repo_visibility = real


def test_restart_flags_running_projects():
    pid = db.create(1, "cut off", "build")
    db.update(pid, status="running")
    assert [p["id"] for p in db.mark_interrupted()] == [pid]
    assert bot.status_of(db.get(pid)) == "build interrupted"
    assert db.mark_interrupted() == []


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
