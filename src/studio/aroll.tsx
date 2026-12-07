import React, { createContext, useContext } from "react";
import { AbsoluteFill, Audio, OffthreadVideo, interpolate, staticFile, useCurrentFrame } from "remotion";
import { dbToGain } from "../audio";
import { TornBox } from "../earworm";
import { FilmFinish } from "../effects";
import { DesignSpace } from "../lib/stage";
import { voxEarworm } from "../tokens/colors";
import { useTheme } from "../tokens/theme";
import type { ARollStyle, Framing } from "./types";

/**
 * The A-roll: the speaker's camera files cut by edit.json and CONFORMED by tools/edit/publish.py into one edited video
 * (public/projects/<slug>/aroll.mp4, no sound: timeline frame N = its frame N) and one spliced, loudness-normalised
 * sound file (aroll.wav). aroll.json lists the segments the conform was made from, so the picture knows where the
 * jump cuts and inserted clips are. Frames are at the storyboard fps.
 */
export type ARollSegment = {
  /** optional id from edit.json: anchors `{"seg": id}` */
  id?: string;
  /** `camera`: the speaker (framing applies). `clip`: an inserted clip with its own sound (always shown full frame) */
  kind: "camera" | "clip";
  /** the edit.json source id (`cam`, ...) or the clip path */
  src: string;
  /** timeline frame where the segment starts, its length, and the source frame it was cut from */
  from: number;
  len: number;
  srcFrom: number;
};
export type ARoll = {
  version: 1;
  fps: number;
  durationInFrames: number;
  /** public/-relative: the conformed picture and the edited sound */
  video: string;
  audio: string;
  segments: ARollSegment[];
};
/** a segment with its jump-cut parity: `alt` segments take the other framing when `jumpCuts` is `alternate` */
export type ResolvedSegment = ARollSegment & { alt: boolean };
export type ResolvedARoll = Omit<ARoll, "segments"> & { segments: ResolvedSegment[]; style: Required<ARollStyle> };

export const AROLL_DEFAULTS: Required<ARollStyle> = { face: { x: 0.5, y: 0.4 }, punch: 1.15, jumpCuts: "alternate", finish: "none", gainDb: 0 };

/** Mark jump cuts: a camera segment that does not continue the previous camera segment's source time flips the parity;
 *  after an inserted clip the speaker comes back in the default framing. */
export const markJumpCuts = (segments: ARollSegment[]): ResolvedSegment[] => {
  let alt = false;
  let prev: ARollSegment | null = null;
  return segments.map((s) => {
    if (s.kind === "clip") {
      prev = null;
      alt = false;
      return { ...s, alt: false };
    }
    if (prev && !(prev.src === s.src && prev.srcFrom + prev.len === s.srcFrom)) alt = !alt;
    prev = s;
    return { ...s, alt };
  });
};

const ARollContext = createContext<ResolvedARoll | null>(null);
export const ARollProvider = ARollContext.Provider;
export const useARoll = () => useContext(ARollContext);

/** the segment playing at timeline frame `f` (binary search) */
export const segmentAt = (segs: ResolvedSegment[], f: number): ResolvedSegment | null => {
  let lo = 0;
  let hi = segs.length - 1;
  while (lo <= hi) {
    const m = (lo + hi) >> 1;
    const s = segs[m];
    if (f < s.from) hi = m - 1;
    else if (f >= s.from + s.len) lo = m + 1;
    else return s;
  }
  return null;
};

/** side panel of `left` / `right` framing, design px */
export const SIDE_PANEL_W = 860;

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

/**
 * The speaker for one scene: the conformed A-roll from the scene's start frame, framed. Must render inside a Sequence
 * that starts at `sceneStart` (the storyboard's SceneView does). Framing changes on the segment boundaries (jump cuts).
 */
export const ARollPicture: React.FC<{ framing: Framing; sceneStart: number; dur: number; missing: ReadonlySet<string>; zoom?: number }> = ({ framing, sceneStart, dur, missing, zoom: zoomOverride }) => {
  const a = useARoll();
  const f = useCurrentFrame();
  const theme = useTheme();
  if (!a) return <AbsoluteFill style={{ background: "#0A0A0A" }} />;
  const { face, punch, jumpCuts, finish } = a.style;
  const seg = segmentAt(a.segments, sceneStart + f);
  const clip = seg?.kind === "clip";
  const panel = !clip && (framing === "left" || framing === "right") ? framing : undefined;
  let zoom = 1;
  if (clip) zoom = 1;
  else if (zoomOverride !== undefined) zoom = zoomOverride;
  else if (framing === "push") zoom = interpolate(f, [0, Math.max(1, dur)], [1, punch], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  else if (!panel) {
    zoom = framing === "punch" ? punch : 1;
    if (jumpCuts === "alternate" && seg?.alt) zoom = zoom === 1 ? punch : 1;
  }
  const video = missing.has(a.video) ? (
    <AbsoluteFill style={{ background: "#2A2A2A", color: "#999", fontFamily: "sans-serif", fontSize: 40, justifyContent: "center", alignItems: "center" }}>
      MISSING {a.video}: run tools/py tools/edit/publish.py
    </AbsoluteFill>
  ) : (
    <OffthreadVideo src={staticFile(a.video)} muted startFrom={sceneStart} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
  );
  let body: React.ReactNode;
  if (!panel) {
    body = (
      <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
        <AbsoluteFill style={{ transformOrigin: `${face.x * 100}% ${face.y * 100}%`, transform: zoom !== 1 ? `scale(${zoom})` : undefined }}>{video}</AbsoluteFill>
      </AbsoluteFill>
    );
  } else {
    // side panel: the frame at `zoom`, shifted so the face sits in the panel's centre, never showing an edge
    const W = 1920 * zoom;
    const H = 1080 * zoom;
    const left = clamp(SIDE_PANEL_W / 2 - face.x * W, SIDE_PANEL_W - W, 0);
    const top = clamp(540 - face.y * H, 1080 - H, 0);
    const x = panel === "right" ? 1920 - SIDE_PANEL_W : 0;
    body = (
      <DesignSpace>
        <div style={{ position: "absolute", left: x - 12, top: -20 }}>
          <TornBox width={SIDE_PANEL_W + 24} height={1120} color={voxEarworm.tornWhite} seed={`panel-${panel}`} rough={10} />
        </div>
        <div style={{ position: "absolute", left: x, top: 0, width: SIDE_PANEL_W, height: 1080, overflow: "hidden" }}>
          <div style={{ position: "absolute", left, top, width: W, height: H }}>{video}</div>
        </div>
      </DesignSpace>
    );
  }
  if (finish !== "grain") return <>{body}</>;
  const t = theme.finish;
  return <FilmFinish preset={{ ...(t.grain ? { grain: t.grain } : {}), ...(t.vignette ? { vignette: t.vignette } : {}) }} seed="aroll">{body}</FilmFinish>;
};

/** The edited A-roll sound (one spliced file, see tools/edit/publish.py). */
export const ARollAudio: React.FC<{ missing: ReadonlySet<string> }> = ({ missing }) => {
  const a = useARoll();
  if (!a || missing.has(a.audio)) return null;
  return <Audio src={staticFile(a.audio)} volume={dbToGain(a.style.gainDb)} name="A-roll" />;
};
