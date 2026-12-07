# src/studio: the edit engine

Renders a whole talking-head video from DATA: `video-projects/<slug>/edit.json` (the cut) + `storyboard.json` (cutaways,
overlays, sound) → `tools/edit/publish.py` → `public/projects/<slug>/` → composition `Edit`.

```
tools/py tools/edit/validate.py <slug>          # anchors, cut, assets + credits, cut spacing, text time, SFX budget
tools/py tools/edit/publish.py <slug> [--draft] # conform the A-roll (picture + sound), cues, storyboard, assets
tools/py tools/edit/render.py <slug> --still 12.5 | --sheet | --draft | --range a-b | (final)
```

| File | Role |
|---|---|
| `types.ts` | the storyboard v2 types (`Storyboard`, `Scene`, `Overlay`, `Anchor`, `ARollStyle`, `Framing`, `Transition`, `MusicTrack`, …) |
| `storyboard.schema.json` | JSON Schema of the same (used by the validator; add `"$schema"` in a storyboard for editor completion) |
| `aroll.tsx` | the A-roll: `aroll.json` types, jump-cut detection (`markJumpCuts`), `ARollProvider`, `ARollPicture` (one muted `OffthreadVideo` at the timeline frame; punch-ins about the face; side-panel framings), `ARollAudio` |
| `resolve.ts` | anchors → frames (`{word, ctx, nth}` in the edited A-roll's cues + the profile's offset per event kind; `{seg}`, `{after}`, `{sec}`, `{end}`), implicit `TalkingHead` scenes in the gaps, overlays, music beds and holes, SFX peaks, asset paths: `resolveStoryboard()` |
| `Timeline.tsx` | the scenes on their cut frames; sound-locked transitions around the cuts; `FilmFinish` on cutaways; `OverlayLayer` |
| `StoryAudio.tsx` | `ARollAudio` + `MusicBed` (ridden under the speaker) + `SongExcerpt` + `SfxAtPeak` + footage sound |
| `EditVideo.tsx` | the composition; `calculateEditMetadata` loads the storyboard, cues and `aroll.json`, resolves everything, checks assets, sets duration (A-roll + `end.tailSec`) and fps. Props: `project`, `preview: true` (drafts: no grain, weave, dust or pulse; never for delivery) |

Rules: frames never appear in a storyboard (spoken words + offsets, segment ids, scene ids; seconds only where nobody
speaks). The Python mirror of the resolver (`tools/edit/storyboard.py`) must stay in step with `resolve.ts`: change both.
Recipes live in `src/recipes/` (cutaways), `src/recipes/scrapbook/` and `src/recipes/overlay/`, built only from kit devices.
Full schema, recipe props and events, and the workflow: `docs/style-guide/14-production-pipeline.md`; editing rules: doc 16.
