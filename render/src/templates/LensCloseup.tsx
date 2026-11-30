import React from "react";
import { HookCloseup } from "./HookCloseup";

/** Back-compat alias: the pilot's lens_closeup template == HookCloseup with the built-in flashlight hero. */
export const LensCloseup: React.FC<React.ComponentProps<typeof HookCloseup>> = (props) => <HookCloseup {...props} />;
