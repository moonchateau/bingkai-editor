/**
 * storyboard.json (version 2): the visual edit of a talking-head video, as DATA.
 *
 * The picture is built in three layers:
 *   1. the A-roll: the speaker, cut by `edit.json` (the edit decision list) and published as `aroll.json`;
 *   2. `scenes`: full-frame cutaways (illustrations, B-roll, title cards) that replace the speaker for a while;
 *      every gap between scenes shows the speaker (an implicit `TalkingHead` scene);
 *   3. `overlays`: graphics drawn over whatever is on screen (lower thirds, keyword pops, photos, lists).
 * The sound is the A-roll's own sound, plus `music` and `sfx`.
 *
 * RULE: frames never appear here. Every time is a spoken WORD of the edited A-roll (plus a small offset in frames at
 * the storyboard fps), an A-roll segment, a scene id, or seconds. Changing the cut (edit.json) re-times the whole video.
 * JSON Schema: src/studio/storyboard.schema.json.
 */
import type { GroundName, PaletteName } from "../tokens/palettes";
export type EventKind =
  | "cut" // keyword cut: word onset, offset 0
  | "object" // collage / object entrance: onset +1
  | "text" // illustrative text (digits, names, key words): onset -7
  | "pop" // single-word kinetic pop: STRESSED syllable +1
  | "title" // title / credit confirming a spoken name: onset +10
  | "caption" // archival-speech caption: onset -4
  | "lyric" // sung-lyric caption: onset +1
  | "name" // name card resolves on the surname: onset +4
  | "exit" // exit move on the next keyword: onset 0
  | "phrase" // cut placed on a phrase's FIRST word: onset -3 (default scene-start kind of the `standard` profile)
  | "highlight" // highlighter sweep on a keyword: onset +1
  | "lowerThird"; // lower third on the person's first full-frame cut: +2

type Common = {
  /** frames (storyboard fps) REPLACING the default offset of the anchor's `kind` (defaults come from SYNC, doc 11 §2) */
  offset?: number;
  /** default offset/edge of this kind of event when `offset`/`edge` are omitted */
  kind?: EventKind;
  /** music-only passages ONLY: move onto the nearest beat / eighth of the first music track that has `cues` */
  snap?: "beat" | "eighth";
};
/**
 * A spoken word of the EDITED A-roll: `word` text (case/punctuation-insensitive), edge = onset (default), stress or end.
 * In a long video, pin the occurrence with `ctx`: a run of consecutive spoken words that contains `word` ("why prices
 * keep rising"); `nth` then counts occurrences of that run. Without `ctx`, `nth` counts occurrences of the word.
 * `tools/py tools/edit/anchor.py <slug> "<phrase>"` prints a unique anchor for any phrase.
 */
export type WordAnchor = Common & { word: string; ctx?: string; nth?: number; edge?: "start" | "stress" | "end" };
/** the END of scene / overlay `after` */
export type AfterAnchor = Common & { after: string };
/** absolute timeline seconds (music-only passages, the tail after the speaker) */
export type SecAnchor = Common & { sec: number };
/** the end of the video */
export type EndAnchor = Common & { end: true };
/** an A-roll segment of edit.json by its `id` (inserted clips, chapters); `$end` = the end of the A-roll */
export type SegAnchor = Common & { seg: string; edge?: "start" | "end" };
export type Anchor = WordAnchor | AfterAnchor | SecAnchor | EndAnchor | SegAnchor;

export type Look = "voxLight" | "voxEarworm" | "voxExplainer" | "voxEditorial" | "paperDesk" | "darkCollage" | "voxScrapbook";

export type TransitionKind = "cut" | "blurThrough" | "spinSwap" | "dip" | "drop" | "glitchCut" | "paperSlide";
/** boundary treatment into a scene (or out of the previous one). Sound-locked kinds bring their SFX (sub_boom, whoosh, black_thump, bass_hit) */
export type Transition = {
  kind: TransitionKind;
  /** dip: "act" (18/17/36 f) or "chapter" (5/9/8 f). paperSlide: "in" (10 f, default) or "out" (12 f) */
  variant?: "act" | "chapter" | "in" | "out";
  /** paperSlide: the corner the sheet comes from ("in", default "bl") or leaves to ("out", default "tr") */
  corner?: "tl" | "tr" | "bl" | "br";
  /** false mutes the transition's own SFX (`standard` profile: silent unless true) */
  sfx?: boolean;
  /** `cut` only: chapter hole. The running music bed ends `hole` frames (5–29) before the cut and the next music cue
   *  starts the profile's `cueAfterCutF` after it. Frames @ the storyboard fps */
  hole?: number;
};

export type SceneEvent = {
  /** key the recipe looks up (see the recipe's `events` in src/recipes/index.ts) */
  id: string;
  at: Anchor;
  /** optional second time (exit / end of a hold), same anchor forms */
  until?: Anchor;
  kind?: EventKind;
};

/** how the speaker is shown. `full`: the camera frame. `punch`: zoomed in on the face (`aroll.punch`). `push`: a slow
 *  push-in from full to punch over the scene. `left` / `right`: the speaker in a torn-edge panel on that side, the look's
 *  ground on the other half (put an overlay there) */
export type Framing = "full" | "punch" | "push" | "left" | "right";

export type Scene = {
  id: string;
  /** recipe name, see src/recipes/index.ts. `TalkingHead` = the speaker with a chosen framing */
  recipe: string;
  /** the cut INTO this scene */
  start: Anchor;
  /** the cut back OUT of it (default: 5 s after the start, or the next scene's start if sooner). Always set it */
  end?: Anchor;
  /** recipe props. Strings `assets/...` / `audio/...` are project-relative; `kit:assets/...` is a kit asset under public/. Keys `at`, `until`, `*At`, `*Until` hold anchors */
  props?: Record<string, unknown>;
  events?: SceneEvent[];
  transitionIn?: Transition;
  /** the cut back to the speaker (or into the next scene when it starts where this one ends) */
  transitionOut?: Transition;
  /** declared montage burst: the validator allows the cut INTO this scene 3 f (not 6) after the previous cut */
  burst?: boolean;
  note?: string;
};

/** a graphic over the picture. Same fields as a scene; its recipe draws on a transparent frame (src/recipes/overlay/) */
export type Overlay = Omit<Scene, "transitionIn" | "transitionOut" | "burst">;

export type MusicTrack = {
  id: string;
  /** project-relative (`audio/music/bed.wav`) or `kit:audio/...` */
  src: string;
  kind?: "bed" | "song";
  in: Anchor;
  out: Anchor;
  /** dB (bed default: the profile's) */
  gainDb?: number;
  /** ride the bed under the speaker with the measured duck (default: the profile's) */
  ride?: boolean | { duckDb?: number; releaseSec?: number; attackSec?: number };
  fadeInSec?: number;
  fadeOutSec?: number;
  /** seconds into the file */
  startFromSec?: number;
  /** cue file of this track (make_cues.py --no-words): enables `snap` in music-only passages */
  cues?: string;
};

export type SfxItem = {
  /** a kit SFX name (whoosh, sub_boom, ...: public/audio/sfx/manifest.json) or a project/kit audio path */
  src: string;
  at: Anchor;
  gainDb?: number;
  /** kit names: `at` is the sound's PEAK (default true) */
  peak?: boolean;
  /** file paths: seconds from the clip start to its peak, filled by publish from the clip's `.json` sidecar */
  peakSec?: number;
};

/** project-wide treatment of the speaker */
export type ARollStyle = {
  /** face centre in the camera frame, 0..1 (default 0.5, 0.4): punch-ins and side panels centre on it */
  face?: { x: number; y: number };
  /** punch-in zoom (default 1.15) */
  punch?: number;
  /** at every jump cut inside the speaker's shots: `alternate` toggles full / punch (default), `none` keeps the framing */
  jumpCuts?: "alternate" | "none";
  /** film finish on the speaker: `none` (default: clean camera picture) or `grain` (the look's grain and vignette only) */
  finish?: "none" | "grain";
  /** A-roll level in dB (default 0: publish has already normalised it to the project's loudness target) */
  gainDb?: number;
};

export type Storyboard = {
  version: 2;
  title?: string;
  /** = the project fps (the camera's frame rate) */
  fps: number;
  look?: Look;
  /** accent palette of the Earworm look (src/tokens/palettes.ts; doc 16 §8). Default "periwinkle", the measured one */
  palette?: PaletteName;
  /** ground of the cutaways: "black" (default, the measured collage) or "paper" (Earworm's white paper, ink flipped) */
  ground?: GroundName;
  /** sync + mix defaults (src/audio/profiles.ts). Default "talking" (speaker on camera, bed ridden well under the voice) */
  profile?: "talking" | "earworm" | "standard" | "scrapbook";
  aroll?: ARollStyle;
  music?: MusicTrack[];
  sfx?: SfxItem[];
  /** full-frame cutaways, in time order, not overlapping */
  scenes: Scene[];
  /** graphics over the picture; may overlap each other and scene cuts */
  overlays?: Overlay[];
  /** the video ends `tailSec` after the A-roll (default 0); an end card goes in that tail */
  end?: { tailSec?: number };
};
