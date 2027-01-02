# Changelog

What changed in Friday, newest first, by the day it was merged. Each line ends with its pull
request. Add a line here in every pull request that changes what the bot does or how it is set
up; documentation-only pull requests are left out.

## 2027-01-02

- A link to a video on YouTube, Instagram, TikTok or X is listened to: the bot downloads it with yt-dlp, Groq turns its sound into text, and the words go on with the message. With `ffmpeg` installed it also takes 24 pictures from the video for the agent to look at. New dependency: `yt-dlp`. (#52)

## 2026-12-28

- The buttons under a build's or a follow-up's answer are chosen by the job to fit it: the merge, fix and deploy buttons when they apply, one-tap replies for a next step it proposed, and none under a plain answer. Asked for in issue #48. (#51)
- The bot sends an issue draft back to the conversation when it lacks the sections on how it works now, what is wanted and where in the code. Telling it to write in full was not enough. (#50)
- A message to a built project shows "Working" and "Follow-up done", no longer "Building" and "Build done": it is often only a question. (#49)
- An issue drafted in the conversation is written in full for a reader who was not in the chat: what was asked, how it works now, what is wanted, why, where, and what is not decided. It reads the relevant part of its own code on GitHub first, and names the files involved. (#47)
- `/chat` and **Back to chat** say which conversation carries on, and show up to five earlier ones as buttons to switch to. Asked for in issue #45. (#46)

## 2026-12-27

- An issue drafted in the conversation shows its bold headings properly in Telegram, and is filed with a label: `bug` for a problem, `enhancement` for an idea. (#44)
- The repository has a pull request template and two issue forms, for a problem and for an idea. (#41)
- Tell the conversation what the bot did wrong and it drafts an issue for the bot's own repository. It is filed only when you tap **File this issue**. Needs `FRIDAY_ISSUES_TOKEN` in `.env`. (#40)
- A build of a website or a web app has GitHub Actions take screenshots with Playwright, looks at them, fixes what is wrong and sends you the last ones. No browser runs on the server. Builds are also told to spend Actions minutes with care on private repositories. (#39)
- In the conversation you can ask in plain words to see your projects, open one or rename one. Opening sends its card and makes your next messages go to it. (#38)
- Friday's own deploy waits up to two hours for a running job, up from 20 minutes: a long build made a deploy give up. The deploy script changed, so it needs installing by hand once. (#36)
- With `API_KEY_21ST` set, a build may look up interface components on 21st.dev from its shell. The key reaches build jobs only. (#35)
- A build with a user interface is told to decide a design direction first, use real content with empty, loading and error states, review it with the installed design skills, and add motion last. On the server, three more plugins were installed for the `friday` user: `ponytail`, `interfaces` and `emil`. (#34)
- No **Deploy** button for a project with nothing to host, such as a phone app: its build or its deploy records that in `nothing-to-host.txt` in the project folder. (#33)
- A build is told plainly that `outbox/` is how a file reaches you and that it needs no tool for it: the second Android build fetched the signed APK and left it beside the repositories. The message for a merge offers **Deploy** only once no pull request is open, and the merge button says so when the project is busy. Every stage is told that you are on a phone and cannot reach the server, so it must not send you there for a command or a file, and a build is told to delete downloads and build outputs it no longer needs. (#32)
- Android builds are told to publish the APK as a release, which the sandbox can download, and to keep the signing key in the repository's secrets instead of committing it. Found by the first real Android build. (#31)

## 2026-12-26

- A **Merge the pull request** button under a build's result and on the project's card. **Deploy** shows only once no pull request is open, the fix button only while one is, and a deploy's own result no longer offers Deploy again. (#29)
- Each conversation gets a short name from the agent, shown by `/resume`. (#28)
- A build can send files on Telegram from `outbox/`. An Android app arrives as an APK, built by GitHub Actions in the app's repository and signed so that updates install. (#27)
- Earlier conversations are kept, and `/resume` goes back to one. (#26)
- Projects started with `/research` or `/plan` are named by the agent in two to five words. `/rename` changes a name by hand. (#25)
- Images are read and voice notes are listened to (voice needs `GROQ_API_KEY`). Other kinds of message get an answer instead of silence. (#24)
- Pull requests are looked at every 2 minutes by default, down from 10. (#22)
- A message when a pull request is merged, with the Deploy button. (#21)
- A deploy puts `main` online, never a branch, and the backend on Render follows `main` afterwards. (#20)
- A follow-up that asks to deploy points to the Deploy button instead of trying. (#19)
- On the server: the `frontend-design` and `superpowers` plugins installed for the `friday` user.

## 2026-12-25

- A **Deploy** button that puts a built project online: database on Supabase, backend on Render, frontend on Vercel, on free plans. (#16)
- The message after Friday's own deploy is clearer and says how long it took. (#14, #15)
- Clearer status messages while a job runs, with the command shown as code. (#13)
- A message for new review comments and failed checks on the pull requests Friday opened. (#12)
- A Telegram message says how each deploy of Friday itself went. (#11)

## 2026-12-22

- Friday answers as Friday and gives projects started from the conversation short titles. (#10)
- Plain messages are answered as a general conversation, which can start a research or a plan job. (#9)
- The project card is formatted too. (#8)
- Bold, code and links from the agent are shown as formatting in Telegram. `CLAUDE.md` added. (#7)
- Merging to `main` deploys to the server by itself, with a rollback if the bot does not stay up. (#6)

## 2026-12-21

- Five small fixes from the first build on the server. (#5)
- No Claude attribution in built projects, and no force-pushing unless asked. (#4)
- An optional sandbox for build commands, and running on a Linux server under systemd. (#3)
- Renamed from Buildbot to Friday. The fix job runs only on private repositories, a second idea from the same research becomes its own project, and `/stop` asks which job when several run. (#2)
- A background service on Windows, the fix button for review comments and failing checks, and a limit on jobs running at once. (#1)
