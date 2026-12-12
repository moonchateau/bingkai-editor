# Getting started

From a raw recording to a finished video, with a coding agent: Claude Code or Gemini in Google Antigravity. You
record, you hand over two files, you approve three things along the way; the agent does the cutting, the graphics, the sound and the render. For the short checklist of a
new video, see [NEW_VIDEO.md](NEW_VIDEO.md).

## 1 · Set up once

```bash
git clone <this repository> bingkai-editor
cd bingkai-editor
bash tools/setup.sh          # Linux, macOS, or Git Bash on Windows
```

Setup installs the Node packages, the Python tools (including the speech recogniser) and the kit's starter assets. The
speech model downloads into `tools/.models/` the first time you transcribe (about 500 MB for English, 1.5 GB for
the `medium` model other languages use). You don't download any pictures, sounds or
music yourself: the editor fetches them from free-licence sources as a video needs them.

**What your computer needs:**
- Node.js 18+, Python 3.10+, FFmpeg and git; ImageMagick 7 is optional;
- Linux, macOS or Windows (run the commands in Git Bash, which comes with Git for Windows);
- disk space: 10–20 GB per long video for the conformed A-roll, caches and renders;
- memory: renders use `VOX_CONCURRENCY` parallel frames (set by setup from your RAM, in `tools/local.env`).

If something is missing, setup prints the install command for your system. `tools/py tools/doctor.py` checks it again.

## Choose your agent

Both agents read the same instructions (`AGENTS.md`) and the same two skills (`.agents/skills/`: `talking-head-edit`
for editing, `vox-assets` for finding pictures, maps and sounds).

- **Claude Code:** run `claude` in this folder (terminal, or the VS Code extension with the folder open). It reads
  `CLAUDE.md`, which imports `AGENTS.md`, and the skills from `.claude/skills/`, a copy kept in step by
  `tools/py tools/dev/sync_skills.py`.
- **Google Antigravity:** File → Open Folder → this folder. It reads `AGENTS.md` as a workspace rule and finds the
  skills in `.agents/skills/` by itself; type `/talking-head-edit` to start one explicitly. Let the agent run terminal
  commands (the editor is a set of commands), and tell it to wait: a final render takes about 40 minutes.
  On Windows its terminal is PowerShell: Python runs as `node tools/py.mjs <script> …`, and the shell scripts go
  through Git Bash, `& "C:\Program Files\Git\bin\bash.exe" tools/setup.sh` (a bare `bash` may start WSL).

Edit a skill in `.agents/skills/`, never in `.claude/skills/`, then run the sync script; the release audit fails on a
stale copy.

## 2 · Record

- **Landscape**, the camera's native frame rate (25 or 30 fps is typical; the edit uses your camera's). 1080p is
  enough; record 4K if you want a 4K delivery.
- **Read from your script.** When you fluff a line, pause and say the line again from its start: the rough cut keeps the
  last take of every line and drops the earlier ones. Chatter between takes ("wait, again") is removed too.
- Several files are fine (the camera split them, or you recorded in parts): hand them over in recording order.
- Good sound matters more than a good picture: a microphone close to you, a quiet room. If your recorder puts a backup
  mic on the other channel, say so (the editor can use one channel only).

## 3 · Hand it over

Open this folder in your agent (see [Choose your agent](#choose-your-agent)) and say what you have:

```text
Edit my video. Raw recording: D:/raw/ep12_A.mp4 and D:/raw/ep12_B.mp4. Script: D:/raw/ep12.md.
I'm Alex Doe, housing reporter. Channel: Rent Desk.
```

The agent follows the `talking-head-edit` skill. It asks what it needs that you did not say (your name for the lower
third, the channel name for the end card, the palette, how involved you want to be), then:

1. **Cuts the recording.** It transcribes every word with its timing and lines the transcript up with your script.
   You get a summary of `EDIT_REPORT.md`: the length before and after, the retakes and chatter it removed, the lines it
   could not find, anything it kept that is not in the script. **You approve the cut** (or ask for changes: "keep the
   joke at 4:12", "the second take of the intro was better", "tighter pauses").
2. **Plans the visuals.** From the edited transcript it writes `PLAN.md`: for each chapter, which line gets which
   graphic, picture, footage or sound. **You approve the plan** (or change it: "a map for the Berlin part", "no music in
   chapter 3", "use my own B-roll from D:/broll/").
3. **Finds the material.** Pictures, footage and maps from the shared free-licence catalog and public-domain
   collections, your own files, music beds and sound effects. Every file is credited in `CREDITS.md`.
4. **Builds and checks the edit.** It writes the storyboard, validates it, renders a draft and contact sheets of every
   graphic, and looks at them. **You review the draft** and give notes.
5. **Renders the final video** to `out/<slug>.mp4`, and writes `DESCRIPTION.md`: YouTube chapters and the credit lines
   the music and pictures need.

Say **"autopilot"** to skip the approvals: the agent takes its recommended choice each time and lists every decision in
`HANDOFF.md`. Say "show me first" to go back.

## 4 · Ask for changes

Changes are words, not timecodes:
- "Cut the part where I talk about my landlord." / "Put back the second example."
- "Make the 'rents doubled' graphic bigger and put it on the left."
- "Add the clip D:/clips/interview.mp4 after 'here's what she told me', with its sound."
- "Use a photo of a 1920s tenement for the history part."
- "Less music." / "No whoosh sounds."

A change to the cut moves every graphic with its words; nothing needs re-timing by hand.

## 5 · Make it your channel's

The defaults (how tight the cut is, the zoom on jump cuts, the music level, how many sound effects, the look of the
lower third) are chosen for this format; doc 16 §8 lists where each one lives. Tell the agent what to change, "for every
video from now on", and it changes the default and records why.

## Where things are

| What | Where |
|---|---|
| Your project (cut, plan, storyboard, credits, reports) | `video-projects/<slug>/` |
| Where a project stands | `tools/py tools/edit/status.py <slug>` |
| Drafts, contact sheets, stills, the final video | `out/` |
| The edited transcript with timecodes | `video-projects/<slug>/TIMELINE.md` |
| What the rough cut removed | `video-projects/<slug>/EDIT_REPORT.md` |
| The graphics, one page each | [`examples/blocks/`](examples/blocks/) |
| The free asset catalog | [`public/assets/library/CATALOG.md`](public/assets/library/CATALOG.md) |
| The style guide and the editing rules | [`docs/style-guide/`](docs/style-guide/README.md), [doc 16](docs/style-guide/16-talking-head.md) |

Your recordings stay where you keep them, and the whole `video-projects/` folder and the renders stay out of git:
back them up yourself.

## Without an agent

Every step is a command (doc 14 §1 lists them; `npm run <name>` works too: `npm run status -- <slug>`):

```bash
tools/py tools/edit/new_project.py ep12 --video D:/raw/ep12.mp4 --script D:/raw/ep12.md
tools/py tools/edit/transcribe.py ep12
tools/py tools/edit/rough_cut.py ep12
tools/py tools/edit/anchor.py ep12 "not enough homes"      # a word anchor for the storyboard
tools/py tools/edit/validate.py ep12
tools/py tools/edit/publish.py ep12 --draft && tools/py tools/edit/render.py ep12 --sheet
tools/py tools/edit/publish.py ep12 && tools/py tools/edit/render.py ep12
tools/py tools/edit/description.py ep12 --write
```

`bash tools/dev/smoke_test.sh` runs the whole pipeline on generated test footage (a minute or two; longer the first time, while the speech model downloads).

## If something goes wrong

- **Check the setup:** `tools/py tools/doctor.py` says what is wrong; `bash tools/setup.sh` fixes it and is safe to
  run again.
- **Words mis-heard** (names, jargon): the script is used as a glossary already; a bigger model helps
  (`transcribe.py <slug> --model medium --force`).
- **The rough cut kept the wrong take or removed a line:** say so; the report lists every removal with its source time.
- **A download fails with HTTP 429** (the site is busy or rate-limiting): try again later, using the command fetch
  prints. Wikimedia asks automated clients for a contact; set `VOX_UA_CONTACT=<your URL or e-mail>` if you want to send
  one. Nothing is sent unless you set it.
- **Licensing:** Remotion is free for individuals, non-profits and companies of up to 3 people. Larger companies need a
  company licence: <https://www.remotion.dev/license>.
