import { registerRoot } from "remotion";
import { ThumbRoot } from "./ThumbRoot";

// Separate entry point so thumbnails never touch the video Root:
//   npx remotion still src/thumb/index.ts ThumbTall out/thumb_9x16.png
registerRoot(ThumbRoot);
