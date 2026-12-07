#!/usr/bin/env python3
"""Where an edit project stands, and the next step.

  tools/py tools/edit/status.py              every project, one line each
  tools/py tools/edit/status.py <slug>       one project: each pipeline step, done / stale / to do, and what to run next

Steps: sources -> transcribe -> rough cut (edit.json) -> cut approved (edit.json "approved": true) -> visual plan
(PLAN.md) -> storyboard -> publish -> render. "stale" means an input changed after the step ran.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load_json, load_project, project_dir, tc  # noqa: E402

PROJECTS = os.path.join(ROOT, "video-projects")


def mtime(p):
    return os.path.getmtime(p) if os.path.exists(p) else 0


def steps(slug):
    """[(name, state, detail, command)] with state in done | stale | todo | missing"""
    proj = load_project(slug)
    d = project_dir(slug)
    P = lambda *a: os.path.join(d, *a)  # noqa: E731
    out = []

    srcs = proj.get("sources", [])
    lost = [s["id"] for s in srcs if not os.path.exists(s["path"])]
    out.append(("sources", "missing" if lost or not srcs else "done",
                f"{len(srcs)} file(s), {tc(sum(s.get('duration', 0) for s in srcs))}" + (f"; NOT FOUND: {', '.join(lost)}" if lost else ""),
                f"fix the paths in video-projects/{slug}/project.json" if lost else ""))

    cams = [s for s in srcs if s.get("kind", "camera") == "camera"]
    tr = [P("transcript", f"{s['id']}.words.json") for s in cams]
    have = [p for p in tr if os.path.exists(p)]
    stale = any(mtime(p) < mtime(s["path"]) for p, s in zip(tr, cams) if os.path.exists(p))
    out.append(("transcribe", "todo" if len(have) < len(tr) else "stale" if stale else "done",
                f"{len(have)}/{len(tr)} camera file(s)", f"tools/py tools/edit/transcribe.py {slug}"))

    ej = P("edit.json")
    edit = load_json(ej) if os.path.exists(ej) else None
    t_tr = max((mtime(p) for p in have), default=0)
    if edit:
        segs = edit.get("segments", [])
        dur = sum(float(s["out"]) - float(s["in"]) for s in segs)
        clips = sum(1 for s in segs if "clip" in s)
        out.append(("rough cut", "stale" if mtime(ej) < t_tr else "done",
                    f"{len(segs)} segments ({clips} inserted clips), {tc(dur)}; read EDIT_REPORT.md",
                    f"tools/py tools/edit/rough_cut.py {slug} --force"))
        out.append(("cut approved", "done" if edit.get("approved") else "todo",
                    "the user has signed off the cut" if edit.get("approved") else "review EDIT_REPORT.md with the user, then set \"approved\": true in edit.json",
                    ""))
    else:
        out.append(("rough cut", "todo", "no edit.json", f"tools/py tools/edit/rough_cut.py {slug}"))
        out.append(("cut approved", "todo", "", ""))

    plan = P("PLAN.md")
    out.append(("visual plan", "done" if os.path.exists(plan) else "todo",
                "PLAN.md" if os.path.exists(plan) else "write PLAN.md from TIMELINE.md (skill: talking-head-edit)",
                f"tools/py tools/edit/anchor.py {slug} --transcript"))

    sbp = P("storyboard.json")
    if os.path.exists(sbp):
        sb = load_json(sbp)
        n_sc, n_ov, n_fx = len(sb.get("scenes", [])), len(sb.get("overlays", [])), len(sb.get("sfx", []))
        state = "done" if n_sc + n_ov else "todo"
        out.append(("storyboard", state, f"{n_sc} cutaways, {n_ov} overlays, {n_fx} SFX, {len(sb.get('music', []))} music",
                    f"tools/py tools/edit/validate.py {slug}"))
    else:
        sb = None
        out.append(("storyboard", "todo", "no storyboard.json", ""))

    man = os.path.join(ROOT, "public", "projects", slug, "manifest.json")
    if os.path.exists(man):
        m = load_json(man)
        newest = max(mtime(ej), mtime(sbp), mtime(P("project.json")))
        out.append(("publish", "stale" if mtime(man) < newest else "done",
                    f"{'draft' if m.get('draft') else 'final'} A-roll, {tc(m.get('frames', 0) / max(1, m.get('fps', 30)))}",
                    f"tools/py tools/edit/publish.py {slug}" + (" --draft" if m.get("draft") else "")))
    else:
        out.append(("publish", "todo", "", f"tools/py tools/edit/publish.py {slug} --draft"))

    final = os.path.join(ROOT, "out", f"{slug}.mp4")
    draft = os.path.join(ROOT, "out", f"{slug}-draft.mp4")
    newest = max(mtime(man), mtime(sbp))
    if os.path.exists(final):
        out.append(("render", "stale" if mtime(final) < newest else "done", f"out/{slug}.mp4", f"tools/py tools/edit/render.py {slug}"))
    elif os.path.exists(draft):
        out.append(("render", "todo", f"draft only (out/{slug}-draft.mp4)", f"tools/py tools/edit/render.py {slug}"))
    else:
        out.append(("render", "todo", "", f"tools/py tools/edit/render.py {slug} --sheet"))
    return proj, out


def summary(slug):
    try:
        proj, st = steps(slug)
    except SystemExit as e:
        return f"{slug:24s} (broken: {e})"
    nxt = next((s for s in st if s[1] != "done"), None)
    return f"{slug:24s} {proj.get('title', '')[:34]:34s} next: {nxt[0] + ' (' + nxt[1] + ')' if nxt else 'finished'}"


def main():
    if len(sys.argv) < 2:
        names = sorted(n for n in os.listdir(PROJECTS) if os.path.exists(os.path.join(PROJECTS, n, "project.json"))) if os.path.isdir(PROJECTS) else []
        if not names:
            print("no projects yet: tools/py tools/edit/new_project.py <slug> --video <raw.mp4> --script <script.md>")
        for n in names:
            print(summary(n))
        return
    slug = sys.argv[1]
    proj, st = steps(slug)
    print(f"{slug}: {proj.get('title', '')}  ({proj.get('fps')} fps, {proj.get('language')})")
    mark = {"done": "ok ", "stale": "old", "todo": "...", "missing": "!! "}
    for name, state, detail, _ in st:
        print(f"  {mark[state]} {name:13s} {detail}")
    nxt = next((s for s in st if s[1] != "done"), None)
    if nxt:
        print(f"\nnext: {nxt[0]} ({nxt[1]})" + (f"\n  {nxt[3]}" if nxt[3] else "") + (f"\n  {nxt[2]}" if nxt[1] == "todo" and not nxt[3] and nxt[2] else ""))
    else:
        print("\nfinished: out/" + slug + ".mp4")


if __name__ == "__main__":
    main()
