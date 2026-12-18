import { useEffect, useState } from "react";

export type Theme = "light" | "dark";
const KEY = "theme";

/** The saved theme, cream-white unless the owner switched to dark. */
export const savedTheme = (): Theme => (localStorage.getItem(KEY) === "dark" ? "dark" : "light");

export const useTheme = () => {
  const [theme, setTheme] = useState<Theme>(savedTheme);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem(KEY, theme);
  }, [theme]);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))] as const;
};
