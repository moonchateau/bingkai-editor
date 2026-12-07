#!/usr/bin/env python3
"""Make a synthetic raw talking-head recording to test the pipeline: a "speaker" (a face shape on a backdrop, with the
SOURCE timecode burned in so every cut can be checked by eye) reading a short script with the usual mess: chatter
before the take, a false start, a stutter, a full retake after "let me try that again", long pauses, chatter after.
The voice is FFmpeg's built-in flite synthesiser (robotic, English only).

  tools/py tools/dev/make_test_footage.py <out dir>      -> <out dir>/raw.mp4 + <out dir>/script.md

Then: tools/py tools/edit/new_project.py test-edit --video <out dir>/raw.mp4 --script <out dir>/script.md --lang en
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 48000
SCRIPT = [
    "Rent in big cities has doubled in ten years.",
    "But wages have barely moved.",
    "So where does the money go?",
    "Economists point to one simple thing: there are not enough homes.",
    "When supply is short, every new renter bids against the last one.",
    "That is the whole story in one sentence.",
]
# what the speaker actually says, in order: (text, pause after in s)
TAKE = [
    ("Okay is it recording", 1.4),
    ("Rent in big cities has doubled in ten years.", 0.5),
    ("But wages have barely", 0.3),
    ("But wages have barely moved.", 1.8),
    ("So so where does the money go?", 0.6),
    ("Economists point to one simple thing: there are not enough houses.", 0.7),
    ("Wait let me try that again", 1.0),
    ("Economists point to one simple thing: there are not enough homes.", 0.4),
    ("When supply is short, every new renter bids against the last one.", 2.5),
    ("That is the whole story in one sentence.", 1.2),
    ("Cut. Was that okay", 1.0),
]


def say(text, tmp):
    tf = os.path.join(tmp, "t.txt")
    with open(tf, "w", encoding="utf-8") as f:
        f.write(text)
    out = os.path.join(tmp, "s.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "flite=textfile=t.txt:voice=slt", "-ar", str(SR), "-ac", "1", out],
                   check=True, cwd=tmp)
    with wave.open(out) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16)


def font():
    for p in ("C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return p
    return None


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    od = os.path.abspath(sys.argv[1])
    os.makedirs(od, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        parts = [np.zeros(int(0.8 * SR), np.int16)]
        for text, pause in TAKE:
            parts += [say(text, tmp), np.zeros(int(pause * SR), np.int16)]
        audio = np.concatenate(parts)
        wav = os.path.join(tmp, "voice.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(audio.tobytes())
        dur = len(audio) / SR
        vf = "drawbox=x=760:y=180:w=400:h=520:color=0xD9B48F:t=fill,drawbox=x=660:y=700:w=600:h=380:color=0x2E4A6B:t=fill"
        f = font()
        if f:
            fe = f.replace(":", "\\:")
            vf += (f",drawtext=fontfile='{fe}':text='SOURCE %{{pts\\:hms}}':x=60:y=60:fontsize=64:fontcolor=white:box=1:boxcolor=black@0.6"
                   f",drawtext=fontfile='{fe}':text='frame %{{n}}':x=60:y=150:fontsize=40:fontcolor=white")
        out = os.path.join(od, "raw.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x5C6E58:s=1920x1080:r=30:d={dur:.3f}", "-i", wav,
                        "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                        "-shortest", out], check=True)
    with open(os.path.join(od, "script.md"), "w", encoding="utf-8") as fh:
        fh.write("# Why rent keeps rising\n\n" + "\n".join(SCRIPT) + "\n")
    print(f"{out} ({dur:.1f} s) and {os.path.join(od, 'script.md')}")


if __name__ == "__main__":
    main()
