import React from "react";
import { interpolate } from "remotion";
import { LabelStrip, XMark, HandRing, TornBox } from "../earworm";
import { Layer, RevealPath } from "../explainer";
import { catmull, pointAt, pointsToD, polyLen, wobblyLine, type Pt } from "../explainer/geometry";
import { rand } from "../lib/random";
import { useDrawingFrame } from "../lib/time";
import { voxEarworm } from "../tokens/colors";
import { ease } from "../tokens/easing";
import { earwormType, typeStyle } from "../tokens/type";
import { capTrim } from "../type/shared";
import { CapsLine, RecipeFrame, clamp01, type RecipeProps } from "./shared";

/*
 * Recipe "network diagram": how something travels through a network, drawn in the Earworm look on the black collage
 * ground. Nodes (devices, servers, routers) pop in, links draw on in periwinkle-indigo "cable", numbered paper packets
 * travel node to node, a paper strip is cut into packets, a tray puts packets back in order, a big mesh stands for
 * "tens of thousands of networks", a camera pushes or pulls. Every time in the props is a frame relative to the scene
 * start, or an anchor (any key `at`, `until` or ending in `At` / `Until`): each step lands on the word that says it.
 * Not measured on a reference video: a kit extension for "how it works" episodes (docs/style-guide/16-talking-head.md).
 */

// local constants (design px); not tokens: specific to this recipe
// broken / congested link, lost packet: the palette's alert (the kit's data red, or a white X where the accent is near red)
const RED = voxEarworm.alert;
const LINK_W = 5;
const PKT_H = 46;
const PKT_CAP = 26;
const SLOT_W = 66;

export type NdKind = "device" | "phone" | "server" | "router" | "screen" | "dot";
export type NdColor = "white" | "accent" | "grey" | "red";

export type NdNode = {
  id: string;
  x: number;
  y: number;
  /** pictogram: laptop `device`, `phone`, `server` rack, `router` (periwinkle disc with arrows), `screen` (w × h frame), `dot` */
  kind?: NdKind;
  /** caps label under the node */
  label?: string;
  /** label above the node instead of under it */
  labelAbove?: boolean;
  /** pop-in frame (default: staggered from 2) */
  at?: number;
  /** a hand ring is drawn round the node at this frame (a step of the route lights up) */
  litAt?: number;
  /** size multiplier (default 1); `screen`: its frame size in design px */
  scale?: number;
  w?: number;
  h?: number;
};

export type NdLink = {
  from: string;
  to: string;
  /** draw-on frame (default: after both nodes are in) */
  at?: number;
  /** bow in design px (sideways from the straight line; negative = other side) */
  bend?: number;
  dashed?: boolean;
  /** the link turns red with an X: congested or broken (route packets round it after this frame) */
  breakAt?: number;
  /** label at the middle of the link ("DASAR LAUT") */
  label?: string;
};

export type NdGroup = {
  /** a network: a charcoal torn patch behind its nodes, caps label in its top-left corner */
  label?: string;
  x: number;
  y: number;
  w: number;
  h: number;
  at?: number;
};

export type NdPacket = {
  /** node ids, in order; consecutive nodes follow their link (straight if none) */
  path: string[];
  /** departure frame (default 12) */
  at?: number;
  /** arrival frame (instead of `dur`) */
  until?: number;
  /** travel length in frames (default from the distance: ≈ 550 px/s) */
  dur?: number;
  /** number on the tag (sequence number) */
  num?: number;
  /** text on the tag instead of a number ("example.com ?") */
  text?: string;
  color?: NdColor;
  /** start at a point, or at a piece of the strip (after the cut), before the first node */
  start?: Pt;
  fromPiece?: number;
  /** end at this point after the last node (a packet that gets lost on the way) */
  to?: Pt;
  /** land in the tray at this arrival slot (0-based) and stay there */
  slot?: number;
  /** stay at the last node after arriving (until the scene ends, or until `holdUntil`) */
  keep?: boolean;
  holdUntil?: number;
  /** hand ring round the tag at this frame (the router "reads" it) */
  ringAt?: number;
};

export type NdFlow = {
  /** a stream of packets on the same path: `count` of them, `every` frames apart */
  path: string[];
  at?: number;
  every?: number;
  count?: number;
  /** no departures after this frame */
  until?: number;
  dur?: number;
  color?: NdColor;
  /** number the tags from `first` */
  numbered?: boolean;
  first?: number;
  /** text on every tag ("VIDEO") */
  text?: string;
};

export type NdNote = { text: string; x: number; y: number; at?: number; until?: number; sub?: string; accent?: boolean };

export type NdStrip = {
  /** a white paper strip (the whole message) that is cut into `pieces` */
  x: number;
  y: number;
  w: number;
  h?: number;
  pieces: number;
  text?: string;
  at?: number;
  cutAt?: number;
  /** the pieces leave (their packets take over) from this frame, `hideStagger` frames apart */
  hideAt?: number;
  hideStagger?: number;
  /** number the pieces after the cut */
  numbered?: boolean;
};

export type NdTray = {
  /** slots where packets land: the CENTRE of the row of slots */
  x: number;
  y: number;
  n: number;
  label?: string;
  at?: number;
  /** packets move from their arrival slot to the slot of their number (1 → slot 0); empty slots show "?" */
  sortAt?: number;
  /** the packets join back into one strip with `text` */
  mergeAt?: number;
  text?: string;
};

export type NdMesh = {
  /** a large mesh of anonymous networks (decorative: not data) */
  n?: number;
  box?: { x: number; y: number; w: number; h: number };
  at?: number;
  /** frames over which the dots pop in */
  stagger?: number;
  /** small packets zip along the mesh */
  pulse?: boolean;
  seed?: string;
};

export type NdCameraKey = { at: number; dur?: number; x?: number; y?: number; scale?: number };

export type NetworkDiagramProps = {
  /** caps title at the top */
  title?: string;
  titleAt?: number;
  nodes?: NdNode[];
  links?: NdLink[];
  groups?: NdGroup[];
  packets?: NdPacket[];
  flows?: NdFlow[];
  notes?: NdNote[];
  strip?: NdStrip;
  tray?: NdTray;
  mesh?: NdMesh;
  /** camera moves: each key eases from the previous state to {x, y (the design point at the centre), scale} */
  camera?: NdCameraKey[];
};

const TAG_COLORS: Record<NdColor, { bg: string; ink: string }> = {
  white: { bg: voxEarworm.paperTag, ink: voxEarworm.paperTagInk },
  accent: { bg: voxEarworm.accent, ink: voxEarworm.white },
  grey: { bg: voxEarworm.labelGrey, ink: voxEarworm.displayDark },
  red: { bg: RED, ink: voxEarworm.alertInk },
};

/** pop scale of a node: .58 → .8 → 1 over 9 frames @25 (the kit's data-dot pop, src/explainer/DotPop.tsx) */
const popScale = (f: number, at: number, k: number) => {
  const t = f - at;
  if (t < 0) return 0;
  return interpolate(t, [0, 3 * k, 9 * k], [0.58, 0.8, 1], { extrapolateRight: "clamp", easing: ease("dotPop") });
};

const tagWidth = (text: string) => Math.max(PKT_H + 14, Math.round(text.length * PKT_CAP * 0.62 + 28));

const nodeHalfH = (n: NdNode) => {
  const s = n.scale ?? 1;
  switch (n.kind ?? "device") {
    case "screen": return (n.h ?? 300) / 2;
    case "dot": return 10 * s;
    case "phone": return 54 * s;
    case "server": return 56 * s;
    case "router": return 46 * s;
    default: return 48 * s;
  }
};

const NodeShape: React.FC<{ n: NdNode }> = ({ n }) => {
  const s = n.scale ?? 1;
  const ink = voxEarworm.onGround;
  const fill = voxEarworm.groundFill;
  switch (n.kind ?? "device") {
    case "dot":
      return <circle r={10 * s} fill={voxEarworm.onGround} />;
    case "phone":
      return (
        <g transform={`scale(${s})`}>
          <rect x={-30} y={-52} width={60} height={104} rx={10} fill={fill} stroke={ink} strokeWidth={6} />
          <line x1={-10} y1={40} x2={10} y2={40} stroke={ink} strokeWidth={4} strokeLinecap="round" />
        </g>
      );
    case "server":
      return (
        <g transform={`scale(${s})`}>
          {[0, 1, 2].map((i) => (
            <g key={i}>
              <rect x={-62} y={-54 + i * 38} width={124} height={30} rx={3} fill={voxEarworm.strip} stroke={ink} strokeWidth={4} />
              <circle cx={40} cy={-39 + i * 38} r={5} fill={voxEarworm.accent} />
              <line x1={-46} y1={-39 + i * 38} x2={10} y2={-39 + i * 38} stroke={voxEarworm.labelGrey} strokeWidth={3} />
            </g>
          ))}
        </g>
      );
    case "router":
      return (
        <g transform={`scale(${s})`}>
          <circle r={46} fill={voxEarworm.accent} stroke={ink} strokeWidth={5} />
          {[0, 90, 180, 270].map((a) => (
            <g key={a} transform={`rotate(${a})`}>
              <line x1={8} y1={0} x2={34} y2={0} stroke={voxEarworm.white} strokeWidth={6} strokeLinecap="round" />
              <path d="M 26 -8 L 36 0 L 26 8" fill="none" stroke={voxEarworm.white} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />
            </g>
          ))}
        </g>
      );
    case "screen": {
      const w = n.w ?? 520;
      const h = n.h ?? 300;
      return <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={8} fill={fill} stroke={ink} strokeWidth={6} />;
    }
    default: // laptop
      return (
        <g transform={`scale(${s})`}>
          <rect x={-60} y={-48} width={120} height={78} rx={6} fill={fill} stroke={ink} strokeWidth={6} />
          <path d="M -76 34 L 76 34 L 66 48 L -66 48 Z" fill={ink} />
        </g>
      );
  }
};

/** a packet: a small paper tag, number or text in condensed caps */
const Tag: React.FC<{ x: number; y: number; text: string; color: NdColor; seed: string; scale?: number }> = ({ x, y, text, color, seed, scale = 1 }) => {
  const c = TAG_COLORS[color];
  const w = tagWidth(text);
  const rot = (rand(`${seed}-rot`) * 2 - 1) * 4;
  return (
    <div style={{ position: "absolute", left: x - w / 2, top: y - PKT_H / 2, width: w, height: PKT_H, background: c.bg, transform: `rotate(${rot}deg) scale(${scale})`, display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 0 0 2px rgba(10,10,10,0.55)" }}>
      <div style={{ whiteSpace: "nowrap", ...capTrim, ...typeStyle({ ...earwormType.subLabel, cap: PKT_CAP, color: c.ink, leading: 1 }) }}>{text}</div>
    </div>
  );
};

/** mesh points on a jittered grid (deterministic) + links to the 2 nearest */
const buildMesh = (m: NdMesh) => {
  const n = m.n ?? 70;
  const box = m.box ?? { x: 80, y: 80, w: 1760, h: 920 };
  const seed = m.seed ?? "mesh";
  const cols = Math.max(1, Math.round(Math.sqrt((n * box.w) / box.h)));
  const rows = Math.max(1, Math.ceil(n / cols));
  const cw = box.w / cols;
  const ch = box.h / rows;
  const pts: Pt[] = [];
  for (let i = 0; i < n; i++) {
    const c = i % cols;
    const r = Math.floor(i / cols);
    pts.push({ x: box.x + (c + 0.15 + rand(`${seed}-x${i}`) * 0.7) * cw, y: box.y + (r + 0.15 + rand(`${seed}-y${i}`) * 0.7) * ch });
  }
  const edges: [number, number][] = [];
  const has = new Set<string>();
  pts.forEach((p, i) => {
    const near = pts.map((q, j) => ({ j, d: Math.hypot(q.x - p.x, q.y - p.y) })).filter((o) => o.j !== i).sort((a, b) => a.d - b.d).slice(0, 2);
    near.forEach(({ j }) => {
      const k = i < j ? `${i}-${j}` : `${j}-${i}`;
      if (!has.has(k)) {
        has.add(k);
        edges.push([i, j]);
      }
    });
  });
  return { pts, edges, seed };
};

/** Recipe "network diagram" (see the header comment). Events: none; every step is timed by its own prop (`at`, `cutAt`, `sortAt`, …). */
export const NetworkDiagram: React.FC<RecipeProps<NetworkDiagramProps>> = ({
  ctx, title, titleAt, nodes = [], links = [], groups = [], packets = [], flows = [], notes = [], strip, tray, mesh, camera = [],
}) => {
  const f = useDrawingFrame();
  const k = ctx.fps / 25;
  const byId = new Map(nodes.map((n, i) => [n.id, { ...n, at: n.at ?? 2 + i * 2 }]));
  const nodeAt = (id: string) => byId.get(id)?.at ?? 0;

  // ---- links: geometry once per link ----
  const linkGeo = links.map((l, i) => {
    const a = byId.get(l.from);
    const b = byId.get(l.to);
    if (!a || !b) return null;
    let pts: Pt[];
    if (l.bend) {
      const len = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      const mid = { x: (a.x + b.x) / 2 - ((b.y - a.y) / len) * l.bend, y: (a.y + b.y) / 2 + ((b.x - a.x) / len) * l.bend };
      pts = catmull([a, mid, b], 16);
    } else {
      pts = wobblyLine(a, b, `${ctx.seed}-l${i}`, 2, 0.004);
    }
    return { l, pts, at: l.at ?? Math.max(nodeAt(l.from), nodeAt(l.to)) + 4 };
  });
  const legPts = (from: string, to: string): Pt[] => {
    for (const g of linkGeo) {
      if (!g) continue;
      if (g.l.from === from && g.l.to === to) return g.pts;
      if (g.l.from === to && g.l.to === from) return [...g.pts].reverse();
    }
    const a = byId.get(from);
    const b = byId.get(to);
    return a && b ? [a, b] : [];
  };

  // ---- strip and tray geometry ----
  const stripH = strip?.h ?? 70;
  const pieceW = strip ? strip.w / strip.pieces : 0;
  const cutP = strip?.cutAt !== undefined ? ease("enter")(clamp01((f - strip.cutAt) / (8 * k))) : 0;
  const pieceGap = 18 * cutP;
  const pieceCentre = (i: number): Pt => {
    if (!strip) return { x: 0, y: 0 };
    const total = strip.w + pieceGap * (strip.pieces - 1);
    const x0 = strip.x + strip.w / 2 - total / 2;
    return { x: x0 + i * (pieceW + pieceGap) + pieceW / 2, y: strip.y + stripH / 2 };
  };
  const mergeP = tray?.mergeAt !== undefined ? ease("enter")(clamp01((f - tray.mergeAt) / (8 * k))) : 0;
  const slotGap = 12 * (1 - mergeP);
  const slotCentre = (i: number): Pt => {
    if (!tray) return { x: 0, y: 0 };
    const x0 = tray.x - (tray.n * SLOT_W + (tray.n - 1) * slotGap) / 2;
    return { x: x0 + i * (SLOT_W + slotGap) + SLOT_W / 2, y: tray.y };
  };

  // ---- packets: the explicit ones + the flows ----
  const all: (NdPacket & { key: string })[] = packets.map((p, i) => ({ ...p, key: `p${i}` }));
  flows.forEach((fl, fi) => {
    const n = fl.count ?? 6;
    for (let i = 0; i < n; i++) {
      const at = (fl.at ?? 12) + i * (fl.every ?? 6);
      if (fl.until !== undefined && at > fl.until) break;
      all.push({ path: fl.path, at, dur: fl.dur, color: fl.color, num: fl.numbered ? (fl.first ?? 1) + i : undefined, text: fl.text, key: `f${fi}-${i}` });
    }
  });
  const route = (p: NdPacket): Pt[] => {
    const pts: Pt[] = [];
    const st = p.fromPiece !== undefined ? pieceCentre(p.fromPiece) : p.start;
    if (st) pts.push(st);
    for (let i = 0; i < p.path.length - 1; i++) pts.push(...legPts(p.path[i], p.path[i + 1]));
    if (p.path.length === 1) {
      const n = byId.get(p.path[0]);
      if (n) pts.push(n);
    }
    if (p.slot !== undefined && tray) pts.push(slotCentre(p.slot));
    if (p.to) pts.push(p.to);
    return pts;
  };
  const timing = (p: NdPacket, pts: Pt[]) => {
    const at = p.at ?? 12;
    const dur = p.until !== undefined ? Math.max(1, p.until - at) : p.dur ?? Math.max(8 * k, Math.round((polyLen(pts) / 22) * k));
    return { at, arrive: at + dur };
  };
  // which sorted slots are filled (for the "?" marks)
  const filled = new Set<number>();
  all.forEach((p) => {
    if (p.slot === undefined || p.num === undefined) return;
    if (f >= timing(p, route(p)).arrive) filled.add(p.num - 1);
  });

  // ---- camera ----
  let cam = { x: 960, y: 540, scale: 1 };
  for (const key of [...camera].sort((a, b) => a.at - b.at)) {
    if (f < key.at && key.at > 0) break;
    const p = ease("pushSoft")(clamp01((f - key.at) / Math.max(1, key.dur ?? 30 * k)));
    const to = { x: key.x ?? cam.x, y: key.y ?? cam.y, scale: key.scale ?? cam.scale };
    cam = { x: cam.x + (to.x - cam.x) * p, y: cam.y + (to.y - cam.y) * p, scale: cam.scale + (to.scale - cam.scale) * p };
  }

  const m = mesh ? buildMesh(mesh) : null;
  const meshAt = mesh?.at ?? 0;
  const meshDotAt = (i: number) => meshAt + Math.round(rand(`${m?.seed}-t${i}`) * (mesh?.stagger ?? 18 * k));

  return (
    <RecipeFrame seed={ctx.seed}>
      <div style={{ position: "absolute", inset: 0, transformOrigin: "0 0", transform: `translate(960px, 540px) scale(${cam.scale}) translate(${-cam.x}px, ${-cam.y}px)` }}>
        {/* networks: charcoal patches */}
        {groups.map((g, i) => {
          const at = g.at ?? 0;
          if (f < at) return null;
          const p = ease("unfurl")(clamp01((f - at + 1) / (6 * k)));
          return (
            <div key={`g${i}`} style={{ position: "absolute", left: g.x, top: g.y, transformOrigin: "0% 50%", transform: `scaleX(${p})` }}>
              <TornBox width={g.w} height={g.h} color={voxEarworm.strip} seed={`${ctx.seed}-g${i}`} rough={14} />
              {g.label && <div style={{ position: "absolute", left: 22, top: 20, whiteSpace: "nowrap", ...capTrim, ...typeStyle({ ...earwormType.subLabel, cap: 30, color: voxEarworm.accent }) }}>{g.label}</div>}
            </div>
          );
        })}

        {/* the mesh, links, nodes: one SVG layer */}
        <Layer>
          {m && m.edges.map(([a, b], i) => {
            const at = Math.max(meshDotAt(a), meshDotAt(b)) + 3 * k;
            const p = clamp01((f - at) / (5 * k));
            return p > 0 ? <RevealPath key={`me${i}`} points={[m.pts[a], m.pts[b]]} p={p} color={voxEarworm.indigo} width={3} /> : null;
          })}
          {m && m.pts.map((pt, i) => {
            const s = popScale(f, meshDotAt(i), k);
            return s > 0 ? <circle key={`md${i}`} cx={pt.x} cy={pt.y} r={7 * s} fill={voxEarworm.onGround} /> : null;
          })}
          {m && mesh?.pulse && m.edges.slice(0, 48).map(([a, b], i) => {
            const start = meshAt + (mesh.stagger ?? 18 * k) + 6 * k;
            if (f < start) return null;
            const period = 16 * k;
            const t = (((f - start + rand(`${m.seed}-o${i}`) * period) % period) + period) % period / period;
            const [p0, p1] = rand(`${m.seed}-d${i}`) > 0.5 ? [m.pts[a], m.pts[b]] : [m.pts[b], m.pts[a]];
            return <circle key={`mp${i}`} cx={p0.x + (p1.x - p0.x) * t} cy={p0.y + (p1.y - p0.y) * t} r={6} fill={voxEarworm.accent} />;
          })}
          {linkGeo.map((g, i) => {
            if (!g) return null;
            const p = ease("enter")(clamp01((f - g.at) / (8 * k)));
            const broken = g.l.breakAt !== undefined && f >= g.l.breakAt;
            const color = broken ? voxEarworm.alertLine : voxEarworm.indigo;
            const w = LINK_W + (broken ? 2 : 0);
            if (p <= 0) return null;
            // RevealPath draws with a dash pattern of its own: a dashed link is revealed solid, then shown dashed
            return g.l.dashed && p >= 1 ? (
              <path key={`l${i}`} d={pointsToD(g.pts)} fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" strokeDasharray="16 12" />
            ) : (
              <RevealPath key={`l${i}`} points={g.pts} p={p} color={color} width={w} />
            );
          })}
          {[...byId.values()].map((n) => {
            const s = popScale(f, n.at, k);
            return s > 0 ? (
              <g key={n.id} transform={`translate(${n.x} ${n.y}) scale(${s})`}>
                <NodeShape n={n} />
              </g>
            ) : null;
          })}
        </Layer>
        {linkGeo.map((g, i) => {
          if (!g) return null;
          const mid = pointAt(g.pts, 0.5);
          return (
            <React.Fragment key={`lx${i}`}>
              {g.l.breakAt !== undefined && <XMark x={mid.x} y={mid.y} size={70} delay={g.l.breakAt} duration={8} color={RED} strokeWidth={7} seed={`${ctx.seed}-x${i}`} />}
              {g.l.label && f >= g.at + 6 * k && <CapsLine text={g.l.label} x={mid.x} y={mid.y + 40} role="subLabel" cap={26} color={voxEarworm.onGroundSoft} seed={`${ctx.seed}-ll${i}`} />}
            </React.Fragment>
          );
        })}
        {[...byId.values()].map((n) => (
          <React.Fragment key={`nl${n.id}`}>
            {n.label && f >= n.at + 3 * k && (
              <CapsLine text={n.label} x={n.x} y={n.labelAbove ? n.y - nodeHalfH(n) - 34 : n.y + nodeHalfH(n) + 38} role="subLabel" cap={30} seed={`${ctx.seed}-n${n.id}`} />
            )}
            {n.litAt !== undefined && f >= n.litAt && (
              // the ring takes in the label under the node
              <HandRing cx={n.x} cy={n.y + (n.label && !n.labelAbove ? 26 : 0)} rx={(n.kind === "screen" ? (n.w ?? 520) / 2 : 74 * (n.scale ?? 1)) + 30} ry={nodeHalfH(n) + 34 + (n.label && !n.labelAbove ? 30 : 0)} delay={n.litAt} color={voxEarworm.accent} width={6} seed={`${ctx.seed}-r${n.id}`} />
            )}
          </React.Fragment>
        ))}

        {/* the strip (whole message) and its pieces */}
        {strip && f >= (strip.at ?? 0) && (
          // the strip unfurls from its left edge (one wrapper); each piece then tilts about its own centre
          <div style={{ position: "absolute", inset: 0, transformOrigin: `${strip.x}px 50%`, transform: `scaleX(${ease("unfurl")(clamp01((f - (strip.at ?? 0) + 1) / (6 * k)))})` }}>
            {Array.from({ length: strip.pieces }, (_, i) => {
              const hideAt = strip.hideAt !== undefined ? strip.hideAt + i * (strip.hideStagger ?? 0) : Infinity;
              if (f >= hideAt) return null;
              const c = pieceCentre(i);
              const rot = cutP * (rand(`${ctx.seed}-pr${i}`) * 2 - 1) * 5;
              const dy = cutP * (rand(`${ctx.seed}-py${i}`) * 2 - 1) * 14;
              return (
                <div key={`sp${i}`} style={{ position: "absolute", left: c.x - pieceW / 2, top: c.y - stripH / 2 + dy, width: pieceW + 1, height: stripH, background: voxEarworm.paperTag, transform: `rotate(${rot}deg)`, display: "flex", alignItems: "center", justifyContent: "center" }}>
                  {strip.numbered && cutP > 0.5 && <div style={{ ...capTrim, ...typeStyle({ ...earwormType.subLabel, cap: PKT_CAP, color: voxEarworm.paperTagInk }) }}>{i + 1}</div>}
                </div>
              );
            })}
          </div>
        )}
        {strip?.text && f >= (strip.at ?? 0) + 4 * k && cutP < 0.3 && (
          <CapsLine text={strip.text} x={strip.x + strip.w / 2} y={strip.y + stripH / 2} role="subLabel" cap={34} color={voxEarworm.paperTagInk} seed={`${ctx.seed}-st`} />
        )}
        {strip && strip.cutAt !== undefined && f >= strip.cutAt - 4 * k && cutP < 1 && (
          <Layer>
            {Array.from({ length: strip.pieces - 1 }, (_, i) => {
              const x = strip.x + (i + 1) * pieceW;
              return <line key={`cut${i}`} x1={x} y1={strip.y - 16} x2={x} y2={strip.y + stripH + 16} stroke={voxEarworm.accent} strokeWidth={4} strokeDasharray="8 7" />;
            })}
          </Layer>
        )}

        {/* the tray: empty slots, "?" for missing ones after the sort, the merged strip */}
        {tray && f >= (tray.at ?? 0) && mergeP < 1 && Array.from({ length: tray.n }, (_, i) => {
          const c = slotCentre(i);
          const missing = tray.sortAt !== undefined && f >= tray.sortAt + 8 * k && !filled.has(i);
          return (
            <div key={`ts${i}`} style={{ position: "absolute", left: c.x - SLOT_W / 2, top: c.y - PKT_H / 2, width: SLOT_W, height: PKT_H, border: `3px dashed ${missing ? RED : voxEarworm.onGroundSoft}`, boxSizing: "border-box", display: "flex", alignItems: "center", justifyContent: "center" }}>
              {missing && <div style={{ ...capTrim, ...typeStyle({ ...earwormType.subLabel, cap: PKT_CAP, color: RED }) }}>?</div>}
            </div>
          );
        })}
        {tray?.label && f >= (tray.at ?? 0) && (
          <CapsLine text={tray.label} x={tray.x} y={tray.y - PKT_H / 2 - 34} role="subLabel" cap={28} color={voxEarworm.onGroundSoft} seed={`${ctx.seed}-tl`} />
        )}

        {/* packets */}
        {all.map((p) => {
          const pts = route(p);
          if (pts.length < 1) return null;
          const { at, arrive } = timing(p, pts);
          if (f < at) return null;
          const inTray = p.slot !== undefined && tray;
          if (!inTray && f >= arrive && !p.keep && !(p.holdUntil !== undefined && f < p.holdUntil)) return null;
          if (inTray && tray?.mergeAt !== undefined && f >= tray.mergeAt + 6 * k) return null;
          let pos: Pt = pts.length === 1 ? pts[0] : pointAt(pts, ease("slide")(clamp01((f - at) / Math.max(1, arrive - at))));
          if (inTray && f >= arrive) {
            pos = slotCentre(p.slot!);
            if (tray!.sortAt !== undefined && p.num !== undefined && f >= tray!.sortAt) {
              const sp = ease("enter")(clamp01((f - tray!.sortAt) / (8 * k)));
              const to = slotCentre(p.num - 1);
              pos = { x: pos.x + (to.x - pos.x) * sp, y: pos.y + (to.y - pos.y) * sp - Math.sin(sp * Math.PI) * 50 };
            }
          }
          const text = p.text ?? (p.num !== undefined ? String(p.num) : "");
          return (
            <React.Fragment key={p.key}>
              <Tag x={pos.x} y={pos.y} text={text} color={p.color ?? "white"} seed={`${ctx.seed}-${p.key}`} />
              {p.ringAt !== undefined && f >= p.ringAt && (
                <HandRing cx={pos.x} cy={pos.y} rx={tagWidth(text) / 2 + 26} ry={PKT_H / 2 + 22} delay={p.ringAt} color={voxEarworm.accent} width={5} seed={`${ctx.seed}-${p.key}-r`} />
              )}
            </React.Fragment>
          );
        })}
        {tray && tray.mergeAt !== undefined && f >= tray.mergeAt && (
          <div style={{ position: "absolute", left: tray.x - (tray.n * SLOT_W) / 2, top: tray.y - PKT_H / 2, width: tray.n * SLOT_W, height: PKT_H, background: voxEarworm.paperTag, transformOrigin: "50% 50%", transform: `scaleY(${ease("enter")(clamp01((f - tray.mergeAt + 1) / (5 * k)))})`, display: "flex", alignItems: "center", justifyContent: "center" }}>
            {tray.text && <div style={{ whiteSpace: "nowrap", ...capTrim, ...typeStyle({ ...earwormType.subLabel, cap: 30, color: voxEarworm.paperTagInk }) }}>{tray.text}</div>}
          </div>
        )}
      </div>

      {/* outside the camera: notes and title stay put */}
      {notes.map((n, i) => {
        const at = n.at ?? 0;
        if (f < at || (n.until !== undefined && f >= n.until)) return null;
        return (
          <LabelStrip key={`no${i}`} lines={[n.text]} x={n.x} y={n.y} delay={at} reveal="wipe" sub={n.sub} seed={`${ctx.seed}-no${i}`}
            role={{ ...earwormType.stripLabel, cap: 44, color: n.accent ? voxEarworm.accent : voxEarworm.offWhite }} />
        );
      })}
      {title && f >= (titleAt ?? 0) && <CapsLine text={title} x={960} y={96} role="stripLabel" cap={54} seed={`${ctx.seed}-t`} />}
    </RecipeFrame>
  );
};
