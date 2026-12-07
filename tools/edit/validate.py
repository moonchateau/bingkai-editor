#!/usr/bin/env python3
"""Check a talking-head edit before publishing: storyboard.json against the edited A-roll, the assets and the timing rules.

  tools/py tools/edit/validate.py <slug> [-q]

Works from edit.json + the transcripts directly (no publish needed). Exit 1 on any ERROR.
  schema     src/studio/storyboard.schema.json (needs `jsonschema`)
  edit       every edit.json segment has a positive length inside its source; inserted clips exist and are credited
  anchors    every word anchor is in the EDITED A-roll (a word the rough cut removed is not); ctx/nth resolve; scene and
             overlay ids exist; prints each resolved time as timeline timecode
  scenes     in time order, not overlapping, an `end` on each (default 5 s), 1-20 s long (a long cutaway hides the
             speaker: split it or use an overlay), cuts >= 6 f apart (3 f into a `burst` scene)
  overlays   an `end` on each (default 4 s), text on screen >= 0.6 s, inside the video
  recipes    known recipe names (scenes: RECIPES, overlays: OVERLAYS in src/recipes/index.ts) and the events they read
  assets     every `assets/..` / `audio/..` / `kit:..` file exists and has a credits entry (CREDITS.md, a sidecar json,
             or the kit's CREDITS.md / SOURCES.md); video files need a CREDITS.md line naming the file
  sound      music in < out; SFX budget per profile (talking: about 3 per minute)
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, ffprobe, load_json, load_project, project_dir, referenced_assets, rnd, tc  # noqa: E402
from storyboard import KIND, Resolver, load_timeline, prop_anchors, registry  # noqa: E402

VIDEO_EXT = {".mp4", ".webm", ".mov", ".mkv"}
TEXT_KINDS = {"text", "title", "name", "caption", "lyric", "pop"}
SPANS = {"blurThrough": (4, 14), "spinSwap": (16, 20), "dip": (35, 36), "drop": (40, 17), "glitchCut": (10, 19), "paperSlide": (0, 12)}
SFX_OF = {"blurThrough": 1, "spinSwap": 1, "dip": 1, "drop": 0, "glitchCut": 3, "paperSlide": 1}


def catalog_paths():
    p = os.path.join(ROOT, "public", "assets", "library", "catalog.json")
    out = set()
    if os.path.exists(p):
        for x in load_json(p).get("assets", []):
            out.add(x["path"])
            out.update(x.get("files", []))
    return out


def credit_ok(rel, pdir):
    base = os.path.basename(rel)
    stem = re.sub(r"(_bw|_cut)$", "", os.path.splitext(base)[0])
    if rel.startswith("kit:"):
        r = rel[4:]
        if r.startswith("audio/sfx/"):
            return True  # procedural (tools/audio/make_sfx.py)
        for dp, _, fs in os.walk(os.path.join(ROOT, "public", "assets")):
            for fn in fs:
                if fn in ("CREDITS.md", "SOURCES.md", "catalog.json", "README.md"):
                    t = open(os.path.join(dp, fn), encoding="utf-8", errors="ignore").read()
                    if base in t or stem in t:
                        return True
        return False
    cp = os.path.join(pdir, "CREDITS.md")
    txt = open(cp, encoding="utf-8", errors="ignore").read() if os.path.exists(cp) else ""
    if os.path.splitext(base)[1].lower() in VIDEO_EXT:
        return base in txt
    side = os.path.join(pdir, os.path.dirname(rel), stem + ".json")
    return base in txt or stem in txt or os.path.exists(side)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("-q", action="store_true", help="only the problems")
    a = ap.parse_args()
    proj = load_project(a.slug)
    pdir = project_dir(a.slug)
    sb = load_json(os.path.join(pdir, "storyboard.json"))
    errors, warnings = [], []
    try:
        import jsonschema
        schema = load_json(os.path.join(ROOT, "src", "studio", "storyboard.schema.json"))
        for e in sorted(jsonschema.Draft202012Validator(schema).iter_errors(sb), key=lambda e: list(e.path)):
            errors.append(f"schema: /{'/'.join(map(str, e.path))}: {e.message[:200]}")
    except ImportError:
        warnings.append("schema: jsonschema not installed, schema check skipped")
    if errors:
        for e in errors:
            print("ERROR", e)
        sys.exit(1)
    fps = sb["fps"]
    if fps != proj["fps"]:
        errors.append(f"storyboard fps {fps} != project fps {proj['fps']} (set storyboard.json fps to the camera's)")

    # ---- edit.json ----
    cues, segs, _ = load_timeline(a.slug, proj, fps)
    durations = {s["id"]: s.get("duration") for s in proj["sources"]}
    for s in segs:
        if s["kind"] == "camera":
            d = durations.get(s["src"])
            if d is None:
                errors.append(f"edit.json segment {s['i']}: unknown source {s['src']!r}")
            elif s["out"] > d + 0.05:
                errors.append(f"edit.json segment {s['i']}: out {s['out']:.2f} s is past the end of {s['src']} ({d:.2f} s)")
        else:
            p = os.path.join(pdir, s["src"])
            if not os.path.exists(p):
                errors.append(f"edit.json segment {s['i']}: clip {s['src']} not found")
            else:
                if not credit_ok(s["src"], pdir):
                    errors.append(f"edit.json clip {s['src']}: no CREDITS.md line naming the file")
                d = ffprobe(p)["duration"]
                if s["out"] > d + 0.05:
                    errors.append(f"edit.json segment {s['i']}: out {s['out']:.2f} s is past the end of {s['src']} ({d:.2f} s)")
    if not cues["words"]:
        warnings.append("the edited A-roll has no words (transcribe first?): word anchors cannot resolve")

    # ---- anchors, scenes, overlays ----
    R = Resolver(sb, cues, segs, fps)
    scene_reg, overlay_reg = registry()
    scenes, overlays = sb.get("scenes", []), sb.get("overlays", []) or []
    ids = [x["id"] for x in scenes + overlays]
    for d in {i for i in ids if ids.count(i) > 1}:
        errors.append(f'duplicate id "{d}" (scene and overlay ids share one namespace)')
    rows, cuts, prev_end = [], [], None
    for i, s in enumerate(scenes):
        R.where = f'scene "{s["id"]}"'
        if s["recipe"] not in scene_reg:
            hint = " (that is an overlay recipe: move it to `overlays`)" if s["recipe"] in overlay_reg else ""
            errors.append(f'{R.where}: unknown recipe "{s["recipe"]}"{hint}')
        st, en = R.safe(R.start_of, s["id"]), R.safe(R.end_of, s["id"])
        if st is None or en is None:
            continue
        if "end" not in s and s["recipe"] != "TalkingHead":
            warnings.append(f"{R.where}: no `end`: it lasts {(en - st) / fps:.1f} s by default; anchor the cut back to the speaker")
        if en - st < fps:
            warnings.append(f"{R.where}: only {(en - st) / fps:.2f} s long")
        elif en - st > 20 * fps and s["recipe"] != "TalkingHead":
            warnings.append(f"{R.where}: {(en - st) / fps:.0f} s without the speaker: split it, or put the speaker back between parts")
        if prev_end is not None and st < prev_end:
            errors.append(f"{R.where}: starts at {tc(st / fps)}, before the previous scene ends ({tc(prev_end / fps)}): scenes may not overlap")
        prev_end = en
        cuts.append((st, f"{R.where} start", bool(s.get("burst"))))
        cuts.append((en, f"{R.where} end", False))
        rows.append(("scene", s["id"], s["recipe"], st, en))
        for e in s.get("events", []):
            R.where = f'scene "{s["id"]}" event "{e["id"]}"'
            if scene_reg.get(s["recipe"]) is not None and e["id"] not in scene_reg[s["recipe"]]:
                warnings.append(f'{R.where}: {s["recipe"]} does not read "{e["id"]}" (reads: {", ".join(sorted(scene_reg[s["recipe"]])) or "none"})')
            f = R.safe(R.anchor, e["at"], e.get("kind") or e["at"].get("kind") or "object", label="event")
            if f is not None and (e.get("kind") or e["at"].get("kind")) in TEXT_KINDS:
                u = R.safe(R.anchor, e["until"], None, True) if "until" in e else en
                if u is not None and u - f < rnd(0.6 * fps):
                    errors.append(f"{R.where}: text on screen {(u - f) / fps:.2f} s (< 0.6 s)")
        R.where = f'scene "{s["id"]}" props'
        for key, an in prop_anchors(s.get("props", {})):
            R.safe(R.anchor, an, "object", key.lower().endswith("until"), key)
        t = s.get("transitionIn") or {}
        if t.get("hole") is not None and t.get("kind") != "cut":
            errors.append(f'scene "{s["id"]}": `hole` is only valid on a `cut` transition')
    for o in overlays:
        R.where = f'overlay "{o["id"]}"'
        if o["recipe"] not in overlay_reg:
            hint = " (that is a scene recipe: move it to `scenes`)" if o["recipe"] in scene_reg else ""
            errors.append(f'{R.where}: unknown overlay recipe "{o["recipe"]}"{hint}')
        st, en = R.safe(R.start_of, o["id"]), R.safe(R.end_of, o["id"])
        if st is None or en is None:
            continue
        if "end" not in o:
            warnings.append(f"{R.where}: no `end`: it stays {(en - st) / fps:.1f} s by default")
        if en - st < rnd(0.6 * fps):
            errors.append(f"{R.where}: on screen {(en - st) / fps:.2f} s (< 0.6 s)")
        if st >= R.video_end:
            errors.append(f"{R.where}: starts after the end of the video")
        rows.append(("overlay", o["id"], o["recipe"], st, en))
        for e in o.get("events", []):
            R.where = f'overlay "{o["id"]}" event "{e["id"]}"'
            if overlay_reg.get(o["recipe"]) is not None and e["id"] not in overlay_reg[o["recipe"]]:
                warnings.append(f'{R.where}: {o["recipe"]} does not read "{e["id"]}" (reads: {", ".join(sorted(overlay_reg[o["recipe"]])) or "none"})')
            R.safe(R.anchor, e["at"], e.get("kind") or e["at"].get("kind") or "object", label="event")
        R.where = f'overlay "{o["id"]}" props'
        for key, an in prop_anchors(o.get("props", {})):
            R.safe(R.anchor, an, "object", key.lower().endswith("until"), key)
    srt = sorted(cuts)
    for (f1, l1, _), (f2, l2, b2) in zip(srt, srt[1:]):
        gap = R.P["burst_gap"] if b2 else R.P["gap"]
        if 0 < f2 - f1 < gap:
            errors.append(f"cuts {f2 - f1} f apart (< {gap} f): {l1} {tc(f1 / fps)} and {l2} {tc(f2 / fps)}")
    # A-roll jump cuts right next to a scene cut make a flash frame
    jumps = [s["from"] for s in segs[1:]]
    for f, label, _ in cuts:
        near = [j for j in jumps if 0 < abs(j - f) < 4]
        if near:
            warnings.append(f"{label} at {tc(f / fps)} is {abs(near[0] - f)} f from an A-roll jump cut: a flash of the speaker shows (move the anchor onto the jump cut or 4+ f away)")

    # ---- sound ----
    for m in sb.get("music", []) or []:
        R.where = f'music "{m["id"]}"'
        fi, fo = R.safe(R.anchor, m["in"], None), R.safe(R.anchor, m["out"], None, True)
        if fi is not None and fo is not None and fo <= fi:
            errors.append(f"{R.where}: out is not after in")
    for x in sb.get("sfx", []) or []:
        R.where = f'sfx "{x["src"]}"'
        R.safe(R.anchor, x["at"], None)
    nsfx = len(sb.get("sfx", []) or []) + sum(SFX_OF.get((s.get("transitionIn") or {}).get("kind"), 0) for s in scenes
                                              if (s.get("transitionIn") or {}).get("sfx", R.P["transition_sfx"]) is not False)
    minutes = max(R.video_end / fps / 60, 1e-9)
    if nsfx > minutes * R.P["sfx_per_min"] + 2:
        warnings.append(f"{nsfx} SFX in {minutes:.1f} min: the {R.profile} budget is about {R.P['sfx_per_min']:.0f} per minute")

    # ---- assets ----
    catalogued = catalog_paths()
    for rel in referenced_assets(sb):
        path = os.path.join(ROOT, "public", rel[4:]) if rel.startswith("kit:") else os.path.join(pdir, rel)
        if not os.path.exists(path):
            hint = f": tools/py tools/library/fetch.py --for-project {a.slug}" if rel.startswith("kit:") and rel[4:] in catalogued else ""
            errors.append(f"assets: {rel} does not exist{hint}")
        elif not credit_ok(rel, pdir):
            errors.append(f"assets: {rel} has no credits entry (CREDITS.md line: title, author, source URL, licence)")
        elif rel.startswith("kit:assets/") and rel[4:] not in catalogued:
            warnings.append(f"assets: {rel} is not in the shared catalog (a private library?): clear its rights before publishing")
        elif os.path.splitext(rel)[1].lower() in VIDEO_EXT and os.path.getsize(path) > 300 * 2**20:
            warnings.append(f"assets: {rel} is {os.path.getsize(path) // 2**20} MB: trim it to the part you use (copied into every render)")

    errors += R.errors
    if not a.q:
        total = R.video_end / fps
        print(f"{a.slug}: {tc(total)} @ {fps} fps, {len(segs)} A-roll segments, {len(cues['words'])} words, "
              f"{len(scenes)} cutaways, {len(overlays)} overlays, profile {R.profile}")
        print(f"\n{'':8}{'id':22} {'recipe':20} {'start':>9} {'end':>9}")
        for kind, sid, rec, st, en in sorted(rows, key=lambda r: r[3]):
            print(f"{kind:8}{sid:22} {rec:20} {tc(st / fps):>9} {tc(en / fps):>9}")
        speaker = R.video_end - sum(en - st for k, _, rec, st, en in rows if k == "scene" and rec != "TalkingHead")
        print(f"\nspeaker on screen {speaker / max(R.video_end, 1) * 100:.0f} % of the time")
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"\n{len(errors)} errors, {len(warnings)} warnings")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
