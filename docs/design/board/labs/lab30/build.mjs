// node build.mjs --stage=A|B|C|D : builds lab30a-standalone.html from src/ (data inline, no server). One src/ tree for all stages (CONTRACT section 8).
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const stage = (process.argv.find((a) => a.startsWith("--stage=")) || "--stage=A").slice(8).toUpperCase();
const read = (n) => fs.readFileSync(path.join(here, "src", n), "utf8");
const modules = ["data.js", "extras.js", "icons.js", "bands.js", "defects.js", "core.js", "gen.js", "palette.js", "cards.js", "kinds.js", "detail.js", "frame.js", "model.js", "geom.js", "layout.js", "scene.js", "ports.js", "route.js", "paths.js", "channels.js", "routes.js", "labels.js", "paint.js", "camera.js", "board-api.js", "ui.js", "boot.js"];
// wrap/wrap.js (pure, tested in wrap/wrap.test.mjs) is inlined as WRAP: "export" stripped, in a function scope so its names stay private
const wrapJs = `const WRAP=(()=>{\n${fs.readFileSync(path.join(here, "wrap", "wrap.js"), "utf8").replace(/^export /gm, "")}\nreturn{wrapText,joinLines,normalise}})();`;
const head = read("head.html").replace("Product board v2 (prototype)", `Board lab 30${stage.toLowerCase()}`);
let html = `${head}<style>${read("style.base.css")}${read("style.29d.css")}${read("style.css")}</style>\n</head><body>\n${read("body.html")}<script>\nconst STAGE=${JSON.stringify(stage)};\n${wrapJs}\n${modules.map(read).join("\n")}\n</script></body></html>\n`;
if (stage !== "A" && stage !== "B") { // 30C quick look: own files, spliced in before boot
  const at = html.indexOf("const BOOT_MS"), pre = html.slice(0, at), ql = read("quicklook.js");
  html = pre.replace(/<\/style>/, read("style-ql.css") + "</style>") + ql + "\n" + html.slice(at);
}
if (stage === "D") { // 30D hats and lenses: PerspectiveSpec data inlined (export stripped), joined layout, lenses, hat switch; spliced after quick look, before boot
  const persp = fs.readFileSync(path.join(here, "perspectives", "perspectives.js"), "utf8").replace(/^export default .*$/m, "").replace(/^export /gm, "");
  const dataEnd = html.indexOf("// ===== perspective stage");
  html = html.slice(0, dataEnd) + `const PERSP=(()=>{\n${persp}\nreturn{FIELDS,KINDS,SPECS,HATS}})();\n` + html.slice(dataEnd);
  const at = html.indexOf("const BOOT_MS");
  html = html.slice(0, at).replace(/<\/style>/, read("style-hats.css") + "</style>") + ["joined.js", "hats.js", "lenses.js"].map(read).join("\n") + "\n" + html.slice(at);
}
const out = `lab30${stage.toLowerCase()}-standalone.html`;
fs.writeFileSync(path.join(here, out), html);
console.log(out, html.length);
