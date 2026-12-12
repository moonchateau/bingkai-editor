# Starting a new Bingkai video

A checklist from idea to upload. Each step says what you do and what the agent does. You approve three things: the
**cut**, the **plan** and the **draft**. The overview of the tool is in [GETTING_STARTED.md](GETTING_STARTED.md).

## 1 · Pick a topic and a short name

Choose a slug: lowercase words joined by hyphens, in English or Indonesian (`cara-kerja-gps`, `sejarah-rupiah`). It
names the project folder and the output files, and it never appears on screen.

## 2 · Write the script

Write it yourself, or ask the agent: *"Write a script about how GPS works, in Indonesian, about 6 minutes."*

- Write in Bahasa Indonesia, the way you speak. A long-form video runs about 130–150 words a minute.
- Mark chapters with `##` headings. They become the chapter tags on screen and the YouTube chapters.
- Put every number, date and name next to its source (a link). The agent records them in `RESEARCH.md`, and only
  sourced facts go on screen.
- Save it as a `.md` or `.txt` file next to your recordings, for example `D:/bingkai/sejarah-rupiah/script.md`.

## 3 · Record

- Landscape at 1080p or 4K, at the camera's normal frame rate (25 or 30 fps). Keep the same setup between videos.
- Sound first: a microphone close to you, a quiet room, no music playing.
- Read from the script. When you stumble, pause and say the **whole sentence again from its start**. The rough cut
  keeps the last good take and removes the earlier ones and the chatter between them.
- Several files are fine. Keep them in recording order, in their own folder outside this repository (for example
  `D:/bingkai/sejarah-rupiah/raw/`). The editor reads them where they are and never copies them into git.

## 4 · Start the project

Open `D:/bingkai-editor` in your agent (Claude Code, or Google Antigravity: File → Open Folder). If you haven't
worked in it for a while, say *"check the setup"* first.
Then hand over the files:

```text
New video. Raw recording: D:/bingkai/sejarah-rupiah/raw/rec1.mp4 and rec2.mp4.
Script: D:/bingkai/sejarah-rupiah/script.md. Slug: sejarah-rupiah. Indonesian.
```

The agent creates `video-projects/sejarah-rupiah/` and transcribes every word with its timing. For Indonesian it uses
the `medium` speech model, which downloads once (about 1.5 GB) into `tools/.models/`. Transcription takes a few
minutes per 10 minutes of footage.

## 5 · Approve the cut

The agent lines the transcript up with your script and removes retakes, false starts, chatter and long pauses. You get a
summary of `EDIT_REPORT.md`: the length before and after, every removal with its time in the recording, and anything
it was unsure about. Watch the cut preview if one is offered, then:

- *"Approved."*, or
- changes in words: *"keep the second take of the intro"*, *"remove the sentence about the bank"*, *"tighter pauses"*.

## 6 · Approve the plan and the colour

The agent writes `PLAN.md`: for each chapter, which line gets which graphic, picture, map, chart or sound. It opens with
the **palette**, the one accent colour for this video, chosen by topic:

| Palette | Suits |
|---|---|
| periwinkle | technology, the internet, how things work |
| merah | history, politics, national stories |
| oranye | economy, energy, industry, prices |
| kunyit | culture, food, archives, old history |
| hijau | environment, farming, nature |
| toska | science, health, the sea |
| jambu | society, people, psychology, pop culture |

The cutaways sit on the black collage ground by default; say *"white background"* for the white-paper ground.

Approve it, or change it: *"use merah"*, *"a map for the Majapahit part"*, *"no music in chapter 3"*, *"use my B-roll
from D:/bingkai/sejarah-rupiah/broll/"*.

## 7 · Let the agent build it

The agent finds pictures, maps, music and sound effects from free-licence sources (no news-agency photos), credits each
one in `CREDITS.md`, writes the storyboard and checks it. Then it renders a half-size **draft** and contact sheets,
and looks at them itself before showing you. A 5-minute video takes about 7 minutes to draft.

## 8 · Review the draft

Watch `out/<slug>-draft.mp4`. The draft has the same cut, timing, sound and graphics as the final video, at half size
and without the film texture. Give notes in words:

- *"the 1945 card comes too early"*, *"bigger text on the inflation chart"*, *"less music under chapter 2"*,
  *"remove the whoosh at 3:10"*.

The agent changes it and shows you again. Repeat until you're happy, then say *"approved, do the final render"*.

## 9 · Final render and upload

The agent re-encodes your footage at full quality and renders `out/<slug>.mp4` at 1080p (ask for 4K if you recorded
4K). This takes longer than the draft. It also writes `video-projects/<slug>/DESCRIPTION.md`:

- the YouTube chapters (times from the final cut);
- the credit lines that CC BY music and pictures require. Paste these into the description: they are a licence
  condition, not a courtesy.

Upload the MP4, paste the description, and add your own text above it.

## 10 · Keep it safe

The whole `video-projects/` folder stays out of git: script, cut, plan, storyboard, credits. Back it up yourself (copy
the folder, or keep it in a synced drive) together with your raw recordings. The renders in `out/` can always be made
again from those two.

## Asking where things stand

*"Where are we on sejarah-rupiah?"* runs the status check: which steps are done and what comes next. You can stop at
any approval and continue in a later session.
