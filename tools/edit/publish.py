#!/usr/bin/env python3
"""Publish a talking-head edit for Remotion: conform the A-roll, splice its sound, map the words, copy the storyboard.

  tools/py tools/edit/publish.py <slug> [--draft] [--clean] [--jobs N]

Writes public/projects/<slug>/ (git-ignored):
  aroll.mp4        the edited picture: every edit.json segment cut from its source, scaled to project.json
                   conform.height (default 1080) 16:9, joined. No sound. Timeline frame N = its frame N.
                   Segments are encoded once and cached (video-projects/<slug>/cache/conform/): changing the cut only
                   encodes the segments that changed. --draft: 540p, fast, for previews (a separate cache).
  aroll.wav        the edited sound: each source high-passed (+ denoised if audio.denoise) and normalised to
                   audio.loudness LUFS (two-pass loudnorm, cached), then spliced sample-accurately with 4 ms fades
  aroll.json       the segments on the timeline (src/studio/aroll.tsx)
  vo.cues.json     the kept words on the timeline: what storyboard anchors resolve against
  storyboard.json  + every project asset it uses; catalogued kit: files are fetched when missing
--clean removes published files that are no longer used. Then preview or render with tools/edit/render.py.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys
import time
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (AUDIO_SR, ROOT, cues_from_words, ffprobe, file_key, load_edit, load_json, load_project, map_words, need,  # noqa: E402
                    project_dir, referenced_assets, rnd, run, sha, tc, timeline, transcript_words, write_if_changed)

FADE_S = 0.004


def src_file(pdir, proj, seg):
    if seg["kind"] == "clip":
        p = os.path.join(pdir, seg["src"])
    else:
        p = next(s["path"] for s in proj["sources"] if s["id"] == seg["src"])
        p = p if os.path.isabs(p) else os.path.join(pdir, p)
    if not os.path.exists(p):
        sys.exit(f"source file not found: {p}")
    return p


# --- sound ------------------------------------------------------------------------------------------------------------

def processed_audio(pdir, path, ac, clip=False):
    """mono 48 kHz s16 WAV of a source: channel pick, high-pass, optional denoise, two-pass loudnorm (cached)"""
    if (ffprobe(path).get("channels") or 2) < 2:
        pan = "pan=mono|c0=c0"  # a mono recording: nothing to pick or mix
    elif clip:
        pan = "pan=mono|c0=0.5*c0+0.5*c1"
    else:
        pan = {"left": "pan=mono|c0=c0", "right": "pan=mono|c0=c1"}.get(ac.get("channel", "mix"), "pan=mono|c0=0.5*c0+0.5*c1")
    chain = [pan]
    if ac.get("highpass") and not clip:
        chain.append(f"highpass=f={ac['highpass']}")
    if ac.get("denoise") and not clip:
        chain.append("afftdn=nf=-25")
    target = f"I={ac['loudness']}:TP={ac['truePeak']}:LRA=11"
    key = sha(file_key(path), chain, target, 2)
    out = os.path.join(pdir, "cache", "audio", f"{os.path.splitext(os.path.basename(path))[0]}.{key}.wav")
    if os.path.exists(out):
        return out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print(f"  sound: measuring {os.path.basename(path)} (loudness pass 1)", flush=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", ",".join(chain + [f"loudnorm={target}:print_format=json"]),
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if r.returncode or not m:
        sys.exit(f"loudness measurement failed for {path}:\n{r.stderr[-1500:]}")
    meas = json.loads(m.group(0))
    ln = (f"loudnorm={target}:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:measured_LRA={meas['input_lra']}"
          f":measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:linear=true")
    print(f"  sound: normalising {os.path.basename(path)} ({meas['input_i']} -> {ac['loudness']} LUFS)", flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-af", ",".join(chain + [ln]), "-ar", str(AUDIO_SR), "-ac", "1",
         "-c:a", "pcm_s16le", out + ".part.wav"])
    os.replace(out + ".part.wav", out)
    return out


def splice_audio(pdir, proj, segs, fps, dst):
    """aroll.wav: each segment's samples at its timeline position, 4 ms fades at every cut"""
    ac = proj["audio"]
    files = {}
    for s in segs:
        k = (s["kind"], s["src"])
        if k not in files:
            files[k] = processed_audio(pdir, src_file(pdir, proj, s), ac, clip=s["kind"] == "clip")
    fade = max(1, int(FADE_S * AUDIO_SR))
    ramp = np.linspace(0, 1, fade, dtype=np.float32)
    tmp = dst + ".part.wav"
    readers = {k: wave.open(f, "rb") for k, f in files.items()}
    try:
        with wave.open(tmp, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(AUDIO_SR)
            for s in segs:
                t0 = rnd(s["from"] * AUDIO_SR / fps)
                n = rnd((s["from"] + s["len"]) * AUDIO_SR / fps) - t0
                rd = readers[(s["kind"], s["src"])]
                s0 = rnd(s["srcFrom"] * AUDIO_SR / fps)
                buf = np.zeros(n, np.float32)
                if s0 < rd.getnframes():
                    rd.setpos(s0)
                    got = np.frombuffer(rd.readframes(n), np.int16).astype(np.float32)
                    buf[:len(got)] = got
                if s.get("gainDb"):
                    buf *= 10 ** (s["gainDb"] / 20)
                f = min(fade, n // 2)
                if f:
                    buf[:f] *= ramp[:f]
                    buf[-f:] *= ramp[:f][::-1]
                out.writeframes(np.clip(buf, -32768, 32767).astype(np.int16).tobytes())
    finally:
        for r in readers.values():
            r.close()
    os.replace(tmp, dst)


# --- picture ----------------------------------------------------------------------------------------------------------

def conform_segments(pdir, proj, segs, fps, draft, jobs):
    """encode every segment (cached) and join them into one file; returns the joined file in the cache"""
    cc = proj["conform"]
    H = 540 if draft else int(cc.get("height", 1080))
    W = rnd(H * 16 / 9 / 2) * 2
    crf, preset = (28, "ultrafast") if draft else (int(cc.get("crf", 18)), cc.get("preset", "veryfast"))
    cdir = os.path.join(pdir, "cache", "conform")
    os.makedirs(cdir, exist_ok=True)
    gop = max(1, rnd(fps * 2))
    jobs_list = []
    for s in segs:
        path = src_file(pdir, proj, s)
        vf = (f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}" if s["kind"] == "camera"
              else f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black")
        key = sha(file_key(path), s["srcFrom"], s["len"], fps, vf, crf, preset, gop, 3)
        out = os.path.join(cdir, f"{key}.mp4")
        s["_file"] = out
        if not os.path.exists(out):
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{s['srcFrom'] / fps:.6f}", "-i", path, "-map", "0:v:0", "-frames:v", str(s["len"]),
                   "-vf", vf + ",setsar=1", "-an", "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
                   "-g", str(gop), "-r", str(fps), "-video_track_timescale", "90000", out + ".part.mp4"]
            jobs_list.append((s, cmd, out))
    if jobs_list:
        print(f"  picture: encoding {len(jobs_list)} of {len(segs)} segments ({W}x{H}, {jobs} at a time; the rest are cached)", flush=True)
        t0, done = time.time(), 0

        def work(item):
            s, cmd, out = item
            run(cmd)
            os.replace(out + ".part.mp4", out)
            return s

        with cf.ThreadPoolExecutor(max_workers=jobs) as ex:
            for _ in ex.map(work, jobs_list):
                done += 1
                if done % 10 == 0 or done == len(jobs_list):
                    print(f"    {done}/{len(jobs_list)} segments ({time.time() - t0:.0f} s)", flush=True)
    lst = os.path.join(cdir, f"join-{'draft' if draft else 'final'}.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for s in segs:
            f.write(f"file '{s['_file'].replace(os.sep, '/')}'\n")
    joined = os.path.join(cdir, f"aroll-{sha([s['_file'] for s in segs])}.mp4")
    if not os.path.exists(joined):
        for old in os.listdir(cdir):
            if old.startswith("aroll-") and old.endswith(".mp4"):
                os.remove(os.path.join(cdir, old))
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", joined + ".part.mp4"])
        os.replace(joined + ".part.mp4", joined)
    return joined, W, H


def place(src, dst):
    """put a file in public/: a hard link when possible (no copy on the same drive), else a copy; skip if current"""
    if os.path.exists(dst):
        a, b = os.stat(src), os.stat(dst)
        if a.st_size == b.st_size and int(a.st_mtime) <= int(b.st_mtime):
            return False
        os.remove(dst)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--draft", action="store_true", help="540p fast conform for previews")
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--jobs", type=int, default=max(1, min(3, (os.cpu_count() or 2) // 4)))
    a = ap.parse_args()
    need("ffmpeg")
    proj = load_project(a.slug)
    pdir = project_dir(a.slug)
    out = os.path.join(ROOT, "public", "projects", a.slug)
    fps = proj["fps"]
    sb_path = os.path.join(pdir, "storyboard.json")
    sb = load_json(sb_path)
    if sb.get("version") != 2:
        sys.exit("storyboard.json must be version 2 (src/studio/types.ts)")
    if sb.get("fps") != fps:
        print(f"warning: storyboard fps {sb.get('fps')} != project fps {fps}: the project's wins for the A-roll")
    segs = timeline(load_edit(a.slug), fps)
    if not segs:
        sys.exit("edit.json has no segments")
    total = segs[-1]["from"] + segs[-1]["len"]
    print(f"{a.slug}: {len(segs)} segments, {tc(total / fps)} @ {fps} fps{' (draft)' if a.draft else ''}")
    os.makedirs(out, exist_ok=True)
    keep = set()

    t0 = time.time()
    joined, W, H = conform_segments(pdir, proj, segs, fps, a.draft, a.jobs)
    place(joined, os.path.join(out, "aroll.mp4"))
    keep.add(os.path.join(out, "aroll.mp4"))
    wav = os.path.join(out, "aroll.wav")
    splice_audio(pdir, proj, segs, fps, wav)
    keep.add(wav)

    words = map_words(segs, transcript_words(a.slug, proj), fps)
    from anchor import write_transcript
    write_transcript(a.slug, proj)
    cues = cues_from_words(words, fps, total / fps, f"{a.slug}-aroll")
    write_if_changed(os.path.join(out, "vo.cues.json"), json.dumps(cues, separators=(",", ":")))
    keep.add(os.path.join(out, "vo.cues.json"))
    aroll = {"version": 1, "fps": fps, "durationInFrames": total, "width": W, "height": H,
             "video": f"projects/{a.slug}/aroll.mp4", "audio": f"projects/{a.slug}/aroll.wav",
             "segments": [{k: s[k] for k in ("kind", "src", "from", "len", "srcFrom")} | ({"id": s["id"]} if s.get("id") else {}) for s in segs]}
    write_if_changed(os.path.join(out, "aroll.json"), json.dumps(aroll, indent=1))
    keep.add(os.path.join(out, "aroll.json"))

    # storyboard + assets
    kit_missing = [r for r in referenced_assets(sb) if r.startswith("kit:") and not os.path.exists(os.path.join(ROOT, "public", r[4:]))]
    if kit_missing:
        print(f"  {len(kit_missing)} kit file(s) not on disk: fetching")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "library", "fetch.py"), "--for-project", a.slug], cwd=ROOT, check=False)
    for x in sb.get("sfx", []) or []:
        srcp = x.get("src", "")
        if "peakSec" in x or not any(c in srcp for c in "/.") or x.get("peak") is False:
            continue
        base = os.path.join(ROOT, "public", srcp[4:]) if srcp.startswith("kit:") else os.path.join(pdir, srcp)
        side = os.path.splitext(base)[0] + ".json"
        if os.path.exists(side):
            pk = load_json(side).get("peak_s")
            if pk is not None:
                x["peakSec"] = pk
    warn, copied = [], 0
    for rel in referenced_assets(sb):
        if rel.startswith("kit:"):
            if not os.path.exists(os.path.join(ROOT, "public", rel[4:])):
                warn.append(f"kit asset not found: public/{rel[4:]}")
            continue
        s = os.path.join(pdir, rel)
        if os.path.exists(s):
            d = os.path.join(out, rel)
            copied += place(s, d)
            keep.add(d)
        else:
            warn.append(f"asset not found (renders as a placeholder): {rel}")
    write_if_changed(os.path.join(out, "storyboard.json"), json.dumps(sb, indent=1, ensure_ascii=False))
    keep.add(os.path.join(out, "storyboard.json"))
    manifest = {"slug": a.slug, "draft": a.draft, "fps": fps, "frames": total, "size": [W, H], "segments": len(segs),
                "words": len(words), "files": sorted(os.path.relpath(p, out).replace(os.sep, "/") for p in keep)}
    mp = os.path.join(out, "manifest.json")
    write_if_changed(mp, json.dumps(manifest, indent=1))
    keep.add(mp)
    removed = 0
    if a.clean:
        keep_abs = {os.path.abspath(p) for p in keep}
        for dp, _, fs in os.walk(out):
            for fn in fs:
                p = os.path.abspath(os.path.join(dp, fn))
                if p not in keep_abs:
                    os.remove(p)
                    removed += 1
    print(f"published -> {os.path.relpath(out, ROOT)}: {tc(total / fps)}, {len(words)} words on the timeline, "
          f"{copied} asset(s) copied{f', {removed} removed' if removed else ''} ({time.time() - t0:.0f} s)")
    for w in warn:
        print("  warning:", w)


if __name__ == "__main__":
    main()
