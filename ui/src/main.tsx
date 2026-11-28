import "./ui/fonts.css";
import "./ui/theme.css";
import "./engine/board.css";
import { createRoot } from "react-dom/client";
import { App } from "./app/App";
import { startTheme } from "./app/providers/theme";

const host = document.getElementById("app");
if (!host) throw new Error("index.html has no #app");

startTheme();
createRoot(host).render(<App />);
