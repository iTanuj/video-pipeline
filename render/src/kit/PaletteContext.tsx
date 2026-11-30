import React, { createContext, useContext } from "react";
import { deepSea, type PaletteColors } from "./palettes/deep-sea";
import { resolvePalette } from "./palettes";

export type PaletteContextValue = {
  palette: string;
  colors: PaletteColors;
};

const PaletteContext = createContext<PaletteContextValue>({ palette: "deep-sea", colors: deepSea });

/** Wrap a composition (or a gallery cell) in this to pin every kit component below it to one topic palette. */
export const PaletteProvider: React.FC<{ palette?: string; children: React.ReactNode }> = ({ palette, children }) => {
  const resolved = resolvePalette(palette);
  const value = React.useMemo(() => ({ palette: palette ?? "deep-sea", colors: resolved.colors }), [palette, resolved]);
  return <PaletteContext.Provider value={value}>{children}</PaletteContext.Provider>;
};

/** The active topic's colours. Defaults to deep-sea outside any provider. */
export const useTokens = (): PaletteColors => useContext(PaletteContext).colors;

/** The active topic's palette name. */
export const usePaletteName = (): string => useContext(PaletteContext).palette;
