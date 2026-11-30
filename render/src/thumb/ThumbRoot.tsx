import React from "react";
import { Composition } from "remotion";
import { thumbPresets } from "./presets";

// Per-video data lives in presets/<slug>.tsx; the brand (badge, type, grain) never changes.
// Each preset registers a tall and a wide composition, so:
//   npx remotion still src/thumb/index.ts ThumbWide-chameleon-mirror-box out.png
export const ThumbRoot: React.FC = () => (
  <>
    {thumbPresets.map(({ ids, size, Art }) => (
      <React.Fragment key={ids.tall}>
        <Composition
          id={ids.tall}
          component={Art}
          width={size.tall[0]}
          height={size.tall[1]}
          fps={30}
          durationInFrames={1}
          defaultProps={{ layout: "tall" as const }}
        />
        <Composition
          id={ids.wide}
          component={Art}
          width={size.wide[0]}
          height={size.wide[1]}
          fps={30}
          durationInFrames={1}
          defaultProps={{ layout: "wide" as const }}
        />
      </React.Fragment>
    ))}
  </>
);
