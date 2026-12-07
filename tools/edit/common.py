"""Shared helpers for the talking-head editing tools (tools/edit/*). Pure stdlib.

Project layout (video-projects/<slug>/):
  project.json      sources (camera files, by absolute path), fps, language, audio + conform settings
  script.md         the script the speaker read (as the user gave it)
  transcript/       <source>.words.json + <source>.md: word timings of each camera file (git-ignored)
  edit.json         the edit decision list: kept ranges of the sources + inserted clips (source seconds)
  EDIT_REPORT.md    what the rough cut removed and why
  storyboard.json   the visual edit: cutaways, overlays, music, SFX (src/studio/types.ts)
  PLAN.md           the visual plan, line by line
  CREDITS.md        every asset and its licence
  assets/, audio/   project assets (music beds, SFX, pictures, B-roll, clips)
  cache/            processed audio + conformed segments (git-ignored, rebuilt on demand)
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys

# Windows consoles default to a legacy code page: print UTF-8 (arrows, accents) instead of failing
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ASSET = re.compile(r"^(kit:)?(assets|audio)/.+\.[A-Za-z0-9]{2,5}$")
ANCHOR_KEYS = {"word", "ctx", "nth", "edge", "offset", "kind", "snap", "after", "sec", "end", "seg"}
ANCHOR_KEY_NAME = re.compile(r"^(at|until)$|(At|Until)$")
AUDIO_SR = 48000

DEFAULT_PROJECT = {
    "language": None,  # None = detect; "en", "id", ...
    "whisper": "small",  # faster-whisper model: tiny, base, small, medium, large-v3, large-v3-turbo (.en variants: English only)
    "audio": {"loudness": -16.0, "truePeak": -1.5, "highpass": 70, "denoise": False, "channel": "mix"},
    "conform": {"height": 1080, "crf": 18, "preset": "veryfast"},
    "cut": {"maxGap": 0.45, "pad": 0.12, "retakes": True, "fillers": False},
}


def project_dir(slug):
    return os.path.join(ROOT, "video-projects", slug)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data, compact=False):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        if compact:
            json.dump(data, f, separators=(",", ":"), ensure_ascii=False)
        else:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")


def write_if_changed(path, text):
    """write only when the content differs: an unchanged file keeps its mtime"""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def deep_merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = deep_merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load_project(slug):
    pdir = project_dir(slug)
    pj = os.path.join(pdir, "project.json")
    if not os.path.exists(pj):
        sys.exit(f"no project {slug}: {os.path.relpath(pj, ROOT)} is missing (tools/py tools/edit/new_project.py)")
    return deep_merge(DEFAULT_PROJECT, load_json(pj))


def source_path(proj, src_id):
    for s in proj.get("sources", []):
        if s["id"] == src_id:
            return s["path"]
    sys.exit(f"edit.json names source {src_id!r}, which project.json does not list")


def rnd(x):
    """JS Math.round"""
    return int(math.floor(x + 0.5))


def norm(s):
    """word key, the same as the TS side (lower case, letters and digits only)"""
    return re.sub(r"[\W_]+", "", s.lower())


def tc(sec):
    """seconds -> h:mm:ss.s / m:ss.s"""
    sec = max(0.0, sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:04.1f}" if h else f"{int(m)}:{s:04.1f}"


def sha(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(json.dumps(p, sort_keys=True).encode() if not isinstance(p, bytes) else p)
    return h.hexdigest()[:16]


def file_key(path):
    st = os.stat(path)
    return [os.path.abspath(path), st.st_size, int(st.st_mtime)]


# --- media -----------------------------------------------------------------------------------------------------------

def need(tool):
    if not shutil.which(tool):
        sys.exit(f"{tool} not found on PATH (install FFmpeg)")


def bash():
    """the bash for tools/*.sh: the one on PATH, else (Windows, called from cmd.exe or npm) Git for Windows' own bash.
    Never WSL's System32/bash.exe, which runs in another filesystem."""
    found = shutil.which("bash")
    if found and "system32" not in found.lower():
        return found
    if sys.platform == "win32":
        git = shutil.which("git")
        roots = [os.path.dirname(os.path.dirname(git))] if git else []
        roots += [os.path.join(os.environ.get(v, ""), "Git") for v in ("ProgramFiles", "ProgramW6432", "LOCALAPPDATA")]
        for r in roots:
            for c in (os.path.join(r, "bin", "bash.exe"), os.path.join(r, "usr", "bin", "bash.exe")):
                if os.path.exists(c):
                    return c
    sys.exit("bash not found: install Git for Windows (it brings Git Bash) or run this from Git Bash")


def ffprobe(path):
    """{duration, fps, width, height, audio (bool), vcodec}"""
    need("ffprobe")
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    fps = None
    if v:
        for key in ("avg_frame_rate", "r_frame_rate"):
            num, _, den = (v.get(key) or "0/0").partition("/")
            if den and float(den) and float(num):
                fps = float(num) / float(den)
                break
    w, h = (v or {}).get("width"), (v or {}).get("height")
    rot = 0
    for sd in (v or {}).get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    return {"duration": float(j["format"].get("duration", 0) or 0), "fps": fps, "width": w, "height": h,
            "audio": a is not None, "vcodec": (v or {}).get("codec_name"), "channels": (a or {}).get("channels")}


def nice_fps(fps):
    """29.97002997 -> 29.97; 30.0 -> 30"""
    if fps is None:
        return 30
    for f in (23.976, 24, 25, 29.97, 30, 48, 50, 59.94, 60):
        if abs(fps - f) < 0.02:
            return int(f) if f == int(f) else f
    return round(fps, 3)


def run(cmd, quiet=True):
    r = subprocess.run(cmd, capture_output=quiet, text=True)
    if r.returncode != 0:
        sys.exit(f"command failed ({r.returncode}): {' '.join(cmd[:8])} ...\n{(r.stderr or '')[-2000:]}")
    return r


# --- the edit: source seconds -> timeline frames -----------------------------------------------------------------

def load_edit(slug):
    p = os.path.join(project_dir(slug), "edit.json")
    if not os.path.exists(p):
        sys.exit(f"{os.path.relpath(p, ROOT)} missing: run tools/py tools/edit/rough_cut.py {slug}")
    return load_json(p)


def timeline(edit, fps):
    """the segments of edit.json on the timeline: [{id, kind, src, in, out, srcFrom, len, from}] (frames at fps).
    A camera segment is {"src": "<source id>", "in": s, "out": s}; an inserted clip is {"clip": "assets/...", "in", "out"}."""
    out, t = [], 0
    for i, s in enumerate(edit.get("segments", [])):
        clip = "clip" in s
        a, b = float(s["in"]), float(s["out"])
        f0, f1 = rnd(a * fps), rnd(b * fps)
        if f1 <= f0:
            continue
        out.append({"i": i, "id": s.get("id"), "kind": "clip" if clip else "camera", "src": s["clip"] if clip else s["src"],
                    "in": a, "out": b, "srcFrom": f0, "len": f1 - f0, "from": t, "gainDb": s.get("gainDb", 0)})
        t += f1 - f0
    return out


def map_words(segs, words_by_src, fps):
    """transcript words (source seconds) -> timeline words (seconds) for the camera segments; a word belongs to the
    segment that holds its midpoint, clipped to the segment's bounds"""
    out = []
    for s in segs:
        if s["kind"] != "camera":
            continue
        a, b = s["srcFrom"] / fps, (s["srcFrom"] + s["len"]) / fps
        shift = s["from"] / fps - a
        for w in words_by_src.get(s["src"], []):
            mid = (w["start"] + w["end"]) / 2
            if a <= mid < b:
                st, en = max(a, w["start"]), min(b, w["end"])
                on = min(max(a, w.get("onset", w["start"])), en)
                stress = min(max(on, w.get("stress", on)), en)
                out.append({"text": w["text"], "start": round(st + shift, 3), "end": round(en + shift, 3),
                            "prob": w.get("prob", 1.0), "onset": round(on + shift, 3), "stress": round(stress + shift, 3),
                            "src": s["src"], "srcStart": w["start"]})
    return out


def cues_from_words(words, fps, duration_s, name, pause_ms=250):
    """a cue file (src/audio/cues.ts, version 2) from timeline words: words, phrases, pauses, speech mask"""
    fr = lambda t: rnd(t * fps)  # noqa: E731
    n = max(1, rnd(duration_s * fps))
    ws = [{"text": w["text"], "start": w["start"], "end": w["end"], "frame_start": fr(w["start"]), "frame_end": fr(w["end"]),
           "prob": w.get("prob", 1.0), "onset": w["onset"], "onset_frame": fr(w["onset"]), "stress": w["stress"],
           "stress_frame": fr(w["stress"])} for w in words]
    phrases, pauses, start = [], [], 0
    gap = pause_ms / 1000
    for i in range(1, len(ws) + 1):
        if i == len(ws) or ws[i]["start"] - ws[i - 1]["end"] >= gap:
            p = ws[start:i]
            if p:
                phrases.append({"text": " ".join(w["text"] for w in p), "start": p[0]["start"], "end": p[-1]["end"],
                                "frame_start": p[0]["frame_start"], "frame_end": p[-1]["frame_end"], "word_start": start, "word_end": i - 1})
            if i < len(ws):
                s, e = ws[i - 1]["end"], ws[i]["start"]
                pauses.append({"start": s, "end": e, "frame_start": fr(s), "frame_end": fr(e), "duration": round(e - s, 3)})
            start = i
    speech = [0] * n
    for w in ws:
        for f in range(max(0, w["frame_start"]), min(n, w["frame_end"] + 1)):
            speech[f] = 1
    empty = {"total": [], "low": [], "mid": [], "high": []}
    return {"version": 2, "name": name, "fps": fps, "duration_s": round(duration_s, 3), "duration_frames": n, "words": ws,
            "phrases": phrases, "pauses": pauses, "pause_ms": pause_ms, "tempo_bpm": 0, "tempo_map": [], "beats": [],
            "downbeats": [], "eighths": [], "onsets": [], "envelope": empty, "speech": speech}


def transcript_words(slug, proj):
    """{source id: [words]} of every transcribed camera source"""
    tdir = os.path.join(project_dir(slug), "transcript")
    out = {}
    for s in proj.get("sources", []):
        p = os.path.join(tdir, f"{s['id']}.words.json")
        if os.path.exists(p):
            out[s["id"]] = load_json(p)["words"]
    return out


# --- storyboard ----------------------------------------------------------------------------------------------------

def is_anchor(v):
    return isinstance(v, dict) and bool(v.keys() & {"word", "after", "sec", "end", "seg"}) and set(v) <= ANCHOR_KEYS


def walk_strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, list):
        for x in v:
            yield from walk_strings(x)
    elif isinstance(v, dict):
        for x in v.values():
            yield from walk_strings(x)


def referenced_assets(sb):
    """project-relative / kit: asset strings used anywhere in the storyboard"""
    return sorted({s for s in walk_strings(sb) if ASSET.match(s)})
