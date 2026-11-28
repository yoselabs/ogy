// node build.mjs : builds lab29d-standalone.html from src/ (lab 28's stylesheet and data + the 29D modules, inline, no server)
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const read = (n) => fs.readFileSync(path.join(here, "src", n), "utf8");
const modules = ["data.js", "extras.js", "icons.js", "core.js", "palette.js", "model.js", "layout.js", "route.js", "route2.js", "cards.js", "kinds.js", "detail.js", "draw.js", "ui.js"];
const head = read("head.html").replace("Product board v2 (prototype)", "Board lab 29D (prototype)");
const html = `${head}<style>${read("style.base.css")}${read("style.29d.css")}</style>\n</head><body>\n${read("body29d.html")}<script>\n${modules.map(read).join("\n")}\n</script></body></html>\n`;
fs.writeFileSync(path.join(here, "lab29d-standalone.html"), html);
console.log("lab29d-standalone.html", html.length);
