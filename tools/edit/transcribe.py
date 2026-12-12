#!/usr/bin/env python3
"""Word timings of every camera file of a project (faster-whisper, CPU, int8).

  tools/py tools/edit/transcribe.py <slug> [--source cam] [--model small] [--lang id] [--force]

Writes video-projects/<slug>/transcript/<source>.words.json and <source>.md (a readable transcript with timecodes).
Words carry `start`/`end` (whisper), `onset` (the speech-energy attack near the start: whisper starts are often early)
and `stress` (the loudest syllable). Skips a source whose transcript is newer than its file (--force redoes it).

Model: project.json "whisper" (new projects: `small` for English or an undetected language, `medium` for any other
`--lang`; `medium` or `large-v3` are more accurate and slower; `*.en` models are English-only).
Language: project.json "language" or --lang (default: detected from the first 30 s).
The script's names and rare words are given to whisper as a glossary, so they come out spelled as in the script.
Speed on a laptop CPU, `small`: roughly 3-6x faster than real time. Models download on first use (~250-1500 MB).
"""
import argparse
import collections
import os
import re
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load_project, need, project_dir, save_json, tc  # noqa: E402

SR = 16000
HOP = 160  # 10 ms
WIN = 512
FILLER_PROMPT = "Umm, let me think like, hmm... Okay, uh, here's what I'm, like, thinking. "


def decode(path, channel="mix"):
    need("ffmpeg")
    pan = {"left": ["-af", "pan=mono|c0=c0"], "right": ["-af", "pan=mono|c0=c1"]}.get(channel, ["-ac", "1"])
    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-vn", *pan, "-ar", str(SR), "-f", "f32le", "-"])
    return np.frombuffer(pcm, np.float32)


def band_energy_db(y):
    """300-3400 Hz energy per 10 ms hop (dB), computed in chunks, 3-hop smoothed"""
    n = max(0, 1 + (len(y) - WIN) // HOP)
    freqs = np.fft.rfftfreq(WIN, 1 / SR)
    band = (freqs >= 300) & (freqs < 3400)
    win = np.hanning(WIN).astype(np.float32)
    out = np.empty(n, np.float32)
    step = 20000
    for i0 in range(0, n, step):
        i1 = min(n, i0 + step)
        idx = (np.arange(i0, i1)[:, None] * HOP) + np.arange(WIN)[None, :]
        spec = np.abs(np.fft.rfft(y[idx] * win, axis=1))[:, band]
        out[i0:i1] = 10 * np.log10((spec.astype(np.float64) ** 2).sum(1) + 1e-12)
    return np.convolve(out, np.ones(3) / 3, mode="same")


def refine(words, es, back=0.10, fwd=0.50, rise_db=3.0, look_s=0.06):
    """onset = the foot of the largest energy rise near the whisper start; stress = the energy peak inside the word
    (same method as tools/audio/make_cues.py refine_words, at 100 hops/s)"""
    fs = SR / HOP
    n = len(es)
    look = max(2, int(look_s * fs))
    for w in words:
        i0 = max(1, int((w["start"] - back) * fs))
        i1 = min(n - 2, max(i0 + 1, int(min(w["end"] - 0.04, w["start"] + fwd) * fs)))
        best = None
        for i in range(i0, i1 + 1):
            if es[i] <= es[i - 1] and es[i] <= es[i + 1]:
                r = float(es[i:min(n, i + look)].max() - es[i])
                if r >= rise_db and (best is None or r > best[0]):
                    best = (r, i)
        onset = best[1] / fs if best else w["start"]
        onset = min(onset, w["end"] - 0.02)
        s0 = int(onset * fs)
        s1 = max(s0 + 1, min(n - 1, int(w["end"] * fs)))
        stress = (s0 + int(np.argmax(es[s0:s1 + 1]))) / fs if s1 > s0 else onset
        w["onset"], w["stress"] = round(onset, 3), round(stress, 3)


def glossary(script, limit=60):
    """names and rare words of the script (capitalised mid-sentence, or containing digits / long), for whisper's prompt"""
    text = re.sub(r"\[[^\]]*\]|[#*_>`]", " ", script)
    counts = collections.Counter()
    for sent in re.split(r"(?<=[.!?])\s+", text):
        toks = re.findall(r"[\w'’-]+", sent)
        for i, t in enumerate(toks):
            if (i > 0 and t[:1].isupper()) or any(c.isdigit() for c in t) or len(t) >= 11:
                counts[t] += 1
    return ", ".join(w for w, _ in counts.most_common(limit))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--source", help="only this source id")
    ap.add_argument("--model")
    ap.add_argument("--lang")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    proj = load_project(a.slug)
    pdir = project_dir(a.slug)
    model_name = a.model or proj.get("whisper") or "small"
    lang = a.lang or proj.get("language")
    script_p = os.path.join(pdir, "script.md")
    script = open(script_p, encoding="utf-8").read() if os.path.exists(script_p) else ""
    gl = glossary(script)
    prompt = (FILLER_PROMPT if proj["cut"].get("fillers") else "") + (f"Glossary: {gl}." if gl else "")
    model = None
    for s in proj["sources"]:
        if a.source and s["id"] != a.source:
            continue
        path = s["path"] if os.path.isabs(s["path"]) else os.path.join(pdir, s["path"])
        out = os.path.join(pdir, "transcript", f"{s['id']}.words.json")
        if not a.force and os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(path):
            print(f"{s['id']}: transcript is current (--force to redo)")
            continue
        if model is None:
            os.environ.setdefault("HF_HOME", os.path.join(os.environ.get("WHISPER_MODELS") or os.path.join(ROOT, "tools", ".models"), "hf"))
            from faster_whisper import WhisperModel
            print(f"loading whisper {model_name} (first use downloads it)...", flush=True)
            # models live next to the tools (the drive the project is on), not in the user cache on the system drive
            models = os.environ.get("WHISPER_MODELS") or os.path.join(ROOT, "tools", ".models")
            os.makedirs(models, exist_ok=True)
            model = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=max(1, (os.cpu_count() or 2) - 1),
                                 download_root=models)
        print(f"{s['id']}: decoding {os.path.basename(path)}", flush=True)
        y = decode(path, proj["audio"].get("channel", "mix"))
        dur = len(y) / SR
        t0 = time.time()
        it, info = model.transcribe(y, language=lang or None, word_timestamps=True, beam_size=5, vad_filter=True,
                                    vad_parameters={"min_silence_duration_ms": 300, "speech_pad_ms": 200},
                                    condition_on_previous_text=False, initial_prompt=prompt or None)
        words, phrases, last = [], [], 0.0
        for seg in it:
            phrases.append({"text": seg.text.strip(), "start": round(seg.start, 3), "end": round(seg.end, 3),
                            "avg_logprob": round(seg.avg_logprob, 3), "no_speech_prob": round(seg.no_speech_prob, 3)})
            for w in seg.words or []:
                t = w.word.strip()
                if t:
                    words.append({"text": t, "start": round(w.start, 3), "end": round(max(w.end, w.start + 0.02), 3), "prob": round(w.probability, 3)})
            if seg.end - last > 60:
                last = seg.end
                el = time.time() - t0
                print(f"  {tc(seg.end)} / {tc(dur)}  ({seg.end / max(el, 1e-3):.1f}x real time)", flush=True)
        refine(words, band_energy_db(y))
        save_json(out, {"source": s["id"], "file": os.path.basename(path), "model": model_name, "language": info.language,
                        "duration": round(dur, 3), "words": words, "phrases": phrases}, compact=False)
        md = os.path.join(pdir, "transcript", f"{s['id']}.md")
        with open(md, "w", encoding="utf-8") as f:
            f.write(f"# Transcript: {s['id']} ({os.path.basename(path)})\n\nwhisper {model_name}, language {info.language}, "
                    f"{len(words)} words. Times are SOURCE times (before the cut).\n\n")
            for p in phrases:
                f.write(f"- `{tc(p['start'])}–{tc(p['end'])}` {p['text']}\n")
        print(f"{s['id']}: {len(words)} words, language {info.language} ({info.language_probability:.2f}), "
              f"{dur / max(time.time() - t0, 1e-3):.1f}x real time -> {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
