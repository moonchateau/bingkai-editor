---
block: end-card
title: End card
section: Ending
recipe: EndCard
summary: Our series name glitches in with a tagline; the video ends on it.
example: example-time-zones#end
preview_sec: 3.5
---

# End card

![End card](end-card.gif)

Our series name glitches in with a tagline; the video ends on it.

**Use it for:** the last 3–4 seconds. **Section:** Ending. **Recipe:** `EndCard` (props and events: [doc 14 §3](../../docs/style-guide/14-production-pipeline.md)).

## Wireframe

The layout at a glance (what the agent shows in a question's preview before anything is rendered):

```text
+--------------------------------------+
|                                      |
|                                      |
|            T I M E   D E S K         |
|             A KIT EXAMPLE            |
|                 ----                 |
|                                      |
+--------------------------------------+
```

## Prompt

Fill in the `{…}` parts and add the line to your edit notes, tied to the spoken line it belongs on ("on 'rents doubled':
[block: …] …"), or send it on its own for a project you already have.

```text
[block: end-card] End on our series name "{SERIES}" with the tagline "{TAGLINE}".
```

## The prompt behind the preview

```text
[block: end-card] End on our series name "TIME DESK" with the tagline "A KIT EXAMPLE".
```

The narration it was built on (the upstream example `example-time-zones`):

> (none: the card follows the last line, "Congress only made the zones law in nineteen eighteen.")

## What the agent builds

Scene `end` of the upstream example `example-time-zones`, as the agent wrote it. In an edit it is a cutaway in `scenes`: it starts
on a spoken word of the edited A-roll (unique `ctx` anchors: `tools/edit/anchor.py`) and the speaker returns when it
ends (`end`, or the next scene's start):

<!-- scene-json -->
```json
{
 "id": "end",
 "recipe": "EndCard",
 "start": {
  "word": "eighteen",
  "nth": 3,
  "edge": "end",
  "offset": 20
 },
 "transitionIn": {
  "kind": "glitchCut"
 },
 "props": {
  "title": "TIME DESK",
  "tagline": "A KIT EXAMPLE"
 }
}
```
<!-- /scene-json -->

## Agent notes

How the agent turns `[block: end-card]` into a scene (the `talking-head-edit` skill reads this section):

- **Storyboard:** `title`, `tagline`; `transitionIn: {"kind": "glitchCut"}`; the storyboard's `end: {"scene": "end", "tailSec": 3–3.5}`. Start it about 20 f after the last word (`edge: "end"`).
- **Never** a real channel's mark or wordmark: always the user's own series name (`NOTICE.md`).
- Credits pages instead: `mode: "credits"` (drawn for the `voxLight` look).
