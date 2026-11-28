import { create } from "zustand";

// The colour scheme: the system setting until the person picks one. `data-theme` on <html> overrides it in the theme
// file; the choice is kept in localStorage (guarded: a private window may refuse it).

export type ThemeMode = "system" | "light" | "dark";
const KEY = "ogy-theme";
const MODES: readonly ThemeMode[] = ["system", "light", "dark"];

function stored(): ThemeMode {
  try {
    const value = localStorage.getItem(KEY);
    return MODES.find((mode) => mode === value) ?? "system";
  } catch {
    return "system";
  }
}

function apply(mode: ThemeMode): void {
  if (mode === "system") document.documentElement.removeAttribute("data-theme");
  else document.documentElement.setAttribute("data-theme", mode);
}

interface ThemeState {
  readonly mode: ThemeMode;
  /** System, then light, then dark, then system again. */
  cycle(): void;
}

export const useTheme = create<ThemeState>((set, get) => ({
  mode: "system",
  cycle() {
    const next = MODES[(MODES.indexOf(get().mode) + 1) % MODES.length] ?? "system";
    try {
      localStorage.setItem(KEY, next);
    } catch {
      // the choice then lasts for this page only
    }
    apply(next);
    set({ mode: next });
  },
}));

/** Read the stored choice once, at start, before the first paint. */
export function startTheme(): void {
  const mode = stored();
  apply(mode);
  useTheme.setState({ mode });
}
