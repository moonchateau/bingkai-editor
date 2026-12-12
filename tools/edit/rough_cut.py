#!/usr/bin/env python3
"""Rough cut of a talking-head recording: edit.json + EDIT_REPORT.md from the transcripts and the script.

  tools/py tools/edit/rough_cut.py <slug> [--force] [--dry-run] [--max-gap 0.45] [--pad 0.12] [--no-retakes] [--fillers]

What it removes (settings: project.json "cut", overridden by the flags):
  retakes      the speaker said a line again: every transcript word is aligned to its place in the script, and when a
               place is spoken more than once the LAST take wins (false starts, stumbles, "let me try that again"
               between them go too). Without a script: a phrase that the next phrase restarts (same opening words) goes.
  stutters     an immediately repeated word or run of words ("the the", "I think I think") keeps its last copy
               (a reduplicated word, "paket-paket", which whisper splits as "paket" "-paket", is one word, not a stutter)
  head / tail  talk before the first scripted line and after the last one ("is it recording?") when there is a script
  pauses       silences longer than `maxGap` s are shortened to ~0.25 s (0.35 s after a sentence end); every kept
               stretch keeps `pad` s of air before its first and after its last word
  fillers      "um", "uh", "erm", "hmm", ... when `fillers` is on (transcribe with it on too: whisper drops most fillers)

edit.json is the edit decision list in SOURCE seconds: {"segments": [{"src": "cam", "in": 12.31, "out": 18.94}, ...]}.
Edit it by hand to restore or remove anything (EDIT_REPORT.md lists each cut with its source time and words). An
inserted clip with its own sound is a segment {"clip": "assets/clips/x.mp4", "in": 0, "out": 6.5, "id": "x"}.
An existing edit.json is kept unless --force (the old one is saved as edit.prev.json).
"""
import argparse
import difflib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load_json, load_project, norm, project_dir, save_json, tc, transcript_words  # noqa: E402

FILLERS = {"um", "umm", "uh", "uhh", "uhm", "erm", "er", "hmm", "hmmm", "hm", "mm", "mhm", "ah", "eh", "ehh", "ehm", "emm", "em", "ee", "eee"}
PHRASE_GAP = 0.30  # s of silence that ends a phrase
HORIZON = 240.0  # s: a later take more than this after an earlier one does not replace it
BACK, FWD = 400, 900  # script tokens searched behind / ahead of the current position
END_PUNCT = re.compile(r"[.!?…]['\"”’)]*$")


def script_tokens(text):
    """spoken tokens of the script: markdown headings, comments, [tags] and markup removed"""
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or s.startswith("//") or s.startswith("<!--"):
            continue
        lines.append(s)
    body = re.sub(r"\[[^\]]*\]", " ", " ".join(lines))
    body = re.sub(r"[*_`>]", " ", body)
    return [t for t in (norm(x) for x in re.findall(r"[\w'’-]+", body)) if t]


def split_phrases(words):
    """phrases = runs of words without a pause >= PHRASE_GAP, also split after sentence punctuation and where the
    speaker restarts (a run of >= 2 words, or the word just said, repeated)"""
    phrases, cur = [], []
    for i, w in enumerate(words):
        if cur and (w["start"] - words[cur[-1]]["end"] >= PHRASE_GAP or END_PUNCT.search(words[cur[-1]]["text"])):
            phrases.append(cur)
            cur = []
        if cur:
            toks = [words[k]["n"] for k in cur]
            n = w["n"]
            # restart: this word begins a repeat of an earlier run in the phrase (look 2 words ahead) or repeats the last word
            nxt = [words[k]["n"] for k in range(i, min(len(words), i + 2))]
            restart = n == toks[-1]
            if not restart and len(nxt) == 2:
                for j in range(len(toks) - 1):
                    if toks[j:j + 2] == nxt:
                        restart = True
                        break
            if restart:
                phrases.append(cur)
                cur = []
        cur.append(i)
    if cur:
        phrases.append(cur)
    return phrases


def lcs(a, b):
    """longest common subsequence of two token lists as [(i, j)]; of the equally long ones, the one closest to the
    diagonal (a misheard word, "router" for "rute", must not pull the next word to a copy further on in the script)"""
    n, m = len(a), len(b)
    dp = [[(0, 0)] * (m + 1) for _ in range(n + 1)]  # (matched, -distance from the diagonal)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            v = max(dp[i - 1][j], dp[i][j - 1])
            if a[i - 1] == b[j - 1]:
                d = dp[i - 1][j - 1]
                v = max(v, (d[0] + 1, d[1] - abs(i - j)))
            dp[i][j] = v
    out, i, j = [], n, m
    while i and j:
        if a[i - 1] == b[j - 1] and dp[i][j] == (dp[i - 1][j - 1][0] + 1, dp[i - 1][j - 1][1] - abs(i - j)):
            out.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif dp[i][j] == dp[i - 1][j]:
            i -= 1
        else:
            j -= 1
    return out[::-1]


def align(phrase_toks, S, ptr):
    """best place of a phrase in the script tokens S near ptr: (start, {phrase idx: script pos}, matched, score) or None"""
    m = len(phrase_toks)
    if not m or not S:
        return None
    head = phrase_toks[:3]

    def cands(lo, hi):
        out = set()
        for s in range(lo, hi):
            if S[s] in head:
                out.add(max(0, s - head.index(S[s])))
        return out

    cs = cands(max(0, ptr - BACK), min(len(S), ptr + FWD)) or cands(0, len(S))
    best = None
    for s in cs:
        pairs = lcs(phrase_toks, S[s:s + m + 4])
        matched = len(pairs)
        score = matched / m - 0.0002 * abs(s - ptr) - (0.0004 * (ptr - s) if s < ptr else 0)
        if best is None or score > best[3]:
            best = (s, {i: s + j for i, j in pairs}, matched, score)
    if best and (best[2] >= 2 or (m == 1 and best[2] == 1)) and best[2] / m >= 0.5:
        return best
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the report, write nothing")
    ap.add_argument("--max-gap", type=float)
    ap.add_argument("--pad", type=float)
    ap.add_argument("--no-retakes", action="store_true")
    ap.add_argument("--fillers", action="store_true")
    a = ap.parse_args()
    proj = load_project(a.slug)
    pdir = project_dir(a.slug)
    cut = proj["cut"]
    max_gap = a.max_gap if a.max_gap is not None else cut["maxGap"]
    pad = a.pad if a.pad is not None else cut["pad"]
    retakes = cut["retakes"] and not a.no_retakes
    fillers = cut["fillers"] or a.fillers
    edit_p = os.path.join(pdir, "edit.json")
    if os.path.exists(edit_p) and not (a.force or a.dry_run):
        sys.exit(f"{os.path.relpath(edit_p, ROOT)} exists (hand edits?): --force to replace it (saved as edit.prev.json), --dry-run to compare")

    by_src = transcript_words(a.slug, proj)
    missing = [s["id"] for s in proj["sources"] if s["id"] not in by_src]
    if missing:
        sys.exit(f"no transcript for {', '.join(missing)}: run tools/py tools/edit/transcribe.py {a.slug}")
    words = []
    for s in proj["sources"]:
        for w in by_src[s["id"]]:
            words.append({**w, "src": s["id"], "n": norm(w["text"]), "drop": None})
    words = [w for w in words if w["n"]]
    # reduplication (Indonesian/Malay "paket-paket", "kira-kira"): whisper writes the second half as its own word
    # "-paket"; join it to the first, as the script has it, so it is never taken for a stutter or a retake
    joined = []
    for w in words:
        p = joined[-1] if joined else None
        if p and w["text"].lstrip().startswith("-") and p["src"] == w["src"] and w["start"] - p["end"] < PHRASE_GAP:
            p.update(text=p["text"].rstrip() + w["text"].strip(), end=w["end"], n=p["n"] + w["n"],
                     prob=min(p.get("prob", 1.0), w.get("prob", 1.0)))
        else:
            joined.append(w)
    words = joined
    script_p = os.path.join(pdir, "script.md")
    S = script_tokens(open(script_p, encoding="utf-8").read()) if os.path.exists(script_p) else []
    has_script = len(S) >= 20

    # per source: a source boundary always ends a phrase
    phrases = []
    i0 = 0
    for i in range(1, len(words) + 1):
        if i == len(words) or words[i]["src"] != words[i - 1]["src"]:
            phrases += [[i0 + k for k in p] for p in split_phrases(words[i0:i])]
            i0 = i

    if fillers:
        for w in words:
            if w["n"] in FILLERS:
                w["drop"] = "filler"

    # ---- retakes ----
    unscripted = []
    if retakes and has_script:
        ptr = 0
        for p in phrases:
            idx = [i for i in p if not words[i]["drop"]]
            res = align([words[i]["n"] for i in idx], S, ptr)
            if not res:
                continue
            s, pos, matched, _ = res
            strong = matched >= 3 or (matched >= 2 and matched == len(idx))
            for k, sp in pos.items():
                words[idx[k]]["pos"] = sp
                words[idx[k]]["strong"] = strong
            ptr = max(pos.values()) + 1
        # last take wins: an earlier word at a script place that a later strong word repeats (within HORIZON) goes
        last = {}
        for i in range(len(words) - 1, -1, -1):
            w = words[i]
            if "pos" not in w or w["drop"]:
                continue
            j = last.get(w["pos"])
            if j is not None and (words[j]["start"] - w["start"] <= HORIZON or words[j]["src"] != w["src"]):
                w["drop"] = "retake"
            elif w.get("strong"):
                last[w["pos"]] = i
        # unaligned words between dropped words, or between a dropped word and a restart, go with them
        posd = [i for i, w in enumerate(words) if "pos" in w]
        k = 0
        while k < len(words):
            if "pos" in words[k] or words[k]["drop"]:
                k += 1
                continue
            j = k
            while j < len(words) and "pos" not in words[j] and not words[j]["drop"]:
                j += 1
            L = next((x for x in range(k - 1, -1, -1) if "pos" in words[x]), None)
            R = j if j < len(words) and "pos" in words[j] else None
            near = lambda x, y: x is not None and y is not None and words[y]["start"] - words[x]["end"] < 5 and words[x]["src"] == words[y]["src"]  # noqa: E731
            Ln, Rn = near(L, k), near(j - 1, R)
            Ld = Ln and words[L]["drop"] == "retake"
            Rd = Rn and words[R]["drop"] == "retake"
            restart = Ln and Rn and words[R]["pos"] <= words[L]["pos"]
            if (Ld and (Rd or restart or R is None)) or (Rd and L is None):
                for x in range(k, j):
                    words[x]["drop"] = "retake"
            elif j - k >= 6 and L is not None and R is not None:
                unscripted.append((k, j))
            k = j
        # head and tail: talk before the first / after the last scripted word, outside the phrases those words are in
        # (a misheard first word, "Tahat ini" for "Saat ini", is part of the first line, not talk before it)
        if posd:
            ph = {i: p for p in phrases for i in p}
            for x in range(0, ph[posd[0]][0]):
                words[x]["drop"] = words[x]["drop"] or "head"
            for x in range(ph[posd[-1]][-1] + 1, len(words)):
                words[x]["drop"] = words[x]["drop"] or "tail"
    elif retakes:
        # no script: a phrase restarted by one of the next 3 phrases (same opening, within 15 s) goes
        for pi, p in enumerate(phrases):
            toks = [words[i]["n"] for i in p]
            for q in phrases[pi + 1:pi + 4]:
                if words[q[0]]["start"] - words[p[-1]]["end"] > 15:
                    break
                qt = [words[i]["n"] for i in q]
                if len(toks) >= 1 and qt[:2] == toks[:2] and difflib.SequenceMatcher(None, toks, qt[:len(toks) + 2]).ratio() >= 0.6:
                    for i in p:
                        words[i]["drop"] = words[i]["drop"] or "retake"
                    break
    # stutters the alignment did not catch: the same word twice in a row, quickly (unless the script repeats it there)
    for i in range(1, len(words)):
        a_, b_ = words[i - 1], words[i]
        if a_["drop"] or b_["drop"] or a_["src"] != b_["src"] or a_["n"] != b_["n"] or b_["start"] - a_["end"] >= 0.6:
            continue
        if a_.get("pos") is not None and b_.get("pos") is not None and a_["pos"] != b_["pos"]:
            continue
        a_["drop"] = "stutter"

    # ---- kept words -> segments (source seconds) ----
    kept = [w for w in words if not w["drop"]]
    segs, pauses = [], []
    for i, w in enumerate(words):
        if w["drop"]:
            continue
        start = min(w["start"], w.get("onset", w["start"]))
        last = segs[-1] if segs else None
        same = last is not None and last["src"] == w["src"]
        if same and last["lastIdx"] == i - 1 and start - last["lastEnd"] <= max_gap:
            last["lastEnd"] = max(last["lastEnd"], w["end"])
            last["lastIdx"] = i
            last["lastText"] = w["text"]
            continue
        if same and last["lastIdx"] == i - 1 and start - last["lastEnd"] > max_gap:
            pauses.append((w["src"], last["lastEnd"], start))
        segs.append({"src": w["src"], "firstStart": start, "lastEnd": w["end"], "firstIdx": i, "lastIdx": i, "lastText": w["text"]})
    # air around each stretch: `pad` after; before, `pad` (or more after a sentence end so the rhythm breathes)
    out = []
    for k, s in enumerate(segs):
        lead = pad
        if k and END_PUNCT.search(segs[k - 1]["lastText"]):
            lead = pad + 0.1
        a0 = max(0.0, s["firstStart"] - lead)
        b0 = s["lastEnd"] + pad
        # the air never reaches into a removed word next to the stretch
        pw = words[s["firstIdx"] - 1] if s["firstIdx"] > 0 else None
        nw = words[s["lastIdx"] + 1] if s["lastIdx"] + 1 < len(words) else None
        if pw is not None and pw["drop"] and pw["src"] == s["src"]:
            a0 = max(a0, min(pw["end"], s["firstStart"]))
        if nw is not None and nw["drop"] and nw["src"] == s["src"]:
            b0 = min(b0, max(nw["start"], s["lastEnd"]))
        if out and out[-1]["src"] == s["src"] and a0 <= out[-1]["out"] + 0.04:
            out[-1]["out"] = round(max(out[-1]["out"], b0), 3)
            continue
        out.append({"src": s["src"], "in": round(a0, 3), "out": round(b0, 3)})
    # never overlap within a source
    for k in range(1, len(out)):
        if out[k]["src"] == out[k - 1]["src"] and out[k]["in"] < out[k - 1]["out"]:
            mid = round((out[k]["in"] + out[k - 1]["out"]) / 2, 3)
            out[k - 1]["out"], out[k]["in"] = mid, mid

    raw = sum(s.get("duration", 0) for s in proj["sources"])
    edited = sum(s["out"] - s["in"] for s in out)
    edit = {"version": 1, "note": "source seconds; generated by tools/edit/rough_cut.py, edit freely", "segments": out}

    # ---- report ----
    lines = [f"# Edit report: {proj.get('title', a.slug)}", "",
             f"Raw {tc(raw)} → edited {tc(edited)} ({len(out)} segments, {edited / raw * 100:.0f} % kept)." if raw else f"Edited {tc(edited)} ({len(out)} segments).",
             f"Settings: maxGap {max_gap} s, pad {pad} s, retakes {'on' if retakes else 'off'}{' (with script)' if has_script and retakes else ' (no script: phrase restarts only)' if retakes else ''}, fillers {'on' if fillers else 'off'}.",
             "Times are SOURCE times (`cam 1:23.4`). To restore something, widen or add a segment in edit.json and run publish again.", ""]
    groups = []
    for w in words:
        if not w["drop"]:
            continue
        if groups and groups[-1]["why"] == w["drop"] and groups[-1]["src"] == w["src"] and w["start"] - groups[-1]["end"] < 2.0:
            groups[-1]["end"] = w["end"]
            groups[-1]["text"].append(w["text"])
        else:
            groups.append({"why": w["drop"], "src": w["src"], "start": w["start"], "end": w["end"], "text": [w["text"]]})
    counts = {}
    for g in groups:
        counts[g["why"]] = counts.get(g["why"], 0) + 1
    lines.append("## Removed")
    lines.append("")
    lines.append(", ".join(f"{n} × {k}" for k, n in counts.items()) + f", {len(pauses)} long pauses shortened." if counts else f"No words removed; {len(pauses)} long pauses shortened.")
    lines.append("")
    for g in groups:
        lines.append(f"- **{g['why']}** `{g['src']} {tc(g['start'])}–{tc(g['end'])}` {' '.join(g['text'])}")
    if pauses:
        long_p = sorted(pauses, key=lambda p: p[1] - p[2])[:15]
        lines += ["", "## Longest pauses shortened", ""] + [f"- `{p[0]} {tc(p[1])}` {p[2] - p[1]:.1f} s" for p in long_p]
    if has_script:
        said = {w["pos"] for w in kept if "pos" in w}
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\[[^\]]*\]|^#.*$", " ", open(script_p, encoding="utf-8").read(), flags=re.M)) if s.strip()]
        gaps, cursor = [], 0
        for s in sents:
            toks = [t for t in (norm(x) for x in re.findall(r"[\w'’-]+", s)) if t]
            span = range(cursor, cursor + len(toks))
            cursor += len(toks)
            if len(toks) >= 3 and sum(1 for p in span if p in said) / len(toks) < 0.4:
                gaps.append(s)
        if gaps:
            lines += ["", "## Script lines not found in the kept recording", "",
                      "Skipped on purpose, ad-libbed differently, or misheard by the transcript: check them.", ""] + [f"- {s[:160]}" for s in gaps[:60]]
        if unscripted:
            lines += ["", "## Kept speech that is not in the script (≥ 6 words)", "", "Ad-libs: keep or cut.", ""]
            for k, j in unscripted[:60]:
                lines.append(f"- `{words[k]['src']} {tc(words[k]['start'])}–{tc(words[j - 1]['end'])}` {' '.join(w['text'] for w in words[k:j])}")
    report = "\n".join(lines) + "\n"
    if a.dry_run:
        print(report)
        return
    if os.path.exists(edit_p):
        os.replace(edit_p, os.path.join(pdir, "edit.prev.json"))
    save_json(edit_p, edit)
    with open(os.path.join(pdir, "EDIT_REPORT.md"), "w", encoding="utf-8") as f:
        f.write(report)
    print(report.split("## Removed")[0].strip())
    print(", ".join(f"{n} × {k}" for k, n in counts.items()) or "no words removed", f"| {len(pauses)} pauses shortened")
    from anchor import write_transcript
    write_transcript(a.slug, proj)
    print(f"wrote {os.path.relpath(edit_p, ROOT)}, EDIT_REPORT.md and TIMELINE.md (the edited transcript with timeline times)")


if __name__ == "__main__":
    main()
