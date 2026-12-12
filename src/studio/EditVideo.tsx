import React, { useMemo } from "react";
import { getStaticFiles } from "@remotion/studio";
import { AbsoluteFill, staticFile, type CalculateMetadataFunction } from "remotion";
import { createCueIndex, type Cues } from "../audio";
import { DESIGN_LANDSCAPE, DesignSizeProvider } from "../lib/stage";
import { paperDesk } from "../tokens/colors";
import { SMALL_SANS, VOX_SANS } from "../tokens/fonts";
import { StyleProvider } from "../tokens/theme";
import { GroundContext, PaletteContext, paletteFamily, paletteVars } from "../tokens/palettes";
import { ARollProvider, type ARoll } from "./aroll";
import { publicPath, resolveStoryboard, type ResolvedStoryboard } from "./resolve";
import { StoryAudio } from "./StoryAudio";
import { OverlayLayer, Timeline } from "./Timeline";
import type { Storyboard } from "./types";

export type { Storyboard } from "./types";
/** Data computed by calculateEditMetadata (never passed by hand). */
export type EditData = { resolved: ResolvedStoryboard; cues: Cues; missing: string[] };
/** Renders public/projects/<slug>/ (published by tools/edit/publish.py <slug>): aroll.json + aroll.wav + vo.cues.json + storyboard.json. */
export type EditVideoProps = {
  project: string;
  data?: EditData;
  /** drafts and previews: drop the finish layers that change every drawing (grain, weave, dust, pulse) on cutaways */
  preview?: boolean;
};
const PREVIEW_FINISH = { grain: null, jitter: null, dust: null, pulse: null } as const;
/** the project the composition opens with in the Studio: the most recently listed published project, else none */
const published = getStaticFiles()
  .map((f) => /^projects\/([^/]+)\/storyboard\.json$/.exec(f.name)?.[1])
  .filter((x): x is string => Boolean(x))
  .sort();
export const defaultEditProps: EditVideoProps = { project: published[0] ?? "" };

const getJson = async <T,>(path: string): Promise<T> => {
  const r = await fetch(staticFile(path));
  if (!r.ok) throw new Error(`edit: cannot load ${path} (${r.status}): run tools/py tools/edit/publish.py <slug> first`);
  return (await r.json()) as T;
};

/** does a public/-relative asset load? (Range GET aborted after the headers: works on the dev server and the render bundle) */
const exists = async (p: string): Promise<boolean> => {
  try {
    const ctl = new AbortController();
    const r = await fetch(staticFile(p), { signal: ctl.signal, headers: { Range: "bytes=0-0" } });
    ctl.abort();
    return r.ok && !/text\/html/.test(r.headers.get("content-type") ?? "");
  } catch {
    return false;
  }
};

export const calculateEditMetadata: CalculateMetadataFunction<EditVideoProps> = async ({ props }) => {
  if (!props.project) return { durationInFrames: 125, fps: 25, props };
  const base = `projects/${props.project}`;
  const sb = await getJson<Storyboard>(`${base}/storyboard.json`);
  const cues = await getJson<Cues>(`${base}/vo.cues.json`);
  const aroll = await getJson<ARoll>(`${base}/aroll.json`);
  const withCues = (sb.music ?? []).find((m) => m.cues);
  const musicCues = withCues?.cues ? await getJson<Cues>(publicPath(props.project, withCues.cues)) : undefined;
  const resolved = resolveStoryboard(sb, props.project, cues, aroll, musicCues);
  const checks = await Promise.all(resolved.assets.map(async (p) => [p, await exists(p)] as const));
  const missing = checks.filter(([, ok]) => !ok).map(([p]) => p);
  for (const p of missing) console.warn(`[edit] asset missing: ${p}`);
  return { durationInFrames: resolved.durationInFrames, fps: resolved.fps, props: { ...props, data: { resolved, cues, missing } } };
};

export const EditVideo: React.FC<EditVideoProps> = ({ project, data, preview }) => {
  const idx = useMemo(() => (data ? createCueIndex(data.cues, data.resolved.fps) : null), [data]);
  const missing = useMemo(() => new Set(data?.missing ?? []), [data]);
  if (!project) return <NothingPublished />;
  if (!data || !idx) return <AbsoluteFill style={{ background: "#0A0A0A" }} />;
  const r = data.resolved;
  return (
    <PaletteContext.Provider value={paletteFamily(r.palette, r.ground)}>
    <GroundContext.Provider value={r.ground}>
    <StyleProvider style={r.look}>
      <DesignSizeProvider value={DESIGN_LANDSCAPE}>
        <ARollProvider value={r.aroll}>
          <AbsoluteFill style={{ background: "#0A0A0A", ...paletteVars(r.palette, r.ground) }}>
            <Timeline scenes={r.scenes} cues={idx} fps={r.fps} missing={missing} end={r.durationInFrames} finish={preview ? PREVIEW_FINISH : undefined} />
            {/* overlays sit on the camera or on their own strips, never on the paper: they keep the black-ground accent */}
            <AbsoluteFill style={paletteVars(r.palette, "black")}>
              <PaletteContext.Provider value={paletteFamily(r.palette, "black")}>
                <OverlayLayer overlays={r.overlays} cues={idx} fps={r.fps} missing={missing} end={r.durationInFrames} />
              </PaletteContext.Provider>
            </AbsoluteFill>
          </AbsoluteFill>
          <StoryAudio cues={idx} music={r.music} sfx={r.sfx} clips={r.clips} missing={missing} />
        </ARollProvider>
      </DesignSizeProvider>
    </StyleProvider>
    </GroundContext.Provider>
    </PaletteContext.Provider>
  );
};

/** shown when no project is published yet */
const NothingPublished: React.FC = () => (
  <AbsoluteFill style={{ background: "#0A0A0A", color: paperDesk.paper, justifyContent: "center", alignItems: "center", gap: 28 }}>
    <div style={{ fontFamily: VOX_SANS, fontWeight: 800, fontSize: 64 }}>No project is published yet</div>
    <div style={{ fontFamily: SMALL_SANS, fontWeight: 500, fontSize: 32, opacity: 0.8 }}>
      tools/py tools/edit/publish.py &lt;slug&gt;
    </div>
  </AbsoluteFill>
);
