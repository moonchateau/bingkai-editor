import { AUDIO_DEFAULTS, createCueIndex, cueFrame, syncF, type CueIndex, type Cues } from "../audio";
import { MIX_PROFILES, SYNC_PROFILES, bedDefaults, profileOf, type ProfileName } from "../audio/profiles";
import { AROLL_DEFAULTS, markJumpCuts, type ARoll, type ResolvedARoll } from "./aroll";
import type { Anchor, EventKind, MusicTrack, Overlay, Scene, SfxItem, Storyboard, Transition } from "./types";
import type { GroundName, PaletteName } from "../tokens/palettes";

/** Default edge per event kind (only `pop` rides the stressed syllable). */
const KIND_EDGE: Partial<Record<EventKind, "stress">> = { pop: "stress" };

/** Default offset (frames @25, scaled to the fps) and edge per event kind of a profile (doc 11 §2). */
export const kindDefaults = (profile: ProfileName): Record<EventKind, { offset: number; edge: "start" | "stress" | "end" }> =>
  Object.fromEntries(
    Object.entries(SYNC_PROFILES[profile].kindOffsetF).map(([k, offset]) => [k, { offset, edge: KIND_EDGE[k as EventKind] ?? "start" }]),
  ) as Record<EventKind, { offset: number; edge: "start" | "stress" | "end" }>;

const ANCHOR_FIELDS = ["word", "ctx", "nth", "edge", "offset", "kind", "snap", "after", "sec", "end", "seg"];
export const isAnchor = (v: unknown): v is Anchor =>
  !!v && typeof v === "object" && !Array.isArray(v) &&
  ("word" in v || "after" in v || "sec" in v || "end" in v || "seg" in v) &&
  Object.keys(v).every((k) => ANCHOR_FIELDS.includes(k));

/** bed drop under clip sound (doc 11 §5: ≈ 20 dB in the speech band); `bed: "out"` takes the bed out for a key bite */
const CLIP_BED_DUCK_DB = -20;
const CLIP_BED_OUT_DB = -60;
/** a scene / overlay without `end` lasts this long (the validator warns) */
const DEFAULT_SCENE_S = 5;
const DEFAULT_OVERLAY_S = 4;

const ANCHOR_KEY = /^(at|until)$|(At|Until)$/;
const ASSET = /^(kit:)?(assets|audio)\/.+\.[A-Za-z0-9]{2,5}$/;

/** `assets/x.png` -> `projects/<slug>/assets/x.png`; `kit:assets/x.png` -> `assets/x.png` (both are public/-relative). */
export const publicPath = (slug: string, s: string) => (s.startsWith("kit:") ? s.slice(4) : `projects/${slug}/${s}`);

const norm = (s: string) => s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");

export type ResolvedScene = {
  id: string; recipe: string; start: number; end: number; dur: number;
  props: Record<string, unknown>;
  /** event id -> frames relative to the scene start */
  events: Record<string, { at: number; until?: number }>;
  transitionIn?: Transition;
  /** an implicit speaker scene filling a gap between cutaways */
  implicit?: boolean;
  seed: string;
};
/** the own sound of a `FootageClip` cutaway (`audio: true`) or a bed window under an inserted A-roll clip. Frames absolute. */
export type ResolvedClip = {
  id: string; src: string;
  /** frame the sound starts (the scene start minus `audioLeadF`, a J-cut) and the source frame it plays from */
  at: number; srcFrom: number; len: number; gainDb: number;
  /** false: no sound here (the A-roll plays it, or there is none); the bed window may still apply */
  play: boolean;
  /** bed gain change under [at, at + len), dB (negative); null = the bed is left alone */
  bedDb: number | null;
};
export type ResolvedTrack = Omit<MusicTrack, "in" | "out" | "src"> & { src: string; in: number; out: number };
export type ResolvedSfx = { src: string; kit: boolean; at: number; gainDb?: number; peak: boolean };
export type ResolvedStoryboard = {
  slug: string; fps: number; look: NonNullable<Storyboard["look"]>; palette: PaletteName; ground: GroundName; profile: ProfileName; durationInFrames: number;
  aroll: ResolvedARoll;
  /** the picture, tiled: cutaways plus implicit TalkingHead scenes in every gap */
  scenes: ResolvedScene[];
  overlays: ResolvedScene[];
  music: ResolvedTrack[]; sfx: ResolvedSfx[];
  clips?: ResolvedClip[];
  /** every public/-relative asset used (checked for existence by calculateMetadata) */
  assets: string[];
};

/** onset / stress / end frame of a word anchor, with `ctx` (a run of consecutive words containing the word) and `nth` */
export const findWordFrame = (idx: CueIndex, a: { word: string; ctx?: string; nth?: number }, edge: "start" | "stress" | "end", offset: number): number => {
  if (!a.ctx) return cueFrame({ cues: idx, word: a.word, nth: a.nth, edge, offset });
  const run = a.ctx.split(/\s+/).map(norm).filter(Boolean);
  const target = norm(a.word);
  const within = run.indexOf(target);
  if (within < 0) throw new Error(`"${a.word}" is not one of the words of ctx "${a.ctx}"`);
  const norms = idx.words.map((w) => norm(w.text));
  let n = 0;
  for (let i = 0; i + run.length <= norms.length; i++) {
    if (run.every((t, k) => norms[i + k] === t) && ++n === (a.nth ?? 1)) {
      const w = idx.words[i + within];
      const base = edge === "end" ? w.frame_end : edge === "stress" ? w.frame_stress : w.frame_onset;
      return base + offset;
    }
  }
  throw new Error(`ctx "${a.ctx}"${a.nth ? "#" + a.nth : ""} not found`);
};

/** Resolve a whole storyboard against the edited A-roll. Throws with the scene id when an anchor does not resolve. */
export const resolveStoryboard = (sb: Storyboard, slug: string, voCues: Cues, aroll: ARoll, musicCues?: Cues): ResolvedStoryboard => {
  const fps = sb.fps;
  const profile = profileOf(sb.profile, sb.look);
  const sync = SYNC_PROFILES[profile];
  const KINDS = kindDefaults(profile);
  const idx: CueIndex = createCueIndex(voCues, fps);
  const mIdx = musicCues ? createCueIndex(musicCues, fps) : null;
  const assets = new Set<string>();
  const k = fps / aroll.fps;
  const segments = aroll.segments.map((s) => ({ ...s, from: Math.round(s.from * k), len: Math.round(s.len * k), srcFrom: Math.round(s.srcFrom * k) }));
  const arollEnd = segments.reduce((m, s) => Math.max(m, s.from + s.len), 0);
  const videoEnd = arollEnd + Math.round((sb.end?.tailSec ?? 0) * fps);
  let where = "storyboard";

  const explicit: (Scene | Overlay)[] = [...sb.scenes, ...(sb.overlays ?? [])];
  const byId = new Map(explicit.map((s) => [s.id, s]));
  const startCache = new Map<string, number>();
  const endCache = new Map<string, number>();
  const stack: string[] = [];

  const anchor = (a: Anchor, defKind: EventKind | null, isUntil = false): number => {
    const kind = a.kind ?? defKind;
    const def = kind ? KINDS[kind] : { offset: 0, edge: "start" as const };
    let f: number;
    if ("word" in a) {
      const off = a.offset ?? (isUntil ? 0 : Math.round(def.offset * fps / 25));
      try {
        f = findWordFrame(idx, a, a.edge ?? def.edge, off);
      } catch (e) {
        throw new Error(`${where}: word "${a.word}"${a.nth ? "#" + a.nth : ""}${a.ctx ? ` (ctx "${a.ctx}")` : ""} not found in the edited A-roll: ${(e as Error).message}`);
      }
    } else {
      const off = a.offset ?? 0;
      if ("sec" in a) f = Math.round(a.sec * fps) + off;
      else if ("after" in a) f = endOf(a.after) + off;
      else if ("seg" in a) {
        if (a.seg === "$end") f = arollEnd + off;
        else {
          const s = segments.find((x) => x.id === a.seg);
          if (!s) throw new Error(`${where}: no A-roll segment with id "${a.seg}" in edit.json`);
          f = (a.edge === "end" ? s.from + s.len : s.from) + off;
        }
      } else f = videoEnd + off;
    }
    if (a.snap && mIdx) f = a.snap === "eighth" ? mIdx.snapToEighth(f) : mIdx.snapToBeat(f);
    return f;
  };

  const guarded = <T,>(id: string, label: string, fn: () => T): T => {
    if (stack.includes(id + label)) throw new Error(`cyclic anchors through "${id}"`);
    stack.push(id + label);
    const prev = where;
    where = `"${id}" ${label}`;
    try {
      return fn();
    } finally {
      where = prev;
      stack.pop();
    }
  };
  function startOf(id: string): number {
    const hit = startCache.get(id);
    if (hit !== undefined) return hit;
    const s = byId.get(id);
    if (!s) throw new Error(`${where}: unknown scene or overlay "${id}"`);
    const isScene = sb.scenes.includes(s as Scene);
    const f = guarded(id, "start", () => anchor(s.start, isScene ? sync.defaultCutKind : "object"));
    startCache.set(id, f);
    return f;
  }
  function endOf(id: string): number {
    const hit = endCache.get(id);
    if (hit !== undefined) return hit;
    const s = byId.get(id);
    if (!s) throw new Error(`${where}: unknown scene or overlay "${id}"`);
    let f: number;
    if (s.end) f = guarded(id, "end", () => anchor(s.end as Anchor, null, true));
    else {
      const i = sb.scenes.indexOf(s as Scene);
      const st = startOf(id);
      f = st + Math.round((i >= 0 ? DEFAULT_SCENE_S : DEFAULT_OVERLAY_S) * fps);
      if (i >= 0 && i + 1 < sb.scenes.length) f = Math.min(f, startOf(sb.scenes[i + 1].id));
    }
    f = Math.min(f, videoEnd);
    endCache.set(id, f);
    return f;
  }

  const walk = (v: unknown, key: string | null, base: number): unknown => {
    if (typeof v === "string") {
      if (ASSET.test(v)) {
        const p = publicPath(slug, v);
        assets.add(p);
        return p;
      }
      return v;
    }
    if (Array.isArray(v)) return v.map((x) => walk(x, null, base));
    if (v && typeof v === "object") {
      if (key && ANCHOR_KEY.test(key) && isAnchor(v)) return anchor(v, "object", /(until)$/i.test(key)) - base;
      return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, walk(x, k, base)]));
    }
    return v;
  };

  const resolveOne = (s: Scene | Overlay): ResolvedScene => {
    const start = startOf(s.id);
    const end = Math.max(start + 1, endOf(s.id));
    const events: ResolvedScene["events"] = {};
    for (const e of s.events ?? []) {
      where = `"${s.id}" event "${e.id}"`;
      events[e.id] = {
        at: anchor(e.at, e.kind ?? "object") - start,
        ...(e.until ? { until: anchor(e.until, null, true) - start } : {}),
      };
    }
    where = `"${s.id}" props`;
    const props = walk(s.props ?? {}, null, start) as Record<string, unknown>;
    where = "storyboard";
    return { id: s.id, recipe: s.recipe, start, end, dur: Math.max(1, end - start), props, events, seed: `${slug}-${s.id}` };
  };

  // cutaways, then the speaker in every gap
  const cut = sb.scenes.map((s) => ({ src: s, r: resolveOne(s) }));
  const scenes: ResolvedScene[] = [];
  let cursor = 0;
  let n = 0;
  let prevSrc: Scene | null = null;
  const fill = (to: number) => {
    if (to <= cursor) return;
    const tin = prevSrc?.transitionOut;
    scenes.push({ id: `aroll-${++n}`, recipe: "TalkingHead", start: cursor, end: to, dur: to - cursor, props: {}, events: {}, implicit: true, seed: `${slug}-aroll-${n}`, ...(tin ? { transitionIn: tin } : {}) });
    prevSrc = null;
    cursor = to;
  };
  for (const { src, r } of cut) {
    fill(r.start);
    const tin = src.transitionIn ?? (prevSrc && r.start <= cursor ? prevSrc.transitionOut : undefined);
    scenes.push({ ...r, ...(tin ? { transitionIn: tin } : {}) });
    prevSrc = src;
    cursor = Math.max(cursor, r.end);
  }
  fill(videoEnd);
  // profiles whose transitions are silent (standard) mute a transition's own SFX unless it sets `sfx` itself
  for (const s of scenes) {
    const t = s.transitionIn;
    if (t && t.kind !== "cut" && t.sfx === undefined && !MIX_PROFILES[profile].transitionSfx) s.transitionIn = { ...t, sfx: false };
  }
  const overlays = (sb.overlays ?? []).map(resolveOne);

  // own sound of cutaways: FootageClip `audio: true` (B-roll is silent by default: the speaker keeps talking)
  const clips: ResolvedClip[] = [];
  for (const { src: s, r: rs } of cut) {
    const p = rs.props as { src?: unknown; startFromSec?: number; endAtSec?: number; audio?: boolean; audioDb?: number; audioLeadF?: number; bed?: string };
    if (s.recipe !== "FootageClip" || typeof p.src !== "string") continue;
    const play = p.audio === true;
    const bed = p.bed ?? (play ? "duck" : "keep");
    if (!play && bed === "keep") continue;
    const from = Math.round((p.startFromSec ?? 0) * fps);
    let at = rs.start - Math.max(0, Math.round(p.audioLeadF ?? 0));
    let srcFrom = from - (rs.start - at);
    if (srcFrom < 0) { at -= srcFrom; srcFrom = 0; }
    const end = p.endAtSec !== undefined ? Math.min(rs.end, rs.start + Math.round((p.endAtSec - (p.startFromSec ?? 0)) * fps)) : rs.end;
    clips.push({ id: s.id, src: p.src, at, srcFrom, len: Math.max(1, end - at), gainDb: p.audioDb ?? -12, play, bedDb: bed === "keep" ? null : bed === "out" ? CLIP_BED_OUT_DB : CLIP_BED_DUCK_DB });
  }
  // inserted clips in the A-roll carry their own sound (in aroll.wav): the music bed drops under them
  for (const s of segments) {
    if (s.kind !== "clip") continue;
    clips.push({ id: `seg-${s.id ?? s.from}`, src: aroll.audio, at: s.from, srcFrom: 0, len: s.len, gainDb: 0, play: false, bedDb: CLIP_BED_DUCK_DB });
  }

  const trackSrc = (src: string) => {
    const p = publicPath(slug, src);
    assets.add(p);
    return p;
  };
  where = "music";
  const music: ResolvedTrack[] = (sb.music ?? []).map((m) => ({
    ...bedDefaults(profile, m), ...m, src: trackSrc(m.src), in: anchor(m.in, null), out: anchor(m.out, null),
  }));
  // chapter hole: `transitionIn: {kind: "cut", hole}` stops the running bed `hole` frames before the cut; the next cue
  // (a track whose `in` lies within 24 f of the cut) starts the profile's cueAfterCutF from it
  for (const sc of scenes) {
    const hole = sc.transitionIn?.kind === "cut" ? sc.transitionIn.hole : undefined;
    if (!hole) continue;
    const c = sc.start;
    const next = music.filter((m) => m.kind !== "song" && Math.abs(m.in - c) <= 24);
    for (const m of music)
      if (m.kind !== "song" && !next.includes(m) && m.in < c && m.out > c - hole) m.out = Math.max(m.in + 1, c - hole);
    for (const m of next) m.in = c + Math.round(sync.cueAfterCutF * fps / 25);
  }
  // EndCard `silent: true`: all music ends at the card's start
  for (const { src: s, r } of cut) {
    if (s.recipe !== "EndCard" || s.props?.silent !== true) continue;
    for (const m of music) if (m.out > r.start) m.out = Math.max(m.in + 1, r.start);
    music.splice(0, music.length, ...music.filter((m) => m.in < r.start));
  }
  where = "sfx";
  const sfx: ResolvedSfx[] = (sb.sfx ?? []).map((x: SfxItem) => {
    const kit = !/[\/.]/.test(x.src);
    const shift = !kit && x.peakSec !== undefined && x.peak !== false ? Math.round(x.peakSec * fps) : 0;
    return { src: kit ? x.src : trackSrc(x.src), kit, at: anchor(x.at, null) - shift, gainDb: x.gainDb, peak: x.peak ?? kit };
  });

  assets.add(aroll.video);
  assets.add(aroll.audio);
  const style = { ...AROLL_DEFAULTS, ...(sb.aroll ?? {}), face: { ...AROLL_DEFAULTS.face, ...(sb.aroll?.face ?? {}) } };
  const resolvedARoll: ResolvedARoll = { ...aroll, fps, segments: markJumpCuts(segments), style };
  return {
    slug, fps, look: sb.look ?? "voxEarworm", palette: sb.palette ?? "periwinkle", ground: sb.ground ?? "black", profile, durationInFrames: Math.max(1, videoEnd), aroll: resolvedARoll,
    scenes, overlays, music, sfx, ...(clips.length ? { clips } : {}), assets: [...assets],
  };
};

export { syncF, AUDIO_DEFAULTS };
