import React from "react";
import { RIVER } from "../../kit/landscape/tone";
import { WideStage } from "../../kit/landscape/WideStage";
import { tokens } from "../../kit/tokens";
import { useTokens } from "../../kit/PaletteContext";

/**
 * A stand-in plate for a template that a later job will build: the river's flat
 * ground plus the template and setup names, so the timeline can be assembled and
 * every registered name resolves to something renderable.
 */
export const WideStub: React.FC<{ name: string; setup: string }> = ({ name, setup }) => {
  const c = useTokens();
  return (
    <WideStage bg={RIVER.mudDark}>
      <rect x={0} y={0} width={1920} height={330} fill={RIVER.skyHigh} />
      <rect x={0} y={330} width={1920} height={60} fill={RIVER.farBank} />
      <rect x={0} y={330} width={1920} height={6} fill={RIVER.farBankLit} />
      <rect x={0} y={390} width={1920} height={690} fill={c.tide} />
      <text
        x={960}
        y={540}
        textAnchor="middle"
        fontFamily={tokens.font.family}
        fontWeight={tokens.font.weightLabel}
        fontSize={88}
        fill={RIVER.silt}
      >
        {name}
      </text>
      <text x={960} y={640} textAnchor="middle" fontFamily={tokens.font.family} fontSize={54} fill={RIVER.siltDim}>
        {setup}
      </text>
    </WideStage>
  );
};
