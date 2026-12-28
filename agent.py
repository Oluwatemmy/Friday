"""Thin wrapper around the Claude Agent SDK: run one stage and report progress."""
import json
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
    create_sdk_mcp_server,
    query,
    tool,
)

import config
from prompts import CHAT, DESIGN, SEND_FILES, SYSTEM_APPEND, USE_21ST, USE_DEPLOY_BUTTON

READ_ONLY_TOOLS = ["WebSearch", "WebFetch", "Read", "Write", "Edit", "Glob", "Grep", "Skill"]

# What the conversation can set going, and nothing else: two jobs that have no shell themselves.
# It reads web pages, so it must never be able to approve a plan, build, or write to a project.
CHAT_STARTS = {
    "research": "Start a research job: thorough web research on a topic that ends in software project "
    "ideas the user picks from. In text give the topic with every detail the user gave about it. In "
    "title give a name of two to five words for the project, without words like \"research\": for "
    "\"research tools for freelance invoicing and suggest projects\" the title is \"Freelance invoicing tools\".",
    "plan": "Start a planning job for a software project the user has described and wants planned or "
    "built. In text give the idea in full with every detail the user gave. In title give a name of "
    "two to five words for the project, such as \"Habit tracker\".",
}
# What it can do with the projects that exist: see them, choose which one the user's next messages
# go to, and change a name. It passes no text on to a project and removes none.
CHAT_MANAGES = {
    "list_projects": ("List the user's projects: the id, name and status of each.", {}),
    "open_project": (
        "Open one of the user's projects, by its id from list_projects. The user is sent its card with "
        "its buttons, and their next messages go to that project. It passes no message on.",
        {"id": int},
    ),
    "rename_project": ("Give one of the user's projects a new name, by its id from list_projects.",
                       {"id": int, "title": str}),
    "draft_issue": (
        "Draft an issue about Friday itself, for its own repository, which anyone can read. The user "
        "is shown the draft with a button, and only their tap files it. kind is \"problem\" or \"idea\". "
        "Read the code the report is about first. The body needs every heading your instructions list and "
        "is refused without them.",
        {"title": str, "body": str, "kind": str},
    ),
}
CHAT_TOOLS = [f"mcp__friday__start_{mode}" for mode in CHAT_STARTS] + [f"mcp__friday__{name}" for name in CHAT_MANAGES]

# Research, planning, progress reports and the conversation cannot run shell commands at all. Building can.
MODES = {
    "chat": {"tools": READ_ONLY_TOOLS, "allowed_tools": READ_ONLY_TOOLS + CHAT_TOOLS},
    "research": {"tools": READ_ONLY_TOOLS, "allowed_tools": READ_ONLY_TOOLS},
    "plan": {"tools": READ_ONLY_TOOLS, "allowed_tools": READ_ONLY_TOOLS},
    "report": {"tools": ["Read", "Glob", "Grep"], "allowed_tools": ["Read", "Glob", "Grep"]},
    "build": {"tools": None, "allowed_tools": READ_ONLY_TOOLS + ["Bash", "Agent", "TodoWrite"]},
    "deploy": {"tools": None, "allowed_tools": READ_ONLY_TOOLS + ["Bash", "Agent", "TodoWrite"]},
}
SHELL_MODES = ("build", "deploy")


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


# Claude Code settings passed with every run. An empty string turns off the line Claude Code
# otherwise adds to commits ("Co-Authored-By: Claude ...") and to pull request descriptions
# ("Generated with Claude Code"). See https://code.claude.com/docs/en/settings-reference
SETTINGS = {"attribution": {"commit": "", "pr": ""}}

_ATTRIBUTION = re.compile(
    r"co-authored-by:[^\n]*(claude|anthropic)|generated with[^\n]*claude code|noreply@anthropic\.com", re.I
)
# Commands that write a commit message, a tag message or text on GitHub.
_WRITES_TEXT = re.compile(r"\bgit\b.*\b(commit|merge|tag|rebase|am|notes|cherry-pick|revert)\b|\bgh\b", re.I | re.S)


def adds_attribution(command: str) -> bool:
    """True for a shell command that would put Claude attribution into a commit or onto GitHub."""
    return bool(_ATTRIBUTION.search(command) and _WRITES_TEXT.search(command))


async def _attribution_guard(input_data, tool_use_id, context):
    """PreToolUse hook: the setting stops Claude Code suggesting attribution; this refuses it outright."""
    if not adds_attribution(str((input_data.get("tool_input") or {}).get("command") or "")):
        return {}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "Projects built here carry no Claude attribution. Run this again without "
            "the Co-Authored-By: Claude line or the Generated with Claude Code line.",
        }
    }


# The deploy stage holds tokens for whole hosting accounts, which cannot be narrowed to one
# project. So the calls that destroy things are refused outright, whatever the prompt says.
_HOSTING = r"(?:api\.render\.com|api\.supabase\.com|api\.vercel\.com)"
_DESTROYS = re.compile(
    r"\bDELETE\b[^\n]*" + _HOSTING + "|" + _HOSTING + r"[^\n]*\bDELETE\b"
    r"|\bvercel(?:@\S+)?\s+(?:[^\n|;&]*\s)?(?:rm|remove|project\s+rm|project\s+remove)\b"
    r"|\bsupabase\s+projects\s+delete\b",
    re.I,
)
# A Render plan other than the free one, written into a call to Render's API.
_PAID_PLAN = re.compile(r'"plan"\s*:\s*"(?!free")[^"]*"')


def deploy_refusal(command: str) -> str | None:
    """Why the deploy stage may not run this command, or None when it may.

    A second line of defence behind the prompt, not a proof: it catches the plain forms of
    deleting something on a hosting account and of asking Render for a paid plan.
    """
    if _DESTROYS.search(command):
        return "Deleting things on a hosting account is not allowed here. Leave it and tell the user."
    if "api.render.com" in command and _PAID_PLAN.search(command):
        return "Only Render's free plan is allowed here. Use \"plan\": \"free\", or stop and tell the user."
    return None


async def _deploy_guard(input_data, tool_use_id, context):
    reason = deploy_refusal(str(input_data.get("tool_input", {}).get("command") or ""))
    if not reason:
        return {}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def sandbox_settings(deploy: bool = False) -> dict | None:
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
        "network": {
            "allowedDomains": config.SANDBOX_DOMAINS
            + (config.DEPLOY_DOMAINS if deploy else ["21st.dev"] if config.API_KEY_21ST else []),
            "strictAllowlist": True,
        },
        "filesystem": {
            "allowWrite": [str(home / ".cache"), str(home / ".npm")]
            + ([str(home / ".local" / "share" / "com.vercel.cli")] if deploy else []),  # the Vercel CLI's own notes
            "denyRead": [
                str(config.DATA_DIR / ".env"),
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


DOING = {
    "Read": "Reading", "Write": "Writing", "Edit": "Editing", "NotebookEdit": "Editing",
    "Grep": "Searching the files for", "WebSearch": "Searching the web for", "WebFetch": "Reading",
    "Skill": "Using the skill",
}
DOING_PLAIN = {
    "Glob": "Looking through the files",
    "Agent": "Handing part of the work to a helper",
    "TodoWrite": "Updating the task list",
}


def describe(name: str, tool_input: dict, cwd: str = "") -> str:
    """One tool call in words, for the status message.

    The first line says what is happening. For a shell command the command follows on the
    lines after it, which the bot shows as code. The project folder is written as a dot.
    """

    def tidy(value, limit: int = 90) -> str:
        text = str(value or "")
        if cwd:
            text = text.replace(cwd, ".")
        text = " ".join(text.split())
        return text if len(text) <= limit else text[: limit - 3] + "..."

    if name == "Bash":
        command = str(tool_input.get("command") or "")
        if cwd:
            command = command.replace(cwd, ".")
        lines = [tidy(line, 70) for line in command.splitlines() if line.strip()]
        shown = lines[:4] + (["..."] if len(lines) > 4 else [])
        return "\n".join([tidy(tool_input.get("description")) or "Running a command"] + shown)
    if name in DOING_PLAIN:
        return DOING_PLAIN[name]
    if name in DOING:
        detail = next((tool_input[key] for key in ("file_path", "notebook_path", "query", "url", "pattern", "skill")
                       if tool_input.get(key)), "")
        detail = tidy(detail)
        return f"{DOING[name]} {detail.removeprefix('./')}".strip()
    if name.startswith("mcp__friday__start_"):
        return "Starting a job"
    if name.startswith("mcp__friday__"):
        return "Writing an issue" if name.endswith("draft_issue") else "Looking at your projects"
    return name


def chat_server(start: Callable[[str, str, str], Awaitable[str]], manage: Callable[[str, dict], Awaitable[str]]):
    """The conversation's own tools, run inside the bot.

    start(mode, text, title) starts a research or plan job. manage(name, args) lists, opens or
    renames a project. Each returns what to tell the agent.
    """

    def manager(name: str):
        @tool(name, *CHAT_MANAGES[name])
        async def run(args):
            return {"content": [{"type": "text", "text": await manage(name, args)}]}

        return run

    def starter(mode: str):
        @tool(f"start_{mode}", CHAT_STARTS[mode], {"text": str, "title": str})
        async def run(args):
            said = await start(mode, str(args.get("text") or ""), str(args.get("title") or ""))
            return {"content": [{"type": "text", "text": said}]}

        return run

    return create_sdk_mcp_server(
        "friday", tools=[starter(mode) for mode in CHAT_STARTS] + [manager(name) for name in CHAT_MANAGES]
    )


def agent_options(cwd: str, mode: str, resume: str | None = None, chat_tools=None) -> ClaudeAgentOptions:
    chat = mode == "chat"
    append = SYSTEM_APPEND + (CHAT if chat else "") + (SEND_FILES + DESIGN if mode == "build" else "")
    if mode == "build" and config.API_KEY_21ST:
        append += USE_21ST
    if mode == "build" and config.DEPLOY_ENV:  # there is a Deploy button to point at
        append += USE_DEPLOY_BUTTON
    return ClaudeAgentOptions(
        cwd=cwd,
        resume=resume,
        model=config.CHAT_MODEL if chat else config.CLAUDE_MODEL,
        max_turns=config.MAX_TURNS,
        permission_mode="acceptEdits",
        system_prompt={"type": "preset", "preset": "claude_code", "append": append},
        mcp_servers={"friday": chat_tools} if chat and chat_tools else {},  # no other stage can start jobs
        skills="all",  # every installed skill and plugin skill, in every stage
        settings=json.dumps(SETTINGS),
        hooks={
            "PreToolUse": [
                HookMatcher(matcher=FILE_TOOLS, hooks=[_path_guard(cwd)]),
                HookMatcher(matcher="Bash", hooks=[_attribution_guard] + ([_deploy_guard] if mode == "deploy" else [])),
            ]
        },
        # No other stage gets the hosting tokens. A build gets the 21st key, if there is one, and nothing else.
        env=dict(config.DEPLOY_ENV)
        if mode == "deploy"
        else {"API_KEY_21ST": config.API_KEY_21ST}
        if mode == "build" and config.API_KEY_21ST
        else {},
        # Only these stages have a shell.
        sandbox=sandbox_settings(deploy=mode == "deploy") if mode in SHELL_MODES else None,
        **MODES[mode],
    )


async def run_agent(
    prompt: str,
    cwd: str,
    mode: str,
    resume: str | None = None,
    on_progress: Callable[[str], Awaitable[None]] | None = None,
    on_session: Callable[[str], None] | None = None,
    chat_tools=None,
) -> AgentResult:
    options = agent_options(cwd, mode, resume, chat_tools)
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
                    await on_progress(describe(block.name, block.input, cwd))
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
