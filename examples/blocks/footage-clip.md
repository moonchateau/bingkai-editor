---
block: footage-clip
title: Archival footage
section: The turn / today / B-roll
recipe: FootageClip
summary: A public-domain film clip, full frame in its own colour, with a corner source tag and a date tag.
example: example-world-time#today
preview_from: 1.0
preview_sec: 3.5
---

# Archival footage

![Archival footage](footage-clip.gif)

A public-domain film clip, full frame in its own colour, with a corner source tag and a date tag.

**Use it for:** moving pictures: a turn to the present, a place, an event on film. **Section:** The turn / today / B-roll. **Recipe:** `FootageClip` (props and events: [doc 14 §3](../../docs/style-guide/14-production-pipeline.md)).

## Wireframe

The layout at a glance (what the agent shows in a question's preview before anything is rendered):

```text
+--------------------------------------+
| [NASA]                               |
|  TODAY                               |
|      ~~~ moving footage, full ~~~    |
|      ~~~ frame, its own colour ~~~   |
|                                      |
|                                      |
+--------------------------------------+
```

## Prompt

Fill in the `{…}` parts and add the line to your edit notes, tied to the spoken line it belongs on ("on 'rents doubled':
[block: …] …"), or send it on its own for a project you already have.

```text
[block: footage-clip] Cut to footage of {SUBJECT} ({SOURCE}){, silent | with its own sound}, with a "{DATE}" tag.
```

## The prompt behind the preview

```text
[block: footage-clip] Cut to NASA footage of Earth from the space station, silent, with a "TODAY" date tag.
```

The narration it was built on (the upstream example `example-world-time`):

> The conference itself never created time zones. Today, the world's zones are set as offsets from Coordinated Universal Time.

## What the agent builds

Scene `today` of the upstream example `example-world-time`, as the agent wrote it. In an edit it is a cutaway in `scenes`: it starts
on a spoken word of the edited A-roll (unique `ctx` anchors: `tools/edit/anchor.py`) and the speaker returns when it
ends (`end`, or the next scene's start):

<!-- scene-json -->
```json
{
 "id": "today",
 "recipe": "FootageClip",
 "start": {
  "word": "conference",
  "offset": -6
 },
 "props": {
  "src": "kit:assets/library/footage/space/film-earth-from-iss-clouds.mp4",
  "startFromSec": 1,
  "audio": false,
  "tag": "NASA",
  "dateTag": {
   "text": "TODAY"
  }
 },
 "events": [
  {
   "id": "date",
   "at": {
    "word": "Today",
    "kind": "text"
   }
  }
 ],
 "note": "block footage-clip; slot=turn claim=fact (RESEARCH 8, 9)"
}
```
<!-- /scene-json -->

## Agent notes

How the agent turns `[block: footage-clip]` into a scene (the `talking-head-edit` skill reads this section):

- **Assets:** `search.py <subject> --kind footage` (NASA, Prelinger PDM, NARA); every clip needs a `CREDITS.md` line.
- **Storyboard:** `src`, `startFromSec`, `audio: false` for B-roll (with sound: `audioDb`, `audioLeadF` for a J-cut, `bed: duck|out`), `tag` (the source, top-left), `dateTag{text}` with event `date` on its word (kind `text`).
