# 14 · Production pipeline: from raw talking head to final render

The editor takes **two inputs**: the raw landscape recording of a speaker (one or more camera files) and the script they
read from. It produces a finished long-form video: the speaker, cut tight, with text, cutaways (illustrations, photos,
footage, clips), graphics over the speaker, music and sound effects in the Vox look. The agent playbook that runs all of
it is `.agents/skills/talking-head-edit/SKILL.md`; the editing rules are doc 16.

## 0 · The idea in one paragraph

Three files describe an edit, all text, all in `video-projects/<slug>/`:
- `edit.json`: **the cut** (the edit decision list): which stretches of which camera file, in what order, plus inserted
  clips. Written by the rough cut, corrected by hand or by the agent.
- `storyboard.json`: **the picture and sound on top**: cutaways that replace the speaker for a while, overlays drawn over
  the picture, music and SFX. **Frames never appear in it**: every time is a spoken word of the *edited* A-roll (a run of
  words, `ctx`, keeps it unique in a long video), an A-roll segment, or a scene. Change the cut and the whole storyboard
  re-times itself.
- `project.json`: the sources (absolute paths to the raw files, which never move into the repository) and the settings
  for transcription, sound and the cut.

```
video-projects/<slug>/                                   public/projects/<slug>/ (git-ignored, written by publish.py)
  project.json  script.md  edit.json  storyboard.json      aroll.mp4  aroll.wav  aroll.json   the conformed A-roll
  CREDITS.md  RESEARCH.md (if any)  PLAN.md               vo.cues.json                       word timings, timeline
  EDIT_REPORT.md  TIMELINE.md       (generated)            storyboard.json  manifest.json  assets/ audio/
  transcript/ cache/ media/ audio/ assets/ (git-ignored)
```

## 1 · Commands

| Step | Command | Output |
|---|---|---|
| Check the machine | `tools/py tools/doctor.py --quick` (setup: `bash tools/setup.sh`) | what is missing |
| 1. Project | `tools/py tools/edit/new_project.py <slug> --video raw.mp4 [--video cam2.mp4] --script script.md [--lang en] [--title "…"]` | `project.json` (sources probed), `script.md`, an empty storyboard, `CREDITS.md` |
| 2. Transcribe | `tools/py tools/edit/transcribe.py <slug> [--model small\|medium\|large-v3]` | `transcript/<id>.words.json` + `.md`: every word with onset, stress and end, in source seconds |
| 3. Rough cut | `tools/py tools/edit/rough_cut.py <slug> [--force] [--max-gap 0.45] [--pad 0.12] [--no-retakes] [--fillers]` | `edit.json`, `EDIT_REPORT.md` (what was removed and why), `TIMELINE.md` |
| 4. Review the cut | read `EDIT_REPORT.md` with the user; edit `edit.json`; set `"approved": true` | the cut the user signed off |
| 5. Timeline transcript | `tools/py tools/edit/anchor.py <slug> --transcript` | `TIMELINE.md`: the edited transcript, phrase by phrase, with timecodes |
| 6. Plan | `PLAN.md` (doc 16 §2) | which line gets which cutaway, overlay, sound |
| 7. Assets | the `vox-assets` skill: `tools/py tools/library/search.py "<words>" [--fetch]`, `tools/source/source_images.py`, user files in `assets/` | every file credited in `CREDITS.md` |
| 8. Anchors | `tools/py tools/edit/anchor.py <slug> "not enough homes" [--word homes]` | a unique `{word, ctx}` anchor for each occurrence |
| 9. Storyboard | `storyboard.json` (§3) | |
| 10. Validate | `tools/py tools/edit/validate.py <slug>` | errors and warnings (§3.5), a table of every scene and overlay |
| 11. Draft | `tools/py tools/edit/publish.py <slug> --draft` then `tools/py tools/edit/render.py <slug> --sheet` / `--still 12.5` / `--draft` | a 540p A-roll; a contact sheet of every cutaway and overlay; stills; a fast preview |
| 12. Final | `tools/py tools/edit/publish.py <slug>` then `tools/py tools/edit/render.py <slug> [--scale 2]` | `out/<slug>.mp4` (1080p; 4K with `--scale 2`) |
| Any time | `tools/py tools/edit/status.py [<slug>]` | each step done / stale / to do, and the next command |

`render.py` runs Remotion through `tools/remotion-locked.sh` (one render at a time) with a minimal public folder for the
project; `--range 120-180` renders part of the video.

### What publish does

- **Sound.** Each camera file is mixed to mono, high-passed (`audio.highpass`, 70 Hz), optionally denoised
  (`audio.denoise`) and normalised in two passes to `audio.loudness` (−16 LUFS, true peak −1.5 dB), then cached. The
  kept stretches are spliced sample-accurately with 4 ms fades into `aroll.wav`. Inserted clips with sound keep it.
- **Picture.** Each segment is encoded on its own (scaled to cover 1920×1080, the storyboard fps, a keyframe every 2 s;
  `conform` settings) and cached by a hash of its source, range and settings; the segments are joined without
  re-encoding into `aroll.mp4`. Timeline frame N is frame N of the file, so the render seeks exactly. Re-cutting
  re-encodes only the new segments.
- **Words.** The transcript words of the kept stretches are mapped onto the timeline (`vo.cues.json`): the anchors of the
  storyboard resolve against these.
- **Assets.** Everything the storyboard references is copied (kit files are fetched from the catalog if missing).

## 2 · `edit.json`: the cut

```jsonc
{ "approved": true,                                        // the user signed off the cut (status.py checks it)
  "segments": [
    { "src": "cam", "in": 12.31, "out": 18.94 },           // a stretch of camera file "cam", source seconds
    { "src": "cam", "in": 21.02, "out": 33.60, "gainDb": 1.5 },
    { "id": "clip1", "clip": "assets/clips/archive.mp4", "in": 0, "out": 6.5, "gainDb": -4 },   // an inserted clip with its own sound
    { "src": "cam2", "in": 4.10, "out": 9.80, "id": "ch2" } // a second camera; an id makes the segment an anchor ({"seg": "ch2"})
  ] }
```

- Segments play in order; a camera segment that does not continue the previous one's frames is a **jump cut**, hidden
  by alternating the framing between full and a punch-in on the face (`aroll.jumpCuts`).
- An inserted clip (`clip`) is shown full frame (letterboxed if its shape differs) with its own sound; the music bed
  drops to −20 dB under it. It needs a line in `CREDITS.md`.
- Tighten or loosen a cut by moving `in` / `out`; `TIMELINE.md` and `EDIT_REPORT.md` give the source times. The rough
  cut never touches an existing `edit.json` without `--force` (the old one goes to `edit.prev.json`).

### What the rough cut removes

| Removed | How it is found |
|---|---|
| **Retakes** | every phrase of the transcript is aligned to its place in the script; when a line is said again, the last take wins (within 4 minutes) and the earlier takes go |
| **Off-script talk** | chatter between takes ("wait, let me try that again"), before the first scripted line and after the last |
| **Stutters and restarts** | a word or run of words said twice in a row where the script does not repeat it |
| **Fillers** (`--fillers` / `cut.fillers`) | um, uh, erm, … (off by default: they are part of how people talk) |
| **Long pauses** | silences longer than `cut.maxGap` (0.45 s) are shortened to it; every kept stretch gets `cut.pad` (0.12 s; +0.1 s after a sentence end) of air, never reaching into a removed word |

Unscripted speech the speaker *meant* (an ad-lib between scripted lines) is kept and listed in `EDIT_REPORT.md` under
"unscripted kept speech", so the user can decide. Script lines that were never found are listed too.

## 3 · `storyboard.json`

TypeScript: `src/studio/types.ts`. JSON Schema: `src/studio/storyboard.schema.json`.

```jsonc
{ "version": 2, "title": "Why rent keeps rising", "fps": 30, "look": "voxEarworm",
  "palette": "oranye",                                     // accent family by topic (doc 16 §6); default "periwinkle"
  "ground": "black",                                       // "paper": white-paper cutaways, ink flipped (doc 16 §6)
  "profile": "talking",                                    // default; sync and mix rules (doc 11 §10, doc 16 §5)
  "aroll": { "face": {"x": 0.5, "y": 0.35},                // where the face is (fractions of the frame): punch-ins zoom here
             "punch": 1.15, "jumpCuts": "alternate",       // "none": no punch-in on jump cuts
             "finish": "none", "gainDb": 0 },              // finish "grain": film grain on the speaker too
  "scenes": [                                              // full-frame cutaways; the speaker fills every gap
    { "id": "wages", "recipe": "KeywordCut",
      "start": {"word": "wages", "ctx": "but wages have barely"},
      "end":   {"word": "money", "ctx": "the same money", "edge": "end"},
      "props": { "src": "kit:assets/cc0/photos/factory.jpg", "word": "WAGES", "sub": "BARELY MOVED" },
      "events": [ {"id": "pop", "at": {"word": "wages", "ctx": "but wages have barely", "kind": "pop"}} ],
      "transitionIn": {"kind": "blurThrough"} },
    { "id": "list", "recipe": "TalkingHead", "props": {"framing": "right"},   // the speaker in a side panel
      "start": {"word": "Economists"}, "end": {"word": "homes", "ctx": "not enough homes", "edge": "end", "offset": 8} } ],
  "overlays": [                                            // drawn over whatever is on screen
    { "id": "host", "recipe": "LowerThird", "start": {"word": "Rent", "kind": "lowerThird"},
      "end": {"sec": 6}, "props": {"name": "Alex Doe", "role": "Housing reporter"} } ],
  "music": [ { "id": "bed", "src": "kit:assets/library/music/curious/music-investigations.wav", "kind": "bed",
               "in": {"sec": 0}, "out": {"end": true}, "fadeOutSec": 2 } ],
  "sfx":   [ { "src": "whoosh", "at": {"word": "wages", "ctx": "but wages have barely", "kind": "phrase"} } ],
  "end":   { "tailSec": 3 } }                              // the video runs this long past the A-roll (end card)
```

### 3.1 Anchors

| Form | Meaning |
|---|---|
| `{"word": "homes", "ctx": "not enough homes", "nth": 1, "edge": "start\|stress\|end", "offset": -3}` | a spoken word of the edited A-roll (case and punctuation ignored). `ctx` is a run of consecutive words containing it; `nth` counts occurrences of that run (or of the word without `ctx`). `start` = refined onset, `stress` = loudest syllable, `end`. `offset` in frames at the storyboard fps |
| `{"seg": "clip1", "edge": "start\|end"}` | an `edit.json` segment by its `id`; `{"seg": "$end"}` is the end of the A-roll |
| `{"after": "sceneId"}` | the end of that scene or overlay |
| `{"sec": 12.5}` | timeline seconds: only where nobody speaks (the tail, a music-only stretch) |
| `{"end": true}` | the end of the video |

**Always use `ctx` in a long video.** "the" occurs hundreds of times; "not enough homes" once. `anchor.py` grows the
run until it is unique. A `ctx` anchor survives any re-cut that keeps those words; when a re-cut removes them, the
validator names the anchor.

`kind` supplies the default offset and edge (doc 11 §2) when `offset` / `edge` are omitted:

| kind | edge | offset (f @25) | for |
|---|---|---|---|
| `phrase` | onset | −3 | a cut on a phrase's **first** word (the `talking` profile's default scene start) |
| `cut` | onset | 0 | a cut on a keyword |
| `object` | onset | +1 | a picture or object entrance (the default event kind) |
| `text` | onset | −7 | digits and typed key words: the graphic is there as the word is said |
| `pop` | **stress** | +1 | a single word popping on its stressed syllable |
| `title` / `name` | onset | +10 / +4 | a title confirming a spoken name; a name card resolving on the surname |
| `caption` / `lyric` | onset | −4 / +1 | captions of archival speech / sung lyrics |
| `highlight` | onset | +1 | a highlighter sweep or ring on a keyword |
| `lowerThird` | onset | +2 | a lower third on the speaker's first appearance |
| `exit` | onset | 0 | an exit move on the next keyword |

Offsets scale with `fps / 25`. `"snap": "beat"\|"eighth"` moves an anchor onto the music grid: only where nobody speaks.

### 3.2 Scenes (cutaways)

`id`, `recipe`, `start`, `end` (**always set it**: default 5 s, or the next scene's start), `props`, `events`,
`transitionIn` (the cut into the scene), `transitionOut` (the cut back to the speaker), `burst`, `note`.

- Every gap between scenes shows the speaker: an implicit `TalkingHead` scene with the `aroll` defaults. Write a
  `TalkingHead` scene only to change the framing for a stretch: `punch` (zoomed on the face), `push` (a slow push-in
  over the scene: a key line), `left` / `right` (the speaker in a torn-edge panel on that side, the look's ground on the
  other half: put a `BulletList` or `PhotoPop` overlay there).
- Cutaways get the look's film finish (grain, weave, vignette); the speaker does not (`aroll.finish: "grain"` adds it).
- **Assets in props:** a string `assets/...` or `audio/...` is project-relative; `kit:assets/...` is a kit file under
  `public/`. Every file needs a line in `CREDITS.md` (kit catalog files are credited in the catalog).
- **Anchors in props:** a key named `at`, `until`, or ending `At` / `Until` that holds an anchor becomes frames relative
  to the scene start.
- **Events:** `{id, at, until?, kind?}`; the recipe reads the ids it lists (§4) and falls back to a measured default.
- **Transitions:** `cut` (default), `blurThrough`, `spinSwap`, `dip` (`variant` act | chapter), `drop`, `glitchCut` (the
  end card), `paperSlide` (scrapbook look); `sfx: false` mutes a transition's sound; `{"kind": "cut", "hole": 12}` is a
  chapter joint (the bed stops `hole` frames before the cut). Frame counts and sounds: doc 07 and doc 11.
- **Sound of a cutaway:** a `FootageClip` is silent under the speaker unless `audio: true` (then −12 dB re the voice by
  default, `audioDb` to change it); the speaker's voice always continues under cutaways.

### 3.3 Overlays (`src/recipes/overlay/`)

Graphics over whatever is on screen, on a transparent frame. `start` is when it appears, `end` when it goes (a hard cut
off, default 4 s). Positions are design px (1920×1080); `side` puts the graphic in the free third beside a centred speaker.

| Overlay | Props | Events (default) |
|---|---|---|
| `LowerThird` | `name`, `role?`, `variant?`, `bar?`, `exit?`, `x?`, `baselineY?` | none. Anchor kind `lowerThird`; 4–6 s |
| `KeywordPop` | `text` (≤ 3 words), `sub?`, `style: "strip"\|"kinetic"` (kinetic: accent caps on a charcoal plate), `side`, `x?`, `y?` | `pop` (overlay start; kinetic pops on the stressed syllable: kind `pop`) |
| `PhotoPop` | `src` (image or clip), `cutout?`, `side`, `w`, `h`, `x?`, `y?`, `rotate?`, `grade: "bw"\|"color"\|"none"`, `caption?`, `credit?`, `startFromSec?` | `caption` |
| `BulletList` | `title?`, `items[]` (≤ 5, ≤ 4 words each), `side`, `x?`, `y?`, `numbered?` | `title`, `item0` … `item4` (default 18 f apart; anchor each on the word that names the point, kind `text`) |
| `ChapterTag` | `title`, `number?` | none. 4–8 s at the start of a chapter |

### 3.4 Music and SFX

- **Music:** `kind: "bed"` is ridden under the speaker (`talking` profile: −16 dB, ducked further while they speak);
  `gainDb`, `ride`, `fadeInSec`, `fadeOutSec`, `startFromSec`. `kind: "song"` (`SongExcerpt`) only where nobody speaks.
  Beds come from the catalog (`search.py --kind music`; CC BY needs its attribution line in the description) or the user.
- **SFX:** `{"src": "whoosh", "at": <anchor>, "gainDb"?}`: a kit sound by name (`public/audio/sfx/`: whoosh,
  paper_flick, stamp_thud, sub_boom, bass_hit, chime, …), a catalog file (`kit:assets/library/sfx/…`) or a project file.
  The sound's peak lands on the anchor (sidecar `.json` `peakSec`). Budget: about 3 per minute (`talking`).

### 3.5 Validator rules (`tools/edit/validate.py`)

Errors: the schema; the storyboard fps differing from the project's; `edit.json` segments with an unknown source, past
the end of their file or with a missing clip; a clip without a `CREDITS.md` line; duplicate ids (scenes and overlays
share one namespace); an anchor whose words are not in the edited A-roll (`anchor.py` shows where a word does occur);
an unknown recipe or overlay; scenes overlapping; text events or overlays on screen under 0.6 s; cuts closer than 6 f
(3 f into a `burst` scene); a `hole` on a transition other than `cut`; music `out` not after `in`; a missing asset or one
without a credit.

Warnings: a scene or overlay without `end`; a cutaway shorter than 1 s or longer than 20 s (the speaker should come
back); a cut within 3 f of an A-roll jump cut (a flash frame); event ids a recipe does not read; more SFX than the
profile's budget; an asset outside the shared catalog (clear its rights) or over the size limit. It also prints the share of the video in
which the speaker is on screen (doc 16 §1: aim for 55–80 %).

Which recipe suits which kind of line (a number, a quote, a place, a document) is doc 13's claim → recipe lookup and doc 16 §3.

## 5 · Known gaps

- The cutaway recipes draw Earworm content (off-white caps, torn borders, periwinkle); on `voxLight` they get the light
  ground but keep that styling. Use `voxEarworm` (the default) or `voxScrapbook` for now.
- `NameCardInterview layout: "fullframe"` is muted; for a guest's clip with sound, insert it in `edit.json` (a `clip`
  segment) or use `FootageClip audio: true`.
- No automatic captions/subtitles burn-in: YouTube's own captions (upload the script or `TIMELINE.md`) serve viewers
  better. `src/type/Subtitles.tsx` exists for a short burned-in stretch.
- Multi-camera footage is cut by hand: `edit.json` takes any source per segment, but nothing chooses the angle.
- Speaker detection is not automatic: set `aroll.face` from a still (`render.py --still`) once per shoot.
