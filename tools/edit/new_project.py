#!/usr/bin/env python3
"""Start a talking-head edit from the raw camera file(s) and the script.

  tools/py tools/edit/new_project.py <slug> --video <raw.mp4> [--video <part2.mp4> ...] [--script <script.md|.txt>]
                                     [--lang en|id|...] [--title "..."] [--copy]

Creates video-projects/<slug>/ with project.json (the camera files by absolute path, their fps, the language),
script.md (a copy of the script), storyboard.json (no cutaways yet: the whole video is the speaker), CREDITS.md and
the asset folders. The camera files stay where they are (--copy puts a copy in video-projects/<slug>/media/, git-ignored).
Several files = one recording split by the camera, or several takes: the edit picks from all of them, in order.

Next:
  tools/py tools/edit/transcribe.py <slug>        word timings of every camera file
  tools/py tools/edit/rough_cut.py <slug>         edit.json: retakes, false starts and long pauses removed
"""
import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, ffprobe, nice_fps, project_dir, save_json  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--video", action="append", required=True, help="raw camera file (repeat for several, in recording order)")
    ap.add_argument("--script", help="the script the speaker read (.md or .txt)")
    ap.add_argument("--lang", help="spoken language code (en, id, ...); default: detected")
    ap.add_argument("--title")
    ap.add_argument("--copy", action="store_true", help="copy the camera files into the project (media/, git-ignored)")
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.slug):
        sys.exit("slug: lower-case letters, digits and dashes (e.g. why-rent-is-high)")
    pdir = project_dir(a.slug)
    if os.path.exists(os.path.join(pdir, "project.json")):
        sys.exit(f"{os.path.relpath(pdir, ROOT)} already exists")
    for d in ("assets", "audio/music", "audio/sfx", "transcript", "cache", "media"):
        os.makedirs(os.path.join(pdir, d), exist_ok=True)
    for d in ("assets", "audio/music", "audio/sfx"):
        open(os.path.join(pdir, d, ".gitkeep"), "w").close()

    sources, fps = [], None
    for i, v in enumerate(a.video):
        if not os.path.exists(v):
            sys.exit(f"not found: {v}")
        p = ffprobe(v)
        if not p["audio"]:
            sys.exit(f"{v} has no audio track: the edit is driven by what the speaker says")
        sid = "cam" if i == 0 else f"cam{i + 1}"
        path = os.path.abspath(v)
        if a.copy:
            dst = os.path.join(pdir, "media", f"{sid}{os.path.splitext(v)[1].lower()}")
            print(f"copying {v} -> {os.path.relpath(dst, ROOT)}")
            shutil.copy2(v, dst)
            path = os.path.relpath(dst, pdir)
        f = nice_fps(p["fps"])
        fps = fps or f
        if f != fps:
            print(f"warning: {v} runs at {f} fps, the project at {fps} fps (frames are resampled)")
        sources.append({"id": sid, "path": path.replace("\\", "/"), "kind": "camera", "duration": round(p["duration"], 3),
                        "fps": f, "width": p["width"], "height": p["height"]})
        print(f"{sid}: {os.path.basename(v)}  {p['duration'] / 60:.1f} min  {p['width']}x{p['height']}  {f} fps  {p['vcodec']}")

    script = ""
    if a.script:
        with open(a.script, encoding="utf-8") as f:
            script = f.read()
    else:
        script = "# Script\n\n(No script given. The rough cut still removes long pauses; retake detection needs the script.)\n"
    with open(os.path.join(pdir, "script.md"), "w", encoding="utf-8") as f:
        f.write(script)

    title = a.title or a.slug.replace("-", " ").capitalize()
    # small is reliable for English; other languages (Indonesian above all: reduplication, loanwords) need medium
    proj = {"slug": a.slug, "title": title, "fps": fps, "language": a.lang, "whisper": "small" if a.lang in (None, "en") else "medium", "sources": sources,
            "audio": {"loudness": -16, "truePeak": -1.5, "highpass": 70, "denoise": False, "channel": "mix"},
            "conform": {"height": 1080, "crf": 18, "preset": "veryfast"},
            "cut": {"maxGap": 0.45, "pad": 0.12, "retakes": True, "fillers": False}}
    save_json(os.path.join(pdir, "project.json"), proj)
    sb = {"$schema": "../../src/studio/storyboard.schema.json", "version": 2, "title": title, "fps": fps, "look": "voxEarworm",
          "aroll": {"face": {"x": 0.5, "y": 0.4}, "punch": 1.15, "jumpCuts": "alternate"},
          "music": [], "sfx": [], "scenes": [], "overlays": []}
    save_json(os.path.join(pdir, "storyboard.json"), sb)
    with open(os.path.join(pdir, "CREDITS.md"), "w", encoding="utf-8") as f:
        f.write(f"# Credits: {title}\n\n"
                "One line per file under assets/ and audio/, and per inserted clip: the file name, title, author, source\n"
                "URL, licence (the validator checks). Catalog files (`kit:` paths) are credited in the catalog; copy their\n"
                "attribution line here only when their licence asks for one (CC BY).\n\n"
                "## Attribution required (put these lines in the video description: tools/edit/description.py)\n\n"
                "## Public domain / CC0 and your own material\n\n")
    print(f"\ncreated {os.path.relpath(pdir, ROOT)} ({len(sources)} camera file(s), {fps} fps)")
    print(__doc__.split("Next:")[1])


if __name__ == "__main__":
    main()
