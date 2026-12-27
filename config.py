import os
import re
from pathlib import Path

ROOT = Path(__file__).parent  # the code
# Where .env, the database, the log and the workspace live. It is the code folder unless
# FRIDAY_DATA says otherwise, which a server uses to keep its data across deploys. It has to
# come from the real environment (the service file), because .env itself is found through it.
DATA_DIR = Path(os.environ.get("FRIDAY_DATA") or ROOT).resolve()


def _load_env_file() -> None:
    env_file = DATA_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ.setdefault(key.strip(), value)


_load_env_file()

# Taken out of the environment so the agent's shell commands do not inherit it.
TELEGRAM_BOT_TOKEN = os.environ.pop("TELEGRAM_BOT_TOKEN", "")
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID") or 0)
# Optional: a Groq key, used only to turn a voice note into text. Kept from the agents likewise.
GROQ_API_KEY = os.environ.pop("GROQ_API_KEY", "")
# Optional: a 21st.dev key. Handed to build runs only, which may then look up interface components.
API_KEY_21ST = os.environ.pop("API_KEY_21ST", "")
# Optional: a second GitHub token, for one thing: filing an issue on Friday's own repository when
# the user taps the button under a draft. It stays in the bot process and reaches no agent.
ISSUES_TOKEN = os.environ.pop("FRIDAY_ISSUES_TOKEN", "")
ISSUES_REPO = "Oluwatemmy/Friday"

# Optional: where the Deploy button may put a built project. Each service is used only when its
# token is set. Like the bot token, they are taken out of the environment: only the deploy
# stage is handed them (see agent_options), so no build, fix or research run ever holds them.
DEPLOY_SERVICES = {  # token name -> what it is for, in the words the deploy prompt uses
    "VERCEL_TOKEN": "Vercel, for a frontend or static site",
    "RENDER_API_KEY": "Render, for a backend or other server",
    "SUPABASE_ACCESS_TOKEN": "Supabase, for a Postgres database",
}
DEPLOY_ENV = {name: value for name in DEPLOY_SERVICES if (value := os.environ.pop(name, ""))}
# Extra hosts the deploy stage's sandboxed commands may reach, on top of SANDBOX_DOMAINS.
DEPLOY_DOMAINS = [
    "vercel.com", "*.vercel.com", "*.vercel.app",
    "api.render.com", "*.onrender.com",
    "api.supabase.com", "*.supabase.co", "*.supabase.com",
]
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL") or None
# Optional: a different (usually faster) model for the conversation. Jobs keep CLAUDE_MODEL.
CHAT_MODEL = os.environ.get("CHAT_MODEL") or CLAUDE_MODEL
MAX_TURNS = int(os.environ.get("MAX_TURNS") or 200)
JOB_TIMEOUT_MINUTES = int(os.environ.get("JOB_TIMEOUT_MINUTES") or 180)
MAX_CONCURRENT_JOBS = int(os.environ.get("MAX_CONCURRENT_JOBS") or 2)
# How often to look at open pull requests for new review comments, failed checks and merges. 0: never.
PR_WATCH_MINUTES = int(os.environ.get("PR_WATCH_MINUTES") or 2)
WORKSPACE_DIR = (DATA_DIR / os.environ.get("WORKSPACE_DIR", "workspace")).resolve()
DB_PATH = DATA_DIR / "friday.db"
LOG_PATH = DATA_DIR / "friday.log"

# Optional: create repositories under this owner (an organization), not the personal account.
GITHUB_OWNER = (os.environ.get("GITHUB_OWNER") or "").strip()
if GITHUB_OWNER and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", GITHUB_OWNER):
    # It goes into a command the agent runs, so it must be a plain GitHub name.
    raise SystemExit("GITHUB_OWNER in .env must be a GitHub user or organization name.")

# Linux and macOS only: confine the build stage's shell commands (see sandbox_settings in agent.py).
SANDBOX = (os.environ.get("SANDBOX") or "").strip().lower() in ("1", "true", "on", "yes")
# The only hosts sandboxed commands may reach. Enough for Python and Node projects.
SANDBOX_DOMAINS = [
    "github.com", "api.github.com", "codeload.github.com", "*.githubusercontent.com",
    "pypi.org", "files.pythonhosted.org", "registry.npmjs.org", "nodejs.org",
] + (os.environ.get("SANDBOX_EXTRA_DOMAINS") or "").replace(",", " ").split()
