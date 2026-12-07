import React from "react";
import { AbsoluteFill } from "remotion";
import { ARollPicture } from "../studio/aroll";
import type { Framing } from "../studio/types";
import { RecipeFrame, type RecipeProps } from "./shared";

export type TalkingHeadProps = {
  /** `full` (default), `punch` (zoomed on the face), `push` (slow push-in over the scene), `left` / `right` (the speaker
   *  in a torn-edge panel on that side; the look's ground fills the other half: put an overlay there) */
  framing?: Framing;
  /** explicit zoom, overriding the framing's (1 = the camera frame) */
  zoom?: number;
  /** panel framings: ground of the free half ("auto" = the look's) */
  ground?: "auto" | "collage" | "theme";
};

/**
 * Recipe "talking head": the speaker (the edited A-roll) at the timeline position of this scene. Every gap between the
 * storyboard's cutaway scenes is an implicit TalkingHead scene with the storyboard's `aroll` defaults; write one explicitly
 * only to change the framing for a stretch (a punch-in on a key line, a side panel next to a list).
 * Jump cuts inside it alternate full / punch when `aroll.jumpCuts` is `alternate` (the default), hiding the cut.
 */
export const TalkingHead: React.FC<RecipeProps<TalkingHeadProps>> = ({ ctx, framing = "full", zoom, ground = "auto" }) => {
  const picture = <ARollPicture framing={framing} sceneStart={ctx.sceneStart} dur={ctx.dur} missing={ctx.missing} zoom={zoom} />;
  if (framing === "left" || framing === "right") {
    return (
      <AbsoluteFill>
        <RecipeFrame seed={ctx.seed} ground={ground}>{null}</RecipeFrame>
        {picture}
      </AbsoluteFill>
    );
  }
  return <AbsoluteFill style={{ background: "#000" }}>{picture}</AbsoluteFill>;
};
