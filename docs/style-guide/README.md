# Vox-style motion graphics — instruction system

This guide tells you (a person or an AI agent) **exactly** how graphics in the Vox look are built in code. In this
editor they go on top of a talking-head video: cutaways that replace the speaker for a while, and overlays drawn over
them. The numbers in docs 01–15 were measured frame by frame on reference videos by the upstream project
([vox-style-animation](https://github.com/ilomon10/vox-style-animation)); its evidence folder (`analysis/`, per-video
reports, frame citations, a cross-series coverage study of six official Vox videos) stays there and is cited as
`analysis/…` in these docs and in code comments. Doc 16 holds this editor's own rules for talking-head videos.

- Tokens: `src/tokens/*`. Colours, easing curves, durations, fonts, type roles and finish presets are all code here, and this guide quotes them.
- Components: `src/effects`, `src/collage`, `src/motion`, `src/transitions`, `src/type`, `src/explainer`, `src/audio`, `src/earworm` and `src/scrapbook`.
- The edit: `src/studio` (A-roll, storyboard engine) and `src/recipes` (cutaway recipes and overlays, listed in doc 14 §3.3 and §4).

**Editing a video?** Give the agent the raw recording and the script. It follows the `talking-head-edit` skill
(`.agents/skills/talking-head-edit/SKILL.md`):
1. rough cut: retakes, stutters, off-script talk and long pauses removed; you approve the cut;
2. a visual plan from the edited transcript ([16](16-talking-head.md)); you approve it;
3. licensed assets, music and SFX ([09](09-assets.md));
4. storyboard, drafts and QA, final render ([14](14-production-pipeline.md)).

## The seven looks

| Style id | Reference | One-line description | Ground | Accent | fps |
|---|---|---|---|---|---|
| `voxLight` | Vox main channel 2020–26 (Electoral College, clean energy, creatine) | **today's Vox explainer**: flat light-grey paper, charts and documents with a lemon highlighter, native-colour footage, sentence-case serif and heavy grotesque type, no film finish | light paper `#EAEAEA` | lemon `#FBFF0B` | 24 (on ones; 12–15 in some videos) |
| `paperDesk` | Porsche documentary (Behance), 196 s | warm scrapbook on a desk: taped prints, yellow highlighter boxes, serif dates, RGB-split | cream paper `#F9EFE6` | lemon `#F2E600` | 30 (graphics 12) |
| `darkCollage` | Dracula collage (Behance), 56 s | B&W engraving cut-outs on scratched black card, theatrical tableaux, film weave | black card `#2B2B2B` | crimson `#8A0315` | 24 (graphics 12) |
| `voxExplainer` | Vox "Epigenetics" excerpt, 51 s | a researcher's desk from above: dotted notebook paper, prints, tape labels, sticky notes, pencil annotations | dotted paper `#D6D3D3` | sticky yellow `#F3DA44` | 24 (on twos) |
| `voxEditorial` | "The Highlight by Vox", 16 s | a single newspaper sheet: big serif title, mustard dry-brush highlighter, clippings | crumpled paper `#B3ACA0` | mustard `#BB923A` | 24 (on ones, long holds) |
| `voxScrapbook` | a Vox brand-studio explainer on the brain and travel, 256 s **with sound** | **the scientific scrapbook**: watercolour paper in one colour per chapter, torn scraps and title strips, engravings multiplied onto the paper, specimen plates with "fig." labels and a magnifier, sheets that slide in from a corner | watercolour paper `#EFEFEF` (pink, mint, blue, coral per chapter) | none (pastel data marks) | 24 (graphics 12) |
| `voxEarworm` | Vox *Earworm* "Quiet Storm", 154 s **with sound** | the *Earworm* series look: near-black collage of B&W cut-outs with torn white borders, condensed caps, karaoke captions, audio visualizers, every cut timed to the voice and music | black paper `#0A0A0A` | periwinkle `#6B74DE` | 25 (graphics 12) |

**Choosing one**
- History, biography or brand story with archival photos → `paperDesk`.
- Dark, gothic or crime topics, folklore, theatre → `darkCollage`.
- Science or policy explainers with diagrams, data and evidence → `voxExplainer`.
- A title sequence, a newsletter or an article read-along → `voxEditorial`.
- Politics, science, data or policy explainers in today's Vox look, or a viewer's question → `voxLight` (it gets the `standard` sync profile: doc 11 §10).
- Science stories told as a sequence of studies, or anything chaptered with diagrams of a thing's parts → `voxScrapbook` (the `scrapbook` profile; doc 15).
- Music or culture stories, anything built around archival audio → `voxEarworm`. Its sound-sync rules (the `earworm` profile) are the most tightly measured; the `standard` profile is what the other Vox series do.

Mixing is allowed per section: wrap each section in its own `<StyleProvider style=…>`.

## The core rules (measured on the reference looks)

1. **12 drawings per second.** Graphics and camera moves step at 12 fps: on twos at 24 fps, or alternating 3/2-frame holds at 30 fps. Live footage, caption fades and the film weave run on ones. → `useDrawingFrame()`
2. **Everything is a physical object lying on a surface.** That means paper, card, prints, tape, sticky notes, slips, books and maps. Nothing floats like UI.
3. **One accent colour per style.** It covers 2–8 % of the frame. Ink is never pure black and paper is never pure white.
4. **Editorial type.** Serifs for topics, titles, years and quotes. A heavy grotesque for concepts (Vox only). Handwriting or a typewriter for labels on objects. Text always sits on a carrier (box, tape, slip, page).
5. **Physical entrances, no fades.** Things drop, rise from behind a mask, slide, peel, unfurl, are drawn on or are wiped on. Opacity fades are only for captions and photos over footage.
6. **Exponential ease-out in, ease-in out, (almost) no overshoot.** 90 % of the travel happens in the first third of the duration.
7. **Hard cuts with motion wrapped around them.** Accelerate into the cut and decelerate out of it. The incoming camera is often already moving. Dissolves are rare (2 frames at most).
8. **Holds are never dead.** There is always a slow drift, a hold-boil jitter, film weave or grain.
9. **Finish everything.** Run a grade/finish pass on the composite: RGB split or lens chromatic aberration, monochrome grain, vignette or worn edges, lifted levels. → `<FilmFinish>`
10. **Pacing.** A new visual beat about every 1 s. Median shot length is 1.3 s (`paperDesk`), 1.6 s (`darkCollage`) or 2.8 s (`voxExplainer`). Beats land 0.2–0.5 s after a narration pause ends.
11. **Author once, render any size.** Author in 1920×1080 design px and render at 4K. Raster assets must be ≥ 2× their on-screen size.
12. **Deterministic.** No `Math.random()`. Seeds derive from ids and the drawing index.
13. **Cut picture to sound.** Record the voice-over first. Anchor cuts on word onsets, pops on stressed syllables, and graphics in pauses on the music's bass notes. Snap to the beat only when music plays alone, never under the voice. Pre-lap the next scene's sound 4–15 f ([11](11-audio-sync.md)).

**Where the 2019–26 Vox sample differs** (`analysis/vox-framework-coverage.md` §5). Rules 1, 7, 9 and 13 hold for the looks above but not for today's main-channel videos, which:
- animate on ones, at 12 or at 15 drawings/s;
- dissolve in 5 of 6 videos;
- use no film finish on the light look and show footage in native colour;
- lead the narrator's phrase start by 0–12 f instead of cutting on a keyword's onset.

`voxLight` and the `standard` profile (doc 11 §10) carry those values. The rest of the conflicts are listed in §5 of the coverage doc: narration share, questions in the script, the music plan and the SFX budget.

## Documents

| # | File | Covers |
|---|---|---|
| 01 | [01-style-dna.md](01-style-dna.md) | the principles, signature devices per style, do/don't |
| 02 | [02-color.md](02-color.md) | palettes (hex tokens and roles), grade, accent and photo treatment rules |
| 03 | [03-typography.md](03-typography.md) | fonts (free and commercial originals), sizes by cap height, text treatments |
| 04 | [04-layout-composition.md](04-layout-composition.md) | canvas, grids, placement, scale and rotation ranges, layering and depth |
| 05 | [05-textures-materials.md](05-textures-materials.md) | paper, grain, chromatic aberration, weave, vignette, dust, shadows, borders, tape and edges, each with a code recipe |
| 06 | [06-motion-language.md](06-motion-language.md) | drawing rate, easing tokens, durations, entrances, camera, puppetry, pacing |
| 07 | [07-transitions.md](07-transitions.md) | every transition, frame by frame, with build instructions |
| 08 | [08-scene-recipes.md](08-scene-recipes.md) | ready-made shot templates with beat timelines |
| 09 | [09-assets.md](09-assets.md) | sourcing CC0/public-domain imagery, the cut-out pipeline, licensing |
| 10 | [10-remotion-implementation.md](10-remotion-implementation.md) | architecture, component API, rendering at 1080p/4K, QA tooling |
| 11 | [11-audio-sync.md](11-audio-sync.md) | **audio–visual sync**: word/stress/pause/beat anchors with measured frame offsets, captions and lyrics, music editing and mix, SFX, audio-reactive graphics, workflow |
| 12 | [12-vox-earworm.md](12-vox-earworm.md) | the `voxEarworm` look: colour, type, layout, motion, transitions with sound, recipes, the asset library cut from the episode |
| 13 | [13-story-to-screen.md](13-story-to-screen.md) | **script → shots** (written for narrated explainers; its claim → recipe lookup applies to any script): the Vox story arc, targets per minute, voice-over formulas, script markup, claim → recipe lookup, asset and music plans, a worked 60 s example |
| 14 | [14-production-pipeline.md](14-production-pipeline.md) | **the pipeline**: commands from raw recording to final render, `edit.json` (the cut), `storyboard.json` (word anchors, no frames), the recipes and overlays, publishing, the validator |
| 15 | [15-vox-scrapbook.md](15-vox-scrapbook.md) | the `voxScrapbook` look: devices with their measured timing, colour, type, layout, finish, sound and what is not built yet |
| 16 | [16-talking-head.md](16-talking-head.md) | **editing a talking head**: speaker share and pacing, the visual plan, which treatment for which line, cuts and jump cuts, sound levels, facts on screen, making it your channel's style |

## Quick start

```bash
bash tools/setup.sh                                # once: node packages, Python tools, the kit assets
npm run studio                                     # Remotion Studio: the Edit composition (props: {"project": "<slug>"})
tools/py tools/edit/status.py <slug>               # where a project stands, and the next command
```

Renders go through `tools/edit/render.py`, which runs `tools/remotion-locked.sh` (`npx remotion …` under a machine-wide
lock, so only one render or still runs at a time; concurrency from `tools/local.env`).

```tsx
// a minimal shot in the Vox explainer style
<StyleProvider style="voxExplainer">
  <FilmFinish>
    <DesignSpace>
      <CameraRig keys={[{ at: 0, x: 960, y: 540, scale: 1 }, { at: 20, x: 960, y: 420, scale: 1.2, ease: "push" }]}
                 drift={{ vx: 0, vy: -3, zoomPerSec: 0.02 }}>
        <Paper kind="dots" width={3000} height={2000} />
        <div style={{ position: "absolute", left: 960, top: 260, transform: "translateX(-50%)" }}>
          <TitleRise delay={6}>Genetics</TitleRise>            {/* rises from its baseline mask */}
        </div>
        <StickyNote text="EPI" x={560} y={230} rotate={-2} delay={34} />
      </CameraRig>
    </DesignSpace>
  </FilmFinish>
</StyleProvider>
```

## Building a shot no recipe covers

The storyboard engine handles timing, sound and finish for every recipe ([14](14-production-pipeline.md)). For a shot
no recipe covers, write a new recipe in `src/recipes/` (register it in `src/recipes/index.ts`) from the kit:

1. **Beats.** Split the line it illustrates into clauses; each clause is one visual beat (about 1 s, 2–3 words). Mark the beats that need emphasis: a push-in, a highlight or a ring.
2. **Objects.** Decide what object carries each beat (print, slip, tape label, card) and which transition wraps each cut (07). Start from the nearest template in 08.
3. **Assets.** Public-domain or CC0 imagery (09), cut out, with provenance, at ≥ 2× resolution.
4. **Build.** A `CameraRig` inside the recipe, the world in design px, every animation from tokens, events read with `ev(ctx, "<id>", default)`.
5. **QA.** Stills at the beats (`tools/edit/render.py <slug> --still <sec>`), the checklist in 01, consecutive frames for stepping.

## Verification

The upstream project rebuilt reference moments from the kit and public-domain assets only, and scored them against the
reference frames: palette ΔE (CIELAB, weighted by colour share) of 1.8–8.3 on all beats but one (14.2, where the photo differs) of four still-image proofs, and
word-anchored cuts and pops within ±2 frames on 77–100 % of the events of four sync proofs of the *Earworm* episode.
The proofs, their reports and the comparison tools are in the upstream repository; this editor keeps the kit they
verified.
