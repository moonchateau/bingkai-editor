import React from "react";
import { Img, OffthreadVideo, staticFile } from "remotion";
import { KineticWord, LabelStrip, TornBox, TornPhoto } from "../../earworm";
import { DesignSpace } from "../../lib/stage";
import { voxEarworm } from "../../tokens/colors";
import { earwormType, typeStyle, type TypeRole } from "../../tokens/type";
import { useDrawingFrame } from "../../lib/time";
import { capTrim, useInlineWidth } from "../../type/shared";
import { CornerTag } from "../../type/CornerTag";
import { LowerThird, type LowerThirdProps } from "../../type/LowerThird";
import { Placeholder, ev, isMissing, warnOnce, type RecipeProps } from "../shared";

/**
 * Overlay recipes: graphics drawn OVER the picture (usually the speaker), on a transparent frame. An overlay's `start`
 * is when it appears and its `end` when it is removed (a hard cut off, the Vox way). Positions are design px
 * (1920×1080); `side` puts the graphic in the free third beside a centred speaker.
 */

type Side = "left" | "right";
const VIDEO = /\.(mp4|webm|mov)$/i;

export type LowerThirdOverlayProps = Pick<LowerThirdProps, "name" | "role" | "variant" | "bar" | "exit" | "x" | "baselineY">;
/** Overlay "lower third": the speaker's (or a guest's) name and role, Vox house style (lemon bar). Start it on the
 *  speaker's first appearance (anchor kind `lowerThird`); 4–6 s is the usual life. */
export const LowerThirdOverlay: React.FC<RecipeProps<LowerThirdOverlayProps>> = ({ ctx, ...p }) => (
  <DesignSpace>
    <LowerThird {...p} delay={0} life={Math.max(1, ctx.dur - 1)} seed={`${ctx.seed}-lt`} />
  </DesignSpace>
);

export type KeywordPopProps = {
  /** the key word or short phrase (≤ 3 words) */
  text: string;
  /** a smaller second line */
  sub?: string;
  /** `strip` (default): off-white caps on a charcoal torn strip. `kinetic`: big accent caps on a charcoal plate that pop on the stressed
   *  syllable (event `pop`) */
  style?: "strip" | "kinetic";
  side?: Side;
  /** override the position: left / top of the strip, or the centre of the kinetic word */
  x?: number;
  y?: number;
};
/** Charcoal torn plate sized to a kinetic word (cap box centred on x, y, as KineticWord sets it), on from `at`. */
const KineticPlate: React.FC<{ text: string; role: TypeRole; x: number; y: number; at: number; padX: number; padY: number; seed: string }> = ({
  text, role, x, y, at, padX, padY, seed,
}) => {
  const f = useDrawingFrame();
  const ref = React.useRef<HTMLDivElement>(null);
  const tw = useInlineWidth(ref);
  const w = tw + 2 * padX;
  const h = role.cap + 2 * padY;
  return (
    <>
      <div ref={ref} aria-hidden style={{ position: "absolute", visibility: "hidden", whiteSpace: "nowrap", ...capTrim, ...typeStyle({ ...role, leading: 1 }) }}>{text}</div>
      {f >= at && tw > 0 && <TornBox width={w} height={h} color={voxEarworm.strip} seed={seed} rough={10} style={{ position: "absolute", left: x - w / 2, top: y - h / 2 }} />}
    </>
  );
};

/** Overlay "keyword pop": the word the speaker is stressing, beside them. Events: `pop` (default: the overlay start). */
export const KeywordPop: React.FC<RecipeProps<KeywordPopProps>> = ({ ctx, text, sub, style = "strip", side = "left", x, y }) => {
  const at = ev(ctx, "pop", 0);
  if (style === "kinetic") {
    // fit the word into its third of the frame (≤ 720 px wide): condensed caps run ≈ 0.57 cap per character
    const cap = Math.min(earwormType.keyword.cap, Math.floor(720 / (Math.max(1, text.length) * 0.57)));
    const kx = x ?? (side === "left" ? 420 : 1500);
    const ky = y ?? (sub ? 470 : 540);
    const sx = x ?? (side === "left" ? 400 : 1520);
    const sy = (y ?? 470) + 130;
    const role = { ...earwormType.keyword, cap };
    const subRole = { ...earwormType.stripLabel, cap: 48 };
    // over the camera the accent cannot carry itself (2.6:1 on a light wall): each word sits on a charcoal torn plate
    return (
      <DesignSpace>
        <KineticPlate text={text} role={role} x={kx} y={ky} at={at} padX={30} padY={20} seed={`${ctx.seed}-wp`} />
        <KineticWord text={text} delay={at} x={kx} y={ky} role={role} glitch="white" seed={`${ctx.seed}-w`} />
        {sub && <KineticPlate text={sub} role={subRole} x={sx} y={sy} at={at + 8} padX={20} padY={13} seed={`${ctx.seed}-sp`} />}
        {sub && <KineticWord text={sub} delay={at + 8} x={sx} y={sy} role={subRole} seed={`${ctx.seed}-s`} />}
      </DesignSpace>
    );
  }
  return (
    <DesignSpace>
      <LabelStrip lines={[text]} sub={sub} delay={at} x={x ?? (side === "left" ? 110 : 1240)} y={y ?? 420} reveal="wipe" seed={`${ctx.seed}-ls`} />
    </DesignSpace>
  );
};

export type PhotoPopProps = {
  /** image (torn B/W or colour print), alpha PNG cut-out (`cutout: true`) or a short video (mp4/webm/mov, muted) */
  src: string;
  cutout?: boolean;
  side?: Side;
  /** print size, design px (default 620 × 460) */
  w?: number;
  h?: number;
  x?: number;
  y?: number;
  rotate?: number;
  grade?: "bw" | "color" | "none";
  /** label strip under the picture */
  caption?: string;
  /** small source line (top-left corner tag) for third-party pictures */
  credit?: string;
  /** video: seconds into the file */
  startFromSec?: number;
};
/** Overlay "photo pop": a picture slams in beside the speaker (one-drawing slam, torn white border). Events: `caption`. */
export const PhotoPop: React.FC<RecipeProps<PhotoPopProps>> = ({ ctx, src, cutout, side = "right", w = 620, h = 460, x, y, rotate, grade = "bw", caption, credit, startFromSec = 0 }) => {
  const left = x ?? (side === "left" ? 120 : 1920 - 120 - w);
  const top = y ?? Math.round((1080 - h) / 2) - 40;
  const rot = rotate ?? (side === "left" ? -2 : 2);
  const miss = isMissing(ctx, src);
  if (miss) warnOnce(`asset missing: ${src ?? "(no src)"}: placeholder drawn`);
  let pic: React.ReactNode;
  if (miss) pic = <Placeholder label={src ?? "photo"} w={w} h={h} x={left} y={top} rotate={rot} />;
  else if (VIDEO.test(src)) {
    pic = (
      <div style={{ position: "absolute", left: left - 14, top: top - 14, transform: `rotate(${rot}deg)` }}>
        <TornBox width={w + 28} height={h + 28} color={voxEarworm.tornWhite} seed={`${ctx.seed}-vb`} rough={8}>
          <div style={{ position: "absolute", left: 14, top: 14, width: w, height: h, overflow: "hidden" }}>
            <OffthreadVideo src={staticFile(src)} muted startFrom={Math.round(startFromSec * ctx.fps)} style={{ width: w, height: h, objectFit: "cover" }} />
          </div>
        </TornBox>
      </div>
    );
  } else if (cutout) {
    pic = <Img src={staticFile(src)} style={{ position: "absolute", left, top, width: w, height: h, objectFit: "contain", transform: `rotate(${rot}deg)`, filter: grade === "bw" ? "grayscale(1) contrast(1.15)" : undefined }} />;
  } else {
    pic = <TornPhoto src={src} x={left} y={top} width={w} height={h} rotate={rot} grade={grade} slam seed={`${ctx.seed}-ph`} />;
  }
  return (
    <DesignSpace>
      {pic}
      {caption && <LabelStrip lines={[caption]} delay={ev(ctx, "caption", 4)} x={left + 30} y={top + h - 20} role={{ ...earwormType.stripLabel, cap: 40 }} seed={`${ctx.seed}-cap`} />}
      {credit && <CornerTag text={credit} />}
    </DesignSpace>
  );
};

export type BulletListProps = {
  title?: string;
  /** the points, ≤ 5, ≤ 4 words each; each appears on its event `item0`, `item1`, … (default: 18 f apart) */
  items: string[];
  side?: Side;
  x?: number;
  y?: number;
  /** numbers instead of plain strips ("1  FIRST POINT") */
  numbered?: boolean;
};
/** Overlay "bullet list": the points of a list building beside the speaker as they name them. Pair it with a TalkingHead
 *  scene in `left` / `right` framing so the list has half the frame. Events: `title`, `item0` … `item4`. */
export const BulletList: React.FC<RecipeProps<BulletListProps>> = ({ ctx, title, items, side = "left", x, y, numbered }) => {
  const left = x ?? (side === "left" ? 110 : 1100);
  const rowH = 118;
  const top = y ?? Math.round(540 - ((items.length + (title ? 1.3 : 0)) * rowH) / 2);
  const t0 = ev(ctx, "title", 0);
  return (
    <DesignSpace>
      {title && <LabelStrip lines={[title]} delay={t0} x={left} y={top} role={{ ...earwormType.keyword, cap: 72 }} seed={`${ctx.seed}-t`} />}
      {items.map((it, i) => (
        <LabelStrip
          key={i} lines={[numbered ? `${i + 1}  ${it}` : it]} delay={ev(ctx, `item${i}`, (title ? 12 : 0) + i * 18)}
          x={left} y={top + (title ? rowH * 1.3 : 0) + i * rowH} role={{ ...earwormType.stripLabel, cap: 52 }} seed={`${ctx.seed}-${i}`}
        />
      ))}
    </DesignSpace>
  );
};

export type ChapterTagProps = {
  /** "Why prices rise" */
  title: string;
  /** "Part 2" / "02" */
  number?: string;
};
/** Overlay "chapter tag": a small chapter label in the top-left corner while a chapter runs (long videos: viewers who
 *  skip in land somewhere they can name). Starts with the chapter; 4–8 s is enough. */
export const ChapterTag: React.FC<RecipeProps<ChapterTagProps>> = ({ ctx, title, number }) => (
  <DesignSpace>
    <LabelStrip lines={[number ? `${number}  ${title}` : title]} delay={0} x={80} y={70} role={{ ...earwormType.stripLabel, cap: 34 }} padX={18} padY={11} seed={`${ctx.seed}-ch`} />
  </DesignSpace>
);
