---
name: talking-head-edit
description: Edit a long-form talking-head YouTube video in the Vox style from the raw landscape recording and the script the speaker read. Rough cut (retakes, stutters, off-script talk, long pauses removed), then text, cutaways, B-roll footage, inserted clips, illustrations, overlays, music and sound effects, rendered with this repo's Remotion kit. Use whenever the user hands over a raw recording (and a script), asks to edit, cut or re-cut a video, add graphics, footage, a clip or SFX to an edit, asks where a project stands, or pastes a `[block: …]` line for a project.
argument-hint: "<raw video path(s)> <script path>  (add 'autopilot' to skip the checkpoints)"
---
<!-- generated from .agents/skills/talking-head-edit/ by tools/dev/sync_skills.py: edit the source, then re-run it -->

# Talking-head edit: raw recording + script → finished video

The user records themselves reading a script, and hands over the raw camera file(s) and the script. You deliver the
finished video: cut tight, with the Vox-style graphics, footage, clips, music and sound effects that make a long-form
explainer, plus its YouTube description block. The speaker carries the video. Your job is to cut cleanly and to show
what they say, never to change what they say.

## 0 · Every session

- `tools/py tools/doctor.py --quick`. If it prints `NOT ready`, run `bash tools/setup.sh` (idempotent; it says what to
  install) and check again. Tell the user about any `--` warning that matters for this video.
- All Python runs through `tools/py`. All Remotion runs through `tools/remotion-locked.sh`; `tools/edit/render.py` does
  that for you. Never run two renders at once (`tools/remotion-locked.sh --wait` waits for one started elsewhere).
- An existing project: `tools/py tools/edit/status.py <slug>` says where it stands and what to run next.

**Read before the first edit of a session:** `docs/style-guide/16-talking-head.md` (the editing rules: all of it) and
`14-production-pipeline.md` (files, commands, anchors, recipes, overlays). Skim `12-vox-earworm.md` (the default look)
or `15-vox-scrapbook.md`, and `11-audio-sync.md` §2 (event kinds). Use `examples/blocks/<name>.md` for a recipe's props,
events and assets before you first use it.

## 1 · Intake (checkpoint C1)

Ask only what the request leaves open, in one round, with the question tool (recommended option first):
- **The files:** the raw camera file(s), in recording order, and the script (`.md` / `.txt`). Without a script, the
  rough cut cannot find retakes: offer to proceed on pauses and stutters only (`--no-retakes`), and say so.
- **Speaker:** name and role for the lower third (or "no lower third").
- **Channel name** for the end card (never Vox's names: `NOTICE.md`).
- **Look:** `voxEarworm` (default, every recipe built for it) or `voxScrapbook` (science, "how it works"; its own six
  recipes). `voxLight` is only partly built: offer it only with that caveat.
- **Involvement:** `guided` (default: you stop at C2, C3 and C4), or `autopilot` (no stops; every decision you took goes
  in `HANDOFF.md`). The user can switch at any time ("stop asking", "show me first").
- Material they already have: B-roll, clips, photos, music, logos of their own channel. Ask where it is.

Then create the project (a short slug: `ep12-rent`):

```bash
tools/py tools/edit/new_project.py <slug> --video "D:/raw/ep12_A.mp4" --video "D:/raw/ep12_B.mp4" --script "D:/raw/ep12.md" --lang en --title "Why rent keeps rising"
```

The camera files stay where they are (project.json points at them). `--copy` copies them into the git-ignored `media/`
only if the user asks. The storyboard fps is the camera's.

## 2 · Transcribe and rough cut (checkpoint C2: the cut)

```bash
tools/py tools/edit/transcribe.py <slug>              # faster-whisper with word times; the script is its glossary
tools/py tools/edit/rough_cut.py <slug>               # edit.json + EDIT_REPORT.md + TIMELINE.md
```

- The default whisper model is `small`. For hard audio (accents, noise, many names) use `--model medium` or `large-v3`
  (slower; GPU if present). Wrong language detected → `--lang`.
- **Read `EDIT_REPORT.md` yourself first.** Check: script lines "not found" (a line the speaker skipped, or whisper
  mis-heard it?), "unscripted kept speech" (an ad-lib worth keeping, or chatter to remove?), the retakes it dropped
  (did the last take really win: the last take is not always the best), and the edited length.
- Then show the user a short summary: length before → after, retakes removed, anything doubtful with its timecode.
  Fix what they want by editing `edit.json` (segments in source seconds: `in` / `out`), or re-run with flags
  (`--max-gap 0.6` for a calmer pace, `--fillers` to remove um/uh, `--force` to overwrite their hand edits: it backs up
  `edit.prev.json`).
- To hear the cut before any graphics: `tools/py tools/edit/publish.py <slug> --draft` and
  `tools/py tools/edit/render.py <slug> --draft` (the whole video, half size; long videos take a while: offer `--range`).
- When the user approves the cut, set `"approved": true` in `edit.json`. Every re-cut after this moves the timecodes,
  never the anchors (they are words).

**Inserted clips** (a clip with its own sound that replaces the speaker for a while: an archive interview, a demo
recording) go in `edit.json` as `{"id": "clip1", "clip": "assets/clips/x.mp4", "in": 0, "out": 6.5}` between camera
segments. B-roll that plays while the speaker keeps talking is a **cutaway** instead (`FootageClip`, §4). Every clip
needs a `CREDITS.md` line naming the file; ask the user whether they own or licensed any clip you did not source.

## 3 · The visual plan (checkpoint C3)

```bash
tools/py tools/edit/anchor.py <slug> --transcript     # TIMELINE.md: the edited transcript, phrase by phrase, with timecodes
```

Write `PLAN.md` from `TIMELINE.md` following doc 16 §2–§3. Open it with the palette for this video, picked by topic
(doc 16 §6), and set it as the storyboard's `palette`. Then one section per chapter, one row per visual idea (timecode,
the line, the treatment, the asset, the sound). Pace it by doc 16 §1: something changes every 5–10 s, the speaker on
screen 55–80 % of the time, a visual inside the first 10 s, chapters marked, one or two emphasis pops a minute.

- Facts on screen come only from what the speaker says or from `RESEARCH.md` (sources). If a graphic needs a figure
  the script does not give (a chart's other bars, a date), research it with sources and record it in `RESEARCH.md`,
  or leave it out. Never invent one. If the speaker states something that looks wrong, flag it to the user.
- Show the plan (in guided mode, chapter by chapter for long videos, with the block wireframes from
  `examples/blocks/<name>.md` as previews). Take the user's changes. In autopilot, go on and list the plan in `HANDOFF.md`.

## 4 · Assets

The `vox-assets` skill covers this. In order:
1. the user's own material (copy it into `assets/`; a `CREDITS.md` line each, "own footage");
2. the shared catalog: `tools/py tools/library/search.py "<words>" [--kind photos|engravings|portraits|maps|cutouts|footage|sfx|music] --fetch` → `kit:assets/library/…` paths;
3. new public-domain / CC0 finds: `tools/py tools/source/source_images.py "<query>" --project video-projects/<slug> [--cutout --bw]`; add good ones to the catalog with `tools/library/add.py`;
4. maps: `tools/py tools/library/make_maps.py country <ISO3> --project <slug>`.

Never news-agency photos. Never Vox's logos, bug, wordmark or series titles. Footage cut from someone else's video is
not usable unless the user owns or licensed it. Every project file under `assets/` and `audio/` gets a `CREDITS.md`
line; CC BY items also go in the "Attribution required" section (it feeds the description).

Music: a bed from the catalog (`--kind music`; CC BY lines), or the user's licensed track in `audio/music/`. Sound
effects: the kit's procedural sounds by name (`whoosh`, `paper_flick`, `stamp_thud`, `sub_boom`, `bass_hit`, `chime`, …)
or catalog SFX.

## 5 · Storyboard

Write `video-projects/<slug>/storyboard.json` (doc 14 §3) from the approved plan:

- `aroll.face`: where the face is, as fractions of the frame. Render one still first
  (`tools/py tools/edit/publish.py <slug> --draft` then `tools/py tools/edit/render.py <slug> --still 5`), look at it,
  set `face`, keep `punch` 1.1–1.25.
- **Anchors:** get each one from `tools/py tools/edit/anchor.py <slug> "<phrase>" [--word <word>]` and paste the
  printed `{word, ctx}`. Never guess a `ctx`; never use bare common words in a long video.
- `scenes` = full-frame cutaways, in time order, each with an `end` on the end of its phrase. `TalkingHead` scenes only
  to change the framing (`push` on the thesis, `right`/`left` beside a `BulletList`).
- `overlays` = `LowerThird`, `KeywordPop`, `PhotoPop`, `BulletList`, `ChapterTag`, each with an `end`.
- The end: an `EndCard` scene at `{"seg": "$end", "offset": 6}` to `{"end": true}`, `transitionIn: {"kind": "glitchCut"}`,
  `end.tailSec` 3–5, the channel's own name.
- `music` and `sfx` from the plan (about 3 SFX a minute).
- For each recipe you use for the first time, read its block page's agent notes (`examples/blocks/`).

```bash
tools/py tools/edit/validate.py <slug>
```

Fix every error. Treat warnings as questions: a flash frame next to a jump cut, a cutaway over 20 s, the SFX budget.

## 6 · Drafts and QA (checkpoint C4: the draft)

```bash
tools/py tools/edit/publish.py <slug> --draft         # 540p A-roll, cached per segment: re-cuts re-encode only what changed
tools/py tools/edit/render.py <slug> --sheet          # out/<slug>-sheet-N.png: every cutaway and overlay, 0.4 s in
tools/py tools/edit/render.py <slug> --still 754.2    # full-quality stills where something looks off
```

**Look at every sheet.** Check: text inside the frame and not over the face; overlays on the free side of the speaker;
pictures, not placeholders (a labelled placeholder = a missing asset); the right words on screen (spelling, numbers);
the end card. Check timing on a `--draft --range a-b` render around the busiest stretch: the graphic lands on its word,
the speaker returns between thoughts, no flash frames. Fix, re-validate, re-publish, re-check.

Show the user the sheets (and a draft range or the whole draft) and take their notes. Notes that change the cut go to
`edit.json` (anchors survive); notes on graphics go to `storyboard.json`.

## 7 · Final render and hand-off

```bash
tools/py tools/edit/publish.py <slug>                 # full-quality A-roll (the final render refuses the draft one)
tools/py tools/edit/render.py <slug>                  # out/<slug>.mp4, 1080p (4K: "conform": {"height": 2160} in project.json, publish, then --scale 2)
tools/py tools/edit/description.py <slug> --write     # DESCRIPTION.md: YouTube chapters + attribution lines
```

Long videos take a long time to render: say so, run it in the background, and do not start another render meanwhile.
Then check the file: duration (ffprobe) equals the A-roll plus the tail; spot-check stills at three chapter starts.

Hand over: `out/<slug>.mp4`, `DESCRIPTION.md` (chapters must start at 0:00, be at least three and at least 10 s each:
the tool warns), `CREDITS.md`, and in autopilot `HANDOFF.md` (every decision you took, what to check first). Name
anything unresolved: an unverified fact, a placeholder, a clip whose rights the user must confirm.

## 8 · Re-edits

- "Cut this part" / "put back the bit about …": edit `edit.json` (TIMELINE.md and EDIT_REPORT.md give source times),
  then `anchor.py --transcript`, `validate.py` (it names anchors whose words were cut), publish, render.
- "Move this graphic" / "change this text": edit `storyboard.json`, validate, publish, check a still.
- A new take recorded later: add it as a source (`project.json` `sources`), `transcribe.py`, and splice its segment into
  `edit.json` by hand; the rough cut does not merge into an approved cut.

## 9 · Rules that never bend

- The script and the recording are the user's: do not reword, reorder or "improve" what they say. Cut only what the
  report justifies or the user asks.
- No invented facts, numbers, quotes or names on screen; sources in `RESEARCH.md`.
- No news-agency photos; every asset credited; no Vox branding.
- The user's footage, transcripts and renders never get committed or published: they live in git-ignored folders
  (`media/`, `cache/`, `transcript/`, `assets/`, `audio/`, `public/projects/`, `out/`). Before any commit:
  `tools/py tools/dev/release_audit.py`.
- Commit only when the user asks.
