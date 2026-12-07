import React from "react";
import { Composition } from "remotion";
import { EditVideo, calculateEditMetadata, defaultEditProps } from "./studio/EditVideo";

// Everything is authored at 1080p design size. Render 4K with --scale=2 (DesignSpace keeps it sharp).
const HD = { width: 1920, height: 1080 } as const;

export const RemotionRoot: React.FC = () => (
  <>
    {/* a talking-head edit: renders public/projects/<slug>/ — pass --props='{"project":"<slug>"}' */}
    <Composition id="Edit" component={EditVideo} {...HD} fps={25} durationInFrames={250}
      defaultProps={defaultEditProps} calculateMetadata={calculateEditMetadata} />
  </>
);
