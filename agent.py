"""Thin wrapper around the Claude Agent SDK: run one stage and report progress."""
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Awaitable, Callable

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    HookMatcher,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    query,
)

import config
from prompts import SYSTEM_APPEND

READ_ONLY_TOOLS = ["WebSearch", "WebFetch", "Read", "Write", "Edit", "Glob", "Grep", "Skill"]

# Research, planning and progress reports cannot run shell commands at all. Building can.
MODES = {
    "research": {"tools": READ_ONLY_TOOLS, "allowed_tools": READ_ONLY_TOOLS},
    "plan": {"tools": READ_ONLY_TOOLS, "allowed_tools": READ_ONLY_TOOLS},
    "report": {"tools": ["Read", "Glob", "Grep"], "allowed_tools": ["Read", "Glob", "Grep"]},
    "build": {"tools": None, "allowed_tools": READ_ONLY_TOOLS + ["Bash", "Agent", "TodoWrite"]},
}


FILE_TOOLS = "Read|Write|Edit|NotebookEdit|Glob|Grep"
# Where installed skills and plugins keep their files. The agent may read these, never write them.
SKILL_DIRS = [Path.home() / ".claude" / "skills", Path.home() / ".claude" / "plugins", Path.home() / ".agents" / "skills"]


def escaping_path(cwd: str, tool_name: str, tool_input: dict) -> str | None:
    """Return the path in a file tool call that leaves cwd, or None if it stays inside."""
    roots = [Path(cwd).resolve()]
    if tool_name in ("Read", "Glob", "Grep"):
        roots += [d.resolve() for d in SKILL_DIRS]
    values = [tool_input.get(key) for key in ("file_path", "notebook_path", "path")]
    if tool_name == "Glob":  # a glob pattern can itself be absolute or climb with ..
        values.append(re.split(r"[*?\[{]", tool_input.get("pattern") or "", maxsplit=1)[0])
    for value in values:
        if not value:
            continue
        value = str(value)
        target = (roots[0] / Path(value).expanduser()).resolve()
        if not any(target.is_relative_to(root) for root in roots):
            return value
    return None


def _path_guard(cwd: str):
    """PreToolUse hook: file tools may only touch the project folder (and read skill files).

    Research and planning read untrusted web pages, so without this a page could
    talk the agent into reading files elsewhere on the computer. It does not
    confine the build stage, which has a shell.
    """

    async def guard(input_data, tool_use_id, context):
        bad = escaping_path(cwd, input_data.get("tool_name", ""), input_data.get("tool_input") or {})
        if not bad:
            return {}
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": f"{bad} is outside the project folder {cwd}. Stay inside it.",
            }
        }

    return guard


def sandbox_settings() -> dict | None:
    """Limits for the build stage's shell commands, or None when SANDBOX is off.

    Commands may write only inside the project folder (the sandbox's default) and the package
    caches, may reach only config.SANDBOX_DOMAINS, and cannot read the bot's settings, database,
    log or Claude login. It fails closed: if the sandbox cannot start the job fails, and a
    command cannot opt out. The rest of ~/.claude stays readable so skills can run their scripts.
    """
    if not config.SANDBOX:
        return None
    home = Path.home()
    return {
        "enabled": True,
        "failIfUnavailable": True,
        "allowUnsandboxedCommands": False,
        "network": {"allowedDomains": list(config.SANDBOX_DOMAINS), "strictAllowlist": True},
        "filesystem": {
            "allowWrite": [str(home / ".cache"), str(home / ".npm")],
            "denyRead": [
                str(config.ROOT / ".env"),
                str(config.DB_PATH),
                str(config.LOG_PATH),
                str(home / ".claude" / ".credentials.json"),
            ],
        },
        "credentials": {"envVars": [{"name": "CLAUDE_CODE_OAUTH_TOKEN", "mode": "deny"}]},
    }


@dataclass
class AgentResult:
    text: str
    session_id: str | None
    is_error: bool


def _describe(block: ToolUseBlock) -> str:
    detail = (
        block.input.get("command")
        or block.input.get("file_path")
        or block.input.get("query")
        or block.input.get("url")
        or block.input.get("pattern")
        or ""
    )
    return f"{block.name}: {str(detail)[:150]}".strip(": ")


async def run_agent(
    prompt: str,
    cwd: str,
    mode: str,
    resume: str | None = None,
    on_progress: Callable[[str], Awaitable[None]] | None = None,
    on_session: Callable[[str], None] | None = None,
) -> AgentResult:
    options = ClaudeAgentOptions(
        cwd=cwd,
        resume=resume,
        model=config.CLAUDE_MODEL,
        max_turns=config.MAX_TURNS,
        permission_mode="acceptEdits",
        system_prompt={"type": "preset", "preset": "claude_code", "append": SYSTEM_APPEND},
        skills="all",  # every installed skill and plugin skill, in every stage
        hooks={"PreToolUse": [HookMatcher(matcher=FILE_TOOLS, hooks=[_path_guard(cwd)])]},
        sandbox=sandbox_settings() if mode == "build" else None,  # only the build stage has a shell
        **MODES[mode],
    )
    last_text = ""
    session_id = resume
    result: AgentResult | None = None
    # Let the stream run to its end: leaving the loop early breaks the SDK's cleanup.
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, SystemMessage):
            # Save the session as soon as it exists, so a stopped or crashed run can be resumed.
            if message.subtype == "init" and message.data.get("session_id"):
                session_id = message.data["session_id"]
                if on_session:
                    on_session(session_id)
        elif isinstance(message, AssistantMessage):
            if message.error:
                result = AgentResult(f"Claude error: {message.error}", session_id, True)
            for block in message.content:
                if isinstance(block, TextBlock) and block.text.strip():
                    last_text = block.text
                elif isinstance(block, ToolUseBlock) and on_progress:
                    await on_progress(_describe(block))
        elif isinstance(message, ResultMessage):
            session_id = message.session_id or session_id
            if message.is_error:
                reason = message.result or "; ".join(message.errors or []) or message.subtype
                result = AgentResult(f"Run stopped: {reason}", session_id, True)
            elif result is None:
                result = AgentResult(message.result or last_text, session_id, False)
    if result is None:
        return AgentResult(last_text or "The run ended without a result.", session_id, True)
    result.session_id = session_id
    return result
