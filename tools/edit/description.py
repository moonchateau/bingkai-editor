#!/usr/bin/env python3
"""The YouTube description block of a project: chapters and the attribution lines its assets need.

  tools/py tools/edit/description.py <slug>            print it
  tools/py tools/edit/description.py <slug> --write    also write video-projects/<slug>/DESCRIPTION.md

Chapters come from the storyboard: every `ChapterTag` overlay and every `ChapterCard` scene (their `title`, with the
`number` if any), at the timeline time they start. YouTube needs the first chapter at 0:00, at least three chapters and
each at least 10 s long; the script adds an "Intro" chapter at 0:00 when the first one starts later, and warns about
the rest. Attribution lines are the bullets of the "Attribution required" section of CREDITS.md (CC BY music, sounds,
pictures). Re-run it after every change to the cut: the times move with it.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_json, load_project, project_dir  # noqa: E402
from storyboard import Resolver, load_timeline  # noqa: E402

CHAPTER_RECIPES = {"ChapterTag", "ChapterCard"}


def yt_time(sec):
    sec = int(sec)
    h, m, s = sec // 3600, sec // 60 % 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def chapters(slug, proj):
    sb = load_json(os.path.join(project_dir(slug), "storyboard.json"))
    fps = sb["fps"]
    cues, segs, _ = load_timeline(slug, proj, fps)
    R = Resolver(sb, cues, segs, fps)
    out = []
    for x in (sb.get("scenes") or []) + (sb.get("overlays") or []):
        if x["recipe"] not in CHAPTER_RECIPES:
            continue
        p = x.get("props") or {}
        title = p.get("title") or x["id"]
        num = p.get("number")
        f = R.start_of(x["id"])
        if f is None:
            continue
        out.append((f / fps, f"{num} · {title}" if num and x["recipe"] == "ChapterTag" else title))
    out.sort()
    # several devices on one chapter (a card, then a tag): keep the first
    dedup = []
    for t, name in out:
        if dedup and t - dedup[-1][0] < 10:
            continue
        dedup.append((t, name))
    return dedup, R.video_end / fps


def attributions(slug):
    p = os.path.join(project_dir(slug), "CREDITS.md")
    if not os.path.exists(p):
        return []
    text = open(p, encoding="utf-8").read()
    m = re.search(r"^## Attribution required[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        return []
    lines = [ln[2:].strip() for ln in m.group(1).splitlines() if ln.startswith("- ")]
    # drop the trailing (`path`) the credits file keeps for the validator
    return [re.sub(r"\s*\(`[^`]+`\)\s*$", "", ln) for ln in lines if ln]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    proj = load_project(a.slug)
    ch, total = chapters(a.slug, proj)
    warn = []
    if ch and ch[0][0] >= 1:
        ch.insert(0, (0, "Intro"))
    elif ch:
        ch[0] = (0, ch[0][1])
    if ch and len(ch) < 3:
        warn.append(f"only {len(ch)} chapters: YouTube shows chapters from 3 on")
    for (t1, n1), (t2, _) in zip(ch, ch[1:] + [(total, None)]):
        if t2 - t1 < 10:
            warn.append(f'chapter "{n1}" is {t2 - t1:.0f} s long: YouTube needs 10 s or more')
    lines = []
    if ch:
        lines += ["Chapters", ""] + [f"{yt_time(t)} {n}" for t, n in ch] + [""]
    att = attributions(a.slug)
    if att:
        lines += ["Credits", ""] + att + [""]
    if not lines:
        lines = ["(no chapters: add ChapterTag overlays or ChapterCard scenes; no attribution lines in CREDITS.md)"]
    text = "\n".join(lines).rstrip() + "\n"
    print(text)
    for w in warn:
        print("WARN ", w)
    if a.write:
        path = os.path.join(project_dir(a.slug), "DESCRIPTION.md")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(f"wrote {os.path.relpath(path)}")


if __name__ == "__main__":
    main()
