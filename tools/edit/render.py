#!/usr/bin/env python3
"""Render a published talking-head edit (after tools/edit/publish.py) with Remotion.

  tools/py tools/edit/render.py <slug>                       final MP4 -> out/<slug>.mp4 (1080p; --scale 2 for 4K)
  tools/py tools/edit/render.py <slug> --draft               fast preview: half size, no grain/weave/dust -> out/<slug>-draft.mp4
  tools/py tools/edit/render.py <slug> --range 60-95         only seconds 60-95 of the timeline (combines with --draft)
  tools/py tools/edit/render.py <slug> --still 12.5 [--still 40]   PNG stills at timeline seconds -> out/<slug>-12.5s.png
  tools/py tools/edit/render.py <slug> --sheet               QA contact sheet: a draft render, then a frame shortly
                                                             after every cutaway and overlay starts -> out/<slug>-sheet-N.png

Every Remotion run copies its public folder into a temporary bundle, so this renders from a folder holding only what
this project needs (out/public-<slug>/: the published project, the kit textures and SFX, the kit assets the storyboard
names; hard links, rebuilt each time) instead of all of public/. Runs go through tools/remotion-locked.sh (one at a time).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, bash, load_json, load_project, referenced_assets, rnd, tc  # noqa: E402

OUT = os.path.join(ROOT, "out")


def link_tree(src, dst):
    for dp, _, fs in os.walk(src):
        for fn in fs:
            s = os.path.join(dp, fn)
            d = os.path.join(dst, os.path.relpath(s, src))
            link(s, d)


def link(s, d):
    os.makedirs(os.path.dirname(d), exist_ok=True)
    try:
        os.link(s, d)
    except OSError:
        shutil.copy2(s, d)


def public_for(slug, sb):
    pub = os.path.join(ROOT, "public")
    dst = os.path.join(OUT, f"public-{slug}")
    shutil.rmtree(dst, ignore_errors=True)
    proj = os.path.join(pub, "projects", slug)
    if not os.path.exists(os.path.join(proj, "aroll.json")):
        sys.exit(f"{slug} is not published: tools/py tools/edit/publish.py {slug}")
    link_tree(proj, os.path.join(dst, "projects", slug))
    for d in ("textures", os.path.join("audio", "sfx")):
        if os.path.isdir(os.path.join(pub, d)):
            link_tree(os.path.join(pub, d), os.path.join(dst, d))
    for rel in referenced_assets(sb):
        if rel.startswith("kit:") and os.path.exists(os.path.join(pub, rel[4:])):
            link(os.path.join(pub, rel[4:]), os.path.join(dst, rel[4:]))
    return dst


def remotion(args):
    cmd = [bash(), os.path.join(ROOT, "tools", "remotion-locked.sh")] + args
    print("$ npx remotion " + " ".join(args[:4]) + " ...", flush=True)
    # Remotion bundles and writes frames in the temp folder: keep it on the project's drive (the system drive may be full)
    tmp = os.path.join(OUT, "tmp")
    os.makedirs(tmp, exist_ok=True)
    r = subprocess.run(cmd, cwd=ROOT, env={**os.environ, "TEMP": tmp, "TMP": tmp, "TMPDIR": tmp})
    if r.returncode:
        sys.exit(r.returncode)


def sheet_times(slug, proj, sb, fps):
    """(label, seconds) to look at: 0.4 s into every cutaway and overlay (whole-video timeline)"""
    from storyboard import Resolver, load_timeline
    cues, segs, _ = load_timeline(slug, proj, fps)
    R = Resolver(sb, cues, segs, fps)
    out = []
    for kind, xs in (("scene", sb.get("scenes", [])), ("overlay", sb.get("overlays", []) or [])):
        for x in xs:
            st = R.safe(R.start_of, x["id"])
            if st is not None:
                out.append((f'{x["id"]} ({x["recipe"]})', st / fps + 0.4))
    return sorted(out, key=lambda t: t[1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--range", help="seconds a-b of the timeline")
    ap.add_argument("--still", type=float, action="append", help="timeline seconds (repeatable)")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--scale", type=float, help="output scale (2 = 4K from the 1080p design)")
    ap.add_argument("--out")
    a = ap.parse_args()
    proj = load_project(a.slug)
    sb = load_json(os.path.join(ROOT, "video-projects", a.slug, "storyboard.json"))
    fps = sb["fps"]
    man_p = os.path.join(ROOT, "public", "projects", a.slug, "manifest.json")
    if not os.path.exists(man_p):
        sys.exit(f"not published yet: tools/py tools/edit/publish.py {a.slug} --draft")
    man = load_json(man_p)
    pdir = os.path.join(ROOT, "video-projects", a.slug)
    if any(os.path.getmtime(os.path.join(pdir, f)) > os.path.getmtime(man_p) for f in ("edit.json", "storyboard.json")
           if os.path.exists(os.path.join(pdir, f))):
        print(f"WARN  edit.json or storyboard.json changed since the last publish: run tools/py tools/edit/publish.py {a.slug}"
              f"{' --draft' if man.get('draft') else ''} first, or this render shows the old version", flush=True)
    final = not (a.draft or a.sheet or a.still or a.range)
    if final and man.get("draft"):
        sys.exit(f"the published A-roll is the 540p draft: run tools/py tools/edit/publish.py {a.slug} (no --draft) before the final render")
    pub = public_for(a.slug, sb)
    os.makedirs(OUT, exist_ok=True)
    props_p = os.path.join(OUT, f"props-{a.slug}{'-draft' if a.draft or a.sheet else ''}.json")
    with open(props_p, "w", encoding="utf-8") as f:
        json.dump({"project": a.slug, **({"preview": True} if a.draft or a.sheet else {})}, f)
    common = ["--props", props_p, "--public-dir", pub]
    if a.still:
        for t in a.still:
            out = a.out or os.path.join(OUT, f"{a.slug}-{t:g}s.png")
            remotion(["still", "src/index.ts", "Edit", out, f"--frame={rnd(t * fps)}", *common] + ([f"--scale={a.scale}"] if a.scale else []))
            print(f"still at {tc(t)} -> {os.path.relpath(out, ROOT)}")
        return
    frames = []
    if a.range:
        s0, _, s1 = a.range.partition("-")
        frames = [f"--frames={rnd(float(s0) * fps)}-{rnd(float(s1) * fps) - 1}"]
    draft = a.draft or a.sheet
    out = a.out or os.path.join(OUT, f"{a.slug}{'-draft' if draft else ''}{('-' + a.range) if a.range else ''}.mp4")
    scale = a.scale if a.scale else (0.5 if draft else None)
    remotion(["render", "src/index.ts", "Edit", out, *common, *frames] + ([f"--scale={scale}"] if scale else []) + (["--crf=26"] if draft else []))
    print(f"-> {os.path.relpath(out, ROOT)}")
    if not a.sheet:
        return
    from PIL import Image, ImageDraw
    t0 = float(a.range.partition("-")[0]) if a.range else 0.0
    shots = [(lab, t) for lab, t in sheet_times(a.slug, proj, sb, fps) if not a.range or t0 <= t < float(a.range.partition("-")[2])]
    if not shots:
        print("nothing to put on a sheet (no cutaways or overlays in range)")
        return
    W, H, cols, per = 480, 270, 4, 24
    with tempfile.TemporaryDirectory() as tmp:
        tiles = []
        for i, (lab, t) in enumerate(shots):
            p = os.path.join(tmp, f"{i}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t - t0):.3f}", "-i", out, "-frames:v", "1", "-vf", f"scale={W}:{H}", p], check=False)
            if os.path.exists(p):
                tiles.append((lab, t, Image.open(p).convert("RGB")))
        for n in range(0, len(tiles), per):
            chunk = tiles[n:n + per]
            rows = (len(chunk) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * W, rows * (H + 28)), "#111")
            d = ImageDraw.Draw(sheet)
            for k, (lab, t, im) in enumerate(chunk):
                x, y = (k % cols) * W, (k // cols) * (H + 28)
                sheet.paste(im, (x, y + 28))
                d.text((x + 6, y + 7), f"{tc(t)}  {lab}"[:70], fill="#EEE")
            sp = os.path.join(OUT, f"{a.slug}-sheet-{n // per + 1}.png")
            sheet.save(sp)
            print(f"sheet -> {os.path.relpath(sp, ROOT)} ({len(chunk)} shots)")


if __name__ == "__main__":
    main()
