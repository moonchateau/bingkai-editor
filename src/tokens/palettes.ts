/**
 * Accent palettes and grounds for the Earworm look (storyboard `palette` and `ground`). Everything else in the look
 * stays fixed: B&W cut-outs, charcoal strips, condensed caps. One palette and one ground per video.
 *
 * `periwinkle` is the family measured on Vox frames (analysis/earworm-*.md). The others are derived from it in OKLCH:
 * the accent's hue (and a lightness that keeps ≥ 4.5:1 on the black ground) changes, and every other role keeps the
 * baseline's lightness step, chroma ratio and hue offset from the accent. Broken / lost things use the kit's data red
 * unless the accent is red or sits near it for colour-blind viewers (deuteranopia OKLab distance < 15): then a white X on
 * a grey line. docs/style-guide/16-talking-head.md §6.
 *
 * `ground: "paper"` puts every cutaway on Earworm's alternate white paper (#F6F6F6): what was drawn light on the black
 * ground (icons, labels on the ground, the white paper tags) turns to near-black ink, the accent family darkens to
 * ≥ 3.6:1 on the paper (same hue, same steps), and a white-X alert becomes an ink X. Strips, tapes and anything on its
 * own charcoal or accent fill keep their colours. Overlays over the camera do not change.
 *
 * Recipes never read the tables here: they use the `voxEarworm` tokens, which are CSS variables (`--bk-*`) falling back
 * to the periwinkle-on-black values. The Edit composition sets the variables from the storyboard (`paletteVars`), and
 * `useGround()` tells code that must branch (the ground texture, map shading, print shadows) which ground it is on.
 */
import { createContext, useContext, type CSSProperties } from "react";

export type PaletteName = "periwinkle" | "merah" | "oranye" | "kunyit" | "hijau" | "toska" | "jambu";
export type GroundName = "black" | "paper";

export type AccentFamily = {
  /** data, key words, X marks, rings, packets */
  accent: string;
  /** credit lines; lines on the white-paper ground */
  accentDeep: string;
  /** cables, vinyl labels */
  indigo: string;
  /** audio-visualizer glow: core, body, edge */
  glowCore: string;
  glowBody: string;
  glow: string;
  /** broken link X, lost packet, missing slot */
  alert: string;
  /** text on an `alert` fill */
  alertInk: string;
  /** a broken link's line */
  alertLine: string;
  /** the end-card marker underline (the end card keeps its own dark card on either ground) */
  underline: string;
};

/** ink for what is drawn straight on the ground (not on a strip, tape or fill of its own) */
export type GroundInk = {
  /** the ground itself */
  ground: string;
  /** icons, rules, dots */
  onGround: string;
  /** labels and captions */
  onGroundText: string;
  /** secondary labels, dashed outlines */
  onGroundSoft: string;
  /** the inside of an icon (a screen, a phone) */
  groundFill: string;
  /** a paper scrap lying on the ground (packets, strip pieces) and its ink */
  paperTag: string;
  paperTagInk: string;
  /** source / credit line under a document */
  sourceInk: string;
};

const RED = { alert: "#C03D40", alertInk: "#FFFFFF", alertLine: "#C03D40" }; // voxExplainer.red, the kit's data red
const WHITE_X = { alert: "#E1E3E5", alertInk: "#161616", alertLine: "#63605F" }; // tornWhite X on a darkCollage grey line
const INK_X = { alert: "#2A2A2A", alertInk: "#F6F6F6", alertLine: "#A5A5A5" }; // WHITE_X on the paper ground
const LEMON = "#F8F005";

export const ACCENT_PALETTES: Record<PaletteName, AccentFamily> = {
  // measured (Vox Earworm): technology, the internet, how things work
  periwinkle: { accent: "#6B74DE", accentDeep: "#4D5092", indigo: "#3A4A89", glowCore: "#8A92DB", glowBody: "#414AA6", glow: "#2A3293", ...RED, underline: LEMON },
  // history, politics, national stories (with the paper ground: merah-putih)
  merah: { accent: "#E54D45", accentDeep: "#9A3E32", indigo: "#903237", glowCore: "#E68073", glowBody: "#AB1E25", glow: "#8C031A", ...WHITE_X, underline: LEMON },
  // economy, energy, industry, prices
  oranye: { accent: "#EA7028", accentDeep: "#A2572B", indigo: "#9A4B2D", glowCore: "#ED9A6E", glowBody: "#B04703", glow: "#913502", ...WHITE_X, underline: LEMON },
  // culture, food, archives, old history
  kunyit: { accent: "#EBAA2D", accentDeep: "#AB853E", indigo: "#A77737", glowCore: "#F4CA82", glowBody: "#B67D01", glow: "#9B6704", ...RED, underline: "#EBAA2D" },
  // environment, farming, nature
  hijau: { accent: "#4AB962", accentDeep: "#3F8652", indigo: "#447A3E", glowCore: "#84CB92", glowBody: "#278837", glow: "#027112", ...WHITE_X, underline: LEMON },
  // science, health, the sea
  toska: { accent: "#0BBDB3", accentDeep: "#318985", indigo: "#2B8074", glowCore: "#79CFC9", glowBody: "#0B8A80", glow: "#057167", ...RED, underline: LEMON },
  // society, people, psychology, pop culture
  jambu: { accent: "#DD5F9D", accentDeep: "#994A6C", indigo: "#8B426D", glowCore: "#E38BB0", glowBody: "#A43673", glow: "#8D1461", ...WHITE_X, underline: LEMON },
};

/** the accent families on the paper ground: each accent darkened in OKLCH (same hue and chroma) to ≥ 3.6:1 on #F6F6F6,
 *  the other roles re-derived from it with the baseline steps. Periwinkle already passes (3.75:1). */
const PAPER_FAMILIES: Record<PaletteName, Pick<AccentFamily, "accent" | "accentDeep" | "indigo" | "glowCore" | "glowBody" | "glow">> = {
  periwinkle: { accent: "#6B74DE", accentDeep: "#4D5092", indigo: "#3A4A89", glowCore: "#8A92DB", glowBody: "#414AA6", glow: "#2A3293" },
  merah: { accent: "#E34B44", accentDeep: "#993C31", indigo: "#8E3136", glowCore: "#E47E71", glowBody: "#A91C24", glow: "#89021A" },
  oranye: { accent: "#D55D04", accentDeep: "#8E4617", indigo: "#86391B", glowCore: "#D8875C", glowBody: "#953C03", glow: "#772A01" },
  kunyit: { accent: "#AA7700", accentDeep: "#715318", indigo: "#6C4810", glowCore: "#B6945B", glowBody: "#744F04", glow: "#5B3B03" },
  hijau: { accent: "#1A943F", accentDeep: "#186332", indigo: "#23581D", glowCore: "#60A66F", glowBody: "#00631B", glow: "#024B09" },
  toska: { accent: "#049089", accentDeep: "#1A605E", indigo: "#11574F", glowCore: "#60A39E", glowBody: "#056059", glow: "#044942" },
  jambu: { accent: "#D15492", accentDeep: "#8E4062", indigo: "#803863", glowCore: "#D881A5", glowBody: "#992B69", glow: "#810057" },
};

export const GROUND_INK: Record<GroundName, GroundInk> = {
  // the measured Earworm values (voxEarworm ground, tornWhite, offWhite, labelGrey, groundScrap; AM cream source line)
  black: { ground: "#0A0A0A", onGround: "#E1E3E5", onGroundText: "#BEBDBE", onGroundSoft: "#A5A5A5", groundFill: "#181818", paperTag: "#E1E3E5", paperTagInk: "#161616", sourceInk: "#F3EFDB" },
  // Earworm's white paper (whitePaper, displayDark): ink stops above #161616, greys keep ≥ 4.5:1 for text
  paper: { ground: "#F6F6F6", onGround: "#1E1E1E", onGroundText: "#2A2A2A", onGroundSoft: "#5E5E5E", groundFill: "#E6E6E6", paperTag: "#2A2A2A", paperTagInk: "#F1F1F1", sourceInk: "#4A4A4A" },
};

export const PALETTE_NAMES = Object.keys(ACCENT_PALETTES) as PaletteName[];

/** the colours of a palette on a ground */
export const paletteFamily = (name: PaletteName = "periwinkle", ground: GroundName = "black"): AccentFamily => {
  const base = ACCENT_PALETTES[name] ?? ACCENT_PALETTES.periwinkle;
  if (ground !== "paper") return base;
  const alert = base.alert === WHITE_X.alert ? INK_X : { alert: base.alert, alertInk: base.alertInk, alertLine: base.alertLine };
  return { ...base, ...PAPER_FAMILIES[name], ...alert };
};

type Role = keyof AccentFamily | keyof GroundInk;
const FALLBACK: Record<Role, string> = { ...ACCENT_PALETTES.periwinkle, ...GROUND_INK.black };

/** the CSS variable of a role: `--bk-accent`, `--bk-on-ground`, … */
const varName = (role: string) => `--bk-${role.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}`;

/** `var(--bk-<role>, <periwinkle-on-black value>)`: what the voxEarworm tokens hold */
export const paletteVar = (role: Role) => `var(${varName(role)}, ${FALLBACK[role]})`;

/** style object setting every `--bk-*` variable (spread into the root element's style) */
export const paletteVars = (name: PaletteName = "periwinkle", ground: GroundName = "black"): CSSProperties =>
  Object.fromEntries(
    Object.entries({ ...paletteFamily(name, ground), ...(GROUND_INK[ground] ?? GROUND_INK.black) }).map(([k, v]) => [varName(k), v]),
  ) as CSSProperties;

/** the hex value behind a token, for code that needs real colour arithmetic (pass `usePalette()`) */
export const resolveColor = (c: string, family: AccentFamily = ACCENT_PALETTES.periwinkle): string => {
  const m = /^var\(--bk-([a-z-]+),\s*([^)]+)\)$/.exec(c);
  if (!m) return c;
  const role = m[1].replace(/-([a-z])/g, (_, ch: string) => ch.toUpperCase()) as keyof AccentFamily;
  return family[role] ?? m[2];
};

/** the current palette's hex values (set by the Edit composition; periwinkle on black elsewhere) */
export const PaletteContext = createContext<AccentFamily>(ACCENT_PALETTES.periwinkle);
export const usePalette = () => useContext(PaletteContext);

/** the current ground (set by the Edit composition; black elsewhere) */
export const GroundContext = createContext<GroundName>("black");
export const useGround = () => useContext(GroundContext);
