---
block: network-diagram
title: Network diagram
section: How it works: a mechanism
recipe: NetworkDiagram
summary: Devices, routers and servers pop in, cables draw on, numbered paper packets travel, split, reroute and reassemble, each step on its word.
---

# Network diagram

A how-it-works diagram in the Earworm look: paper-cut nodes on the black collage ground, periwinkle-indigo "cables",
numbered paper packets. Every step lands on the word that says it. A kit extension for explainer episodes: it was not
measured on a reference video (doc 16 §8).

**Use it for:** a line that describes a mechanism: something is sent, split, routed, looked up, lost, re-sent or put
back together. **Section:** How it works. **Recipe:** `NetworkDiagram`.

## Wireframe

```text
+--------------------------------------------------+
|  [1][2][3]                .--(R)--.               |
|  [=SERVER=]--------(R)---<         >---[ SCREEN ] |
|  KOMPUTER LAIN            '--(R)--'    [1][2][_]  |
|                          DASAR LAUT     LAYARMU   |
+--------------------------------------------------+
```

## Prompt

```text
[block: network-diagram] Show {WHAT TRAVELS} going from {A} to {B} through {ROUTERS / NETWORKS}; on "{WORD}" {STEP}.
```

## Props

Every time is a frame relative to the scene start, or an anchor (`{word, ctx, kind?, offset?}`) in any key named `at`,
`until` or ending in `At` / `Until`. Positions are design px (1920×1080).

| Prop | What |
|---|---|
| `nodes[]` | `{id, x, y, kind: device\|phone\|server\|router\|screen\|dot, label?, labelAbove?, at?, litAt?, scale?, w?, h?}`; `litAt` draws a hand ring round the node (and its label) |
| `links[]` | `{from, to, at?, bend?, dashed?, label?, breakAt?}`; `breakAt` turns the cable red with an X (congested or broken) |
| `groups[]` | `{label, x, y, w, h, at?}`: a network, a charcoal torn patch behind its nodes |
| `packets[]` | `{path: [node ids], at?, until? \| dur?, num? \| text?, color: white\|accent\|grey\|red, start?, fromPiece?, to?, slot?, keep?, holdUntil?, ringAt?}`; `fromPiece` starts at a piece of the strip, `to` ends at a point (a lost packet), `slot` lands in the tray |
| `flows[]` | `{path, at, every, count, until?, color, numbered?, first?, text?}`: a stream of packets |
| `strip` | `{x, y, w, h?, pieces, text?, at?, cutAt, numbered?, hideAt?, hideStagger?}`: one message cut into packets |
| `tray` | `{x, y (centre), n, label?, at?, sortAt?, mergeAt?, text?}`: arrival slots; `sortAt` puts packets in number order ("?" in a missing slot); `mergeAt` joins them into one strip |
| `mesh` | `{n, box, at, stagger, pulse, seed}`: a large anonymous mesh (decorative, not data) |
| `camera[]` | `{at, dur?, x, y, scale}` keys: push in or pull out |
| `notes[]` | `{text, x, y, at, until?, sub?, accent?}`: a caps label strip (left/top at x, y) |
| `title` | caps line at the top |

## What the agent builds

Scene `nd-dns` of the first project (a name goes in, a number comes back):

<!-- scene-json -->
```json
{
 "id": "nd-dns",
 "recipe": "NetworkDiagram",
 "start": {"word": "Perangkatmu", "ctx": "Perangkatmu bertanya nama ini", "kind": "phrase"},
 "end": {"word": "angka", "ctx": "jawaban berupa angka", "edge": "end", "offset": 10},
 "props": {
  "nodes": [{"id": "me", "kind": "device", "x": 400, "y": 560, "label": "PERANGKATMU"},
            {"id": "dns", "kind": "server", "x": 1520, "y": 560, "label": "DNS"}],
  "links": [{"from": "me", "to": "dns", "at": 6}],
  "packets": [
   {"path": ["me", "dns"], "text": "EXAMPLE.COM ?", "at": 10, "until": {"word": "alamatnya", "ctx": "nama ini alamatnya", "kind": "object"}},
   {"path": ["dns", "me"], "text": "192.0.2.1", "color": "accent", "at": {"word": "angka", "ctx": "jawaban berupa angka", "offset": -30}, "keep": true}
  ]
 }
}
```
<!-- /scene-json -->

## Agent notes

- **One idea per scene.** A diagram explains one step (split, route, look up, reorder); 5–14 s. Bring the speaker back
  between steps; the recap at the end of a video may replay the whole route.
- **Time every step on its word**: the cut on "dipotong", the red link on "rusak", the sort on "menyusun". Use `offset`
  on one anchor to stagger packets.
- **Labels in the video's language**, caps, ≤ 3 words. Numbers on tags are sequence numbers, not data.
- **Example names and addresses**: use the reserved ones (`example.com`, RFC 2606; `192.0.2.x`, RFC 5737), never a
  real person's or company's address.
- The mesh is decorative: do not present its dots as real networks or locations.
- A long project keeps its diagram layouts in a small script (`video-projects/<slug>/build_nd.py`) that writes the
  scenes into `storyboard.json`: easier to adjust than hand-edited JSON.
