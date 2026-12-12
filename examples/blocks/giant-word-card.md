---
block: giant-word-card
title: Giant word or number
section: The number / the claim
recipe: GiantWordCard
summary: A word or number fills the frame, with an optional small torn photo tucked beside it.
example: example-time-zones#railroads
preview_sec: 3.5
---

# Giant word or number

![Giant word or number](giant-word-card.gif)

A word or number fills the frame, with an optional small torn photo tucked beside it.

**Use it for:** the line that carries the key number or claim. **Section:** The number / the claim. **Recipe:** `GiantWordCard` (props and events: [doc 14 §3](../../docs/style-guide/14-production-pipeline.md)).

## Wireframe

The layout at a glance (what the agent shows in a question's preview before anything is rendered):

```text
+--------------------------------------+
|                                      |
|      ##   ####   T I M E S           |
|      56          (fills the frame)   |
|                          .-------.   |
|                          | photo |   |
|                          '-------'   |
+--------------------------------------+
```

## Prompt

Fill in the `{…}` parts and add the line to your edit notes, tied to the spoken line it belongs on ("on 'rents doubled':
[block: …] …"), or send it on its own for a project you already have.

```text
[block: giant-word-card] Fill the screen with "{TEXT}"{, with a small photo of SUBJECT}.
```

## The prompt behind the preview

```text
[block: giant-word-card] Fill the screen with "56 TIMES", with a small locomotive photo.
```

The narration it was built on (the upstream example `example-time-zones`):

> For the railroads, that was a problem: by one count, they ran on fifty-six different times.

## What the agent builds

Scene `railroads` of the upstream example `example-time-zones`, as the agent wrote it. In an edit it is a cutaway in `scenes`: it starts
on a spoken word of the edited A-roll (unique `ctx` anchors: `tools/edit/anchor.py`) and the speaker returns when it
ends (`end`, or the next scene's start):

<!-- scene-json -->
```json
{
 "id": "railroads",
 "recipe": "GiantWordCard",
 "start": {
  "word": "For"
 },
 "props": {
  "text": "56 TIMES",
  "ground": "white",
  "photo": "kit:assets/library/photos/transport/photo-steam-locomotive-side-1901.jpg",
  "photoBox": {
   "x": 1180,
   "y": 660,
   "w": 560,
   "h": 182,
   "rotate": 2
  }
 },
 "events": [
  {
   "id": "photo",
   "at": {
    "word": "railroads",
    "kind": "object"
   }
  }
 ],
 "note": "slot=question claim=number (RESEARCH 2)"
}
```
<!-- /scene-json -->

## Agent notes

How the agent turns `[block: giant-word-card]` into a scene (the `talking-head-edit` skill reads this section):

- **Script** (upstream: narration written for the scene; in an edit the script is yours, so read this as which kind of line suits the block): spell the number as spoken; the number itself must be in `RESEARCH.md` (keep qualifiers such as "by one count").
- **Storyboard:** `text` (1–2 words or a number), `ground: white|black`, optional `photo` + `photoBox` (design px) that never covers the letters. Event `photo` on the noun it shows (kind `object`).
- **Check:** a still with the photo in: every letter readable.
