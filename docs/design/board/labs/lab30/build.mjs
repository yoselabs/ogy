// node build.mjs --stage=A : builds lab30a-standalone.html from src/ (data inline, no server). One src/ tree for all stages (CONTRACT section 8).
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const stage = (process.argv.find((a) => a.startsWith("--stage=")) || "--stage=A").slice(8).toUpperCase();
const read = (n) => fs.readFileSync(path.join(here, "src", n), "utf8");
const modules = ["data.js", "extras.js", "icons.js", "bands.js", "defects.js", "core.js", "gen.js", "palette.js", "cards.js", "kinds.js", "detail.js", "frame.js", "model.js", "geom.js", "layout.js", "scene.js", "ports.js", "route.js", "paths.js", "channels.js", "routes.js", "labels.js", "paint.js", "camera.js", "board-api.js", "ui.js", "boot.js"];
const head = read("head.html").replace("Product board v2 (prototype)", `Board lab 30${stage.toLowerCase()}`);
let html = `${head}<style>${read("style.base.css")}${read("style.29d.css")}${read("style.css")}</style>\n</head><body>\n${read("body.html")}<script>\nconst STAGE=${JSON.stringify(stage)};\n${modules.map(read).join("\n")}\n</script></body></html>\n`;
if (stage !== "A") { // 30C quick look: own files, spliced in before boot
  const at = html.indexOf("const BOOT_MS"), pre = html.slice(0, at), ql = read("quicklook.js");
  html = pre.replace(/<\/style>/, read("style-ql.css") + "</style>") + ql + "\n" + html.slice(at);
}
const out =`lab30${stage.toLowerCase()}-standalone.html`;
fs.writeFileSync(path.join(here, out), html);
console.log(out, html.length);
