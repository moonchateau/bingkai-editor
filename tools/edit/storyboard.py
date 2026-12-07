"""Resolve a storyboard (version 2) against the edited A-roll, in Python: the mirror of src/studio/resolve.ts used by
validate.py, anchor.py and render.py (QA sheets). Frames are at the storyboard fps."""
import os
import re

from common import ANCHOR_KEY_NAME, ROOT, is_anchor, load_json, norm, rnd

# default offset (frames @25) and edge per event kind (src/audio/profiles.ts, SYNC in src/audio/defaults.ts)
KIND = {"cut": (0, "start"), "object": (1, "start"), "text": (-7, "start"), "pop": (1, "stress"), "title": (10, "start"),
        "caption": (-4, "start"), "lyric": (1, "start"), "name": (4, "start"), "exit": (0, "start"),
        "phrase": (-3, "start"), "highlight": (1, "start"), "lowerThird": (2, "start")}
PROFILES = {  # default scene-start kind, min cut gap, burst gap, SFX budget / min, transitions sound, phrase offset
    "talking": {"cut_kind": "phrase", "gap": 6, "burst_gap": 3, "sfx_per_min": 3, "transition_sfx": True},
    "earworm": {"cut_kind": "cut", "gap": 6, "burst_gap": 6, "sfx_per_min": 60 / 13, "transition_sfx": True},
    "standard": {"cut_kind": "phrase", "gap": 6, "burst_gap": 3, "sfx_per_min": 1.5, "transition_sfx": False},
    "scrapbook": {"cut_kind": "phrase", "gap": 6, "burst_gap": 3, "sfx_per_min": 3, "transition_sfx": True, "phrase_off": -6},
}
DEFAULT_SCENE_S, DEFAULT_OVERLAY_S = 5, 4


class Unresolved(Exception):
    pass


class Resolver:
    """sb: storyboard dict; cues: the timeline cue dict (common.cues_from_words); segs: common.timeline(); fps"""

    def __init__(self, sb, cues, segs, fps):
        self.sb, self.fps = sb, fps
        self.words = cues["words"]
        self.norms = [norm(w["text"]) for w in self.words]
        self.segs = segs
        self.profile = sb.get("profile") or "talking"
        self.P = PROFILES[self.profile]
        self.aroll_end = max((s["from"] + s["len"] for s in segs), default=0)
        self.video_end = self.aroll_end + rnd((sb.get("end") or {}).get("tailSec", 0) * fps)
        self.scenes = sb.get("scenes", [])
        self.overlays = sb.get("overlays", []) or []
        self.by_id = {x["id"]: x for x in self.scenes + self.overlays}
        self._start, self._end, self._stack = {}, {}, []
        self.errors, self.report = [], []
        self.where = "storyboard"

    # --- anchors ---
    def word_index(self, a):
        """index of the word an anchor names (ctx + nth, or nth occurrence of the word); None if absent"""
        target = norm(a["word"])
        nth = a.get("nth", 1)
        if not a.get("ctx"):
            n = 0
            for i, t in enumerate(self.norms):
                if t == target:
                    n += 1
                    if n == nth:
                        return i
            return None
        run = [t for t in (norm(x) for x in a["ctx"].split()) if t]
        if target not in run:
            raise Unresolved(f'"{a["word"]}" is not one of the words of ctx "{a["ctx"]}"')
        within, n = run.index(target), 0
        for i in range(len(self.norms) - len(run) + 1):
            if self.norms[i:i + len(run)] == run:
                n += 1
                if n == nth:
                    return i + within
        return None

    def anchor(self, a, def_kind, is_until=False, label=""):
        kind = a.get("kind") or def_kind
        off0, edge0 = KIND[kind] if kind else (0, "start")
        if kind == "phrase":
            off0 = self.P.get("phrase_off", off0)
        if "word" in a:
            off = a["offset"] if "offset" in a else (0 if is_until else rnd(off0 * self.fps / 25))
            i = self.word_index(a)
            if i is None:
                raise Unresolved(f'word "{a["word"]}"{"#" + str(a["nth"]) if a.get("nth") else ""}'
                                 f'{" (ctx " + repr(a["ctx"]) + ")" if a.get("ctx") else ""} is not in the edited A-roll')
            w = self.words[i]
            edge = a.get("edge", edge0)
            base = w["frame_end"] if edge == "end" else w["stress_frame"] if edge == "stress" else w["onset_frame"]
            f = base + off
            self.report.append((self.where, label or "word", f'{a["word"]}{"#" + str(a["nth"]) if a.get("nth") else ""}/{edge}{off:+d}', f, i))
            return f
        off = a.get("offset", 0)
        if "sec" in a:
            return rnd(a["sec"] * self.fps) + off
        if "after" in a:
            return self.end_of(a["after"]) + off
        if "seg" in a:
            if a["seg"] == "$end":
                return self.aroll_end + off
            s = next((x for x in self.segs if x.get("id") == a["seg"]), None)
            if s is None:
                raise Unresolved(f'no edit.json segment with id "{a["seg"]}"')
            return (s["from"] + s["len"] if a.get("edge") == "end" else s["from"]) + off
        return self.video_end + off

    def _guard(self, key, where, fn):
        if key in self._stack:
            raise Unresolved(f"cyclic anchors through {key}")
        self._stack.append(key)
        prev, self.where = self.where, where
        try:
            return fn()
        finally:
            self.where = prev
            self._stack.pop()

    def start_of(self, sid):
        if sid in self._start:
            return self._start[sid]
        x = self.by_id.get(sid)
        if x is None:
            raise Unresolved(f'unknown scene or overlay "{sid}"')
        scene = x in self.scenes
        f = self._guard(sid + ":s", f'"{sid}" start', lambda: self.anchor(x["start"], self.P["cut_kind"] if scene else "object", label="start"))
        self._start[sid] = f
        return f

    def end_of(self, sid):
        if sid in self._end:
            return self._end[sid]
        x = self.by_id.get(sid)
        if x is None:
            raise Unresolved(f'unknown scene or overlay "{sid}"')
        if x.get("end"):
            f = self._guard(sid + ":e", f'"{sid}" end', lambda: self.anchor(x["end"], None, True, "end"))
        else:
            st = self.start_of(sid)
            scene = x in self.scenes
            f = st + rnd((DEFAULT_SCENE_S if scene else DEFAULT_OVERLAY_S) * self.fps)
            if scene:
                i = self.scenes.index(x)
                if i + 1 < len(self.scenes):
                    f = min(f, self.start_of(self.scenes[i + 1]["id"]))
        f = min(f, self.video_end)
        self._end[sid] = f
        return f

    def safe(self, fn, *args, **kw):
        """call fn; on an unresolved anchor record the error and return None"""
        try:
            return fn(*args, **kw)
        except Unresolved as e:
            self.errors.append(f"{self.where}: {e}")
            return None


def prop_anchors(v, key=None):
    """(key, anchor) for every anchor-valued prop"""
    if isinstance(v, list):
        for x in v:
            yield from prop_anchors(x)
    elif isinstance(v, dict):
        if key and ANCHOR_KEY_NAME.search(key) and is_anchor(v):
            yield key, v
        else:
            for k, x in v.items():
                yield from prop_anchors(x, k)


def registry():
    """(scene recipes -> events, overlay recipes -> events) parsed from src/recipes/index.ts"""
    t = open(os.path.join(ROOT, "src", "recipes", "index.ts"), encoding="utf-8").read()
    out = []
    for name in ("RECIPES", "OVERLAYS"):
        m = re.search(name + r": Record<string, Entry> = \{(.*?)\n\};", t, re.S)
        body = m.group(1) if m else ""
        out.append({k: set(re.findall(r'"([^"]+)"', ev)) for k, ev in re.findall(r"(\w+): \{ component: \w+, events: \[([^\]]*)\]", body)})
    return out


def load_timeline(slug, proj, sb_fps=None):
    """(cues, segs, fps): the timeline words of the current edit.json + transcripts, without publishing"""
    from common import cues_from_words, load_edit, map_words, timeline, transcript_words
    fps = sb_fps or proj["fps"]
    segs = timeline(load_edit(slug), fps)
    words = map_words(segs, transcript_words(slug, proj), fps)
    total = (segs[-1]["from"] + segs[-1]["len"]) if segs else 0
    return cues_from_words(words, fps, total / fps, slug), segs, fps


def load_sb(slug):
    return load_json(os.path.join(ROOT, "video-projects", slug, "storyboard.json"))
