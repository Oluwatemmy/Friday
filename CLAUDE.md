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
| `CHANGELOG.md` | What changed, newest first, one line per pull request |
| `service.ps1` | Background task on Windows |
| `deploy/friday.service` | systemd unit for the Linux server |
| `deploy/friday-deploy` | The deploy script. Runs on the server as root |
| `.github/workflows/deploy.yml` | Tests on every pull request; on `main`, tests and then the deploy |

A project moves through stages: research, plan, build, with report, fix and deploy as side jobs. Each
stage is one agent run in the project's own folder under `workspace/`, resuming the same
Claude session. Only the build, fix and deploy jobs have a shell.

The conversation is a hidden row in the same table with the stage `chat`. A plain message goes
to the open project (the `active` table), or to the conversation when none is open. Its agent
gets six in-process tools, defined in `agent.py`: `start_research` and `start_plan`,
`list_projects`, `open_project` and `rename_project`, and `draft_issue` (all four in
`manage_from_chat` in `bot.py`). `draft_issue` shows the user a draft; their tap on its button
makes the bot run `gh issue create` on Friday's own repository (`file_issue`), with the label
`bug` or `enhancement` from the draft's kind (`ISSUE_LABELS`). `prompts.CHAT` lists what a
draft's body must hold; the owner found the first ones too short (2026-12-28). It tells the
conversation to read Friday's code on GitHub first, with its web tools: the repository is
public, and the path guard keeps file tools out of the release folder on the server. The prompt
alone did not work (issue #48 was as short as before), so `manage_from_chat` refuses a body
without the headings in `ISSUE_HEADINGS`, or over 3000 characters, and says what is missing. Each
conversation's Claude session is listed in the `conversations` table: `/new` starts another and
`/resume` puts an earlier session back on the hidden row. `/chat` leaves a project and carries
on with the session on the hidden row: its reply names that conversation and offers the others
(`back_in_chat` in `bot.py`).

A deploy starts only from the **Deploy** button and puts `main` online, never a branch. A
project with nothing to host (a phone app, a command-line tool) gets no button: a build or a
deploy writes `nothing-to-host.txt` in the project folder, and `can_deploy` in `bot.py` looks for it. A
follow-up message to a built project runs as a build (its status message says "Working", from
`job_words` in `bot.py`): it holds no hosting token and, with the
sandbox on, cannot reach the hosting services, so its prompt tells it to send the user to the
button. The backend on Render follows `main` by itself after the first deploy. The frontend on
Vercel does not, because Vercel's free plan cannot follow a repository owned by a GitHub
organization: it is uploaded again on each deploy.

A message is not only text. A photo or an image file is saved under `uploads/` in the folder of
whoever gets the message, and the prompt names it for the agent's Read tool. A voice note is
turned into text by Groq (`GROQ_API_KEY`, in the bot process only), shown back, and handled as
typed. Any other kind of message gets a one-line refusal.

A text message with a link to YouTube, Instagram, TikTok or X (`VIDEO_LINK` in `bot.py`) is
listened to before it is handed on: `fetch_video` runs `yt-dlp` as its own process with an
almost empty environment, because it reads pages from the internet, and takes the smallest
form that has sound, under 24 MB. Groq turns it into text, and `with_video` adds the title,
the description and the words to the message, marked as material from the internet. The
download lives in a temporary folder and is gone when the function returns. When `ffmpeg` is
on the machine (the owner asked for Friday to see, 2027-01-02) the video is taken at up to
720 lines, and `take_frames` cuts it into a small sound file for Groq and `FRAMES` pictures
in `uploads/video/` of whoever gets the message, replacing those of the video before. Without
`ffmpeg` nothing is seen and the message says so. `ffmpeg` is a system package: the owner
installs it by hand. A post made of pictures is not fetched: yt-dlp takes videos only, and
Instagram and X show pictures only to a logged-in account.
When the download fails the message goes on with a note that nobody heard the video.

Names come from the agent. The first run of a `/research` or `/plan` project, and the first
message of a new conversation, are asked to write two to five words to `title.txt`, which the
bot reads once and removes. `/rename` changes a project's name by hand.

A built project's pull requests get buttons from `pr_buttons` in `bot.py`: merge and fix while
one is open, **Deploy** once none is. Under a build's or a follow-up's result the job chooses among
them: it writes `buttons.txt` (read once by `take_buttons`), naming `merge`, `fix` or `deploy`, or
giving a short reply that the user can send with one tap (`reply_buttons`, the `say` action). The
job only chooses: each of the bot's buttons is still shown and honoured only when `pr_buttons` allows
it, and a reply goes back to the same job that wrote it. The project's card always has them all. The bot merges on the user's tap; no agent does. A job
with a shell can leave files in `outbox/`, which are sent on Telegram after its last message:
this is how an Android APK, built by GitHub Actions in the app's repository, reaches the user.

A background loop looks at each project's open pull requests every `PR_WATCH_MINUTES` and sends
a message for a new review comment or a failed check (with the fix button) and for a merge
(with the Deploy button). A merged or closed pull request is not looked at again.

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
- **Update `README.md`, `CHANGELOG.md` and this file in every pull request**, and after work
  done by hand on the server. The changelog gets one line, under the day's date. README: behaviour, settings, setup steps. This file: how it works, the enforced
  rules, "Where the work stands" and "Not yet proven". The owner asked for this on 2026-12-26.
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
   Commits and pull request titles follow Conventional Commits (`feat(chat): ...`). A pull
   request's description uses the headings of `.github/PULL_REQUEST_TEMPLATE.md`: `gh pr create
   --body` does not fill the template in, so write them yourself. Issues have two forms in
   `.github/ISSUE_TEMPLATE/`, a problem and an idea. Left out on purpose for a one-person
   project: a contributing guide, commit linting, code owners and Dependabot.
4. Merging to `main` deploys by itself: GitHub runs the tests, then asks the server over SSH
   to run `friday-deploy`, which builds a new release, runs the tests again, waits up to
   two hours (`WAIT_MINUTES`; the workflow's own limit is 150 minutes) for a running job to finish, switches `/home/friday/current` and restarts the service. It rolls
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
- The conversation has no shell and can start only a research or a plan job. Of the projects
  that exist it can list them, rename one, and open one, which only changes where the user's
  next messages go. It cannot approve, build, remove a project, or pass any text on to one:
  it reads web pages, so its words must never reach a job that has a shell.
- No Claude attribution: set in the agent's settings, checked on every shell command, and
  stated in every prompt.
- With `SANDBOX=1` a build fails if the sandbox cannot start. It never runs unconfined.
- The fix job runs only on repositories GitHub confirms are private.
- Watching pull requests reads only counts, a commit id and whether it was merged, never comment
  text, and starts no job.
- The hosting tokens are handed only to the deploy stage, which starts only from the user's tap.
  That stage is refused the plain forms of deleting on a hosting account and of a paid Render plan.
- (Prompt only, no code behind it.) Every stage is told the user is on a phone and cannot reach
  the server: no job may send them there for a command or a file. The owner asked for this on
  2026-12-27, and for jobs not to fill the server's disk, which other software shares.
- The 21st key is handed only to a build, which is also the only stage whose sandbox may reach
  `21st.dev`. It is the one secret a build holds: a build reads web pages, so treat that key as
  one that could leak, and never add a more valuable one the same way.
- An issue on Friday's repository is filed only by the user's tap, by the bot itself, with
  `FRIDAY_ISSUES_TOKEN`, which no agent holds. The conversation only drafts: it reads web
  pages and the repository is public, so the user reads the text first. Friday never changes
  its own code: the owner reviews each issue and the fix goes through a pull request.
- A job's files reach the user only from `outbox/` in the project folder, after a job with a shell: plain
  files in that folder itself, never a link.
- A project's pull request is merged only by the user's tap on the merge button, by the bot
  itself with `gh pr merge`. No agent is told to merge, and one with a failed check is refused.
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
- There is no `claude` command on the server. The copy Friday runs is inside its Python
  package, at `.venv/lib/python3.14/site-packages/claude_agent_sdk/_bundled/claude` under
  `/home/friday/current`. Run it as the `friday` user for anything Claude Code's own command
  line does, such as `plugin install <name>` and `plugin list`.
- Installed for the `friday` user on 2026-12-26, from the built-in plugin directory:
  `frontend-design` and `superpowers`. They live in `/home/friday/.claude/plugins`, outside the
  release folders, so a deploy keeps them. The conversation listed their skills when asked.
- Installed the same way on 2026-12-27, each after `plugin marketplace add <repository>`:
  `ponytail@ponytail` (DietrichGebert/ponytail), `interfaces@interfaces` (jakubkrehel/skills)
  and `emil@emilkowalski` (emilkowalski/skills). Ponytail works through three hooks that run
  `node` (session start, subagent start, prompt submit); none acts on a tool call. They fire
  inside Friday: the conversation said ponytail mode was active, and listed the skills of all
  five plugins (2026-12-27). Bare commands in a root shell install for root, not for
  Friday: use `su - friday` first. That mistake was made once and undone.
- Looked at and not installed: A1 Gallery (browser-only sign-in), Playwright (a browser on the
  server, outside the sandbox). Each also needs jobs to be allowed to call an outside tool
  server, which they are not. Ask the owner before either. 21st is used without one: its
  command-line tool, from a build's shell, with `API_KEY_21ST`. The key was added on the
  server on 2026-12-27. No build has run a `21st` command yet.
- `prompts.DESIGN` is added to build runs: the rules for work with a user interface. It names no
  particular skill, so it holds whichever design plugins are installed.
- No browser runs on the server (2 CPUs and 4 GB, shared with other software). `prompts.DESIGN`
  has a build add a `workflow_dispatch` workflow that takes Playwright screenshots on GitHub
  Actions and uploads them to a `screenshots` prerelease, which the build downloads and reads.
  The owner chose this on 2026-12-27. Do not propose a browser on the server again.
- Actions minutes: projects live in the `Oluwatemmy-labs` organization, which is on GitHub's
  free plan (checked 2026-12-27). Minutes are counted against the owner of a repository, so
  the organization's own allowance applies to them, not the owner's personal plan. The end
  of `prompts.SEND_FILES` tells every build to spend minutes with care on a private
  repository. The owner asked for that on 2026-12-27. It is prompt only, with no code behind it.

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
- **`FRIDAY_ISSUES_TOKEN`**, for issues about Friday itself, in the same `.env`. A fine-grained
  token named `Friday-Issue` on the owner's personal account, for the `Oluwatemmy/Friday`
  repository only, with Issues (read and write). It expires on 2027-12-25. The server's
  `GH_TOKEN` cannot do this: it belongs to the organization and cannot write to a repository
  outside it. Added on the server on 2026-12-27. Renew it the same way as `GH_TOKEN`. Proven
  the same day: the conversation drafted an issue, and the owner's tap filed it as #43.
- **`API_KEY_21ST`**, for component lookups in builds, in the same `.env`. Its expiry was not
  recorded: check 21st.dev's settings. Without it a build simply is not told about 21st.
- **`GROQ_API_KEY`**, for voice notes and linked videos, in the same `.env`. Its expiry was not recorded: check
  Groq's console. Without a working key the bot says it cannot turn the voice note into text.
  When one runs out, the Deploy job reports that the service refused it. Renew it the same way
  as `GH_TOKEN`, and update the date here.

## Where the work stands

Last updated 2027-01-02. Change this section in any pull request that makes it out of date.

Done and running on the server:

- The conversation: plain messages, `/chat`, `/new`, and research or a plan started from plain
  words. It answers as Friday and gives projects short titles.
- Deploys of the notes test project (two repositories), with the sandbox on: a first deploy, and
  later ones from `main` after a merge that updated what was already online.
- A follow-up to a built project opening a new pull request, and the message for its merge with
  the Deploy button.
- `/resume` listing a conversation.
- The `frontend-design` and `superpowers` plugins reaching a job.

Merged on 2026-12-26 and waiting for a first real use (see "Not yet proven"): images, voice
notes, agent-written names, `/rename`, the merge button, files from `outbox/` and Android APKs.

Next, in this order. Each step proves lines of "Not yet proven":

1. In the conversation: send a screenshot with a caption, then a voice note. Send `/new`, ask
   something, and check `/resume` shows it under a short name. Tap it and carry on.
2. Open the notes test project and send `/rename Notes app`.
3. Send that project a small change. Under the result, tap **Merge the pull request**, then
   **Deploy** in the reply. The deploy's result should carry no buttons.
4. Send it another change and leave a review comment on the new pull request: a message with
   the fix button should arrive within `PR_WATCH_MINUTES`. Tap it.
5. Ask for a small Android app, approve the plan, and wait for the APK on Telegram. Ask for a
   change and install the second APK over the first.
6. Remove the proven lines below, in the pull request that records the result.

Ideas raised and not started. Ask the owner before building any of them:

- Have `prompts.BUILD` add a test workflow to each repository it creates. Without one there are
  no checks, so the failed-check message cannot be tested on Friday's own projects.
- Queue a message sent to the conversation while it is busy, in place of refusing it.
- A fully automatic frontend deploy. A GitHub Actions workflow in each frontend repository would
  do it, but the account-wide Vercel token would be stored outside Friday. The owner chose the
  merge message with the Deploy button over this.

## Not yet proven

- The rollback after an unhealthy restart.
- Production following `main`: a Render service made with, or moved to, `"branch": "main"` and
  `"autoDeployTrigger": "commit"` (names taken from Render's API reference, never run), and the
  refusal to deploy before a first merge.
- The fix job against real review comments.
- Pull request watching against real GitHub, in part. The message for a merge has arrived, with
  the Deploy button. Not seen yet: a message for a new comment and for a failed check.
- `service.ps1 install` on a clean Windows machine.
- The merge button against real GitHub, with the server's token, and a deploy result that
  carries no buttons.
- Sending files and Android apps: a file left in `outbox/` arriving on Telegram, and an APK built
  by GitHub Actions, fetched from the `test-build` prerelease with the sandbox on and sent. The
  server's `GH_TOKEN` already has Workflows (write) and Actions (read). A first Android build
  (a voice notes app, 2026-12-26) passed its checks on GitHub but sent nothing: it kept the APK
  as a workflow artifact, which the sandbox cannot download, and the token could not set the
  signing secrets (403: it needs Secrets, read and write). A second run (2026-12-27), with that
  permission added, set both secrets, published a signed APK to a release (tagged `v1.0`, not
  `test-build`) and downloaded it with the sandbox on: those three are proven. It still sent
  nothing, because it saved the file beside the repositories, not in `outbox/`, saying it had
  no tool for sending files. The prompt now says the folder is the way and no tool is needed.
  A file arriving from `outbox/` was then seen: asked to move the APK there, the build did, and
  the 33 MB file came on Telegram. A later redesign of the app then sent its APK and
  screenshots through `outbox/` without being told to. That second APK installed on the owner's phone as
  an update over the first, so the signing key in the repository's secrets works. Not yet seen:
  `nothing-to-host.txt` hiding the Deploy button.
- Screenshots from GitHub Actions: a build adding the Playwright workflow, reading the
  screenshots and sending them. Never run.
- Listening to and looking at a linked video, on the server. Only the download and the cut
  into sound and pictures were run, on the laptop, for one YouTube video. `ffmpeg` is not
  installed on the server yet (2027-01-02). Not known: whether YouTube, Instagram, TikTok and X let the server's
  address download at all, and whether YouTube keeps working without a JavaScript runtime
  for yt-dlp (it warned about that and still downloaded).
- Not yet tried in a real chat: an image, a voice note through Groq, `title.txt` naming a new
  project or a new conversation, and `/rename`. (`/resume` reopening an earlier session was seen on 2026-12-27.)
- The deploy stage, in part. Never run yet: the refusal of a delete or of a paid Render plan.

Remove a line from this list in the pull request that proves it.
