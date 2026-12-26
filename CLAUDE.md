# Friday

A personal Telegram bot for one user. It holds a general conversation, researches a topic, plans the idea the user picks,
builds it with the Claude Agent SDK and opens pull requests on GitHub. `README.md` is the
user-facing description and is kept accurate: read it first, and update it in the same pull
request whenever behaviour, settings or setup steps change.

The local folder may still be called `buildbot`, the project's old name. The repository is
`Oluwatemmy/Friday` and it is public, so nothing private goes into any committed file.

## Where things are

| File | What it holds |
|---|---|
| `bot.py` | Telegram handlers, the project menu, running a stage and reporting its result |
| `agent.py` | The Claude Agent SDK wrapper: tools per stage, the path guard and attribution guard hooks, sandbox settings |
| `prompts.py` | The instructions for each stage, and the rules repeated in all of them |
| `db.py` | Project state in SQLite |
| `config.py` | Settings from `.env`. `FRIDAY_DATA` chooses where `.env`, the database, the log and the workspace live |
| `test_friday.py` | Every check, as plain functions with `assert` |
| `service.ps1` | Background task on Windows |
| `deploy/friday.service` | systemd unit for the Linux server |
| `deploy/friday-deploy` | The deploy script. Runs on the server as root |
| `.github/workflows/deploy.yml` | Tests on every pull request; on `main`, tests and then the deploy |

A project moves through stages: research, plan, build, with report, fix and deploy as side jobs. Each
stage is one agent run in the project's own folder under `workspace/`, resuming the same
Claude session. Only the build, fix and deploy jobs have a shell.

The conversation is a hidden row in the same table with the stage `chat`. A plain message goes
to the open project (the `active` table), or to the conversation when none is open. Its agent
gets two in-process tools, `start_research` and `start_plan`, defined in `agent.py`.

## Working on it

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt     (Linux: .venv/bin/python)
.venv\Scripts\python test_friday.py
```

The tests need no `.env`, no network and no framework. They must pass before every commit.

- **Never start `python bot.py` with the real bot token.** Only one process may use a
  Telegram bot token at a time, and the server is that process. A second copy makes both fail.
- **Development happens on Windows, production is Linux.** Windows behaviour must keep
  working. The sandbox exists only on Linux and macOS, so it cannot be run here: say so
  plainly when a change can only be confirmed on the server.
- **Check the SDK, do not remember it.** Before using a `claude-agent-sdk` option or field,
  read its name in the installed package under `.venv`.
- **Keep it small.** Standard library first, no new dependency for what a few lines do, no
  abstractions for one use. Non-trivial logic gets one check in `test_friday.py`.
- **Files under `deploy/` and `.github/workflows/` use Unix line endings** (`.gitattributes`
  enforces it). A test fails if the deploy script contains a carriage return.

## How changes ship

1. Branch off `main`, commit in sensible steps, push, open a pull request. One concern per
   pull request.
2. The owner merges. Never merge, never push to `main`, never force-push or rewrite pushed
   history unless the owner's own message asks for it.
3. No Claude or Anthropic attribution in commits, pull requests, comments or files.
4. Merging to `main` deploys by itself: GitHub runs the tests, then asks the server over SSH
   to run `friday-deploy`, which builds a new release, runs the tests again, waits for a
   running job to finish, switches `/home/friday/current` and restarts the service. It rolls
   back if the bot is not still up 20 seconds later.
5. A deploy never installs `deploy/friday.service` or `deploy/friday-deploy` on the server:
   both run with root's authority, so the owner installs them by hand. When a pull request
   changes either, say so in its description and give the install commands.

## Rules the code enforces, and must keep enforcing

Each has a check in `test_friday.py`. Do not weaken one without the owner asking.

- Only `ALLOWED_USER_ID` can use the bot.
- The Telegram token is removed from the environment before any agent starts.
- File tools cannot leave the project folder (read-only access to installed skills excepted).
- No shell before the user approves a plan.
- The conversation has no shell and can start only a research or a plan job. It cannot
  approve, build, or write to an existing project.
- No Claude attribution: set in the agent's settings, checked on every shell command, and
  stated in every prompt.
- With `SANDBOX=1` a build fails if the sandbox cannot start. It never runs unconfined.
- The fix job runs only on repositories GitHub confirms are private.
- Watching pull requests reads only counts, a commit id and whether it was merged, never comment
  text, and starts no job.
- The hosting tokens are handed only to the deploy stage, which starts only from the user's tap.
  That stage is refused the plain forms of deleting on a hosting account and of a paid Render plan.
- Pull requests never reach the deploy key, and repository code never runs as root.

## Helping the owner on the server

The owner runs server commands themselves and pastes the output back. They know Python well
and Linux less, so explain each step plainly: what it does and what to expect.

- One step at a time, and wait for the output before the next.
- Never ask for a token, password or private key to be pasted into the chat.
- Keep every command line under about 60 characters. Their terminal breaks longer pasted
  lines in two, which has already produced a half-written sudo rule once. Use short
  variables to split long commands.
- Other software runs on the same server. Do not stop, restart or change anything that is
  not Friday's.

## Things that expire

- **The server's `GH_TOKEN`** is a fine-grained GitHub token named `friday-server`, owned by
  the `Oluwatemmy-labs` organization. It expires around 2027-12-22. When it does, builds stop
  with "The GitHub CLI is not logged in". To renew: create a new token with the same
  permissions on GitHub, put it in `GH_TOKEN` in `/home/friday/friday/.env` on the server,
  run `systemctl restart friday`, and update the date here.
- **The hosting tokens** for the Deploy button, all named "Friday Automatic Deploys" on their
  service and kept in the same `.env`:
  - `VERCEL_TOKEN` expires around 2027-12-25.
  - `SUPABASE_ACCESS_TOKEN` expires on 2027-12-25. It is scoped to one organization, with write
    on "Organization projects" only and read on six more rows. Supabase cannot change a token's
    access after it is made: to add a permission, make a new token and delete the old one.
  - `RENDER_API_KEY` is scoped to services, deploys, monitoring and workspaces. Check its expiry
    in Render's dashboard.
  When one runs out, the Deploy job reports that the service refused it. Renew it the same way
  as `GH_TOKEN`, and update the date here.

## Not yet proven

- The rollback after an unhealthy restart.
- Production following `main`: a Render service made with, or moved to, `"branch": "main"` and
  `"autoDeployTrigger": "commit"` (names taken from Render's API reference, never run), and the
  refusal to deploy before a first merge.
- The fix job against real review comments.
- Pull request watching against real GitHub: a message for a new comment, for a failed check and for a
  merge (with the Deploy button), with the server's fine-grained token.
- `service.ps1 install` on a clean Windows machine.
- The deploy stage, in part. A first deploy has worked, with the sandbox on: a database on
  Supabase, a backend on Render and a frontend on Vercel, from a project with two repositories.
  Never run yet: a second deploy that updates what `DEPLOY.md` lists, a deploy from `main` after
  the pull request is merged, and the refusal of a delete or of a paid Render plan.

Remove a line from this list in the pull request that proves it.
