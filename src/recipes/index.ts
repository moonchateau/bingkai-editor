import type React from "react";
import { ColdOpenYear } from "./ColdOpenYear";
import { DataChart } from "./DataChart";
import { DocumentHighlight } from "./DocumentHighlight";
import { EndCard } from "./EndCard";
import { FootageClip } from "./FootageClip";
import { GiantWordCard } from "./GiantWordCard";
import { KaraokeQuote } from "./KaraokeQuote";
import { KeywordCut } from "./KeywordCut";
import { MapRouteScene } from "./MapRouteScene";
import { MontageCrane } from "./MontageCrane";
import { NameCardInterview } from "./NameCardInterview";
import { NetworkDiagram } from "./NetworkDiagram";
import { PhotoCollageUnfold } from "./PhotoCollageUnfold";
import { QuoteCard } from "./QuoteCard";
import { SeriesIdent } from "./SeriesIdent";
import { ChapterCard } from "./scrapbook/ChapterCard";
import { PaperStat } from "./scrapbook/PaperStat";
import { SpecimenCompare } from "./scrapbook/SpecimenCompare";
import { SpecimenInterview } from "./scrapbook/SpecimenInterview";
import { SpecimenPlate } from "./scrapbook/SpecimenPlate";
import { StampedStat } from "./scrapbook/StampedStat";
import { TalkingHead } from "./TalkingHead";
import { BulletList, ChapterTag, KeywordPop, LowerThirdOverlay, PhotoPop } from "./overlay/overlays";

export * from "./shared";
export { ColdOpenYear, DataChart, DocumentHighlight, EndCard, FootageClip, GiantWordCard, KaraokeQuote, KeywordCut, MapRouteScene, MontageCrane, NameCardInterview, NetworkDiagram, PhotoCollageUnfold, QuoteCard, SeriesIdent };
export { ChapterCard, PaperStat, SpecimenCompare, SpecimenInterview, SpecimenPlate, StampedStat, TalkingHead };
export { BulletList, ChapterTag, KeywordPop, LowerThirdOverlay, PhotoPop };

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Entry = { component: React.FC<any>; events: string[] };

/** storyboard.json `scenes[].recipe` -> component: full-frame pictures. Every recipe also accepts `ctx` (see shared.tsx) and the events listed. */
export const RECIPES: Record<string, Entry> = {
  // the speaker (every gap between cutaways is an implicit TalkingHead)
  TalkingHead: { component: TalkingHead, events: [] },
  // cutaways
  ColdOpenYear: { component: ColdOpenYear, events: ["year", "place"] },
  KeywordCut: { component: KeywordCut, events: ["pop", "sub", "exit"] },
  PhotoCollageUnfold: { component: PhotoCollageUnfold, events: ["title"] },
  NameCardInterview: { component: NameCardInterview, events: ["resolve", "lowerThird", "exit"] },
  KaraokeQuote: { component: KaraokeQuote, events: [] },
  GiantWordCard: { component: GiantWordCard, events: ["converge", "photo", "exit"] },
  MontageCrane: { component: MontageCrane, events: [] },
  MapRoute: { component: MapRouteScene, events: ["route", "label"] },
  DocumentHighlight: { component: DocumentHighlight, events: ["ring0", "ring1", "ring2", "hl0", "hl1", "hl2", "read", "isolate", "push"] },
  DataChart: { component: DataChart, events: ["count", "label"] },
  // how-it-works diagrams: nodes, links, packets, timed by their own props (kit extension, not measured)
  NetworkDiagram: { component: NetworkDiagram, events: [] },
  QuoteCard: { component: QuoteCard, events: ["type", "done", "credit"] },
  EndCard: { component: EndCard, events: [] },
  SeriesIdent: { component: SeriesIdent, events: [] },
  FootageClip: { component: FootageClip, events: ["lowerThird", "date"] },
  // scrapbook look (voxScrapbook, analysis/vox-sample/vox_braintravel.md)
  ChapterCard: { component: ChapterCard, events: ["number", "title"] },
  SpecimenPlate: { component: SpecimenPlate, events: ["subject", "backdrop", "magnifier", "label0", "label1", "label2", "label3", "source", "swap"] },
  PaperStat: { component: PaperStat, events: ["value", "context", "payoff"] },
  StampedStat: { component: StampedStat, events: ["stamp"] },
  SpecimenCompare: { component: SpecimenCompare, events: ["left", "right", "callouts"] },
  SpecimenInterview: { component: SpecimenInterview, events: ["label"] },
};

/** storyboard.json `overlays[].recipe` -> component: graphics over the picture, on a transparent frame (src/recipes/overlay/). */
export const OVERLAYS: Record<string, Entry> = {
  LowerThird: { component: LowerThirdOverlay, events: [] },
  KeywordPop: { component: KeywordPop, events: ["pop"] },
  PhotoPop: { component: PhotoPop, events: ["caption"] },
  BulletList: { component: BulletList, events: ["title", "item0", "item1", "item2", "item3", "item4"] },
  ChapterTag: { component: ChapterTag, events: [] },
};
