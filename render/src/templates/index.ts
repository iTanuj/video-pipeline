import React from "react";
import { CreatureView } from "./CreatureView";
import { ThroughTheirEyes } from "./ThroughTheirEyes";
import { EndCard } from "./EndCard";
import { EyesReveal } from "./EyesReveal";
import { DiverMoment } from "./DiverMoment";
import { HookCloseup } from "./HookCloseup";
import { LensCloseup } from "./LensCloseup";
import { WideDiver } from "./WideDiver";
import { FlipTransition } from "./FlipTransition";
import { Placeholder } from "./Placeholder";
import { PovBeam } from "./PovBeam";
import { BoxTopdown } from "./BoxTopdown";
import { ChameleonFlank } from "./ChameleonFlank";
import { MirrorSplit } from "./MirrorSplit";
import { CopyFan } from "./CopyFan";
import { GlassPush } from "./GlassPush";
import { ReverseView } from "./ReverseView";
import { GaugePair } from "./GaugePair";
import { DiagramPlate } from "./DiagramPlate";
import { WideGillWall } from "./wide/WideGillWall";
import { WideRiverBank } from "./wide/WideRiverBank";
import { WideBodyCutaway } from "./wide/WideBodyCutaway";
import { WideOrganCloseup } from "./wide/WideOrganCloseup";
import { WideSinkScale } from "./wide/WideSinkScale";
import { WideColdWater } from "./wide/WideColdWater";
import { WideLampCone } from "./wide/WideLampCone";
import { WideSharkSenses } from "./wide/WideSharkSenses";

/** Template registry: `timeline.scenes[].template` is looked up here by name. */
export const templates: Record<string, React.FC<any>> = {
  placeholder: Placeholder,
  pov_beam: PovBeam,
  flip_transition: FlipTransition,
  // pilot names (kept for existing timelines)
  creature_view: CreatureView,
  eyes_reveal: EyesReveal,
  lens_closeup: LensCloseup,
  wide_diver: WideDiver,
  diver_moment: DiverMoment,
  end_card: EndCard,
  // generalised names
  through_their_eyes: ThroughTheirEyes,
  hook_closeup: HookCloseup,
  // chameleon-mirror-box (stage 6b): all built on the 6a cast
  box_topdown: BoxTopdown,
  chameleon_flank: ChameleonFlank,
  mirror_split: MirrorSplit,
  copy_fan: CopyFan,
  glass_push: GlassPush,
  reverse_view: ReverseView,
  gauge_pair: GaugePair,
  diagram_plate: DiagramPlate,
  // landscape pilot (stage 4): wide 1920x1080 plates
  WideGillWall,
  WideRiverBank,
  WideBodyCutaway,
  WideOrganCloseup,
  WideSinkScale,
  WideColdWater,
  WideLampCone,
  WideSharkSenses,
};
