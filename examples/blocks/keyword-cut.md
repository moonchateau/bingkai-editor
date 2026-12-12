---
block: keyword-cut
title: Keyword over a photo
section: Context
recipe: KeywordCut
summary: One word slams onto a torn photo exactly on the spoken word, with a small line under it.
example: example-time-zones#noon
preview_sec: 3.5
---

# Keyword over a photo

![Keyword over a photo](keyword-cut.gif)

One word slams onto a torn photo exactly on the spoken word, with a small line under it.

**Use it for:** any line that turns on one word. **Section:** Context. **Recipe:** `KeywordCut` (props and events: [doc 14 §3](../../docs/style-guide/14-production-pipeline.md)).

## Wireframe

The layout at a glance (what the agent shows in a question's preview before anything is rendered):

```text
+--------------------------------------+
| .---------------.                    |
| |               |      NOON          |
| |  torn photo   |   (slams on the    |
| |               |    spoken word)    |
| '---------------'   NEW YORK . PHILA |
|                                      |
+--------------------------------------+
```

## Prompt

Fill in the `{…}` parts and add the line to your edit notes, tied to the spoken line it belongs on ("on 'rents doubled':
[block: …] …"), or send it on its own for a project you already have.

```text
[block: keyword-cut] The word {WORD} pops over a photo of {SUBJECT}, with "{SMALL LINE}" under it.
```

## The prompt behind the preview

```text
[block: keyword-cut] The word NOON pops over a busy street photo from about 1900, with "NEW YORK · PHILADELPHIA" under it.
```

The narration it was built on (the upstream example `example-time-zones`):

> Noon came when the sun stood highest, so noon in New York was not noon in Philadelphia.

## What the agent builds

Scene `noon` of the upstream example `example-time-zones`, as the agent wrote it. In an edit it is a cutaway in `scenes`: it starts
on a spoken word of the edited A-roll (unique `ctx` anchors: `tools/edit/anchor.py`) and the speaker returns when it
ends (`end`, or the next scene's start):

<!-- scene-json -->
```json
{
 "id": "noon",
 "recipe": "KeywordCut",
 "start": {
  "word": "Noon"
 },
 "props": {
  "src": "kit:assets/library/photos/cities/photo-mulberry-street-nyc-1900.jpg",
  "word": "NOON",
  "sub": "NEW YORK · PHILADELPHIA",
  "side": "left"
 },
 "events": [
  {
   "id": "pop",
   "at": {
    "word": "Noon",
    "kind": "pop"
   }
  },
  {
   "id": "sub",
   "at": {
    "word": "Philadelphia",
    "kind": "object"
   }
  }
 ],
 "note": "slot=context claim=fact (RESEARCH 1)"
}
```
<!-- /scene-json -->

## Agent notes

How the agent turns `[block: keyword-cut]` into a scene (the `talking-head-edit` skill reads this section):

- **Script** (upstream: narration written for the scene; in an edit the script is yours, so read this as which kind of line suits the block): stress the keyword (`*Noon*`); start the scene on the sentence's first word.
- **Storyboard:** `src`, `word` (caps, ≤ 10 letters reads best), `sub`, `side: left|right` (the side away from the photo's subject). Events `pop` on the keyword (kind `pop`) and `sub` on the word the small line names (kind `object`).
- **Assets:** a photo with an empty side for the word (`--kind photos`).
