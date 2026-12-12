---
block: data-bars
title: Bar chart
section: Evidence: a comparison
recipe: DataChart
summary: Bars grow to their values on the spoken number, each labelled.
example: example-world-time#vote
preview_sec: 2.3
---

# Bar chart

![Bar chart](data-bars.gif)

Bars grow to their values on the spoken number, each labelled.

**Use it for:** two to five numbers side by side. **Section:** Evidence: a comparison. **Recipe:** `DataChart` (props and events: [doc 14 §3](../../docs/style-guide/14-production-pipeline.md)).

## Wireframe

The layout at a glance (what the agent shows in a question's preview before anything is rendered):

```text
+--------------------------------------+
|       THE GREENWICH VOTE . 1884      |
|        22                            |
|      ######                          |
|      ######      1         2         |
|      ######   ######    ######       |
|       FOR    AGAINST  ABSTAINED      |
+--------------------------------------+
```

## Prompt

Fill in the `{…}` parts and add the line to your edit notes, tied to the spoken line it belongs on ("on 'rents doubled':
[block: …] …"), or send it on its own for a project you already have.

```text
[block: data-bars] Bars for {A: N, B: M, …} titled "{LABEL}".
```

## The prompt behind the preview

```text
[block: data-bars] Bars for the vote: for 22, against 1, abstained 2, titled "THE GREENWICH VOTE · 1884".
```

The narration it was built on (the upstream example `example-world-time`):

> Greenwich won the vote: twenty-two to one, with two abstaining.

## What the agent builds

Scene `vote` of the upstream example `example-world-time`, as the agent wrote it. In an edit it is a cutaway in `scenes`: it starts
on a spoken word of the edited A-roll (unique `ctx` anchors: `tools/edit/anchor.py`) and the speaker returns when it
ends (`end`, or the next scene's start):

<!-- scene-json -->
```json
{
 "id": "vote",
 "recipe": "DataChart",
 "start": {
  "word": "Greenwich"
 },
 "props": {
  "mode": "bars",
  "label": "THE GREENWICH VOTE · 1884",
  "bars": [
   {
    "label": "FOR",
    "value": 22,
    "display": "22"
   },
   {
    "label": "AGAINST",
    "value": 1,
    "display": "1"
   },
   {
    "label": "ABSTAINED",
    "value": 2,
    "display": "2"
   }
  ]
 },
 "events": [
  {
   "id": "count",
   "at": {
    "word": "twenty-two",
    "kind": "object"
   }
  }
 ],
 "note": "block data-bars; slot=payoff claim=number (RESEARCH 7)"
}
```
<!-- /scene-json -->

## Agent notes

How the agent turns `[block: data-bars]` into a scene (the `talking-head-edit` skill reads this section):

- **Storyboard:** `mode: "bars"`, `label`, `bars[{label, value, display}]` (2–5). Event `count` on the first spoken number (kind `object`).
- **Facts:** every value comes from `RESEARCH.md`.
