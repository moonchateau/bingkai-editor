# 16 · Editing a talking head: rules for long-form YouTube

How this editor turns a raw recording of a speaker into a long-form video in the Vox look. Docs 01–15 hold the look
(measured on Vox's own videos); this doc holds the **editing defaults of this tool**. They are starting points chosen
for this format, not measurements: change them per channel, and write down what you change (§8).

The pipeline and the file formats are doc 14; the agent playbook is `.agents/skills/talking-head-edit/SKILL.md`.

## 1 · The shape of a talking-head video

The speaker carries the video. Graphics serve what they say; they never compete with it.

| Rule | Default | Why |
|---|---|---|
| Speaker on screen | **55–80 %** of the running time (the validator prints it) | the viewer subscribed to a person; full-frame cutaways are punctuation |
| Something changes on screen | about every **5–10 s**: a cutaway, an overlay, a framing change, or a jump cut's punch-in | a static frame for 30 s loses viewers; a change every second is a different genre |
| Cutaway length | **2–8 s** typical; up to 20 s for a sequence (footage, a map route); longer → split it or bring the speaker back | the voice continues, so the viewer needs the face back to stay with the argument |
| Overlay length | **3–6 s**; a list stays until its last point has been said, plus 1 s | long enough to read twice |
| Opening | a cutaway or overlay inside the **first 10 s** | the hook is said *and* shown |
| End | an `EndCard` after the last word (`{"seg": "$end"}` + 0.2 s), `end.tailSec` 3–5 s | |

**Come back to the speaker for** opinion, direct address ("here's what I think"), jokes, the thesis, transitions between
ideas, and any line that only works with a face. **Cut away for** what can be shown: a number, a place, a person, a
document, a thing, an event, a list.

## 2 · The plan (`PLAN.md`)

Before any storyboard, write `PLAN.md` from `TIMELINE.md` (the edited transcript with timecodes). One section per
chapter of the script, one row per visual idea:

```markdown
## 2 · Why supply matters (2:14–5:40)

| At | Line (anchor ctx) | Treatment | Asset | Sound |
|---|---|---|---|---|
| 2:14 | "the number of new homes" | ChapterTag "02 · Supply" | | |
| 2:31 | "fell by half between 2006 and 2011" | cutaway DataChart bars (2 bars) | numbers: RESEARCH 3 | |
| 2:44 | "economists agree on one simple thing" | TalkingHead right + BulletList (2 items) | | paper_flick on item 1 |
| 3:10 | "zoning rules in" | cutaway DocumentHighlight | a public-domain zoning ordinance | |
```

- Plan every chapter before building any: the plan shows the pacing (§1) at a glance.
- **The user approves the plan** (or the chapters they care about) before the storyboard is written. For a 20-minute
  video, that is 40–120 rows.
- The plan names facts only from the script or `RESEARCH.md` (§7).

## 3 · Which treatment for which line

| The line… | Treatment (recipe) | Notes |
|---|---|---|
| names a number that matters | `KeywordPop` (overlay) for one number; `DataChart` counter or bars (cutaway) for a comparison; `PaperStat` / `StampedStat` (scrapbook look) | the number on screen is the number said, with its unit |
| stresses one word or idea | `KeywordPop` `style: "kinetic"` on the stressed syllable (kind `pop`), or `KeywordCut` (cutaway) with a photo | at most one or two a minute: emphasis wears out |
| lists points | `TalkingHead` `framing: right` (or left) + `BulletList` on the free side, each item on the word that names it (kind `text`) | ≤ 5 items, ≤ 4 words each |
| introduces a person | `PhotoPop` with `caption` (their name) while the speaker continues; `NameCardInterview` for a guest's clip | portraits: public domain, CC0 or the user's own |
| introduces the speaker or a guest on camera | `LowerThird` overlay, kind `lowerThird`, 4–6 s, on their first appearance | once per video per person |
| names a place or a route | `MapRoute` (cutaway) | maps from the catalog or `tools/library/make_maps.py` |
| quotes a document, law, study or article | `DocumentHighlight` (cutaway) with the quoted words highlighted, `source` line | the page must be public domain or the user's; otherwise `QuoteCard` |
| quotes a person | `QuoteCard` (cutaway) with attribution | the exact words, sourced |
| tells a historical event | `ColdOpenYear`, `PhotoCollageUnfold`, `MontageCrane` or `FootageClip` (public-domain footage) | |
| explains a mechanism (sent, split, routed, looked up, lost, re-sent, reassembled) | `NetworkDiagram` (cutaway): nodes, cables, numbered packets, each step on its word (`examples/blocks/network-diagram.md`) | one step per scene, 5–14 s; reserved example names and addresses |
| shows something that moves | `FootageClip` (cutaway), or an inserted clip in `edit.json` when its own sound matters | sound off under the speaker unless `audio: true` |
| starts a chapter | `ChapterTag` overlay (4–8 s), or a `GiantWordCard` / `ChapterCard` cutaway with a chapter joint (`transitionIn: {kind: "cut", hole}`) for the big turns | chapters also become YouTube chapters (`tools/edit/description.py`) |
| makes the key claim | `TalkingHead` `framing: push` (a slow push-in) on the speaker | no graphic: the face sells it |
| refers to something visible ("this chart", "look at this") | a cutaway or `PhotoPop` that shows exactly that, starting on the word | |
| is a joke, an aside, direct address | the speaker, `framing: punch` if it needs a beat | |

Doc 13's claim → recipe table and the block pages in `examples/blocks/` (preview GIF, wireframe, props) cover each
cutaway recipe in more detail. In a block page, the "Script" notes describe the kind of line that suits it.

## 4 · Cuts

- **Jump cuts are fine** in this format: the rough cut makes many. With `aroll.jumpCuts: "alternate"` each one switches
  between the full frame and a punch-in on the face (`aroll.punch`, 1.15 by default; 1.1–1.25 reads as intentional,
  more loses resolution on 1080p footage). Set `aroll.face` once per shoot from a still.
- **Cover a bad join with a cutaway.** When a jump cut is jarring (the speaker moved a lot, the light changed), start a
  cutaway or an overlay on it. Put the cutaway's start *on* the jump cut or 4+ frames away: 1–3 frames between them
  flash the speaker (the validator warns).
- Cutaways start on the **first word of the phrase** they illustrate (the `talking` profile's default `phrase` kind:
  3 frames before the onset @25). Use kind `cut` to land on a keyword inside the phrase.
- Cutaways end on the **end of the phrase** (`edge: "end"`, a few frames of `offset`), so the speaker returns between
  thoughts, not mid-word.
- **Transitions:** hard cuts by default. `blurThrough` or `paperSlide` (scrapbook look) for a change of subject;
  `glitchCut` into the end card; a chapter joint for a new act. Not every cut: one designed transition per minute or so.
- **Never fix a retake with graphics.** If the rough cut kept the wrong take, change `edit.json`
  (`EDIT_REPORT.md` lists every take it dropped, with source times).

## 5 · Sound

| Element | Default | |
|---|---|---|
| Voice | normalised to **−16 LUFS**, true peak −1.5 dB (`project.json` `audio`), 70 Hz high-pass | `audio.denoise: true` for a noisy room (light FFT denoise); `audio.channel` picks one channel of a stereo recorder (`left` / `right`) when the other is a backup mic |
| Music bed | −16 dB under the voice and **ridden** (ducked further while the speaker talks) | one bed per chapter at most; let it breathe in the gaps (a chapter joint, the end card) |
| SFX | about **3 per minute**: on graphic entrances and designed transitions, not on every overlay | kit sounds (`whoosh`, `paper_flick`, `stamp_thud`, …) are CC0; peak on the anchor |
| Inserted clips | their own sound at the level set by `gainDb` in `edit.json`; the bed drops to −20 dB under them | |
| Footage cutaways | silent under the speaker; `audio: true` for a moment of real sound (−12 dB) | |

## 6 · The look

- `voxEarworm` is the default: black collage ground, torn B/W prints, condensed caps, periwinkle accent. The speaker
  stays in native colour and without film grain (`aroll.finish: "none"`); cutaways get the look's finish.
- `voxScrapbook` suits science and "how it works" channels (doc 15). Its six recipes plus the overlays work with it.
- `voxLight` (today's Vox explainer) is only partly covered: most cutaway recipes still draw Earworm content on it.
- One look per channel. The look is what makes a series recognisable.
- **Palettes (Earworm):** one accent per video, chosen by topic in `PLAN.md` and set as the storyboard's `palette`.
  Only the accent family changes (key words, data, rings, packets, cables, glow); the black ground, B/W prints,
  charcoal strips and condensed caps stay. `periwinkle` is the one measured on Vox; the others are derived from it in
  OKLCH with the same lightness steps (`src/tokens/palettes.ts`).

  | `palette` | accent | for | broken / lost things |
  |---|---|---|---|
  | `periwinkle` (default) | #6B74DE | technology, the internet, how things work | data red |
  | `merah` | #E54D45 | history, politics, national stories | white X on a grey line |
  | `oranye` | #EA7028 | economy, energy, industry, prices | white X on a grey line |
  | `kunyit` | #EBAA2D | culture, food, archives, old history | data red |
  | `hijau` | #4AB962 | environment, farming, nature | white X on a grey line |
  | `toska` | #0BBDB3 | science, health, the sea | data red |
  | `jambu` | #DD5F9D | society, people, psychology, pop culture | white X on a grey line |

  Every accent passes 4.5:1 on the black ground and none passes 3:1 on a light wall behind the speaker, so kinetic
  `KeywordPop` words sit on a charcoal plate. Merah is the data red itself; oranye, jambu and hijau sit too near it for
  colour-blind viewers, hence the white X. On the white-paper ground the ink carries text and the accent is a
  highlighter: kunyit, toska and hijau are under 2.4:1 there. Kunyit takes over the end-card underline from the lemon.
- **Ground:** `"ground": "paper"` puts every cutaway on Earworm's white paper (#F6F6F6) instead of the black collage.
  What was drawn light on the ground (icons, ground labels, the white paper tags of a network diagram, source lines)
  turns to near-black ink; the palette's accent family darkens to at least 3.6:1 on the paper (same hue, same steps:
  toska #0BBDB3 becomes #049089); a white-X alert becomes an ink X; prints get a soft contact shadow; maps print light.
  Strips, tapes, the end card and everything over the camera keep their colours. Giant-word cards follow the ground.
- **No Vox branding:** never Vox's logo, wordmark, bug or series titles (`NOTICE.md`). The end card and any ident use the
  channel's own name.

## 7 · Facts on screen

- A graphic states only what the speaker says, or what the script's sources (`RESEARCH.md`) support. Never invent a
  number, a date, a quote or a name to fill a graphic.
- A number, quote or claim shown on screen gets a source: a `source` line (`DocumentHighlight`, `PaperStat`), a
  corner tag, or the description.
- When the speaker misspoke (a wrong figure), flag it to the user; do not "fix" it silently on screen.
- No news-agency photos. Every asset has a line in `CREDITS.md` (catalog files are credited in the catalog); CC BY lines
  go in the description (`tools/edit/description.py`).

## 8 · Making it your channel's style

Change the defaults where they live, so every video gets them:
- cut: `tools/edit/common.py` `DEFAULT_PROJECT["cut"]` (or one project's `project.json`);
- sound: `DEFAULT_PROJECT["audio"]`, and the `talking` profile in `src/audio/profiles.ts` (bed level, SFX budget);
- punch-in and face: `AROLL_DEFAULTS` in `src/studio/aroll.tsx`;
- the overlay designs: `src/recipes/overlay/overlays.tsx`;
- this doc's §1 targets: the validator's warnings in `tools/edit/validate.py`.

Record each decision here, under a "Channel decisions" heading, with the date and the reason.
