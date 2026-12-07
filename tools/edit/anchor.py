#!/usr/bin/env python3
"""Find spoken words on the EDITED timeline and print anchors for storyboard.json.

  tools/py tools/edit/anchor.py <slug> "not enough homes"            every occurrence, with a unique anchor for each
  tools/py tools/edit/anchor.py <slug> "not enough homes" --word homes   anchor on that word of the phrase (default: the first)
  tools/py tools/edit/anchor.py <slug> --transcript [--out TIMELINE.md]  the edited transcript, phrase by phrase, with
                                                                          timeline timecodes (the base of the visual plan)

Works from edit.json + the transcripts (no publish needed). Anchors use `ctx` (the run of words around the target,
lengthened until it is unique), so they survive re-cuts that move the words in time.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load_project, norm, project_dir, tc  # noqa: E402
from storyboard import load_timeline  # noqa: E402


def occurrences(norms, run):
    return [i for i in range(len(norms) - len(run) + 1) if norms[i:i + len(run)] == run]


def unique_ctx(norms, texts, i0, n, target_k):
    """grow the window [i0, i0+n) right, then left, until it occurs once; returns (ctx text, nth)"""
    a, b = i0, i0 + n
    for _ in range(12):
        occ = occurrences(norms, norms[a:b])
        if len(occ) == 1:
            return " ".join(texts[a:b]), 1
        if b < len(norms) and b - a < 9:
            b += 1
        elif a > 0 and b - a < 9:
            a -= 1
        else:
            break
    occ = occurrences(norms, norms[a:b])
    return " ".join(texts[a:b]), occ.index(a) + 1


def clean(t):
    return t.strip(".,!?;:\"“”'’()")


def write_transcript(slug, proj, out=None):
    """TIMELINE.md: the edited transcript, phrase by phrase, with timeline timecodes"""
    cues, _, _ = load_timeline(slug, proj)
    lines = [f"# Timeline transcript: {proj.get('title', slug)}", "",
             f"The EDITED A-roll ({tc(cues['duration_s'])}, {len(cues['words'])} words), phrase by phrase. Timecodes are timeline times;",
             "they move when edit.json changes, the words do not: anchor on words (tools/edit/anchor.py).", ""]
    for p in cues["phrases"]:
        lines.append(f"- `{tc(p['start'])}` {p['text']}")
    out = out or os.path.join(project_dir(slug), "TIMELINE.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return out, len(cues["phrases"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("phrase", nargs="?")
    ap.add_argument("--word")
    ap.add_argument("--transcript", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    proj = load_project(a.slug)
    cues, segs, fps = load_timeline(a.slug, proj)
    words = cues["words"]
    norms = [norm(w["text"]) for w in words]
    texts = [clean(w["text"]) for w in words]
    if a.transcript:
        out, n = write_transcript(a.slug, proj, a.out)
        print(f"wrote {os.path.relpath(out, ROOT)} ({n} phrases)")
        return
    if not a.phrase:
        sys.exit("give a phrase, or --transcript")
    run = [t for t in (norm(x) for x in a.phrase.split()) if t]
    target = norm(a.word) if a.word else run[0]
    if target not in run:
        sys.exit(f"--word {a.word!r} is not in the phrase")
    k = run.index(target)
    occ = occurrences(norms, run)
    if not occ:
        # fuzzy help: where do the phrase's words occur?
        hits = [i for i, t in enumerate(norms) if t == target]
        sys.exit(f'"{a.phrase}" is not in the edited A-roll.' + (f" \"{target}\" occurs at: " + ", ".join(
            f"{tc(words[i]['start'])} ({' '.join(texts[max(0, i - 3):i + 4])})" for i in hits[:10]) if hits else " Was it cut? See EDIT_REPORT.md."))
    for i in occ:
        w = words[i + k]
        ctx, nth = unique_ctx(norms, texts, i, len(run), k)
        anchor = {"word": texts[i + k], "ctx": ctx, **({"nth": nth} if nth > 1 else {})}
        print(f"{tc(w['onset'])}  (frame {w['onset_frame']})  …{' '.join(texts[max(0, i - 4):i + len(run) + 4])}…")
        print("   " + json.dumps(anchor, ensure_ascii=False))


if __name__ == "__main__":
    main()
