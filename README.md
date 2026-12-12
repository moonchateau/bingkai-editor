# Bingkai editor: talking-head videos in the Vox style

An editing tool for **Bingkai**, a long-form talking-head YouTube channel in Bahasa Indonesia. You record yourself
reading a script, and hand the raw landscape recording and the script to a coding agent (Claude Code, or Gemini in
Google Antigravity). It cuts the recording and builds the visual edit on top, in the Vox look:

- **the cut:** retakes, false starts, stutters, off-script chatter and long pauses removed, with a report of every
  removal for you to approve;
- **the edit:** text and keyword pops, lower thirds, lists beside you, photo and illustration pop-ups, full-frame
  cutaways (archival photos, maps, documents with highlights, counters and charts, quotes, animated network diagrams
  for how-it-works explanations), B-roll footage, inserted clips with their own sound, chapter tags, an end card;
- **the sound:** your voice levelled to −16 LUFS, a music bed ridden under you, sound effects on the graphics;
- **the hand-off:** the rendered MP4 (1080p or 4K) and a YouTube description block with chapters and credits.

The look stays one (black collage ground, black-and-white cut-outs, condensed caps); the accent colour is picked per video
from seven palettes matched to topics (`"palette"` in the storyboard, [doc 16 §6](docs/style-guide/16-talking-head.md)).

Everything is data: `edit.json` is the cut, `storyboard.json` is the graphics and sound, and every time in it is a
**spoken word**, never a frame. Change the cut and every graphic moves with its word.

Built on [vox-style-animation](https://github.com/ilomon10/vox-style-animation), a Remotion kit and a style guide
measured frame by frame on Vox's videos. Not affiliated with Vox Media ([NOTICE.md](NOTICE.md)).

## Getting started

```bash
bash tools/setup.sh              # once (Linux, macOS, or Git Bash on Windows): node packages, Python tools, kit assets
claude                           # or open the folder in Antigravity; then: "edit my video: D:/raw/ep12.mp4, script D:/raw/ep12.md"
```

Read [GETTING_STARTED.md](GETTING_STARTED.md) for the whole workflow, what you approve along the way and how to ask for
changes, and [NEW_VIDEO.md](NEW_VIDEO.md) for the step-by-step checklist of a new Bingkai video.

Needs Node.js 18+, Python 3.10+, FFmpeg and git; ImageMagick 7 is optional (picture grading falls back to Pillow).
`tools/py tools/doctor.py` checks the machine. Long videos need disk space for the conformed A-roll and renders
(10–20 GB per long video). The first transcription downloads the whisper model into `tools/.models/` (about 1.5 GB for
`medium`, git-ignored); set `WHISPER_MODELS` to keep it elsewhere.

**Language.** Scripts, on-screen text and transcription are in Bahasa Indonesia: set `"language": "id"` in
`project.json` (or pass `--lang id` to `transcribe.py`). The rough cut understands Indonesian reduplication
("paket-paket") and does not mistake it for a stutter. Counters can use Indonesian number formatting (`sep: "."`,
`decimalMark: ","` on `DataChart`).

## How an edit is made

```
raw recording + script
  └─ new_project.py ─ transcribe.py (faster-whisper, word times) ─ rough_cut.py → edit.json + EDIT_REPORT.md   ← you approve the cut
       └─ anchor.py --transcript → TIMELINE.md → PLAN.md (which line gets which graphic)                       ← you approve the plan
            └─ assets (shared catalog, public-domain sources, your files) → storyboard.json → validate.py
                 └─ publish.py --draft → render.py --sheet / --draft                                           ← you review the draft
                      └─ publish.py → render.py → out/<slug>.mp4 + description.py → DESCRIPTION.md
```

`tools/py tools/edit/status.py <slug>` tells you where a project stands. The commands, file formats and recipes are in
[doc 14](docs/style-guide/14-production-pipeline.md); the editing rules (pacing, which graphic for which line, sound
levels) in [doc 16](docs/style-guide/16-talking-head.md).

## The skills

| Skill | Use |
|---|---|
| `talking-head-edit` | the whole edit, from raw recording to final render (`.agents/skills/talking-head-edit/SKILL.md`) |
| `vox-assets` | finding, fetching and adding free-licence pictures, footage, maps, music and sound effects |

## Repository map

| Path | What |
|---|---|
| `tools/edit/` | the editor: new project, transcribe, rough cut, anchors, validate, publish (conform), render, status, description |
| `src/studio/` | the edit engine: A-roll, storyboard resolver, timeline, overlays, sound, the `Edit` composition |
| `src/recipes/` | `TalkingHead`, 15 cutaway recipes (including `NetworkDiagram`), 6 scrapbook recipes, 5 overlays |
| `src/` (rest) | the kit: tokens, effects, collage, motion, transitions, type, annotations, audio sync, the Earworm and scrapbook looks |
| `docs/style-guide/` | the look (01–15, measured upstream) and the editing rules (16) |
| `examples/blocks/` | one page per recipe: a preview GIF, a wireframe, the props and the agent notes |
| `public/assets/library/` | the shared asset catalog (links, licences, checksums; files are fetched on demand) |
| `tools/library/`, `tools/source/`, `tools/assets/` | catalog search and fetch, sourcing from public-domain collections, cut-outs |
| `video-projects/<slug>/` | one folder per video, created by `new_project.py`. The whole folder is git-ignored |

## Privacy

The repository holds the kit only, never a video. Your recordings stay where you keep them (`project.json` points at
them), and the whole `video-projects/` folder (scripts, transcripts, cuts, storyboards, plans, research, credits and
downloaded assets) is git-ignored, as are the conformed A-roll in `public/projects/` and the renders in `out/`. Back
up `video-projects/` yourself. Before committing, run `tools/py tools/dev/release_audit.py`.

## Licences

- **Code:** MIT ([LICENSE](LICENSE)).
- **Docs, style guide and skills:** CC BY 4.0 ([LICENSE-docs.md](LICENSE-docs.md)).
- **Generated assets:** CC0. **Catalogued assets:** each keeps its own terms, recorded in the catalog.
- **Third-party software and models:** installed by setup, not shipped, with their own licences. Remotion's licence
  matters for companies of more than 3 people. Details are in [NOTICE.md](NOTICE.md).
