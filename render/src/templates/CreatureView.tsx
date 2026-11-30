import React from "react";
import { ThroughTheirEyes, type ThroughTheirEyesProps } from "./ThroughTheirEyes";

/** Pilot cast preset ids (deep-sea topic). Kept as a type alias; new ids are welcome. */
export type Subject = string;

export type CreatureViewProps = Omit<ThroughTheirEyesProps, "preset" | "topic"> & {
  subject: Subject;
};

/** Back-compat alias: `creature_view` == ThroughTheirEyes pinned to the pilot's deep-sea cast. */
export const CreatureView: React.FC<CreatureViewProps> = ({ subject, ...rest }) => <ThroughTheirEyes {...rest} preset={subject} topic="deep-sea" />;
