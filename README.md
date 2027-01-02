# Friday

**A personal Telegram bot that you can talk to, and that turns a topic into a pull request.**

Write to it from your phone like any assistant: it answers, searches the web and remembers the conversation. Ask it to research a topic, or send one with `/research`, and it researches the space, proposes project ideas, writes a plan for the one you pick, and after you approve, builds the project on your computer and opens pull requests on your GitHub. It runs locally on the [Claude Agent SDK](https://docs.claude.com/en/api/agent-sdk/overview) and uses your Claude subscription.

```mermaid
flowchart LR
    A["/research topic"] --> B[Ideas as buttons]
    B -->|tap an idea| C[PLAN.md]
    P["/plan idea"] --> C
    C -->|Approve and build| D[Code, tests, commits]
    D --> E[Pull request per repository]
```

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [How it works](#how-it-works)
- [Safety](#safety)
- [Limitations](#limitations)
- [Troubleshooting](#troubleshooting)

What changed and when is in [CHANGELOG.md](CHANGELOG.md).

## Features

- **Conversation.** Any message is answered like a personal assistant would, with web search when it needs current facts. Say "research invoicing tools for freelancers" or "plan a habit tracker" and it starts that project for you, no command needed.
- **Images and voice notes.** Send a screenshot or a photo, with or without a caption, and it looks at it. Send a voice note and it is turned into text and treated as if you had typed it.
- **Video links.** Send a link to a video on YouTube, Instagram, TikTok or X, with what you want done with it. It listens to the video, looks at pictures taken from it when `ffmpeg` is installed, and works from both.
- **Research.** Searches the web for existing products, gaps and complaints, then sends 3 to 6 project ideas as buttons along with the full findings as a file.
- **Planning.** Writes a `PLAN.md` covering scope, tech stack, architecture, repositories and an ordered task list. Nothing is built until you approve it.
- **Building.** Creates private GitHub repositories, implements the plan on a branch, runs the code and its tests, and opens a pull request for each repository.
- **Follow-ups in plain language.** While a project is open, any message you send continues it: "use Postgres instead", "fix the failing test". Its status message says "Working", since a follow-up may be only a question. The buttons under its answer are chosen by the job to fit what it said: merge and fix when it changed a pull request, a one-tap reply such as "Yes, add the backend" when it proposed a next step, and none under a plain answer. `/chat` takes you back to the conversation.
- **Your skills come along.** Every skill and plugin skill installed in your Claude Code is available to the agent in each stage.
- **Fixes its own pull requests.** One tap sends the agent back to address review comments and failing checks on the pull requests it opened.
- **Sends you files.** A build can hand you a file on Telegram. An Android app arrives as an APK you install: GitHub Actions builds it in the app's repository, and each later change sends an updated one.
- **Deploys what it built.** Once you have merged, one tap puts a project's `main` branch online, on free plans, and sends you the links: the database on Supabase, the backend on Render, the frontend on Vercel. After that the backend follows `main` by itself.
- **Watches its pull requests.** When a pull request it opened gets a new review comment or a failed check, it tells you, with the fix button attached. When you merge one, it tells you with the **Deploy** button attached.
- **Runs in the background.** On Windows it can start at logon with no window and restart itself if it dies. On a Linux server it runs under systemd, with an optional sandbox for build commands.
- **Several projects at once.** Each project keeps its own folder, stage and Claude session, and you switch between them from a menu.
- **Readable replies.** The agent's bold text, code and links are shown as formatting in Telegram, not as raw symbols.
- **Tells you about deploys.** On a server with automatic deploys, a Telegram message says when a new version is running or why a deploy failed.
- **Live progress.** A status message shows what the agent is doing and for how long, and you can ask for a progress report at any time.
- **Single user.** Only one Telegram account, the one you configure, can use the bot.

## Requirements

| Tool | Why |
|---|---|
| Python 3.10 or newer | Runs the bot |
| [Git](https://git-scm.com/) | The build stage commits and pushes |
| [GitHub CLI](https://cli.github.com/) (`gh`), logged in | Creates repositories and pull requests |
| [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) with a Claude subscription | Provides the token the agent runs on |
| A Telegram account | To talk to the bot |

## Installation

1. Get the code and open a terminal in its folder.

2. Create a virtual environment and install the dependencies.

   Windows:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   macOS and Linux:
   ```
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Log in to GitHub:
   ```
   gh auth login
   ```

4. Create your Telegram bot: message [@BotFather](https://t.me/BotFather), send `/newbot`, and copy the token it gives you.

5. Find your Telegram user id: message [@userinfobot](https://t.me/userinfobot).

6. Get a Claude token for your subscription:
   ```
   claude setup-token
   ```

7. Copy `.env.example` to `.env` and fill in the values from steps 4 to 6.

## Configuration

All settings live in `.env`.

| Variable | Required | Default | Description |
|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Yes | | Token from @BotFather |
| `ALLOWED_USER_ID` | Yes | | Your numeric Telegram user id. Nobody else can use the bot |
| `CLAUDE_CODE_OAUTH_TOKEN` | No | | Token from `claude setup-token`. Leave empty if you are already logged in with `claude` on this computer |
| `CLAUDE_MODEL` | No | SDK default | Model to use for every stage |
| `CHAT_MODEL` | No | `CLAUDE_MODEL` | Model for the conversation only, for example a faster one. Jobs keep `CLAUDE_MODEL` |
| `MAX_TURNS` | No | `200` | Most agent turns allowed in one run |
| `JOB_TIMEOUT_MINUTES` | No | `180` | A job is stopped after this many minutes. Reply to continue it |
| `PR_WATCH_MINUTES` | No | `2` | How often the bot looks at the open pull requests it made, for new review comments, failed checks and merges. `0` turns it off |
| `FRIDAY_ISSUES_TOKEN` | No | | Lets you file an issue about the bot itself from the conversation. A fine-grained GitHub token for the bot's own repository only, with one permission: Issues, read and write. It stays in the bot and reaches no job |
| `GROQ_API_KEY` | No | | Lets the bot listen to voice notes and to linked videos. A free key from [console.groq.com](https://console.groq.com/keys). The audio of each is sent to Groq to be turned into text |
| `MAX_CONCURRENT_JOBS` | No | `2` | How many projects may work at the same time. Progress reports and conversation replies are not counted |
| `GH_TOKEN` | No | | A fine-grained GitHub token used instead of `gh auth login`. Meant for a server |
| `GITHUB_OWNER` | No | | Create repositories under this organization instead of your personal account |
| `VERCEL_TOKEN` | No | | Lets the **Deploy** button put frontends on Vercel. See [Deploying a project](#deploying-a-project) |
| `RENDER_API_KEY` | No | | Lets it put backends on Render |
| `SUPABASE_ACCESS_TOKEN` | No | | Lets it create Postgres databases on Supabase |
| `FRIDAY_DATA` | No | the code folder | Where `.env`, the database, the log and the workspace live. Set in the service file on a server, not in `.env` |
| `SANDBOX` | No | off | Linux and macOS only. Set to `1` to confine the build stage's shell commands. See [Safety](#safety) |
| `SANDBOX_EXTRA_DOMAINS` | No | | Extra hosts sandboxed commands may reach, separated by spaces or commas |
| `WORKSPACE_DIR` | No | `workspace` | Folder where project folders are created |

> **Billing.** Make sure `ANTHROPIC_API_KEY` is not set on your computer. If it is, runs are billed to the API instead of your subscription.

## Usage

Start the bot:

```
python bot.py
```

It works for as long as this window stays open. Then open your bot in Telegram.

### Running in the background (Windows)

To keep the bot running without a window, from PowerShell in the project folder:

```
.\service.ps1 install
```

This starts the bot now and at every logon, and starts it again within 5 minutes if it ever stops. It runs as a Task Scheduler task under your own account, so it needs no admin rights and keeps your GitHub and Claude logins. Close any `python bot.py` window first: two copies cannot share one Telegram bot.

| Command | What it does |
|---|---|
| `.\service.ps1 install` | Start in the background, now and at every logon |
| `.\service.ps1 status` | Show whether it is running and the last log lines |
| `.\service.ps1 remove` | Stop it and remove the task |

After changing the code or `.env`, run `install` again to restart it. Everything the bot logs goes to `friday.log`.

If PowerShell refuses to run the script, use `powershell -ExecutionPolicy Bypass -File service.ps1 install`.

### Running on a Linux server

`deploy/friday.service` is a systemd unit that runs the bot as its own `friday` user, from the release that `/home/friday/current` points at. It starts after the network is up, restarts on failure, caps memory and CPU so builds cannot starve other projects on the server, and blocks connections to private network addresses. The setup and day-to-day commands are in the comments at the top of that file.

On a shared server, turn the sandbox on:

1. Install the `bubblewrap` and `socat` packages. The sandbox cannot start without them, and with `SANDBOX=1` a build then fails instead of running unconfined.
2. In `.env`, set `SANDBOX=1` and a fine-grained `GH_TOKEN`. Set `GITHUB_OWNER` if repositories should go to an organization.
3. Run `gh auth setup-git` once as the `friday` user, so `git push` can use the token.

#### Ubuntu 24.04 and later: let the sandbox start

On these versions the first build can fail with:

```
apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied
```

Ubuntu loads an AppArmor profile, `bwrap-userns-restrict`, that strips privileges from anything bubblewrap starts, and the sandbox needs a nested user namespace inside bubblewrap. To fix it, switch that profile off and let bubblewrap create user namespaces. Run as root:

```bash
mkdir -p /etc/apparmor.d/disable
ln -s /etc/apparmor.d/bwrap-userns-restrict /etc/apparmor.d/disable/
apparmor_parser -R /etc/apparmor.d/bwrap-userns-restrict
cat > /etc/apparmor.d/bwrap <<'EOF'
abi <abi/4.0>,
include <tunables/global>
profile bwrap /usr/bin/bwrap flags=(unconfined) {
  userns,
  include if exists <local/bwrap>
}
EOF
apparmor_parser -r /etc/apparmor.d/bwrap
```

This loosens the rule for every program on the server that uses bubblewrap, not only Friday. Check that it worked; the command prints `nested-ok`:

```bash
su - friday -c "bwrap --ro-bind / / --unshare-user --dev /dev --proc /proc unshare -Ur true && echo nested-ok"
```

Run the check again after a reboot or a kernel upgrade. Because the sandbox fails closed, a build on a server where this has stopped working fails instead of running unconfined.

Two things behave differently inside the sandbox:

- **Only Python and Node package hosts are allowed by default.** A project in another language needs its package hosts added to `SANDBOX_EXTRA_DOMAINS`, for example `crates.io static.crates.io` for Rust or `proxy.golang.org sum.golang.org` for Go.
- **Each sandboxed command gets its own private network.** A server started in one command cannot be called from another. To test a running server, the agent has to start it and call it within the same command.

#### Skills and plugins on a server

The agent gets every skill and plugin installed for the user Friday runs as. A server has no `claude` command, but Friday's Python package carries its own copy, and that copy installs plugins. As root:

```
c=/home/friday/current/.venv/lib/python3.14
c=$c/site-packages/claude_agent_sdk/_bundled/claude
su - friday -c "$c plugin install frontend-design"
su - friday -c "$c plugin list"
```

Change `python3.14` to the server's Python version; `find /home/friday/current/ -name claude -path '*_bundled*'` prints the exact path. Plugins are kept in `/home/friday/.claude/plugins`, so a deploy does not remove them, and the next job uses them without a restart. To check, ask the bot in the conversation which skills it has. Each installed skill adds to what every job reads, so install the ones that change what gets built.

A plugin from outside the built-in directory needs its source added first, and is installed by its full name. Open a shell as that user (`su - friday`), then:

```
cd /home/friday/current/.venv/lib/python3.14
C=site-packages/claude_agent_sdk/_bundled/claude
$C plugin marketplace add jakubkrehel/skills
$C plugin install interfaces@interfaces
```

Run without `su`, the same commands install for root, where Friday never looks.

A build that has a user interface is told to decide a design direction before coding, to use real content with empty, loading and error states, to review the result with whatever design skills are installed, and to add motion last. It has no browser on the server. For a website or a web app it adds a workflow to the repository that takes screenshots with Playwright on GitHub Actions, at a phone width and a desktop width. The build looks at them, fixes what is wrong, looks at most twice, and sends you the last ones on Telegram.

GitHub Actions minutes cost nothing on a public repository and are limited on a private one, so a build is told to spend them with care: Linux runners only, a time limit and a dependency cache on every job, a newer push stopping the older run, no scheduled runs, and no run started again only to see whether it passes. Its final message says how many runs it started.

With `API_KEY_21ST` in `.env` (a key from [21st.dev](https://21st.dev/settings/api-keys)), a build may also search 21st.dev for components and fetch their code with the `21st` command-line tool. The key is handed to build jobs only, and the sandbox lets only a build reach `21st.dev`. Searching is free, but 21st allows only two component fetches a day on the free plan, so the build is told to compare search results first, fetch only what is hard to build well, and write buttons, cards, heroes and simple sections itself.

### Automatic deploy on merge to main

`.github/workflows/deploy.yml` runs the tests on every pull request. On a push to `main` it runs them again and then asks the server to deploy over SSH. The server does the work itself with `deploy/friday-deploy`:

1. Fetches `main` into a new folder under `/home/friday/releases/`, installs the requirements and runs the tests there.
2. Waits up to two hours while a job is running (a long build, such as an Android app, can take over an hour), because a restart cuts a job off. If it is still running, the deploy fails and can be re-run from the Actions tab.
3. Points `/home/friday/current` at the new release and restarts the service.
4. If the bot is not still running 20 seconds later, it points the link back, restarts again and fails the deploy.
5. Leaves the outcome in a small file in the data folder. Within a minute the bot sends it to you on Telegram: which commit was deployed and how long it took, or why the deploy failed, and whether the service file or the deploy script now needs installing by hand.

`.env`, the database, the log and the workspace live in `/home/friday/friday` (set by `FRIDAY_DATA` in the service file), so a deploy never touches them.

What keeps this safe:

- **The key can only deploy.** The SSH key belongs to a `deploy` user whose `authorized_keys` line forces the deploy script, and a sudo rule allows that user this one script and nothing else. A leaked key can only trigger a deploy of what is already on `main`.
- **Repository code never runs as root.** The script fetches, installs and tests as the `friday` user. Root only switches the link and restarts the service.
- **Root-level files are updated by hand.** A deploy never replaces the service file or the deploy script itself; it prints a note when they differ from the repository.
- **Pull requests never reach the key.** The deploy job runs only for `main`.

The workflow needs three repository secrets (Settings, Secrets and variables, Actions):

| Secret | What it is |
|---|---|
| `DEPLOY_SSH_KEY` | The private half of a key made only for deploys |
| `DEPLOY_HOST` | The server's address |
| `DEPLOY_KNOWN_HOSTS` | One line: `friday-server` followed by the server's public host key, so the workflow knows it reached the right server |

Add them on the **Secrets** tab, not the Variables tab: a variable can be read back and can show up in logs.

Server setup, once, as root. Some of these lines are long: if your terminal breaks a pasted line in two, type it instead, because half a sudo rule is still a rule.

```bash
# 1. The deploy script, and a first release. It builds main, runs the tests and
#    points /home/friday/current at the result.
install -m 755 -o root -g root deploy/friday-deploy /usr/local/bin/friday-deploy
friday-deploy

# 2. The service file, so the bot runs from /home/friday/current.
#    (On a server that already runs Friday, use "systemctl restart friday" for the last part.)
cp /home/friday/current/deploy/friday.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now friday

# 3. A user that can run only that script.
adduser --disabled-password --gecos "" deploy
echo 'deploy ALL=(root) NOPASSWD: /usr/local/bin/friday-deploy ""' > /etc/sudoers.d/friday-deploy
chmod 440 /etc/sudoers.d/friday-deploy && visudo -cf /etc/sudoers.d/friday-deploy
sudo -u deploy sudo -n /usr/local/bin/friday-deploy     # works: "Already running ..."
sudo -u deploy sudo -n /usr/local/bin/friday-deploy x   # refused
sudo -u deploy sudo -n id                               # refused

# 4. A key for it. The private half goes into the DEPLOY_SSH_KEY secret.
ssh-keygen -t ed25519 -N "" -C friday-deploy -f /root/deploy_key
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
echo "command=\"sudo /usr/local/bin/friday-deploy\",restrict $(cat /root/deploy_key.pub)" > /home/deploy/.ssh/authorized_keys
chown deploy:deploy /home/deploy/.ssh/authorized_keys && chmod 600 /home/deploy/.ssh/authorized_keys
ssh -i /root/deploy_key deploy@localhost id             # runs the deploy script, not "id"

# 5. The line for the DEPLOY_KNOWN_HOSTS secret (public, safe to show).
echo "friday-server $(cut -d' ' -f1,2 /etc/ssh/ssh_host_ed25519_key.pub)"
```

To check the whole chain, start the workflow by hand from the Actions tab (**Run workflow**). With nothing new on `main` its log ends with `Already running <commit>. Nothing to do.`

Day to day:

| Situation | What to do |
|---|---|
| A deploy failed | The Actions run is red and the bot keeps running the previous release. Read the log, fix, and merge again or re-run the job |
| The log prints `NOTE: ... differs from the installed ...` | The service file or the deploy script changed. Review it and install it by hand as root, with the commands from steps 1 and 2 |
| Roll back by hand | `ln -sfn /home/friday/releases/<older> /home/friday/current && systemctl restart friday`. The five newest releases are kept |
| Which release is running | `readlink -f /home/friday/current` |

### Commands

| Command | What it does |
|---|---|
| `/research <topic>` | Researches the topic and sends project ideas as buttons |
| `/plan <idea>` | Skips research and plans your own idea |
| `/projects` | Opens the menu of your saved projects |
| `/rename <name>` | Gives the open project a new name. Its folder and repositories keep theirs |
| `/chat` | Leaves the open project. Your messages go to the conversation again: it names the one that carries on, and shows up to five others as buttons to switch to |
| `/new` | Starts a fresh conversation. The earlier one is kept for `/resume` |
| `/resume` | Lists your last 10 conversations, each under a short name the agent gave it. Tap one to carry on with it |
| `/stop` | Stops the running job or reply. If several are running, it asks which one |
| `/help` | Shows the command list |
| any other message | With no project open: the conversation. With a project open: a follow-up to it, in its current stage |

### Talking to it

With no project open, every message goes to the conversation. It can search the web, read pages you link, and keep notes when you ask it to remember something. It cannot run commands or build anything.

When you ask it to research a topic for project ideas, or to plan a project, it starts that as a project, exactly as `/research` and `/plan` do. You can also ask it which projects you have, to open one ("open the voice notes app") or to rename one: it does the same as `/projects` and `/rename`. Opening sends you the project's card with its buttons. It does not pass your message on to the project, so say what you want changed once the project is open, and it cannot remove a project: tap **Remove** on the card for that. Starting or opening a project **opens** it: from then on your messages are follow-ups to that project. Send `/chat`, or tap **Back to chat** on the project's card, to return to the conversation. A project that is working keeps working after you leave it and still reports when it is done.

**Images.** A photo, a screenshot or an image sent as a file goes wherever your text would: to the open project, or to the conversation. It is saved in that project's folder under `uploads/` and the agent opens it. Write what you want in the caption; without one it is asked to look at the image.

**Reporting a problem with the bot.** With `FRIDAY_ISSUES_TOKEN` set, tell the conversation what it or a job did wrong and ask it to make an issue. It writes a title and a full description (what you asked for, how it works now, what is wanted, why, where in the code, and what is still unclear), after reading the relevant part of its own public code, and shows them (the bot sends a draft back to be rewritten when it leaves those parts out) to you with a **File this issue** button. A problem is filed with the label `bug` and an idea with `enhancement`. Nothing is filed until you tap it, and the issue goes to the bot's own repository, which is public: read the draft first. To change the draft, say what to change. It cannot change its own code.

**Voice notes.** With `GROQ_API_KEY` set, a voice note or an audio file is turned into text by Groq's Whisper model. The bot shows you the text it heard, then treats it as a typed message. Without the key it says so. Other kinds of message (videos, stickers, other files) are answered with a line saying it cannot open them.

**Video links.** With `GROQ_API_KEY` set, a message with a link to YouTube, Instagram, TikTok or X makes the bot download the video in its smallest form with [yt-dlp](https://github.com/yt-dlp/yt-dlp), send its sound to Groq, and hand the words, the title and the description on with your message. The download is deleted straight away. What this does not do:

- Without `ffmpeg` on the machine it hears and does not see: anything only shown on screen is missed, and about an hour of video is the limit (Groq takes 25 MB).
- With `ffmpeg` (on Ubuntu: `sudo apt install ffmpeg`) the video is taken at up to 720 lines and 24 pictures spread over its length are saved in `uploads/video/` for the agent to open. They replace the pictures of the video before. Something shown between two of them is still missed. The limit is a 400 MB download.
- A post made of pictures, with no video, is not fetched: send a screenshot of it.
- These sites often refuse a download from a server, Instagram, TikTok and X most of all. The bot then says it could not get the sound and carries on with the link alone.

Each reply is a full agent run, so expect a few seconds before it answers. One reply at a time: a message sent while it is still answering is refused, not queued.

`/new` starts a fresh conversation and `/resume` goes back to an earlier one, with everything that was said in it. Conversations are kept by Claude Code on the machine running Friday, which removes ones left untouched for about 30 days: resuming one that old starts from nothing.

### A typical session

1. Send `/research tools for freelance invoicing`.
2. Read the summary, open `research.md` if you want the detail, and tap the idea you like. You can come back and tap another idea later: it is planned as its own project from the same research.
3. Read the plan. Reply with changes ("make the backend FastAPI") as many times as you need.
4. Tap **Approve and build**.
5. Receive the pull request links and review them on GitHub.
6. Left review comments, or a check failed? Tap **Fix reviews and failing checks** and the agent pushes fixes to the same branch.
7. Merge when you are happy.

### Deploying a project

Once a project is built and you have merged its pull request, **Deploy** puts its `main` branch online. What is online is what you merged, as with any production site. The button appears when at least one of the three tokens below is set, and each service is used only if its token is set. Tapped before anything is merged, it tells you to merge first.

| Service | Used for | Token | Where to make it |
|---|---|---|---|
| Vercel | A frontend or static site | `VERCEL_TOKEN` | vercel.com, Account Settings, Tokens |
| Render | A backend or other server | `RENDER_API_KEY` | Render dashboard, Account Settings, API Keys |
| Supabase | A Postgres database | `SUPABASE_ACCESS_TOKEN` | supabase.com dashboard, Account, Access Tokens |

Put each token in `.env` and restart the bot. Two more things are needed once:

- **Render must be able to read your repositories.** In the Render dashboard, connect GitHub and give Render's GitHub App access to the account or organization the repositories are created under. Without it Render cannot fetch a private repository, and the deploy will stop and say so.
- **Node.js on the machine running the bot.** The Vercel command-line tool is run with `npx`.

What a deploy does:

1. Works out what the project needs: a database, a backend, a frontend, or any mix.
2. Creates them in that order, because the backend needs the database's address and the frontend needs the backend's.
3. Deploys `main`. A repository with nothing merged yet is left out, and the reply says so.
4. Checks that each address answers and that the frontend reaches the backend.
5. Writes `DEPLOY.md` in the project folder with what it created, so the next deploy updates those and does not create copies.
6. Sends you each link.

Things to know:

- **Free plans only.** A free Render service sleeps after a while without visitors, so the first visit takes about a minute. Free plans limit how many projects you can have; when a limit is reached the deploy stops for that part and tells you.
- **What happens when you merge later.** The backend updates by itself: Render deploys every merge to `main`. The frontend does not: tap **Deploy** after merging a frontend change. Friday sends you a message with the button within `PR_WATCH_MINUTES` of a merge. Vercel's free plan cannot follow a repository that belongs to a GitHub organization, so the frontend is uploaded from the machine running Friday each time.
- **There are no preview links.** Nothing is online for a pull request until it is merged.
- **If the code must change to run online**, the deploy opens a new pull request with the change. Merge it, then tap **Deploy** again.
- **The Vercel link is the project's main address.** The Vercel project is created only for this, and Vercel always treats the first deploy of a new project as production. That also means the link opens without logging in.
- **Deploying again** takes another tap. A plain follow-up message never deploys: asked to in a follow-up, the agent makes any code change that is needed and tells you to tap **Deploy**.
- **Nothing is deleted for you.** To take a project offline, remove it in each service's own dashboard.

### Files and Android apps

A build, a fix or a follow-up can leave files in the project's `outbox/` folder. They are sent to you on Telegram after its last message, and the folder is emptied. Telegram limits a bot to 50 MB a file, so anything over 45 MB is named, not sent. The file itself stays where it was made (an Android APK is built and kept on GitHub, in the repository's releases): the copy on the server exists only to be sent, and is removed afterwards. Friday is told that you are on a phone: it should never ask you to run a command on the server or to copy a file from it. An Android app's signing key is the one thing it keeps there, in the project's `signing-backup/` folder, as well as in the repository's secrets.

The machine running Friday has no Android tools, so an Android app is built by GitHub Actions in the app's own repository. The workflow builds the APK on every push to the pull request's branch and keeps the latest one on a prerelease called `test-build`. Friday waits for the run, downloads the APK and sends it. Every build is signed with one key, kept as secrets of the repository and never committed, so a newer APK installs over the older one. A copy of the key is left in the project folder under `signing-backup/`: save it somewhere safe, because without it no later build can update the installed app. Ask for a change in a follow-up and you get the updated APK the same way.

- With a fine-grained `GH_TOKEN`, add three permissions: **Workflows: read and write** (to push the workflow file), **Actions: read** (to wait for the run) and **Secrets: read and write** (to store the signing key).
- The APK must come from a release. With the sandbox on, the machine cannot reach the storage that holds workflow artifacts, so the build is told to publish a release and download from it.
- A private repository uses your GitHub Actions minutes. The free plan includes 2,000 a month.

### The projects menu

`/projects` lists your 20 most recent projects with their status. A project started with `/research` or `/plan` is named by the agent in two to five words once its first run ends; until then it carries your own sentence. `/rename` changes the name of the open project at any time. Tapping one opens it, so your messages go to it, and shows:

- its status, start time and last activity
- what it is doing right now, if a job is running
- its pull request links and the last update
- **Stop**: shown while a job is running
- **Progress report**: what is finished, what is left and the recommended next step
- **Deploy**: shown once the project's pull requests are merged and a hosting token is set. Not shown for a project with nothing to host, such as a phone app. See [Deploying a project](#deploying-a-project)
- **Merge the pull request**: shown while the project has an open pull request. It merges each open one into `main` for you, and leaves one with a failed check alone. The same button is under a build's last message
- **Fix reviews and failing checks**: shown while the project has an open pull request. The agent reads the review comments and check results, fixes them on the pull request's branch and pushes. It never merges, and it only runs on private repositories
- **Files**: sends `research.md` and `PLAN.md` and shows the project folder path on the machine running Friday
- **Remove**: takes the project off the list. Its files and GitHub repositories stay
- **Back to chat**: leaves the project, the same as `/chat`

## Reporting a problem or an idea

Open an issue on the repository: there is a form for a problem and one for an idea. The repository is public, so leave out secrets and anything private. A pull request starts from a template with the sections every change here has: what changes, why, what to do on the server, and what is not proven yet.

## How it works

```
friday/
├── bot.py            Telegram handlers, the project menu, running and reporting stages
├── agent.py          Wrapper around the Claude Agent SDK: one run, with progress
├── prompts.py        The instructions for each stage
├── db.py             Project state in SQLite
├── config.py         Settings loaded from .env
├── test_friday.py    Checks for the guards: python test_friday.py
├── CLAUDE.md         Notes for an AI coding session working on this repository
├── service.ps1       Runs the bot in the background on Windows
├── deploy/
│   ├── friday.service   Runs the bot under systemd on a Linux server
│   └── friday-deploy    Deploys the newest main on the server
├── .github/workflows/deploy.yml   Tests every pull request, deploys main
├── friday.log        Created on first run
├── friday.db         Created on first run
└── workspace/        One folder per project
```

Every project moves through stages. Each stage is one agent run inside the project's own folder, and each run resumes the same Claude session, so the agent remembers the research when it plans and the plan when it builds.

| Stage | What the agent may use | What it produces |
|---|---|---|
| Conversation | Web search, web fetch, file tools, and two tools that start a research or plan job | A reply |
| Research | Web search, web fetch, file tools | `research.md`, `ideas.json` |
| Plan | Web search, web fetch, file tools | `PLAN.md` |
| Build | Everything above plus the shell | Repositories, commits, pull requests |
| Report | Read-only file tools | A short status summary |

In the build stage, for each repository in the plan the agent creates a private GitHub repository with only a README on `main`, does all the work on the branch `build/initial`, runs the code and tests, and opens a pull request into `main`.

The conversation is not a project: it has one Claude session of its own and one folder, `workspace/<n>-chat`, where it keeps the notes you ask for. `/new` starts a new session and leaves the notes.

Project state (title, stage, status, session, folder, pull request links, last update) is stored in `friday.db`, so your projects and the conversation are still there after a restart.

## Safety

- **One user.** Commands and buttons from anyone other than `ALLOWED_USER_ID` are ignored.
- **File tools stay in the project folder.** In every stage, reading, writing and searching files outside the project's own folder is blocked (the one exception: it may read, not write, your installed skill and plugin files), so a web page read during research cannot make the agent open files elsewhere on your computer.
- **The bot token stays with the bot.** The Telegram token is removed from the environment before any agent starts.
- **No shell before approval.** The conversation, research, planning and progress reports cannot run shell commands. Only the build stage can, and it starts only when you tap **Approve and build**.
- **The conversation can start two things only.** It reads web pages, so a page could try to steer it. The most it can do is start a research job or a plan job, neither of which has a shell. It cannot approve a plan, build, or send anything to an existing project.
- **Shell commands are confined only with `SANDBOX=1`.** There are two modes:
  - **Sandbox on** (Linux and macOS): the build stage's commands can write only inside the project folder and the package caches (`~/.cache`, `~/.npm`). They can reach only GitHub, PyPI, npm, nodejs.org and the hosts in `SANDBOX_EXTRA_DOMAINS`. They cannot read the bot's `.env`, database or log, or the Claude login, and they do not see the Claude token. If the sandbox cannot start, the job fails instead of running unconfined.
  - **Sandbox off** (the default, and always on Windows): the agent runs shell commands on your computer as you. The file tools are confined to the project folder, but shell commands are not: there it is an instruction, not an enforced limit. Run the bot on a machine and account you are comfortable with.
- **Private by default.** Repositories are created private.
- **Deploy tokens stay out of builds.** The Vercel, Render and Supabase tokens are removed from the environment when the bot starts and are handed only to a deploy job, which starts only from your tap on **Deploy**. A build, a fix or a research run never holds them, and with the sandbox on a build cannot reach those services at all.
- **A deploy cannot delete or buy.** These tokens cover a whole account and cannot be narrowed to one project. So the deploy job is told to use free plans and to touch only what it created, and the plain forms of deleting something on a hosting account or asking Render for a paid plan are refused before they run. That check is a second layer, not a guarantee: keep no payment method on accounts you do not want charged.
- **Watching only counts.** When the bot looks at a pull request it reads the number of comments, whether a check failed and whether it was merged, never the text of a comment, and it starts nothing by itself.
- **Review fixes are private only.** The fix job acts on pull request comments with a shell available, so the bot refuses to start it unless GitHub confirms every repository involved is private. On a public repository a stranger's comment would otherwise become instructions to an agent on your computer.
- **Nothing lands on main unreviewed.** Work goes to a branch with a pull request. Merging is up to you.
- **Secrets stay local.** `.env`, the database and the workspace are excluded from Git.

## Limitations

- Jobs do not survive a restart. When the bot starts again it tells you which projects were cut off, and a reply to the project continues it from its saved session.
- The bot must be running on your computer to respond. There is no hosted mode. The background script is Windows only; on a Linux server use the systemd unit.
- The bot tells you about new review comments, failed checks and merges, but a fix or a deploy still starts with your tap. It looks every `PR_WATCH_MINUTES`, so the message can be that late, and a comment made in the few minutes after a fix job ends may go unannounced.
- It is built for one person. There are no accounts, roles or shared projects.

## Troubleshooting

| Message or symptom | What to do |
|---|---|
| `Set TELEGRAM_BOT_TOKEN and ALLOWED_USER_ID in .env` | Create `.env` from `.env.example` and fill in both values |
| The bot does not answer | Check that `python bot.py` is still running and that `ALLOWED_USER_ID` is your own id |
| A question was sent to a project, not answered | A project is open. Send `/chat`, then ask again |
| You asked a project to deploy and it said it cannot reach Vercel or Render | A message to a project is a build, which never holds the hosting tokens. Tap **Deploy** on the project |
| `I am still answering your last message` | Wait for the reply, or send `/stop`, then send it again |
| `The GitHub CLI (gh) is not installed` | Install it from [cli.github.com](https://cli.github.com/), then run `gh auth login` |
| `The GitHub CLI is not logged in` | Run `gh auth login`. On a server, the token in `GH_TOKEN` is missing or has expired: create a new one, put it in `.env` and restart the bot |
| `This plan is not waiting for approval` | The button is from an earlier step. Reply to the project to change or continue it |
| `This project never got started` | Its first run ended before a session existed. Start again with `/research` or `/plan` |
| `... projects are already working, which is the limit` | Wait for one to finish, stop one, or raise `MAX_CONCURRENT_JOBS` |
| `Conflict: terminated by other getUpdates request` in the log | Two copies of the bot are running. Close the extra one |
| `Not started. These repositories are not private` | The fix button only works on private repositories. Make the repository private, or reply to the project with what to fix |
| `This project is already working` | Wait for it to finish, or send `/stop` first |
| Status `build made no pull request` | The build ended without opening a pull request, so it is not counted as built. Reply to the project to continue it |
| No **Deploy** button | Set at least one of `VERCEL_TOKEN`, `RENDER_API_KEY` and `SUPABASE_ACCESS_TOKEN` in `.env` and restart. The project also needs a finished build with a pull request |
| A deploy says Render cannot read the repository | Give Render's GitHub App access to the repositories' owner. See [Deploying a project](#deploying-a-project) |
| `apply-seccomp: ... Permission denied` in a build on Ubuntu | See [Ubuntu 24.04 and later](#ubuntu-2404-and-later-let-the-sandbox-start) |
| No idea buttons after research | The agent did not write a usable `ideas.json`. Reply asking it to write the file again |
| Runs are charged to the API | Remove `ANTHROPIC_API_KEY` from your environment |
